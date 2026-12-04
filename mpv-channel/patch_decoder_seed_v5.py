#!/usr/bin/env python3
"""Advance the decoder seed marker from v4 to v5 and widen the v4 whitelist.

The v4 marker short-circuits seedBundled, so a device that already ran v4 kept
its old UI plugin. v5 also ships different UI and MPV containers, so their exact
v4 hashes must be recognised as replaceable known candidates.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

CLASS = 'com/github/tvbox/osc/mobile/security/NativeIdentity.smali'
PREVIOUS_MARKER = '.own-mpv-decoder-v4'
NEW_MARKER = '.own-mpv-decoder-v5'
# Exact container hashes of the shipped v4 candidate as they land on device.
V4_UI = '3defeed3898b26c841a401eb7bbe2b538d184e540361319707aa1b2c7fd8d775'
V4_MPV = 'dd69e92b79ed7de47179126834669a485bf1c8ed8fd29cbf8cb44b2daf5cd541'
# Last entry of each branch; the new check is inserted after it.
MPV_TAIL = '455769f267744d7ee0fc3726b371de7b21361f57715c6e2f8f1e6c1a0ad50a49'
UI_TAIL = '6191bd015bacf5940833b3ef826beb49fc2cc7e5cace9d94dd0899670b784b2f'
OUTPUT = Path('/tmp/rev-kore-mpv-channel/v5/build/host2/classes.dex')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def hash_check(value):
    return (
        f'\n    const-string v2, "{value}"\n\n'
        '    invoke-virtual {v1, v2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
        '    move-result v2\n\n'
        '    if-nez v2, :cond_a6\n'
    )


def insert_after(text, anchor, block):
    """Insert a hash check right after the anchor's terminating branch."""
    pattern = (r'    const-string v2, "' + re.escape(anchor) + r'"\n\n'
               r'    invoke-virtual \{v1, v2\}, Ljava/lang/String;->equals\(Ljava/lang/Object;\)Z\n\n'
               r'    move-result v2\n\n'
               r'    if-nez v2, :cond_a6\n')
    matches = list(re.finditer(pattern, text))
    if len(matches) != 1:
        raise ValueError(f'Whitelist anchor not unique: {anchor}')
    end = matches[0].end()
    return text[:end] + block + text[end:]


def patch_seed(tree, dry_run=False):
    path = Path(tree) / CLASS
    raw = path.read_bytes()
    original = raw.decode('utf-8')
    if NEW_MARKER in original:
        raise ValueError('v5 decoder seed already applied')
    if original.count(PREVIOUS_MARKER) != 1:
        raise ValueError('Expected exactly one v4 decoder marker')
    if V4_UI in original or V4_MPV in original:
        raise ValueError('v4 container hashes already whitelisted')

    updated = original.replace(PREVIOUS_MARKER, NEW_MARKER, 1)
    updated = insert_after(updated, MPV_TAIL, hash_check(V4_MPV))
    updated = insert_after(updated, UI_TAIL, hash_check(V4_UI))

    if updated.count(NEW_MARKER) != 1 or PREVIOUS_MARKER in updated:
        raise ValueError('Marker migration produced an inconsistent result')
    if updated.count(V4_MPV) != 1 or updated.count(V4_UI) != 1:
        raise ValueError('Whitelist insertion produced an inconsistent result')

    result = {
        'path': CLASS,
        'beforeSha256': sha(raw),
        'afterSha256': sha(updated.encode()),
        'edits': [
            'decoder_marker_v4_to_v5',
            'exact_decoder_v4_mpv_hash',
            'exact_decoder_v4_ui_hash',
        ],
        'previousMarker': PREVIOUS_MARKER,
        'newMarker': NEW_MARKER,
        'decoderV4UiContainerSha256': V4_UI,
        'decoderV4MpvContainerSha256': V4_MPV,
        'unknownInstalledPluginsOverwritten': False,
        'dryRun': dry_run,
    }
    if not dry_run:
        temporary = path.with_suffix('.decoder-tmp')
        try:
            temporary.write_bytes(updated.encode())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host2-smali', required=True, type=Path)
    parser.add_argument('--check', action='store_true', help='preflight only')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = patch_seed(args.host2_smali, args.check)
    if not args.check:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        temporary = OUTPUT.with_suffix('.decoder-tmp')
        try:
            subprocess.run(['smali', 'assemble', '--api', '26', '--jobs', '2',
                            '-o', str(temporary), str(args.host2_smali)], check=True)
            data = temporary.read_bytes()
            if not data.startswith(b'dex\n'):
                raise ValueError('Assembler did not produce a DEX file')
            os.replace(temporary, OUTPUT)
        finally:
            temporary.unlink(missing_ok=True)
        result.update({'dex': str(OUTPUT), 'dexSha256': sha(data), 'assembled': True})
    text = json.dumps(result, indent=2) + '\n'
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text)
    print(text, end='')


if __name__ == '__main__':
    main()
