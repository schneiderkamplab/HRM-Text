from scripts.wandb_writer_lock import validate_wandb_endpoint
import pytest


def test_web_ui_rejected_before_network(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("WANDB_CONFIG_DIR", str(tmp_path))
    monkeypatch.delenv("WANDB_BASE_URL", raising=False)
    (tmp_path / "settings").write_text("[default]\nbase_url=https://forge.coreweave.com/wandb\n")
    with pytest.raises(ValueError, match="HTTP 405"):
        validate_wandb_endpoint()
    monkeypatch.setenv("WANDB_BASE_URL", "https://api.wandb.ai")
    validate_wandb_endpoint()


def test_custom_api_not_overridden(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("WANDB_CONFIG_DIR", str(tmp_path))
    monkeypatch.setenv("WANDB_BASE_URL", "https://wandb.example.org")
    validate_wandb_endpoint()
