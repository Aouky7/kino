#!/usr/bin/env python3
"""Prepare or verify authenticated accepted-v9 inputs for the audio candidate."""
import argparse
import json
from pathlib import Path
from subtitle_candidate import (ARCHIVE, PROJECT, inspect_apk, prepare, summary, verify_prepared)

WORK = Path('/tmp/rev-kore-audio')
BASE = PROJECT / 'out/subtitles-candidate/Kore-Own-MPV-Subtitles-arm64-20261205-060825-650711.apk'
BASE_SHA = '941dffce469b9019fe6bb393c9640ea6873349149410eaf9146957ac21d913db'
SEED_MARKER = 'kore-own-v11-mpv-audio'
# Fixed bump from the baseline is not enough: every audio build would land on the same
# numbers and the host would keep the already-installed plugin. Raise these per build.
UI_VERSION = '1.0.21'
MPV_VERSION = '1.0.6'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'verify'])
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare(BASE, BASE_SHA, WORK)
    else:
        signer = json.loads((ARCHIVE / 'signer-public.json').read_text())
        baseline = inspect_apk(BASE, (ARCHIVE / 'payload-root.key').read_bytes(),
                               signer['certificate_sha256'], BASE_SHA)
        verify_prepared(baseline, WORK)
        print(json.dumps(summary(baseline, BASE_SHA), ensure_ascii=False))


if __name__ == '__main__':
    main()
