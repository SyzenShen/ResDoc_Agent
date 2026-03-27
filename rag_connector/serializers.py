from rest_framework import serializers
from .models import DocumentKnowledgeBinding, AiQueryLog


class DocumentKnowledgeBindingSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentKnowledgeBinding
        fields = [
            'id',
            'file',
            'dataset_name',
            'ragflow_document_id',
            'parse_type',
            'parse_status',
            'doc_hash',
            'sync_enabled',
            'last_synced_at',
            'last_error',
            'metadata_snapshot',
            'created_at',
            'updated_at',
        ]


class AiQueryLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = AiQueryLog
        fields = [
            'id',
            'user',
            'project',
            'query',
            'answer_summary',
            'cited_files',
            'exported_manifest_path',
            'created_at',
        ]
