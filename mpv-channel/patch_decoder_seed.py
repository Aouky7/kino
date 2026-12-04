#!/usr/bin/env python3
"""Upgrade exact MPV/UI candidates to the new decoder UI build."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

CLASS = 'com/github/tvbox/osc/mobile/security/NativeIdentity.smali'
KNOWN_UI = '2b1a440db11c0726a48ff43a2ea814dfbdb426693e404576cf780ffda65bf647'
KNOWN_MPV = 'e681a7b05e4034794e7117e9517264fd8213b7f2247a77c0b8b26cb8179567d1'
INTERIM_UI = '91aac3047c0ef5478dbe78ecb1e74904cc37b0ae5373e617ba291a0b94da7d0c'
INTERIM_MPV = '238bbe70f125088933d6eae17fdd6bfa91d721c786f026bfbbd3df9648660618'
DECODER_V1_UI = '6191bd015bacf5940833b3ef826beb49fc2cc7e5cace9d94dd0899670b784b2f'
DECODER_V1_MPV = '455769f267744d7ee0fc3726b371de7b21361f57715c6e2f8f1e6c1a0ad50a49'
DECODER_V2_UI = 'fbe134befc188f65b896a03509590af15be494f083906ab1ea4e4035b360081e'
OLD_MARKER = '.own-mpv-tracks-v1'
OLDER_MARKER = '.own-mpv-decoder-v1'
PREVIOUS_MARKER = '.own-mpv-decoder-v2'
PREVIOUS_DECODER_V3_MARKER = '.own-mpv-decoder-v3'
NEW_MARKER = '.own-mpv-decoder-v4'
OUTPUT = Path('/tmp/rev-kore-mpv-channel/decoder/build/host2/classes.dex')
SEED = 'private static declared-synchronized seedBundled(Landroid/content/Context;)V'
TRIAL = 'private static brokenTrial(Ljava/io/File;)Z'
# Pin both complete methods so every anchor is checked before the single write.
METHOD_SHA256 = {
    SEED: '461208f3c966612c78a09da6ca06ee7edb76ca59ab963e4b20497a53c62bce8f',
    TRIAL: '02b765e2a7ba98e9b34783cf2aff25ea172785b5b709471d9049c9a80c7fcf5d',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def patch_seed(tree, dry_run=False):
    path = Path(tree) / CLASS
    raw = path.read_bytes()
    original = raw.decode('utf-8')
    if NEW_MARKER in original:
        raise ValueError('Decoder seed already applied; no difference to apply')
    methods = {}
    for signature, expected in METHOD_SHA256.items():
        matches = list(re.finditer(r'^\.method ' + re.escape(signature) +
                                  r'\n(.*?)^\.end method', original, re.M | re.S))
        if len(matches) != 1 or sha(matches[0].group(1).encode()) != expected:
            raise ValueError('Tracks seed anchor mismatch: ' + signature)
        methods[signature] = matches[0].group(1)
    seed = methods[SEED].replace(OLD_MARKER, NEW_MARKER, 1)
    trial = methods[TRIAL]
    trial = trial.replace('9112e38da511c1b78d4616c0bf8ad1058134ea22ae5164b242fdaa89a78a5a8a', KNOWN_MPV, 1)
    trial = trial.replace('d040b5ccb9b66fc54604e8b89132c72b9fa221916934548d2cf449c8ab5a72f4', KNOWN_UI, 1)
    mpv_anchor = f'''    if-nez v2, :cond_a8

    goto :goto_7
'''
    mpv_upgrade = f'''    if-nez v2, :cond_a8

    const-string v2, "{INTERIM_MPV}"

    invoke-virtual {{v1, v2}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v2

    if-nez v2, :cond_a8

    const-string v2, "{DECODER_V1_MPV}"

    invoke-virtual {{v1, v2}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v2

    if-nez v2, :cond_a8

    goto :goto_7
'''
    if trial.count(mpv_anchor) != 1:
        raise ValueError('MPV trial anchor mismatch')
    trial = trial.replace(mpv_anchor, mpv_upgrade, 1)
    ui_anchor = f'''    if-nez v2, :cond_a8

    :cond_7c
'''
    ui_upgrade = f'''    if-nez v2, :cond_a8

    const-string v2, "{INTERIM_UI}"

    invoke-virtual {{v1, v2}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v2

    if-nez v2, :cond_a8

    const-string v2, "{DECODER_V2_UI}"

    invoke-virtual {{v1, v2}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v2

    if-nez v2, :cond_a8

    const-string v2, "{DECODER_V1_UI}"

    invoke-virtual {{v1, v2}}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v2

    if-nez v2, :cond_a8

    :cond_7c
'''
    if trial.count(ui_anchor) != 1:
        raise ValueError('UI trial anchor mismatch')
    trial = trial.replace(ui_anchor, ui_upgrade, 1)
    start, end = trial.index('    :cond_7c\n'), trial.index('    :cond_a8\n')
    # The inherited fallback hashes would also replace unrelated user files.
    trial = trial[:start] + '    :cond_7c\n    goto/16 :goto_7\n\n' + trial[end:]
    updated = original.replace(methods[SEED], seed, 1).replace(methods[TRIAL], trial, 1)
    if updated == original or updated.count(NEW_MARKER) != 1:
        raise ValueError('Decoder seed produced no unique migration')
    result = {
        'path': CLASS, 'beforeSha256': sha(raw), 'afterSha256': sha(updated.encode()),
        'edits': ['decoder_marker_v4', 'exact_tracks_mpv_hash', 'exact_tracks_ui_hash',
                  'exact_interim_decoder_mpv_hash', 'exact_interim_decoder_ui_hash',
                  'exact_decoder_v1_mpv_hash', 'exact_decoder_v1_ui_hash',
                  'exact_decoder_v2_ui_hash', 'remove_legacy_trial_hash_fallbacks'],
        'knownUiContainerSha256': KNOWN_UI, 'knownMpvContainerSha256': KNOWN_MPV,
        'interimUiContainerSha256': INTERIM_UI, 'interimMpvContainerSha256': INTERIM_MPV,
        'decoderV1UiContainerSha256': DECODER_V1_UI, 'decoderV1MpvContainerSha256': DECODER_V1_MPV,
        'previousDecoderUiContainerSha256': DECODER_V2_UI,
        'oldMarker': OLD_MARKER, 'previousDecoderMarker': PREVIOUS_MARKER,
        'previousDecoderV3Marker': PREVIOUS_DECODER_V3_MARKER, 'newMarker': NEW_MARKER,
        'unknownInstalledPluginsOverwritten': False, 'dryRun': dry_run,
        'deviceMigrationTested': False,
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
    parser.add_argument('--check', action='store_true', help='preflight only; do not patch or assemble')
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
