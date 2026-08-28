import os

from app.config import load_env_file


def test_load_env_file_sets_missing_values_without_overwriting_environment(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("DEEPSEEK_API_KEY=from-file\nUNRELATED=value\n", encoding="utf-8")
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.setenv("UNRELATED", "from-environment")

    load_env_file(env_file)

    assert os.environ["DEEPSEEK_API_KEY"] == "from-file"
    assert os.environ["UNRELATED"] == "from-environment"
