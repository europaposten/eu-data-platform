"""Lake storage abstraction over local disk and Cloudflare R2 (S3)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pyarrow as pa
from deltalake import DeltaTable, write_deltalake

from eu_data_platform.config import Settings, load_settings


class LakeStorage:
    """Read and write lake objects. Delta tables use the same URI scheme on local disk and R2."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or load_settings()
        self.storage = self.settings.storage
        if self.storage not in {"local", "s3"}:
            raise ValueError(f"Unsupported EU_DATA_STORAGE={self.storage}")
        if self.storage == "s3":
            self._apply_s3_env()

    def storage_options(self) -> dict[str, str] | None:
        if self.storage != "s3":
            return None
        missing = [
            name
            for name, value in {
                "R2_ENDPOINT": self.settings.r2_endpoint,
                "R2_ACCESS_KEY_ID": self.settings.r2_access_key_id,
                "R2_SECRET_ACCESS_KEY": self.settings.r2_secret_access_key,
            }.items()
            if not value
        ]
        if missing:
            raise RuntimeError(f"S3/R2 storage requires {', '.join(missing)}")
        return {
            "AWS_ACCESS_KEY_ID": self.settings.r2_access_key_id or "",
            "AWS_SECRET_ACCESS_KEY": self.settings.r2_secret_access_key or "",
            "AWS_ENDPOINT_URL": self.settings.r2_endpoint or "",
            "AWS_REGION": self.settings.aws_region or "auto",
            "AWS_DEFAULT_REGION": self.settings.aws_region or "auto",
            "AWS_S3_ALLOW_UNSAFE_RENAME": "true",
            "AWS_VIRTUAL_HOSTED_STYLE_REQUEST": "false",
        }

    def _apply_s3_env(self) -> None:
        options = self.storage_options() or {}
        for key, value in options.items():
            os.environ[key] = value
        os.environ.setdefault("AWS_REGION", "auto")
        os.environ.setdefault("AWS_DEFAULT_REGION", "auto")
        os.environ["AWS_S3_ALLOW_UNSAFE_RENAME"] = "true"

    def uri(self, *parts: str) -> str:
        base = self.settings.lake_uri.rstrip("/")
        suffix = "/".join(part.strip("/") for part in parts if part)
        if self.storage == "local":
            path = Path(base)
            if not path.is_absolute():
                path = (self.settings.repo_root / path).resolve()
            return str(path / suffix) if suffix else str(path)
        if base.startswith("s3://"):
            return f"{base}/{suffix}" if suffix else base
        bucket = self.settings.r2_bucket or base
        return f"s3://{bucket}/{suffix}" if suffix else f"s3://{bucket}"

    def write_bytes(self, relative: str, payload: bytes) -> str:
        target = self.uri(relative)
        if self.storage == "local":
            path = Path(target)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(payload)
            return target
        client = self._s3_client()
        bucket, key = self._split_s3(target)
        client.put_object(Bucket=bucket, Key=key, Body=payload)
        return target

    def write_json(self, relative: str, payload: Any) -> str:
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return self.write_bytes(relative, raw)

    def read_bytes(self, relative: str) -> bytes:
        target = self.uri(relative)
        if self.storage == "local":
            return Path(target).read_bytes()
        client = self._s3_client()
        bucket, key = self._split_s3(target)
        return client.get_object(Bucket=bucket, Key=key)["Body"].read()

    def write_delta(self, relative: str, table: pa.Table, mode: str = "overwrite") -> str:
        target = self.uri(relative)
        if self.storage == "local":
            Path(target).parent.mkdir(parents=True, exist_ok=True)
        write_deltalake(
            target,
            table,
            mode=mode,  # type: ignore[arg-type]
            schema_mode="overwrite" if mode == "overwrite" else "merge",
            storage_options=self.storage_options(),
        )
        return target

    def read_delta(self, relative: str) -> pa.Table:
        table = DeltaTable(self.uri(relative), storage_options=self.storage_options())
        return table.to_pyarrow_table(engine="datafusion")

    def list_files(self, relative_prefix: str) -> list[str]:
        """Return lake-relative paths of files stored under a prefix."""
        target = self.uri(relative_prefix)
        base = self.uri()
        if self.storage == "local":
            root = Path(target)
            if not root.exists():
                return []
            base_path = Path(base)
            return sorted(
                str(path.relative_to(base_path)).replace(os.sep, "/")
                for path in root.rglob("*")
                if path.is_file()
            )
        client = self._s3_client()
        bucket, key_prefix = self._split_s3(target)
        _, base_prefix = self._split_s3(base if base.endswith("/") else base + "/")
        found: list[str] = []
        paginator = client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=bucket, Prefix=key_prefix.rstrip("/") + "/"):
            for item in page.get("Contents", []):
                key = item["Key"]
                if base_prefix and key.startswith(base_prefix):
                    key = key[len(base_prefix):]
                found.append(key)
        return sorted(found)

    def read_json(self, relative: str) -> Any:
        return json.loads(self.read_bytes(relative).decode("utf-8"))

    def delta_exists(self, relative: str) -> bool:
        try:
            DeltaTable(self.uri(relative), storage_options=self.storage_options())
            return True
        except Exception:
            return False

    def _s3_client(self) -> Any:
        import boto3
        from botocore.config import Config

        options = self.storage_options() or {}
        return boto3.client(
            "s3",
            endpoint_url=options["AWS_ENDPOINT_URL"],
            aws_access_key_id=options["AWS_ACCESS_KEY_ID"],
            aws_secret_access_key=options["AWS_SECRET_ACCESS_KEY"],
            region_name=options["AWS_REGION"] or "auto",
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
        )

    @staticmethod
    def _split_s3(uri: str) -> tuple[str, str]:
        parsed = urlparse(uri)
        return parsed.netloc, parsed.path.lstrip("/")


def get_storage(settings: Settings | None = None) -> LakeStorage:
    return LakeStorage(settings)
