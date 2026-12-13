import importlib.util
import json
import os
from pathlib import Path

import pytest


@pytest.fixture
def paths(monkeypatch):
    # 只加载路径模块，避免改动正在运行的服务及其配置。
    source = Path(__file__).resolve().parents[1] / "app/utils/path_helper.py"
    spec = importlib.util.spec_from_file_location("storage_paths", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for key in ("NOTE_OUTPUT_DIR", "OUT_DIR", "VECTOR_DB_DIR"):
        monkeypatch.delenv(key, raising=False)
    return module


def test_custom_paths(paths, tmp_path, monkeypatch):
    cfg = json.loads(paths.CONFIG.read_text(encoding="utf8"))
    cfg.update(storage="本地数据", models=str(tmp_path / "weights"))
    cfg["directories"].update(audios="media/audio", notes="results", screenshots="images")
    file = tmp_path / "runtime-paths.json"
    file.write_text(json.dumps(cfg), encoding="utf8")
    monkeypatch.chdir(tmp_path.parent)
    paths.configure_storage(file)
    root = tmp_path / "本地数据"
    assert Path(paths.get_model_dir()) == tmp_path / "weights/whisper"
    assert Path(paths.get_data_dir()) == root / "media/audio"
    assert Path(paths.get_data_dir("videos")) == root / "videos"
    assert paths.upload_path("上传.mp4") == root / "uploads/上传.mp4"
    assert Path(paths.get_app_dir("grid_output")) == root / "cache/grid_output"
    assert Path(paths.get_data_dir("notes/subtitles")) == root / "results/subtitles"
    assert paths.runtime_path("notes/exports", "") == root / "results/exports"
    assert Path(os.environ["OUT_DIR"]) == root / "images"
    assert Path(os.environ["NOTE_OUTPUT_DIR"]) == root / "results"
    assert Path(os.environ["VECTOR_DB_DIR"]) == root / "vector_db"
    assert all((root / name).is_dir() for name in cfg["directories"].values())


@pytest.mark.parametrize("folder", ["", ".", "../backend", "notes", "backups/old"])
def test_reject_shared_or_invalid_public_folder(paths, tmp_path, folder):
    cfg = json.loads(paths.CONFIG.read_text(encoding="utf8"))
    cfg["directories"]["uploads"] = folder
    file = tmp_path / "runtime-paths.json"
    file.write_text(json.dumps(cfg), encoding="utf8")
    with pytest.raises(ValueError):
        paths.configure_storage(file)
    assert not (tmp_path / "storage").exists()


@pytest.mark.parametrize("name", ["", "..", "../notes/a", r"..\notes\a", "a:b"])
def test_invalid_upload_name(paths, name):
    with pytest.raises(ValueError):
        paths.upload_path(name)
