#!/usr/bin/env python3
"""Check APK rotation is scoped to the selected build tree without deleting files."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT.parent))
sys.path.insert(0, str(PROJECT))
import package_channel

with TemporaryDirectory(prefix='kore-package-path-check-') as temporary:
    root = Path(temporary)
    package_channel.TEMP = root
    for tracks, decoder, build_root in [
        (False, False, root),
        (True, False, root / 'tracks'),
        (False, True, root / 'decoder'),
    ]:
        package_channel.TRACKS_CANDIDATE = tracks
        package_channel.DECODER_CANDIDATE = decoder
        package_channel.BUILD = build_root / 'build'
        with patch.object(package_channel.subprocess, 'run') as run:
            package_channel.cleanup_build_apks()
        args, = run.call_args.args
        assert args == ['keep-latest', 'build', '*.apk', '2'], args
        assert run.call_args.kwargs['cwd'] == build_root, run.call_args
        assert run.call_args.kwargs['check'] is True
print('PACKAGE_CLEANUP_PATHS_PASS base, tracks and decoder candidates stay isolated')
