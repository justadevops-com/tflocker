import boto3
import json
import sys
from ..utils import to_terraform_json

class S3:
    def __init__(_self, backend_info):
        _self.bucket = backend_info.get("bucket").strip('"\'')
        _self.key = backend_info.get("key").strip('"\'')
        _self.use_lockfile = backend_info.get("use_lockfile", False)
        _self.dynamodb_table = backend_info.get("dynamodb_table", "").strip('"\'')
        _self.region = backend_info.get("region", "").strip('"\'') or None
        _self.path = f"{_self.bucket}/{_self.key}"
        try:
            if _self.use_lockfile:
                _self.s3_client = boto3.client("s3", region_name=_self.region)
                _self.ddb_resource = None
            else:
                _self.s3_client = None
                dynamodb = boto3.resource("dynamodb", region_name=_self.region)
                _self.ddb_resource = dynamodb.Table(_self.dynamodb_table)
        except Exception as e:
            print("Encountered an exception while initializing AWS boto3 clients")
            print(e)
            sys.exit(1)

    
    def get_lock(_self):
        if _self.use_lockfile:
            try:
                response = _self.s3_client.get_object(Bucket=_self.bucket, Key=f"{_self.key}.tflock")
                lock_data = json.loads(response["Body"].read().decode("utf-8"))
            except _self.s3_client.exceptions.NoSuchKey:
                return None
        else:
            response = _self.ddb_resource.get_item(
                Key={
                    "LockID": f"{_self.bucket}/{_self.key}"
                }
            )
            lock_data = response.get("Item")
            if lock_data is None:
                return None
            lock_data = json.loads(lock_data["Info"])
        return lock_data

    def put_lock(_self, lock_data):
        if _self.use_lockfile:
            try:
                _self.s3_client.put_object(
                    Bucket=_self.bucket,
                    Key=f"{_self.key}.tflock",
                    Body=json.dumps(lock_data).encode("utf-8")
                )
            except Exception as e:
                print("Encountered an error while pushing to S3 the lock")
                print(e)
                sys.exit(1)
        else:
            try:
                _self.ddb_resource.put_item(Item={
                    "LockID": f"{_self.bucket}/{_self.key}",
                    "Info": to_terraform_json(lock_data)
                })
            except Exception as e:
                print("Encountered an error while pushing to DynamoDB the lock")
                print(e)
                sys.exit(1)

    def remove_lock(_self):
        if _self.use_lockfile:
            try:
                _self.s3_client.delete_object(
                    Bucket=_self.bucket,
                    Key=f"{_self.key}.tflock"
                )
            except Exception as e:
                print("Couldn't remove the lock in AWS S3")
                print(e)
                sys.exit(1)
        else:
            try:
                _self.ddb_resource.delete_item(
                    Key={
                        'LockID': f"{_self.bucket}/{_self.key}"
                    }
                )
            except Exception as e:
                print("Couldn't remove the lock in AWS DynamoDB")
                print(e)
                sys.exit(1)