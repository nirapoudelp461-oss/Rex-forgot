"""One-time, non-destructive import of legacy REXXGLORY JSON/TXT state.

Run from the project directory after configuring Firebase service credentials:
    python migrate_legacy_to_firebase.py
Original files are never deleted or modified. Existing Firebase values win.
"""
import glob
import json
import os
from pathlib import Path
import firebase_store as fb

ROOT = Path(__file__).resolve().parent


def merge_missing(current, incoming):
    if current is None:
        return incoming
    if isinstance(current, dict) and isinstance(incoming, dict):
        out = dict(current)
        for key, value in incoming.items():
            out[key] = merge_missing(out.get(key), value)
        return out
    if isinstance(current, list) and isinstance(incoming, list):
        out = list(current)
        seen = {record_key(x) for x in out if record_key(x) is not None}
        for item in incoming:
            key = record_key(item)
            if key is None or key not in seen:
                out.append(item)
                if key is not None:
                    seen.add(key)
        return out
    return current


def record_key(value):
    if not isinstance(value, dict):
        return None
    for field in ("uid", "login_uid", "game_uid", "group_id", "id", "code"):
        if value.get(field) not in (None, ""):
            return (field, str(value[field]))
    return None


def import_json_file(filename, path, transform=None):
    source = ROOT / filename
    if not source.is_file():
        return False
    with source.open("r", encoding="utf-8") as handle:
        incoming = json.load(handle)
    if transform:
        incoming = transform(incoming)
    fb.transaction(path, lambda current: merge_missing(current, incoming))
    print(f"Imported/merged {filename} -> /{path}")
    return True


def as_records(value):
    if isinstance(value, dict):
        return list(value.values())
    return value if isinstance(value, list) else []


def main():
    imported = []
    mappings = [
        ("users.json", "users", None),
        ("accounts.json", "accounts", as_records),
        ("coupons.json", "coupons", None),
        ("notices.json", "notices", None),
        ("token_cache.json", "token_cache", None),
        ("devices.json", "device_profiles", None),
        ("clan_history.json", "clan_history", None),
        ("clan_state.json", "clan_state/completed", None),
        ("glory.json", "glory/total", None),
    ]
    for filename, path, transform in mappings:
        if import_json_file(filename, path, transform):
            imported.append(filename)

    teams_dir = ROOT / "teams"
    if teams_dir.is_dir():
        for filename in sorted(glob.glob(str(teams_dir / "group_*.json"))):
            with open(filename, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            gid = str(data.get("group_id") or Path(filename).stem[6:])
            fb.transaction(f"teams/{gid}", lambda current, d=data: merge_missing(current, d))
            imported.append(str(Path(filename).relative_to(ROOT)))

    output_dir = ROOT / "ff_account"
    if output_dir.is_dir():
        for filename in sorted(glob.glob(str(output_dir / "gen_active_*.json"))):
            with open(filename, "r", encoding="utf-8") as handle:
                records = json.load(handle)
            category = "generated"
            fb.transaction(f"generated_accounts/{category}", lambda current, d=records: merge_missing(current, d))
            imported.append(str(Path(filename).relative_to(ROOT)))
        rare_file = output_dir / "account_rare.json"
        if rare_file.is_file():
            with rare_file.open("r", encoding="utf-8") as handle:
                records = json.load(handle)
            fb.transaction("generated_accounts/rare", lambda current: merge_missing(current, records))
            imported.append("output/account_rare.json")
        proxy_file = output_dir / "working_proxies.txt"
        if proxy_file.is_file():
            proxies = [line.strip() for line in proxy_file.read_text(encoding="utf-8").splitlines() if line.strip()]
            fb.transaction("proxy_data/working", lambda current: merge_missing(current, proxies))
            imported.append("output/working_proxies.txt")

    print(f"Migration finished. Imported/merged {len(imported)} source(s).")
    print("No source files were deleted. Review Firebase data before removing legacy backups.")
    if not imported:
        print("No legacy data files were found in the project directory.")


if __name__ == "__main__":
    main()
