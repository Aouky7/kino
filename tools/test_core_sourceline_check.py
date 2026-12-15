"""The source-config replay must consume the same paths as the release driver."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

import build

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))
import core_sourceline_check as runner


class SourceLinePathsTests(unittest.TestCase):
    def test_asm_matches_driver_for_default_relative_and_absolute_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / 'paths.json'
            for directory in (None, 'other/lib', str(Path(tmp) / 'alternate lib')):
                with self.subTest(directory=directory):
                    config.write_text(json.dumps({'dex2jarLibraries': directory} if directory else {}))
                    expected = build.load_settings(config)['dex2jarLibraries'] / 'asm-9.5.jar'
                    self.assertEqual(runner.resolve_paths(config)['asm'], expected)

    def test_build_jar_uses_configured_bash_and_asm(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            config = work / 'paths.json'
            config.write_text(json.dumps({'tools': {'bash': '/custom/bash'},
                                          'dex2jarLibraries': '/custom/lib'}))
            run = Mock()
            run.paths = runner.resolve_paths(config)
            runner.build_jar(run, work, work / 'smali', 'check')
            commands = {label: list(map(str, argv)) for (argv, label), _ in run.call_args_list}
            self.assertEqual(commands['check-dex2jar'][0], '/custom/bash')
            self.assertIn('/custom/lib/asm-9.5.jar', commands['check-framefix-javac'])
            self.assertIn('/custom/lib/asm-9.5.jar', commands['check-framefix'][2].split(':'))
