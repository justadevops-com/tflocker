import boto3
import pytest
from conftest import BUCKET, TABLE

from tflocker.backend_handler import load_backend

LOCK = {"ID": "lock-id", "Who": "someone@ci"}


def test_reads_the_state_path_from_the_backend_file(project):
    assert load_backend("backend.tf").path == "state-bucket/app/terraform.tfstate"


def test_get_lock_returns_none_without_a_lock(project):
    assert load_backend("backend.tf").get_lock() is None


def test_put_lock_saves_the_lock(project):
    backend = load_backend("backend.tf")
    backend.put_lock(LOCK)
    assert backend.get_lock() == LOCK


def test_remove_lock_deletes_the_lock(project):
    backend = load_backend("backend.tf")
    backend.put_lock(LOCK)
    backend.remove_lock()
    assert backend.get_lock() is None


@pytest.mark.parametrize("content", ["", "terraform {}", 'terraform {\n  backend "local" {}\n}'])
def test_unsupported_backend_is_reported(tmp_path, capsys, content):
    backend_file = tmp_path / "backend.tf"
    backend_file.write_text(content)
    with pytest.raises(SystemExit) as stopped:
        load_backend(backend_file)
    assert stopped.value.code == 1
    assert "No supported backend found" in capsys.readouterr().out


def test_missing_backend_file_is_reported(tmp_path, capsys):
    with pytest.raises(SystemExit) as stopped:
        load_backend(tmp_path / "missing.tf")
    assert stopped.value.code == 1
    assert "missing.tf" in capsys.readouterr().out


def test_region_comes_from_the_backend_file(aws, tmp_path):
    # The lock table only exists in us-east-1, so another region cannot find it
    backend_file = tmp_path / "backend.tf"
    backend_file.write_text(
        'terraform {\n  backend "s3" {\n'
        f'    bucket = "{BUCKET}"\n    key = "app/terraform.tfstate"\n'
        f'    dynamodb_table = "{TABLE}"\n    region = "eu-west-3"\n  }}\n}}\n'
    )
    backend = load_backend(backend_file)
    with pytest.raises(boto3.client("dynamodb").exceptions.ResourceNotFoundException):
        backend.get_lock()
