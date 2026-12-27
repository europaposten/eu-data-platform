"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from eu_data_platform.api.keys import create_key, list_keys, revoke_key
from eu_data_platform.api.plans import TIERS
from eu_data_platform.export.catalog import export_catalog
from eu_data_platform.pipeline import run_pipeline
from eu_data_platform.sharing.profile import generate_share_profile, write_share_profile


def _print(payload: object) -> None:
    print(json.dumps(payload, indent=2, default=str))


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="EU data platform pipeline and open-data tools")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Run the Bronze/Silver/Gold pipeline")
    run.add_argument("--mode", choices=["fixture", "live"], default=None)

    sub.add_parser("catalog", help="Inspect warehouse tables and export catalog/manifest.json")

    keys = sub.add_parser("keys", help="Manage optional API keys")
    keys_sub = keys.add_subparsers(dest="keys_command", required=True)
    create = keys_sub.add_parser("create", help="Create a hashed API key")
    create.add_argument("--customer", required=True)
    create.add_argument("--tier", required=True, choices=list(TIERS))
    keys_sub.add_parser("list", help="List API keys without raw secrets")
    revoke = keys_sub.add_parser("revoke", help="Revoke an API key")
    revoke.add_argument("key_id")

    sharing = sub.add_parser("sharing", help="Delta Sharing helpers")
    sharing_sub = sharing.add_subparsers(dest="sharing_command", required=True)
    profile = sharing_sub.add_parser(
        "generate-profile",
        help="Write a Delta Sharing .share profile",
    )
    profile.add_argument("--customer", required=True)
    profile.add_argument("--endpoint", default=None)
    profile.add_argument("--out", default=None)
    profile.add_argument("--expires-days", type=int, default=365)

    args = parser.parse_args(argv)
    if args.command == "run":
        if args.mode:
            import os

            os.environ["EU_DATA_MODE"] = args.mode
        _print(run_pipeline())
        return
    if args.command == "catalog":
        _print(export_catalog())
        return
    if args.command == "keys":
        if args.keys_command == "create":
            record, raw = create_key(args.customer, args.tier)
            payload = record.public_dict()
            payload["api_key"] = raw
            payload["warning"] = "Store the raw api_key now. Only the salted hash is kept."
            _print(payload)
            return
        if args.keys_command == "list":
            _print({"keys": list_keys()})
            return
        if args.keys_command == "revoke":
            try:
                record = revoke_key(args.key_id)
            except KeyError as exc:
                print(str(exc), file=sys.stderr)
                raise SystemExit(1) from exc
            _print(record.public_dict())
            return
    if args.command == "sharing" and args.sharing_command == "generate-profile":
        profile_payload = generate_share_profile(
            customer=args.customer,
            endpoint=args.endpoint,
            expires_days=args.expires_days,
        )
        out = Path(args.out) if args.out else Path(f"{args.customer}.share")
        write_share_profile(profile_payload, out)
        public = dict(profile_payload)
        public["profile_path"] = str(out)
        _print(public)
        return
    parser.error("Unknown command")


if __name__ == "__main__":
    main()
