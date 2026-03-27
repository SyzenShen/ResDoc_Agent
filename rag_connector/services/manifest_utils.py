from typing import List, Dict, Any


def build_manifest_items_for_files(files) -> List[Dict[str, Any]]:
    items = []
    for f in files:
        name = getattr(f, 'title', '') or getattr(f, 'original_filename', '') or f'file_{getattr(f, "id", "")}'
        items.append({
            'file_id': getattr(f, 'id', None),
            'name': name,
            'project': getattr(f, 'project', ''),
            'download_url': f'/api/files/{getattr(f, "id", "")}/download/',
            'preview_url': f'/api/files/{getattr(f, "id", "")}/preview/',
        })
    return items
