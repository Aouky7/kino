#!/usr/bin/env python3
"""Sync a Kino release's APK, runtime plugin packages and catalog into kino-market."""
import argparse
import hashlib
import json
import re
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ABIS = ("arm64-v8a", "armeabi-v7a")
HOST_PACKAGE = "Koreplay_Mobile_release-universal.apk"
HOST_URL_BASE = "https://raw.githubusercontent.com/Aouky7/kino-market/main/packages"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def version_code(version: str) -> int:
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
    if not match:
        raise SystemExit(f"invalid versionName: {version!r}")
    major, minor, patch = (int(part) for part in match.groups())
    if minor > 999 or patch > 999:
        raise SystemExit(f"invalid versionName: {version!r}")
    code = major * 1_000_000 + minor * 1_000 + patch
    if code <= 0 or code > 2_100_000_000:
        raise SystemExit(f"invalid versionName: {version!r}")
    return code


def package_files(assets: Path) -> dict[tuple[str, str], Path]:
    found: dict[tuple[str, str], Path] = {}
    for path in sorted(assets.rglob("*.koreplugin")):
        stem = path.name[: -len(".koreplugin")]
        for abi in ABIS:
            suffix = f"-{abi}"
            if stem.endswith(suffix):
                pair = (stem[: -len(suffix)], abi)
                if pair in found:
                    raise SystemExit(f"duplicate plugin package: {pair}")
                found[pair] = path
                break
        else:
            raise SystemExit(f"unknown ABI in plugin package: {path.name}")
    return found


def same_file(left: Path, right: Path) -> bool:
    return left.is_file() and left.stat().st_size == right.stat().st_size and sha256(left) == sha256(right)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--market-dir", required=True, type=Path)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--apk", required=True, type=Path)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()

    market = args.market_dir
    catalog_path = market / "catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    packages = market / "packages"
    packages.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    entries = catalog.get("entries", [])
    host = next((entry for entry in entries if entry.get("kind") == "host"), None)
    if host is None or len(host.get("versions", [])) != 1:
        raise SystemExit("catalog.json must contain exactly one host version")
    host_version = host["versions"][0]
    url_base = host_version.get("url", "").rsplit("/", 1)[0] or HOST_URL_BASE

    changed = False

    def update(entry_version: dict, fields: dict) -> bool:
        entry_changed = False
        for key, value in fields.items():
            if entry_version.get(key) != value:
                entry_version[key] = value
                entry_changed = True
        if entry_changed:
            entry_version["publishedAt"] = now
        return entry_changed

    apk_dest = packages / HOST_PACKAGE
    if not same_file(apk_dest, args.apk):
        shutil.copyfile(args.apk, apk_dest)
        changed = True
    changed |= update(host_version, {
        "version": args.version,
        "versionCode": version_code(args.version),
        "url": f"{url_base}/{HOST_PACKAGE}",
        "size": apk_dest.stat().st_size,
        "sha256": sha256(apk_dest),
    })

    found = package_files(args.assets)
    used: set[tuple[str, str]] = set()
    for entry in entries:
        if entry is host:
            continue
        for entry_version in entry.get("versions", []):
            pair = (entry["id"], entry_version.get("abi"))
            source = found.get(pair)
            if source is None:
                raise SystemExit(f"missing plugin package for {pair}")
            used.add(pair)
            name = f"{pair[0]}-{pair[1]}.koreplugin"
            dest = packages / name
            if not same_file(dest, source):
                shutil.copyfile(source, dest)
                changed = True
            with zipfile.ZipFile(dest) as archive:
                meta = json.loads(archive.read("plugin.json"))
            if meta.get("pluginId") != pair[0]:
                raise SystemExit(f"plugin id mismatch in {name}: {meta.get('pluginId')!r}")
            compatibility = meta.get("compatibility", {})
            fields = {
                "version": meta["pluginVersion"],
                "url": f"{url_base}/{name}",
                "size": dest.stat().st_size,
                "sha256": sha256(dest),
                "guardSha256": meta["guardSha256"],
            }
            if "hostApiMin" in compatibility:
                fields["minHostApi"] = compatibility["hostApiMin"]
            if "hostApiMax" in compatibility:
                fields["maxHostApi"] = compatibility["hostApiMax"]
            # The generic runtime API is still 1. Let older clients filter out CPython
            # 3.11 packages before downloading; the signed plugin API remains authoritative.
            if pair[0] == "python" and compatibility.get("pluginApi") == 2:
                minimum = entry_version.get("minHostVersion") or "2.1.7"
                fields["minHostVersion"] = max(minimum, "2.1.7", key=version_code)
            changed |= update(entry_version, fields)

    extra = sorted(set(found) - used)
    if extra:
        raise SystemExit(f"plugin packages not present in catalog.json: {extra}")

    expected = {HOST_PACKAGE} | {
        f"{entry['id']}-{version['abi']}.koreplugin"
        for entry in entries if entry is not host
        for version in entry.get("versions", [])
    }
    for path in sorted(packages.iterdir()):
        if path.is_file() and path.name not in expected:
            path.unlink()
            changed = True

    if changed:
        catalog["updatedAt"] = now
        catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"kino-market updated: version {args.version}, {len(used)} plugin packages")
    else:
        print("kino-market already up to date")


if __name__ == "__main__":
    main()
