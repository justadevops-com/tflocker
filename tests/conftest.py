import json
import sys

import boto3
import pytest
from moto import mock_aws

from tflocker.main import main

BUCKET = "state-bucket"
TABLE = "lock-table"

LOCK_SETTINGS = {
    "s3": "use_lockfile = true",
    "dynamodb": f'dynamodb_table = "{TABLE}"',
}


@pytest.fixture
def aws(monkeypatch):
    """A fake AWS account with an empty bucket and lock table."""
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    monkeypatch.delenv("AWS_ENDPOINT_URL", raising=False)
    with mock_aws():
        boto3.client("s3").create_bucket(Bucket=BUCKET)
        boto3.client("dynamodb").create_table(
            TableName=TABLE,
            KeySchema=[{"AttributeName": "LockID", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "LockID", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        yield


@pytest.fixture(params=["s3", "dynamodb"])
def write_backend(request, aws, tmp_path, monkeypatch):
    """Write backend files. Each test runs once per lock type."""
    monkeypatch.chdir(tmp_path)

    def write(file_name, state_key):
        (tmp_path / file_name).write_text(
            'terraform {\n  backend "s3" {\n'
            f'    bucket = "{BUCKET}"\n    key = "{state_key}"\n'
            f"    {LOCK_SETTINGS[request.param]}\n  }}\n}}\n"
        )

    return write


@pytest.fixture
def project(write_backend):
    write_backend("backend.tf", "app/terraform.tfstate")


@pytest.fixture
def run_cli(monkeypatch, capsys):
    """Run tflocker, answer its prompt, and return what it printed."""

    def run(*arguments, answer=""):
        monkeypatch.setattr(sys, "argv", ["tflocker", *arguments])
        monkeypatch.setattr("builtins.input", lambda prompt: answer)
        capsys.readouterr()
        main()
        return capsys.readouterr().out

    return run


@pytest.fixture
def read_lock(run_cli):
    def read(*arguments):
        return json.loads(run_cli("--print", "--json", *arguments))

    return read
