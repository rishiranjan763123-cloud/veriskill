from pathlib import Path

from app.core.config import get_settings
from app.core.errors import BadRequest


class Storage:
    """S3-compatible object storage with a local-disk fallback for development."""

    def __init__(self):
        s = get_settings()
        self.bucket = s.s3_bucket
        self.root = Path(s.local_storage_dir).resolve()
        self._s3 = None
        if s.s3_endpoint_url:
            import boto3

            self._s3 = boto3.client(
                "s3", endpoint_url=s.s3_endpoint_url, aws_access_key_id=s.s3_access_key,
                aws_secret_access_key=s.s3_secret_key, region_name=s.s3_region,
            )

    def _local(self, key: str) -> Path:
        path = (self.root / key).resolve()
        if not str(path).startswith(str(self.root)):
            raise BadRequest("Invalid storage key")
        return path

    def put_bytes(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        if self._s3:
            self._s3.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)
        else:
            path = self._local(key)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        return key

    def get_bytes(self, key: str) -> bytes:
        if self._s3:
            return self._s3.get_object(Bucket=self.bucket, Key=key)["Body"].read()
        return self._local(key).read_bytes()

    def presigned_url(self, key: str, expires: int = 3600) -> str | None:
        if self._s3:
            return self._s3.generate_presigned_url("get_object", Params={"Bucket": self.bucket, "Key": key}, ExpiresIn=expires)
        return None  # local files are served through the API

    def delete(self, key: str) -> None:
        if self._s3:
            self._s3.delete_object(Bucket=self.bucket, Key=key)
        else:
            self._local(key).unlink(missing_ok=True)


def get_storage() -> Storage:
    return Storage()
