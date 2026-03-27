from django.urls import path
from . import views

urlpatterns = [
    path('sync-document', views.sync_document),
    path('query', views.ai_query),
    path('export-manifest', views.export_manifest),
    path('bindings', views.list_bindings),
]
