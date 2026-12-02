"""第二阶段公共工具：路径、JSON 读写、版本与配置指纹。

所有路径均由项目根目录推导，不依赖当前工作目录。
"""

from __future__ import annotations

import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from core.paths import CONFIG_DIR, PROJECT_ROOT, results_dir

STAGE2_CONFIG_DIR = CONFIG_DIR
DUT_SPEC_DIR = CONFIG_DIR / "duts"
DOCS_DIR = PROJECT_ROOT / "docs"
#: 生成产物统一放在 reports/stage2/，与 reports/ Python 包共存但不互相导入
REPORTS_ROOT = PROJECT_ROOT / "reports" / "stage2"


def stage2_results_dir() -> Path:
    """第二阶段运行目录：<结果目录>/stage2。"""
    return results_dir() / "stage2"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def timestamp_slug() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def read_json(path: Path, default: Any = None) -> Any:
    if not path.is_file():
        return default
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    return path


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return path


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def config_fingerprint(paths: Iterable[Path]) -> str:
    """对一组配置文件路径与内容做稳定指纹，用于追溯配置版本。"""
    digest = hashlib.sha256()
    for path in sorted(Path(p) for p in paths):
        if not path.is_file():
            digest.update(f"{path.name}:MISSING\n".encode("utf-8"))
            continue
        digest.update(path.name.encode("utf-8"))
        digest.update(file_sha256(path).encode("ascii"))
    return digest.hexdigest()[:16]


def environment_snapshot() -> dict[str, Any]:
    return {
        "python_version": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "project_root": str(PROJECT_ROOT),
        "results_dir": str(results_dir()),
    }


def relative(path: Path) -> str:
    """返回相对项目根目录的 POSIX 路径，便于报告引用。"""
    try:
        return Path(path).resolve().relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return str(path)
