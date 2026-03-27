from django.utils import timezone
from django.db import transaction
from django.db.models import Q
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import TokenAuthentication
from rest_framework.response import Response
from rest_framework import status

from file_upload.models import File
from file_upload.permission_utils import can_view_or_download_file, can_edit_file_metadata
from .models import DocumentKnowledgeBinding, AiQueryLog
from .serializers import DocumentKnowledgeBindingSerializer
from .services import ragflow_client
from .services.manifest_utils import build_paths_for_files


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@authentication_classes([TokenAuthentication])
def sync_document(request):
    file_id = request.data.get('file_id')
    dataset_name = (request.data.get('dataset_name') or '').strip()
    parse_type = (request.data.get('parse_type') or '').strip() or 'auto'
    try:
        f = File.objects.get(id=file_id)
    except File.DoesNotExist:
        return Response({'detail': 'file not found'}, status=status.HTTP_404_NOT_FOUND)
    if not can_view_or_download_file(request.user, f) or not can_edit_file_metadata(request.user, f):
        return Response({'detail': 'forbidden'}, status=status.HTTP_403_FORBIDDEN)
    doc_hash = f.checksum or ''
    metadata_snapshot = {
        'name': f.name,
        'size_bytes': f.size_bytes,
        'project': f.project,
        'file_format': f.file_format,
    }
    with transaction.atomic():
        binding, _ = DocumentKnowledgeBinding.objects.update_or_create(
            file=f,
            dataset_name=dataset_name,
            defaults={
                'parse_type': parse_type,
                'doc_hash': doc_hash,
                'metadata_snapshot': metadata_snapshot,
                'sync_enabled': True,
            },
        )
        up = ragflow_client.upload_file_to_filesystem(f.file.path, dataset_name)
        if up.get('status') != 'ok':
            binding.last_error = up.get('error') or 'upload failed'
            binding.parse_status = 'error'
            binding.save(update_fields=['last_error', 'parse_status'])
            return Response({'status': 'error', 'error': binding.last_error}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        binding.ragflow_document_id = up.get('document_id') or ''
        lk = ragflow_client.link_file_to_dataset(binding.ragflow_document_id, dataset_name)
        if lk.get('status') != 'ok':
            binding.last_error = lk.get('error') or 'link failed'
            binding.parse_status = 'error'
            binding.save(update_fields=['last_error', 'parse_status', 'ragflow_document_id'])
            return Response({'status': 'error', 'error': binding.last_error}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        tq = ragflow_client.trigger_parse(binding.ragflow_document_id, parse_type)
        if tq.get('status') == 'queued':
            binding.parse_status = 'queued'
            binding.last_error = ''
        elif tq.get('status') == 'ok':
            binding.parse_status = 'running'
            binding.last_error = ''
        else:
            binding.parse_status = 'error'
            binding.last_error = tq.get('error') or 'parse failed'
        binding.last_synced_at = timezone.now()
        binding.save()
    return Response(DocumentKnowledgeBindingSerializer(binding).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@authentication_classes([TokenAuthentication])
def ai_query(request):
    project_id = (request.data.get('project_id') or '').strip()
    query = (request.data.get('query') or '').strip()
    dataset_names = request.data.get('dataset_names') or []
    files_qs = File.objects.all()
    if project_id:
        files_qs = files_qs.filter(project=project_id)
    allowed_files = []
    for f in files_qs[:500]:
        if can_view_or_download_file(request.user, f):
            allowed_files.append(f)
    ds = []
    if dataset_names:
        ds = [str(d) for d in dataset_names if str(d)]
    else:
        ds = list(DocumentKnowledgeBinding.objects.filter(file__in=allowed_files).values_list('dataset_name', flat=True).distinct())
    res = ragflow_client.query_dataset(ds, query, limit=5)
    if res.get('status') != 'ok':
        return Response({'status': 'error', 'error': res.get('error') or 'query failed'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    cited_ids = []
    for c in res.get('citations') or []:
        doc_id = c.get('document_id') or ''
        bound = DocumentKnowledgeBinding.objects.filter(ragflow_document_id=doc_id).first()
        if bound and bound.file in allowed_files:
            cited_ids.append(bound.file_id)
    AiQueryLog.objects.create(
        user=request.user,
        project=project_id,
        query=query,
        answer_summary=res.get('answer') or '',
        cited_files=cited_ids,
    )
    return Response({'answer': res.get('answer'), 'cited_file_ids': cited_ids})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
@authentication_classes([TokenAuthentication])
def export_manifest(request):
    project_id = (request.data.get('project_id') or '').strip()
    selected = request.data.get('selected_file_ids') or []
    files_qs = File.objects.all()
    if project_id:
        files_qs = files_qs.filter(project=project_id)
    files = []
    for f in files_qs.filter(id__in=selected):
        if can_view_or_download_file(request.user, f):
            files.append(f)
    paths = build_paths_for_files(files)
    AiQueryLog.objects.create(
        user=request.user,
        project=project_id,
        query='',
        answer_summary='',
        cited_files=[f.id for f in files],
        exported_manifest_path='',
    )
    return Response({'paths': paths})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
@authentication_classes([TokenAuthentication])
def list_bindings(request):
    file_id = request.query_params.get('file_id')
    project_id = request.query_params.get('project_id')
    qs = DocumentKnowledgeBinding.objects.select_related('file').all()
    if file_id:
        qs = qs.filter(file_id=file_id)
    if project_id:
        qs = qs.filter(file__project=project_id)
    bindings = []
    for b in qs[:200]:
        if can_view_or_download_file(request.user, b.file):
            bindings.append(b)
    ser = DocumentKnowledgeBindingSerializer(bindings, many=True)
    return Response(ser.data)
