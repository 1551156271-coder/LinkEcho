import os
from pathlib import Path

from app.config import load_env_file


PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = PROJECT_ROOT / "backend"


def test_load_env_file_sets_missing_values_without_overwriting_environment(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("DEEPSEEK_API_KEY=from-file\nUNRELATED=value\n", encoding="utf-8")
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setenv("UNRELATED", "from-environment")

    load_env_file(env_file)

    assert os.environ["DEEPSEEK_API_KEY"] == "from-file"
    assert os.environ["UNRELATED"] == "from-environment"


def test_project_import_paths_are_stable():
    import app
    import scripts.build_zhuziqing_corpus as builder

    assert Path(app.__file__).resolve().is_relative_to(BACKEND_ROOT)
    assert Path(builder.__file__).resolve().is_relative_to(PROJECT_ROOT)
