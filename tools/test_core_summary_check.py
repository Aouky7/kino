#!/usr/bin/env python3
"""Guards for the SourceViewModel B1b dual-DEX replay runner (pure functions)."""
import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))

import core_summary_check as runner  # noqa: E402


class CaseInventoryTests(unittest.TestCase):
    def test_inventory_is_unique_and_covers_every_entry(self):
        cases = runner.build_cases()
        names = [case['name'] for case in cases]
        self.assertEqual(len(cases), 70)
        self.assertEqual(len(set(names)), len(names))
        entries = {case['entry'] for case in cases}
        self.assertEqual(entries, {
            'summarizeSort', 'summarizeXml', 'appendVideoSummary', 'safe', 'sourceName',
            'containsDouban', 'isDoubanSource', 'isFirstSource', 'hasActionVideo',
            'hasActionSort', 'hasHomeRecVideos', 'shouldBypassSortCache', 'usesSpider',
            'trace', 'setResolvePushDetails', 'lifecycle', 'sortCacheLru', 'onCleared'})

    def test_assertion_count_is_frozen(self):
        cases = runner.build_cases()
        self.assertEqual(sum(len(runner.ENTRY_KEYS) + 1 for _ in cases), 210)
        reference = [runner.normalise(runner.expected_view(case)) for case in cases]
        failures, assertions = runner.compare(cases, reference, reference)
        self.assertEqual((failures, assertions), ([], 210))

    def test_fixture_json_is_deterministic(self):
        first = json.dumps(runner.build_cases(), ensure_ascii=False, separators=(',', ':'))
        second = json.dumps(runner.build_cases(), ensure_ascii=False, separators=(',', ':'))
        self.assertEqual(first, second)


class SummaryModelTests(unittest.TestCase):
    def test_append_video_summary_truncates_at_thirty(self):
        videos = [{'id': str(index)} for index in range(35)]
        text = runner._append_video_summary('', videos)
        self.assertEqual(text.count(' | vod{'), 30)
        self.assertTrue(text.endswith(' | ...5 more'))

    def test_append_video_summary_skips_null_entries(self):
        text = runner._append_video_summary('pre', [None, {'id': 'v1'}])
        self.assertEqual(text.count(' | vod{'), 1)
        self.assertTrue(text.startswith('pre | vod{id=v1'))

    def test_summarize_sort_prefers_home_list(self):
        spec = runner.sort_spec(list_videos=[runner.video(video_id='v1')],
                                video_list=[runner.video(video_id='h1')])
        text = runner._sort_summary(spec)
        self.assertIn('home=1', text)
        self.assertIn('id=h1', text)
        self.assertNotIn('id=v1', text)

    def test_summarize_xml_reports_message_and_count(self):
        text = runner._xml_summary(runner.xml_spec(msg='ok',
                                                   movie_videos=[runner.video(video_id='v1')]))
        self.assertTrue(text.startswith('videos=1 msg=ok'))

    def test_lru_model_evicts_eldest_and_honours_access_order(self):
        plain = runner._lru(['a', 'b', 'c', 'd', 'e', 'f'], None, None)
        self.assertEqual(plain['keysAfterInsert'], ['b', 'c', 'd', 'e', 'f'])
        touched = runner._lru(['a', 'b', 'c', 'd', 'e'], ['b'], ['f'])
        self.assertEqual(touched['keysAfterInsert2'], ['c', 'd', 'e', 'b', 'f'])


class CompareTests(unittest.TestCase):
    def test_compare_flags_reference_expectation_and_differential(self):
        case = next(item for item in runner.build_cases() if item['entry'] == 'safe')
        expected = runner.normalise(runner.expected_view(case))
        broken = dict(expected, ret='wrong')
        failures, assertions = runner.compare([case], [broken], [expected])
        self.assertEqual(assertions, 3)
        self.assertTrue(any(row['kind'] == 'reference-expectation' for row in failures))
        self.assertTrue(any(row['kind'] == 'differential' for row in failures))


if __name__ == '__main__':
    unittest.main()
