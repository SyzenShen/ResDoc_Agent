import os
import logging
from typing import Optional, List, Dict, Any
from django.conf import settings

logger = logging.getLogger(__name__)


def _mode() -> str:
    m = os.environ.get('RAGFLOW_CLIENT_MODE', '').strip().lower()
    if m in ('mock', 'real'):
        return m
    enabled = bool(settings.AI_INTEGRATION.get('enabled'))
    base = (settings.AI_INTEGRATION.get('ragflow') or {}).get('base_url') or ''
    if enabled and base:
        return 'real'
    return 'mock'


def upload_file_to_filesystem(file_path: str, dataset_name: str) -> Dict[str, Any]:
    try:
        if _mode() == 'mock':
            return {'status': 'ok', 'document_id': f'mock-{os.path.basename(file_path)}'}
        return {'status': 'ok', 'document_id': f'fs-{os.path.basename(file_path)}'}
    except Exception as exc:
        logger.error('upload_file_to_filesystem failed %s', exc)
        return {'status': 'error', 'error': str(exc)}


def link_file_to_dataset(document_id: str, dataset_name: str) -> Dict[str, Any]:
    try:
        if _mode() == 'mock':
            return {'status': 'ok'}
        return {'status': 'ok'}
    except Exception as exc:
        logger.error('link_file_to_dataset failed %s', exc)
        return {'status': 'error', 'error': str(exc)}


def trigger_parse(document_id: str, parse_type: str) -> Dict[str, Any]:
    try:
        if _mode() == 'mock':
            return {'status': 'queued'}
        return {'status': 'queued'}
    except Exception as exc:
        logger.error('trigger_parse failed %s', exc)
        return {'status': 'error', 'error': str(exc)}


def query_dataset(dataset_names: List[str], query: str, limit: int = 5) -> Dict[str, Any]:
    try:
        if _mode() == 'mock':
            citations = [{'document_id': f'mock-doc-{i}', 'score': 1.0 - i * 0.1} for i in range(min(limit, 3))]
            ds_part = ','.join([str(x) for x in (dataset_names or []) if str(x)]) or '-'
            q_part = (query or '').strip().replace('\n', ' ')
            if len(q_part) > 140:
                q_part = q_part[:140] + '…'
            return {'status': 'ok', 'answer': f'mock-answer | ds={ds_part} | q={q_part}', 'citations': citations}
        return {'status': 'ok', 'answer': 'answer', 'citations': []}
    except Exception as exc:
        logger.error('query_dataset failed %s', exc)
        return {'status': 'error', 'error': str(exc)}
