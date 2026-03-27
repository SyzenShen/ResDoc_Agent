from django.conf import settings
from django.db import models


class DocumentKnowledgeBinding(models.Model):
    file = models.ForeignKey('file_upload.File', on_delete=models.CASCADE, related_name='rag_bindings')
    dataset_name = models.CharField(max_length=255)
    ragflow_document_id = models.CharField(max_length=255, blank=True, default='')
    parse_type = models.CharField(max_length=50, blank=True, default='')
    parse_status = models.CharField(max_length=50, blank=True, default='pending')
    doc_hash = models.CharField(max_length=255, blank=True, default='')
    sync_enabled = models.BooleanField(default=True)
    last_synced_at = models.DateTimeField(blank=True, null=True)
    last_error = models.TextField(blank=True, default='')
    metadata_snapshot = models.JSONField(blank=True, default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('file', 'dataset_name')]
        ordering = ['-updated_at']


class AiQueryLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='ai_query_logs')
    project = models.CharField(max_length=255, blank=True, default='')
    query = models.TextField()
    answer_summary = models.TextField(blank=True, default='')
    cited_files = models.JSONField(blank=True, default=list)
    exported_manifest_path = models.CharField(max_length=1024, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
