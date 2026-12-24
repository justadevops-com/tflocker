import argparse
import json
import getpass
import importlib.metadata

from datetime import datetime, UTC
from .backend_handler import load_backend
from .lock_manager import Lock_manager
from .utils import lock_printer


def args_handler():
    parser = argparse.ArgumentParser(description="Manually manage locks for Terraform/Tofu state.")

    parser.add_argument("lock_message", nargs='?', help="Lock message")
    parser.add_argument("-p", "--print", action="store_true", help="Print the current lock status for the current state")
    parser.add_argument("-j", "--json", action="store_true", help="Changes the output to JSON")
    parser.add_argument("-f", "--file", default="backend.tf", help="File containing the backend block for the current state")
    parser.add_argument("-u", "--update", action="store_true", help="Update an existing manual lock for the current state")
    parser.add_argument("-d", "--delete", action="store_true", help="Delete the lock for the current state")

    return parser.parse_args()


def describe_lock(lock_message):
    return {
        "Who": getpass.getuser(),
        "Created": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "Info": lock_message or "",
        "Version": importlib.metadata.version('tflocker'),
    }


def main():
    args = args_handler()
    lock_manager = Lock_manager(load_backend(args.file))
    if args.print and not args.json:
        lock_data = lock_manager.get_lock()
        lock_printer(lock_data)
    elif args.print and args.json:
        lock_data = lock_manager.get_lock()
        if lock_data is None:
            print('{"Info": "No lock present!"}')
            return
        print(json.dumps(lock_data, indent=4))
    elif args.update:
        lock_printer(lock_manager.update_lock(**describe_lock(args.lock_message)))
    elif args.delete:
        lock_manager.remove_lock()
        print("Lock deleted")
    else:
        lock_printer(lock_manager.create_lock(**describe_lock(args.lock_message)))
