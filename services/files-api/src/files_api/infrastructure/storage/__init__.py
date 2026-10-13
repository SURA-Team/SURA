"""Armazenamento compativel com S3 do files-api."""

from files_api.infrastructure.storage.s3_client import create_s3_client
from files_api.infrastructure.storage.s3_object_storage import S3ObjectStorage
from files_api.infrastructure.storage.s3_read_url_signer import S3ReadUrlSigner
from files_api.infrastructure.storage.s3_upload_url_signer import S3UploadUrlSigner

__all__ = [
    "S3ObjectStorage",
    "S3ReadUrlSigner",
    "S3UploadUrlSigner",
    "create_s3_client",
]
