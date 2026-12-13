import json
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
CONFIG = BACKEND.parent / "runtime-paths.json"
_runtime = {}
_models = None


def configure_storage(config=CONFIG):
    """源码版在加载路由、日志和任务服务之前统一解析路径。"""
    global _runtime, _models
    if getattr(sys, "frozen", False) or not config.is_file():
        return  # 打包版及只包含 backend 的 Docker 镜像保留原有目录
    settings = json.loads(config.read_text(encoding="utf-8-sig"))

    def directory(parent, value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{config}: 目录不能为空")
        return (parent / value).resolve()

    base = directory(config.parent, settings["storage"])
    models = directory(config.parent, settings["models"])
    venv = directory(config.parent, settings["venv"])
    paths = {}
    for key in ("videos", "audios", "screenshots", "uploads", "notes", "logs",
                "cache", "vector_db", "backups"):
        name = settings["directories"][key]
        path = directory(base, name)
        if Path(name).anchor or ".." in Path(name).parts or base not in path.parents:
            raise ValueError(f"{key} 必须是 storage 下的相对目录")
        paths[key] = path

    # 只有上传和截图对浏览器开放，任何目录都不能包含其他类别的文件。
    roots = [base, models, venv]
    for group in (roots, list(paths.values())):
        for i, path in enumerate(group):
            if any(path == p or path in p.parents or p in path.parents for p in group[:i]):
                raise ValueError(f"{config}: 目录重叠 {path}")
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    _runtime, _models = paths, models
    for setting, key in (("NOTE_OUTPUT_DIR", "notes"), ("OUT_DIR", "screenshots"),
                         ("VECTOR_DB_DIR", "vector_db")):
        os.environ[setting] = str(paths[key])


def storage_configured():
    return bool(_runtime)


def runtime_path(name, fallback):
    """子路径随所属目录移动，例如 notes/exports。"""
    if not _runtime:
        return Path(fallback)
    key, _, suffix = name.partition("/")
    return _runtime[key] / suffix


def upload_path(filename: str) -> Path:
    folder = runtime_path("uploads", "uploads").resolve()
    if not filename or any(c in filename for c in ("/", "\\", ":", "\x00")):
        raise ValueError("无效的上传文件名")
    path = (folder / filename).resolve()
    if path.parent != folder or filename in (".", ".."):
        raise ValueError("无效的上传文件名")
    return path


def _data_root():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return BACKEND / "data"


def get_data_dir(kind="audios"):
    folder = runtime_path(kind, _data_root() / "data")
    folder.mkdir(parents=True, exist_ok=True)
    return str(folder)


def get_model_dir(subdir: str = "whisper") -> str:
    if getattr(sys, "frozen", False):
        base = Path(os.getenv("APPDATA") or Path.home()) / "BiliNote" / "models"
    else:
        base = _models or (BACKEND / os.getenv("BILINOTE_MODELS_DIR", "models")).resolve()
    folder = base / subdir
    folder.mkdir(parents=True, exist_ok=True)
    return str(folder)


def get_app_dir(subdir: str = "") -> str:
    folder = runtime_path("cache", _data_root()) / subdir
    folder.mkdir(parents=True, exist_ok=True)
    return str(folder)
