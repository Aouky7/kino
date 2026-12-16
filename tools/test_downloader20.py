#!/usr/bin/env python3
"""Fast negative controls for the build.20 downloader regression adapter."""
import copy
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'host/tests'), str(ROOT / 'tools')]
from build20 import downloader


class Downloader20Tests(unittest.TestCase):
    def test_independent_candidate_expectations(self):
        before = [dict(name='cancel', actual={'inline': True}, expected={'inline': True})]
        after = [dict(name='cancel', actual={'inline': False}, expected={'inline': False})]
        self.assertEqual(downloader.compare(before, after), ([], 2))
        broken = copy.deepcopy(after)
        broken[0]['actual']['inline'] = True
        failures, assertions = downloader.compare(before, broken)
        self.assertEqual(assertions, 2)
        self.assertEqual(failures[0]['kind'], 'candidate-expectation')

    def test_missing_oracle_is_rejected(self):
        case = dict(name='empty', actual={'value': True}, expected={})
        with self.assertRaisesRegex(ValueError, 'Incomplete independent'):
            downloader.compare([case], [case])

    def test_build20_has_ten_complete_classes(self):
        self.assertEqual(len(downloader.TARGETS20), 10)
        self.assertEqual(len(set(downloader.TARGETS20)), 10)
        self.assertIn(downloader.PREFIX + 'PluginDownloaderKt', downloader.TARGETS20)
        self.assertIn(downloader.PREFIX + 'PluginDownloader$download$5$1', downloader.TARGETS20)

    def test_target_and_http_shadow_rejected_in_jar_and_directory(self):
        with tempfile.TemporaryDirectory(prefix='rev-downloader20-shadow-') as temporary:
            root = Path(temporary)
            names = {downloader.TARGETS20[0] + '.class', 'okhttp3/Call.class'}
            for index, name in enumerate(names):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'fixture class entry')
                with self.assertRaisesRegex(ValueError, 'class shadow'):
                    downloader.reject_shadows([root], names)
                archive = root / (str(index) + '.jar')
                with zipfile.ZipFile(archive, 'w') as output:
                    output.writestr(name, b'fixture class entry')
                with self.assertRaisesRegex(ValueError, 'class shadow'):
                    downloader.reject_shadows([archive], names)

    def test_both_versions_are_checked(self):
        original = dict(name='progress', actual={'received': 2}, expected={'received': 3})
        candidate = dict(name='progress', actual={'received': 4}, expected={'received': 3})
        failures, count = downloader.compare([original], [candidate])
        self.assertEqual(count, 2)
        self.assertEqual({row['kind'] for row in failures},
                         {'reference-expectation', 'candidate-expectation'})

    def test_case_order_and_duplicates_rejected(self):
        case = dict(name='one', actual={'value': 1}, expected={'value': 1})
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            downloader.compare([case, case], [case, case])
        other = dict(case, name='two')
        with self.assertRaisesRegex(ValueError, 'order differs'):
            downloader.compare([case, other], [other, case])

    def test_full_case_scope_rejects_missing_executor_rendezvous(self):
        source = (ROOT / 'host/tests/jvm/DownloaderHarness.java').read_text()
        baseline = re.search(r'static final String\[\] NAMES=\{([^}]+)\};', source)
        names = json.loads('[' + baseline[1] + ']') + sorted(downloader.EXTRA_CASES)
        cases = [dict(name=name) for name in names]
        downloader.check_case_scope(cases)
        for broken in (cases[:-1], [dict(name='other') if case['name'] in ('cancel-blocking-rendezvous', 'length-short')
                                    else case for case in cases]):
            with self.assertRaisesRegex(ValueError, 'all 55 legacy and five'):
                downloader.check_case_scope(broken)


if __name__ == '__main__':
    unittest.main()
