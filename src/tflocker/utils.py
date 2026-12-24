import json

PRINTED_FIELDS = ["ID", "Operation", "Info", "Who", "Version", "Created", "Path"]

def lock_printer(lock_data):
    if lock_data is None:
        print("No lock found")
        return
    print("Lock information:")
    for field in PRINTED_FIELDS:
        print(f"\t{field}: {lock_data[field]}")

def to_terraform_json(lock_data):
    # OpenTofu only unlocks if this text is exactly what it would have written
    text = json.dumps(lock_data, separators=(",", ":"), ensure_ascii=False)
    return text.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")