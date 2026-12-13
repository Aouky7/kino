#!/usr/bin/env python3
"""Guards for the core search behaviour replay runner (pure functions, no DEX work)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))

import core_search_check as runner  # noqa: E402


def case(name, **fields):
    found = next(item for item in runner.build_cases() if item['name'] == name)
    copy = dict(found)
    copy.update(fields)
    return copy


class CaseInventoryTests(unittest.TestCase):
    def test_inventory_covers_every_source_type_and_channel(self):
        cases = runner.build_cases()
        names = [item['name'] for item in cases]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(len(cases), 51)
        self.assertEqual({item['target'] for item in cases},
                         {'own', 'searchResult', 'quickSearchResult', 'detailFallbackSearchResult',
                          'detailResult'})
        self.assertEqual({item['entry'] for item in cases},
                         {'getSearch', 'getDetailFallbackSearch', 'json3', 'json4', 'xml3', 'xml4',
                          'absXml', 'tryMinifyJson', 'postSearchResult', 'postEmptySearchResult'})
        kinds = {source['type'] for item in cases for source in item['sources']}
        self.assertEqual(kinds, {0, 1, 3, 4, 9})

    def test_every_case_uses_a_configured_source_or_an_absent_key(self):
        for item in runner.build_cases():
            keys = {source['key'] for source in item['sources']}
            self.assertTrue(item['sourceKey'] in keys or item['sourceKey'] in ('', 'absent'),
                            item['name'])


class RequestTests(unittest.TestCase):
    def test_type_one_adds_the_detail_flag_and_the_request_tag(self):
        lines = runner.request_block(case('type1-search-channel'))
        self.assertEqual(lines, ['GET:https://fixture.invalid/json', 'params:wd=关键词',
                                 'params:ac=detail', 'tag:detail_fallback_search',
                                 'execute:https://fixture.invalid/json'])

    def test_type_zero_keeps_the_null_parameter_pair_the_bytecode_sends(self):
        lines = runner.request_block(case('type0-xml-fqn-root'))
        self.assertIn('params:null=null', lines)
        self.assertNotIn('params:ac=detail', lines)

    def test_type_four_sends_quick_false_and_the_ext_parameter(self):
        lines = runner.request_block(case('type4-detail-extend'))
        self.assertEqual(lines, ['GET:https://fixture.invalid/detail', 'tag:detail_fallback_search',
                                 'params:wd=关键词', 'params:ac=detail', 'params:quick=false',
                                 'params:extend=1', 'execute:https://fixture.invalid/detail'])
        self.assertNotIn('params:extend=', runner.request_block(case('type4-detail-empty-ext')))

    def test_spider_and_unknown_sources_send_no_request(self):
        self.assertEqual(runner.request_block(case('type3-spider-result')), [])
        self.assertEqual(runner.request_block(case('type9-unknown')), [])


class ExpectationTests(unittest.TestCase):
    def test_missing_source_publishes_an_empty_result_on_the_requested_channel(self):
        expected = runner.expected(case('lookup-missing-source'))
        self.assertEqual(expected['events'], ['apiConfig.getSource:absent',
                                              'postValue:com.github.tvbox.osc.bean.AbsXml'])
        self.assertEqual(expected['result'], {'sourceKey': 'absent',
                                              'searchToken': 'tok-lookup-missing-source',
                                              'movieNull': True, 'videoCount': -1})

    def test_search_result_channel_posts_an_event_instead_of_setting_the_live_data(self):
        expected = runner.expected(case('type1-search-channel'))
        self.assertEqual(expected['events'], [
            'apiConfig.getSource:src-json', 'body.string', 'apiConfig.getSource:src-json',
            'eventbus.post:RefreshEvent:6:sourceKey=src-json:'
            'searchToken=tok-type1-search-channel:videos=2'])
        self.assertEqual(expected['result']['videoCount'], 2)

    def test_fallback_entry_routes_through_the_main_handler(self):
        expected = runner.expected(case('type1-fallback-entry'))
        self.assertEqual(expected['events'][-2:], ['handler.post',
                                                  'setValue:com.github.tvbox.osc.bean.AbsXml'])

    def test_null_body_fails_the_request_instead_of_reaching_the_parser(self):
        expected = runner.expected(case('type1-null-body'))
        self.assertNotIn('body.string', expected['events'])
        self.assertEqual(expected['events'], ['apiConfig.getSource:src-json',
                                              'postValue:com.github.tvbox.osc.bean.AbsXml'])
        self.assertTrue(expected['result']['movieNull'])

    def test_unparsable_payload_posts_null_to_a_plain_target(self):
        for name in ('type1-empty-body', 'type1-malformed-json'):
            expected = runner.expected(case(name))
            self.assertEqual(expected['events'][-1], 'postValue:null', name)
            self.assertIsNone(expected['result'], name)

    def test_missing_or_empty_list_is_zero_videos_not_a_failure(self):
        for name in ('type1-json-empty-list', 'type1-json-missing-list'):
            expected = runner.expected(case(name))
            self.assertEqual(expected['result']['videoCount'], 0, name)
            self.assertFalse(expected['result']['movieNull'], name)

    def test_spider_payload_is_parsed_and_empty_spider_payload_is_not(self):
        self.assertEqual(runner.expected(case('type3-spider-result'))['result']['videoCount'], 2)
        for name in ('type3-spider-null', 'type3-spider-empty', 'type3-spider-throws'):
            expected = runner.expected(case(name))
            self.assertIsNone(expected['result'], name)
            self.assertEqual(expected['events'][-1], 'postValue:null', name)

    def test_http_error_skips_the_body_and_publishes_an_empty_result(self):
        expected = runner.expected(case('type1-http-error'))
        self.assertNotIn('body.string', expected['events'])
        self.assertTrue(expected['result']['movieNull'])


class ObservationTests(unittest.TestCase):
    def test_log_events_are_outside_the_contract(self):
        view = runner.normalise({'events': ['apiConfig.getSource:k',
                                           'log.trace:search|k|开始|x'],
                                 'requests': [], 'result': None})
        self.assertEqual(view['events'], ['apiConfig.getSource:k'])

    def test_compare_reports_a_reference_drift_and_a_differential(self):
        cases = [case('lookup-missing-source')]
        good = runner.expected(cases[0])
        observation = dict(name=cases[0]['name'], events=good['events'], requests=good['requests'],
                           result=dict(sourceKey='absent', searchToken='tok-lookup-missing-source',
                                       movieNull=True, videoCount=-1, msg=None))
        self.assertEqual(runner.compare(cases, [observation], [observation])[0], [])
        drifted = dict(observation, events=[])
        failures, assertions = runner.compare(cases, [drifted], [observation])
        # Three expected fields plus the reference/candidate differential row.
        self.assertEqual(assertions, 4)
        self.assertEqual([row['kind'] for row in failures], ['reference-expectation', 'differential'])


class MutationTests(unittest.TestCase):
    def test_mutation_inventory_targets_the_search_owner(self):
        self.assertEqual(set(runner.MUTANTS), {'search-no-source-guard', 'search-wd-parameter-renamed',
                                               'search-detail-flag-dropped',
                                               'search-empty-result-channel',
                                               'json-search-channel-branch', 'json-static-token',
                                               'absxml-split-limit', 'post-empty-search-channel',
                                               'post-result-fallback-direct', 'minify-fallback-value',
                                               'dispatch-quick-flag', 'success-xml-uses-json'})
        owners = {runner.OWNER, runner.SUCCESS, runner.DISPATCH}
        for name, (owner, old, new) in runner.MUTANTS.items():
            self.assertIn(owner, owners, name)
            self.assertNotEqual(old, new, name)

    def test_mutation_requires_one_anchor_and_changes_only_that_anchor(self):
        tree = {runner.OWNER: 'a\n    const-string v11, "wd"\nb\n'}
        changed = runner.mutate(tree, 'search-wd-parameter-renamed')
        self.assertIn('"word"', changed[runner.OWNER])
        self.assertEqual(changed[runner.OWNER].count('"wd"'), 0)
        with self.assertRaisesRegex(ValueError, 'not unique'):
            runner.mutate({runner.OWNER: '    const-string v11, "wd"\n' * 2},
                          'search-wd-parameter-renamed')

    def test_single_owner_tree_keeps_only_the_owner(self):
        tree = {runner.OWNER: 'x', 'Lcom/other;': 'y'}
        self.assertEqual(list(runner.single_owner_tree(tree, runner.OWNER)), [runner.OWNER])


if __name__ == '__main__':
    unittest.main()
