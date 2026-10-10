"""Armazenamento compativel com S3 do files-api."""

from files_api.infrastructure.storage.s3_client import create_s3_client
from files_api.infrastructure.storage.s3_upload_url_signer import S3UploadUrlSigner

__all__ = [
    "S3UploadUrlSigner",
    "create_s3_client",
]
