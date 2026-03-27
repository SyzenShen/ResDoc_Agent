from typing import List
from pathlib import Path


def build_paths_for_files(files) -> List[str]:
    paths = []
    for f in files:
        p = Path(getattr(f, 'file').path)
        if p.exists():
            paths.append(str(p))
    return paths
