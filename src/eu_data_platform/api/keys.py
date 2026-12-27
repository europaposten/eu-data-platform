"""API key registry: salted SHA-256 hashes in SQLite, JSON file or env JSON."""

from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from eu_data_platform.api.plans import normalize_tier, scopes_for
from eu_data_platform.config import Settings, load_settings

KEY_PREFIX = "eudp_"


@dataclass
class ApiKeyRecord:
    key_id: str
    customer: str
    tenant_id: str
    tier: str
    salt: str
    key_hash: str
    scopes: list[str]
    active: bool
    created_at: str
    revoked_at: str | None = None

    def public_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload.pop("salt", None)
        payload.pop("key_hash", None)
        return payload


def new_salt() -> str:
    return secrets.token_hex(16)


def new_raw_key() -> str:
    return KEY_PREFIX + secrets.token_urlsafe(32)


def new_key_id() -> str:
    return "key_" + secrets.token_hex(8)


def hash_key(raw: str, salt: str | None = None) -> str:
    """Return a SHA-256 digest. Salted when a salt is provided."""
    material = f"{salt}:{raw}" if salt else raw
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def connect(settings: Settings | None = None) -> sqlite3.Connection:
    settings = settings or load_settings()
    path = Path(settings.api_db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    _ensure_schema(con)
    return con


def _ensure_schema(con: sqlite3.Connection) -> None:
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS tenants (
            tenant_id TEXT PRIMARY KEY,
            plan TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS api_keys (
            key_hash TEXT PRIMARY KEY,
            tenant_id TEXT NOT NULL,
            active INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS usage_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id TEXT NOT NULL,
            path TEXT NOT NULL,
            status_code INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    columns = {row[1] for row in con.execute("PRAGMA table_info(api_keys)").fetchall()}
    additions = {
        "key_id": "TEXT",
        "customer": "TEXT",
        "tier": "TEXT",
        "salt": "TEXT",
        "scopes": "TEXT",
        "revoked_at": "TEXT",
    }
    for name, ddl in additions.items():
        if name not in columns:
            con.execute(f"ALTER TABLE api_keys ADD COLUMN {name} {ddl}")
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_api_keys_key_id ON api_keys(key_id)")
    con.commit()


def _row_to_record(row: sqlite3.Row | dict[str, Any]) -> ApiKeyRecord:
    data = dict(row)
    scopes_raw = data.get("scopes") or "[]"
    if isinstance(scopes_raw, str):
        try:
            scopes = json.loads(scopes_raw)
        except json.JSONDecodeError:
            scopes = [part for part in scopes_raw.split(",") if part]
    else:
        scopes = list(scopes_raw)
    tier = normalize_tier(data.get("tier") or data.get("plan") or "editorial")
    return ApiKeyRecord(
        key_id=data.get("key_id") or data.get("key_hash", "")[:16],
        customer=data.get("customer") or data.get("tenant_id") or "unknown",
        tenant_id=data.get("tenant_id") or data.get("customer") or "unknown",
        tier=tier,
        salt=data.get("salt") or "",
        key_hash=data["key_hash"],
        scopes=scopes or scopes_for(tier),
        active=bool(data.get("active", True)),
        created_at=data.get("created_at") or _now(),
        revoked_at=data.get("revoked_at"),
    )


def _sqlite_records(settings: Settings) -> list[ApiKeyRecord]:
    con = connect(settings)
    rows = con.execute("SELECT * FROM api_keys").fetchall()
    con.close()
    return [_row_to_record(row) for row in rows]


def _json_payload(settings: Settings) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if settings.api_keys_json:
        payload = json.loads(settings.api_keys_json)
        records.extend(payload.get("keys", payload if isinstance(payload, list) else []))
    if settings.api_keys_file and Path(settings.api_keys_file).exists():
        payload = json.loads(Path(settings.api_keys_file).read_text(encoding="utf-8"))
        records.extend(payload.get("keys", payload if isinstance(payload, list) else []))
    return records


def load_records(settings: Settings | None = None) -> list[ApiKeyRecord]:
    settings = settings or load_settings()
    merged: dict[str, ApiKeyRecord] = {}
    if settings.api_key_registry in {"sqlite", "auto", ""}:
        for record in _sqlite_records(settings):
            merged[record.key_id] = record
    if settings.api_key_registry in {"json", "auto", "sqlite"}:
        for item in _json_payload(settings):
            record = _row_to_record(item)
            merged[record.key_id] = record
    if settings.api_key_registry == "json" and not merged:
        for item in _json_payload(settings):
            record = _row_to_record(item)
            merged[record.key_id] = record
    return list(merged.values())


def find_by_raw_key(raw: str, settings: Settings | None = None) -> ApiKeyRecord | None:
    settings = settings or load_settings()
    for record in load_records(settings):
        candidate = hash_key(raw, record.salt or None)
        if secrets.compare_digest(candidate, record.key_hash):
            return record
        if record.salt:
            legacy = hash_key(raw)
            if secrets.compare_digest(legacy, record.key_hash):
                return record
    return None


def find_by_key_id(key_id: str, settings: Settings | None = None) -> ApiKeyRecord | None:
    for record in load_records(settings):
        if record.key_id == key_id:
            return record
    return None


def _persist_sqlite(record: ApiKeyRecord, settings: Settings) -> None:
    con = connect(settings)
    con.execute(
        "INSERT OR IGNORE INTO tenants (tenant_id, plan, created_at) VALUES (?, ?, ?)",
        (record.tenant_id, record.tier, record.created_at),
    )
    con.execute(
        """
        INSERT OR REPLACE INTO api_keys (
            key_hash, tenant_id, active, created_at, key_id, customer,
            tier, salt, scopes, revoked_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record.key_hash,
            record.tenant_id,
            1 if record.active else 0,
            record.created_at,
            record.key_id,
            record.customer,
            record.tier,
            record.salt,
            json.dumps(record.scopes),
            record.revoked_at,
        ),
    )
    con.commit()
    con.close()


def _persist_json(settings: Settings) -> None:
    if not settings.api_keys_file:
        return
    path = Path(settings.api_keys_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "keys": [
            {
                "key_id": record.key_id,
                "customer": record.customer,
                "tenant_id": record.tenant_id,
                "tier": record.tier,
                "salt": record.salt,
                "key_hash": record.key_hash,
                "scopes": record.scopes,
                "active": record.active,
                "created_at": record.created_at,
                "revoked_at": record.revoked_at,
            }
            for record in _sqlite_records(settings)
        ]
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def create_key(
    customer: str,
    tier: str,
    settings: Settings | None = None,
    *,
    raw_key: str | None = None,
) -> tuple[ApiKeyRecord, str]:
    settings = settings or load_settings()
    normalized = normalize_tier(tier)
    raw = raw_key or new_raw_key()
    salt = new_salt()
    record = ApiKeyRecord(
        key_id=new_key_id(),
        customer=customer,
        tenant_id=customer,
        tier=normalized,
        salt=salt,
        key_hash=hash_key(raw, salt),
        scopes=scopes_for(normalized),
        active=True,
        created_at=_now(),
    )
    _persist_sqlite(record, settings)
    if settings.api_key_registry in {"json", "auto"} or settings.api_keys_file:
        _persist_json(settings)
    return record, raw


def list_keys(settings: Settings | None = None) -> list[dict[str, Any]]:
    return [record.public_dict() for record in load_records(settings)]


def revoke_key(key_id: str, settings: Settings | None = None) -> ApiKeyRecord:
    settings = settings or load_settings()
    record = find_by_key_id(key_id, settings)
    if record is None:
        raise KeyError(f"Unknown key_id={key_id}")
    record.active = False
    record.revoked_at = _now()
    _persist_sqlite(record, settings)
    if settings.api_key_registry in {"json", "auto"} or settings.api_keys_file:
        _persist_json(settings)
    return record


def bootstrap_legacy_key(settings: Settings | None = None) -> None:
    settings = settings or load_settings()
    if not settings.bootstrap_api_key:
        return
    existing = find_by_raw_key(settings.bootstrap_api_key, settings)
    if existing is not None:
        return
    create_key(
        settings.bootstrap_tenant,
        "editorial",
        settings,
        raw_key=settings.bootstrap_api_key,
    )


def registry_contains_raw_key(raw: str, settings: Settings | None = None) -> bool:
    blob = json.dumps(list_keys(settings))
    if raw in blob:
        return True
    settings = settings or load_settings()
    con = connect(settings)
    dump = " ".join(
        str(value)
        for row in con.execute("SELECT * FROM api_keys").fetchall()
        for value in row
    )
    con.close()
    return raw in dump
