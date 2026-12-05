#!/usr/bin/env python3
"""Reseal accepted-v9 audio changes; use --check-only before signing a candidate.

Inputs: /tmp/rev-kore-audio/build/{core,ui,mpv,host2}/classes.dex.
Native libraries and all other members come from the authenticated v9 baseline.
"""
from pathlib import Path
from audio_candidate import BASE, BASE_SHA, MPV_VERSION, PROJECT, SEED_MARKER, UI_VERSION, WORK
from package_subtitles import main as package_main


def main():
    package_main(base=BASE, baseline_sha=BASE_SHA, work=WORK,
                 out=PROJECT / 'out/audio-candidate',
                 delivery=Path('/sdcard/Download/DSH-Go/kore-own-mpv-audio/out'),
                 seed_marker=SEED_MARKER, feature='mpv-audio-candidate',
                 artifact_prefix='Kore-Own-MPV-Audio-arm64-', description=__doc__,
                 ui_version=UI_VERSION, mpv_version=MPV_VERSION)


if __name__ == '__main__':
    main()
