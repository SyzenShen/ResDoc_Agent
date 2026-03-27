import os
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'file_project.settings')
os.environ.setdefault('DB_ENGINE', 'django.db.backends.sqlite3')
django.setup()

from django.contrib.auth import get_user_model
from rag_connector.models import DocumentKnowledgeBinding
from rag_connector.services import ragflow_client
from rag_connector.services.manifest_utils import build_manifest_items_for_files
from file_upload.models import File

def run():
    User = get_user_model()
    u = User.objects.first()
    if not u:
        print('no user')
        return
    f = File.objects.first()
    if not f:
        print('no file')
        return
    b, _ = DocumentKnowledgeBinding.objects.update_or_create(
        file=f,
        dataset_name='demo',
        defaults={'parse_type': 'auto', 'sync_enabled': True},
    )
    up = ragflow_client.upload_file_to_filesystem(f.file.path, 'demo')
    print('upload:', up)
    q = ragflow_client.query_dataset(['demo'], 'hello', limit=3)
    print('query:', q)
    manifest = build_manifest_items_for_files([f])
    print('manifest:', manifest)

if __name__ == '__main__':
    run()
