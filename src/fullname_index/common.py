from __future__ import annotations

import re
from pathlib import Path


def sql_path(path: Path) -> str:
    return str(path.resolve()).replace("\\", "/").replace("'", "''")


def normalize_name(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())
