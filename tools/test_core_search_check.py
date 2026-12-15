#!/usr/bin/env python3
"""Guards for the core search behaviour replay runner (pure functions, no DEX work)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))

import core_search_check as runner  # noqa: E402


def case(name, **fields):
    found = next(item for item in runner.build_cases() if item['name'] == name)
    copy = dict(found)
    copy.update(fields)
    return copy


def observation(item, **overrides):
    exp = runner.expected(item)
    obs = dict(name=item['name'], events=list(exp['events']), requests=list(exp['requests']))
    if exp.get('result') is not None:
        obs['result'] = dict(exp['result'])
    for key in ('ret', 'retClass', 'structure'):
        if key in exp:
            obs[key] = exp[key]
    obs.update(overrides)
    return obs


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

    def test_expected_field_inventory_keeps_the_frozen_assertion_count(self):
        cases = runner.build_cases()
        self.assertEqual(sum(len(runner.expected(item)) + 1 for item in cases), 222)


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


class ReplayBindingTests(unittest.TestCase):
    def test_candidate_replays_its_own_converted_jar_not_the_reference_jar(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reference_jar = root / 'core' / 'actual.jar'
            reference_jar.parent.mkdir(parents=True)
            reference_jar.write_bytes(b'reference')
            candidate_jar = root / 'candidate-core' / 'actual.jar'
            candidate_jar.parent.mkdir(parents=True)
            candidate_jar.write_bytes(b'candidate')
            libraries = dict(jar=root / 'libraries' / 'libs.jar')
            reference = dict(jar=reference_jar, dexSha256='ref-dex')
            candidate = dict(jar=candidate_jar, dexSha256='cand-dex')
            self.assertEqual(runner.replay_jars(reference, libraries),
                             [reference_jar, libraries['jar']])
            self.assertEqual(runner.replay_jars(candidate, libraries),
                             [candidate_jar, libraries['jar']])
            self.assertNotIn(reference_jar, runner.replay_jars(candidate, libraries))
            runner.validate_replay_binding('reference', reference, 'ref-dex', reference_jar)
            runner.validate_replay_binding('candidate', candidate, 'cand-dex', candidate_jar)
            wrong_jar = dict(candidate, jar=reference_jar)
            with self.assertRaisesRegex(ValueError, 'different JAR'):
                runner.validate_replay_binding('candidate', wrong_jar, 'cand-dex', candidate_jar)
            with self.assertRaisesRegex(ValueError, 'another DEX'):
                runner.validate_replay_binding('candidate', candidate, 'ref-dex', candidate_jar)
            missing = root / 'missing.jar'
            with self.assertRaisesRegex(ValueError, 'missing'):
                runner.validate_replay_binding('candidate', dict(candidate, jar=missing),
                                               'cand-dex', missing)

    def test_replay_binding_uses_the_executed_jar_digest_and_requires_origins(self):
        with tempfile.TemporaryDirectory() as directory:
            jar = Path(directory) / 'actual.jar'
            jar.write_bytes(b'frame-fixed')
            self.assertEqual(runner.replay_binding('dex-sha', jar, True),
                             dict(dexSha256='dex-sha', jarSha256=runner.sha(jar),
                                  targetOriginsVerified=True))
            with self.assertRaisesRegex(ValueError, 'not verified'):
                runner.replay_binding('dex-sha', jar, None)


class OriginTests(unittest.TestCase):
    def test_origin_validation_requires_all_four_classes_on_the_expected_jar(self):
        expected = Path('/tmp/ref/core/actual.jar')
        origins = {name: str(expected) for name in runner.TARGET_CLASSES}
        data = dict(targetOriginsVerified=True, origins=origins)
        self.assertTrue(runner.validate_origins(data, expected))
        wrong = dict(origins)
        wrong[runner.TARGET_CLASSES[1]] = '/tmp/other/actual.jar'
        with self.assertRaisesRegex(ValueError, 'Target origin differs'):
            runner.validate_origins(dict(targetOriginsVerified=True, origins=wrong), expected)
        missing = {name: origins[name] for name in runner.TARGET_CLASSES[:-1]}
        with self.assertRaisesRegex(ValueError, 'origin set differs'):
            runner.validate_origins(dict(targetOriginsVerified=True, origins=missing), expected)
        with self.assertRaisesRegex(ValueError, 'did not verify'):
            runner.validate_origins(dict(targetOriginsVerified=False, origins=origins), expected)


class ComparisonGuardTests(unittest.TestCase):
    def test_compare_rejects_truncated_or_reordered_results_before_comparing(self):
        cases = [case('lookup-missing-source'), case('lookup-empty-key')]
        observations = [observation(item) for item in cases]
        self.assertEqual(runner.compare(cases, observations, observations)[0], [])
        with self.assertRaisesRegex(ValueError, 'Candidate result count differs'):
            runner.compare(cases, observations, observations[:1])
        with self.assertRaisesRegex(ValueError, 'Reference result count differs'):
            runner.compare(cases, observations[:1], observations)
        reordered = [observations[1], observations[0]]
        with self.assertRaisesRegex(ValueError, 'case order differs'):
            runner.compare(cases, observations, reordered)
        with self.assertRaisesRegex(ValueError, 'case order differs'):
            runner.compare(cases, reordered, observations)

    def test_case_rows_record_both_reference_and_candidate_observations(self):
        item = case('lookup-missing-source')
        reference = observation(item)
        candidate = observation(item, events=[])
        rows = runner.case_rows([item], [reference], [candidate])
        self.assertEqual(set(rows[0]), {'name', 'expected', 'observed', 'candidateObserved'})
        self.assertEqual(rows[0]['observed'], runner.normalise(reference))
        self.assertEqual(rows[0]['candidateObserved'], runner.normalise(candidate))
        self.assertEqual(rows[0]['expected'], runner.expected(item))
        with self.assertRaisesRegex(ValueError, 'Candidate result count differs'):
            runner.case_rows([item], [reference], [])


class ResumeTests(unittest.TestCase):
    INPUTS = dict(referenceDexSha256='ref-dex', candidateDexSha256='cand-dex',
                  dependencyApkSha256='apk-sha')

    def test_manifest_binds_both_dex_inputs_and_the_dependency_apk(self):
        manifest = runner.new_manifest(self.INPUTS)
        self.assertEqual(runner.verify_manifest(manifest, dict(self.INPUTS)), {})
        for key, value in (('referenceDexSha256', 'other-ref'),
                           ('candidateDexSha256', 'other-cand'),
                           ('dependencyApkSha256', 'other-apk')):
            with self.assertRaisesRegex(ValueError, key):
                runner.verify_manifest(manifest, dict(self.INPUTS, **{key: value}))

    def test_resume_requires_an_input_bound_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(ValueError, 'input-bound work manifest'):
                runner.load_manifest(root, self.INPUTS)
            runner.save_manifest(root / runner.MANIFEST_NAME, runner.new_manifest(self.INPUTS))
            self.assertEqual(runner.load_manifest(root, self.INPUTS)['inputs'], self.INPUTS)

    def test_artifact_reuse_requires_matching_dex_and_jar_digests(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            jar = root / 'actual.jar'
            jar.write_bytes(b'jar-one')
            tree = root / 'all-smali'
            tree.mkdir()
            artifacts = {'candidate': {'dexSha256': 'cand-dex', 'jarSha256': runner.sha(jar)}}
            self.assertTrue(runner.artifact_reusable(artifacts, 'candidate', 'cand-dex', jar, tree))
            self.assertFalse(runner.artifact_reusable(artifacts, 'candidate', 'ref-dex', jar, tree))
            jar.write_bytes(b'jar-two')
            self.assertFalse(runner.artifact_reusable(artifacts, 'candidate', 'cand-dex', jar, tree))
            self.assertFalse(runner.artifact_reusable(artifacts, 'candidate', 'cand-dex',
                                                      root / 'missing.jar', tree))

    def test_prepare_replay_removes_stale_results_and_origins(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            out = root / 'candidate'
            out.mkdir()
            (out / 'old.txt').write_text('old')
            fixture_path = root / 'candidate-fixtures.json'
            result_path = root / 'candidate-results.json'
            origins_path = root / 'candidate-origins.json'
            fixture_path.write_text('old fixture')
            result_path.write_text('old result')
            origins_path.write_text('old origins')
            fixture, result, origins = runner.prepare_replay(out, 'candidate', [{'name': 'x'}])
            self.assertFalse(out.exists())
            self.assertEqual((fixture, result, origins), (fixture_path, result_path, origins_path))
            self.assertEqual(json.loads(fixture.read_text()), [{'name': 'x'}])
            self.assertFalse(result.exists())
            self.assertFalse(origins.exists())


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
