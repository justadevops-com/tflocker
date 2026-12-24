import sys
import hcl2
from .backends.S3 import S3

def load_backend(backend_file="backend.tf"):
    try:
        with open(backend_file, "r") as file:
            config = hcl2.load(file)
    except Exception as e:
        print(e)
        sys.exit(1)

    backend_info = {}
    for terraform_block in config.get("terraform", []):
        if "backend" in terraform_block:
            backend_info = terraform_block["backend"][0]
            break

    handlers = [{"key": '"s3"', "backend": S3}]
    backend = next((backend for backend in handlers if backend["key"] in backend_info), None)
    if backend is None:
        print("No supported backend found")
        sys.exit(1)
    return backend["backend"](backend_info[backend["key"]])
