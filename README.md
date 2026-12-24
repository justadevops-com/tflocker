# tflocker

Manually lock a Terraform or OpenTofu state, so that nobody can run `plan` or `apply` on it until you remove the lock.

Use it to protect a state during a migration, an incident or a deployment freeze. Anyone who tries to use the state sees who locked it and why.

## Requirements

- Python 3.11 or later
- A state stored in the `s3` backend, with locking set up through an S3 lock file (`use_lockfile`) or a DynamoDB table (`dynamodb_table`)
- AWS credentials that can access the lock

## Installation

With [uv](https://docs.astral.sh/uv/):

```sh
uv tool install git+https://github.com/justadevops-com/tflocker
```

With pip:

```sh
pip install git+https://github.com/justadevops-com/tflocker
```

## Usage

Run `tflocker` from the folder that contains your `backend.tf`.

### Lock the state

```console
$ tflocker "Database migration, ask Sam"
Lock information:
	ID: ae38815a-c6a7-44e9-9965-baf4d18e673b
	Operation: Manual lock
	Info: Database migration, ask Sam
	Who: alex
	Version: 0.1.0
	Created: 2026-12-24T02:18:58Z
	Path: my-states/network/terraform.tfstate
```

The message is optional. If the state is already locked, `tflocker` stops and leaves the existing lock in place.

### Other commands

| Command | What it does |
|---|---|
| `tflocker --print` | Show the current lock |
| `tflocker --print --json` | Show the current lock as JSON |
| `tflocker --update "New message"` | Replace the message, author and date of a manual lock |
| `tflocker --delete` | Show the lock, ask for confirmation, then delete it |
| `tflocker --file prod.tf "Message"` | Read the backend from another file (works with every command) |

`--update` only changes locks created by `tflocker`. Without a new message, it clears the current one.

> [!WARNING]
> `--delete` can remove any lock, including one held by a running `apply`. Check the `Operation` and `Who` fields before you confirm: a lock created by `tflocker` shows `Manual lock`.

You can also remove a lock with `tofu force-unlock <ID>` or `terraform force-unlock <ID>`.

## Configuration

`tflocker` reads these settings from the `backend "s3"` block:

```hcl
terraform {
  backend "s3" {
    bucket       = "my-states"
    key          = "network/terraform.tfstate"
    region       = "eu-west-3"
    use_lockfile = true # or: dynamodb_table = "my-lock-table"
  }
}
```

If `region` is missing, the region from your AWS environment is used. If both lock types are set, `tflocker` uses the S3 lock file.

### AWS credentials

Credentials come from the usual AWS sources, such as environment variables, `AWS_PROFILE` or an SSO session. They need these permissions:

| Lock type | Permissions |
|---|---|
| S3 lock file | `s3:GetObject`, `s3:PutObject` and `s3:DeleteObject` on `<key>.tflock`, and `s3:ListBucket` on the bucket |
| DynamoDB | `dynamodb:GetItem`, `dynamodb:PutItem` and `dynamodb:DeleteItem` on the table |

## Limitations

- Only the `default` workspace is locked. Other workspaces of the same project stay unlocked.
- Values must be written directly in the backend block. Values passed with `-backend-config` are not read.
- Other backend settings, such as `profile`, `assume_role` and `kms_key_id`, are ignored.
- If someone starts an `apply` at the same moment as you create a lock, one lock can overwrite the other. Run `tflocker --print` afterwards to check that yours is in place.

## Development

Run the tests, which use a simulated AWS account:

```sh
uv run pytest
```

Run them on the oldest supported Python version:

```sh
uv run --isolated --python 3.11 pytest
```

# AI Use

AI was used as a reviewer and wrote the tests / readme

## License

[GNU General Public License v3.0](LICENSE)
