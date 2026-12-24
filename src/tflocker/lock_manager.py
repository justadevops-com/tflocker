import sys
import uuid
from .utils import lock_printer

MANUAL_OPERATION = "Manual lock"


class Lock_manager:
    def __init__(_self, handler):
        _self.handler = handler

    def get_lock(_self):
        lock_data = _self.handler.get_lock()
        return lock_data

    def create_lock(_self, Who, Created, Info, Version):
        if _self.handler.get_lock() is not None:
            sys.exit("A lock already exists, use --print to see it")
        lock_data = {
            "ID": str(uuid.uuid4()),
            "Operation": MANUAL_OPERATION,
            "Info": Info,
            "Who": Who,
            "Version": Version,
            "Created": Created,
            "Path": _self.handler.path,
        }
        _self.handler.put_lock(lock_data)
        return lock_data

    def update_lock(_self, Who, Created, Info, Version):
        lock_data = _self.handler.get_lock()
        if lock_data is None:
            sys.exit("No lock present!")
        if lock_data["Operation"] != MANUAL_OPERATION:
            sys.exit(f"This is not a manual lock: it is held by {lock_data['Who']}")
        lock_data.update(Who=Who, Created=Created, Info=Info, Version=Version)
        _self.handler.put_lock(lock_data)
        return lock_data


    def remove_lock(_self):
        lock_data = _self.handler.get_lock()
        if lock_data is None:
            print("No lock present!")
            sys.exit(1)
        lock_printer(lock_data)
        user_input = input("Do you want to remove this lock ? yY/nN\n").lower()
        if user_input == "y":
            _self.handler.remove_lock()
        else:
            sys.exit("Not removing lock!")