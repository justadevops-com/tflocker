from importlib.metadata import entry_points

import boto3
import pytest
from conftest import TABLE

from tflocker.backend_handler import load_backend
from tflocker.main import main

TERRAFORM_LOCK = {
    "ID": "terraform-lock-id",
    "Operation": "OperationTypeApply",
    "Info": "",
    "Who": "someone@ci",
    "Version": "1.13.0",
    "Created": "2026-12-23T00:00:00Z",
    "Path": "state-bucket/app/terraform.tfstate",
}


@pytest.fixture
def terraform_lock(project):
    """The state is locked by a running Terraform apply."""
    load_backend("backend.tf").put_lock(TERRAFORM_LOCK)


def test_installed_command_runs_the_cli():
    [command] = entry_points(group="console_scripts", name="tflocker")
    assert command.load() is main


def test_print_without_a_lock(project, run_cli):
    assert "No lock found" in run_cli("--print")


def test_print_shows_each_field(terraform_lock, run_cli):
    output = run_cli("--print")
    assert "ID: terraform-lock-id" in output
    assert "Who: someone@ci" in output


def test_print_json(terraform_lock, read_lock):
    assert read_lock() == TERRAFORM_LOCK


def test_print_json_without_a_lock(project, read_lock):
    assert read_lock() == {"Info": "No lock present!"}


def test_create_locks_the_state(project, run_cli, read_lock):
    run_cli("Migration in progress")
    lock = read_lock()
    assert lock["Info"] == "Migration in progress"
    assert lock["Operation"] == "Manual lock"
    assert lock["Path"] == "state-bucket/app/terraform.tfstate"


def test_create_does_not_overwrite_an_existing_lock(terraform_lock, run_cli, read_lock):
    with pytest.raises(SystemExit, match="already exists"):
        run_cli("Mine now")
    assert read_lock() == TERRAFORM_LOCK


def test_file_option_selects_which_state_is_locked(project, write_backend, run_cli, read_lock):
    write_backend("prod.tf", "prod/terraform.tfstate")
    run_cli("--file", "prod.tf", "Prod only")
    assert read_lock("--file", "prod.tf")["Path"] == "state-bucket/prod/terraform.tfstate"
    assert "No lock found" in run_cli("--print")


def test_update_changes_the_message_and_keeps_the_id(project, run_cli, read_lock):
    run_cli("First message")
    original_id = read_lock()["ID"]
    output = run_cli("--update", "Second message")
    assert "Info: Second message" in output
    assert read_lock()["Info"] == "Second message"
    assert read_lock()["ID"] == original_id


def test_update_refuses_a_terraform_lock(terraform_lock, run_cli, read_lock):
    with pytest.raises(SystemExit, match="not a manual lock"):
        run_cli("--update", "Mine now")
    assert read_lock() == TERRAFORM_LOCK


def test_update_without_a_lock_stops(project, run_cli):
    with pytest.raises(SystemExit):
        run_cli("--update", "Message")


@pytest.mark.parametrize("answer", ["y", "Y"])
def test_delete_removes_the_lock_after_a_yes(terraform_lock, run_cli, answer):
    output = run_cli("--delete", answer=answer)
    assert "someone@ci" in output
    assert "Lock deleted" in output
    assert "No lock found" in run_cli("--print")


@pytest.mark.parametrize("answer", ["n", "no", "q", ""])
def test_delete_keeps_the_lock_without_a_yes(terraform_lock, run_cli, read_lock, capsys, answer):
    try:
        output = run_cli("--delete", answer=answer)
    except SystemExit:
        output = capsys.readouterr().out
    assert read_lock() == TERRAFORM_LOCK
    assert "Lock deleted" not in output


def test_delete_without_a_lock_stops(project, run_cli):
    with pytest.raises(SystemExit):
        run_cli("--delete", answer="y")


def test_created_date_has_no_fraction_of_a_second(project, run_cli, read_lock):
    # OpenTofu drops trailing zeros, so a fraction could stop it from unlocking
    run_cli("Migration in progress")
    assert "." not in read_lock()["Created"]


@pytest.mark.parametrize("write_backend", ["dynamodb"], indirect=True)
def test_dynamodb_lock_text_is_what_opentofu_writes(project, run_cli, read_lock):
    # OpenTofu 1.10+ only unlocks if the saved text is exactly the same as its own
    run_cli("Migration prévue <a & b>")
    lock = read_lock()
    saved_item = boto3.resource("dynamodb").Table(TABLE).scan()["Items"][0]
    assert saved_item["Info"] == (
        f'{{"ID":"{lock["ID"]}","Operation":"Manual lock",'
        r'"Info":"Migration prévue \u003ca \u0026 b\u003e",'
        f'"Who":"{lock["Who"]}","Version":"{lock["Version"]}",'
        f'"Created":"{lock["Created"]}","Path":"state-bucket/app/terraform.tfstate"}}'
    )
