#!/usr/bin/env python3
"""Guards for the hasPlayableDetail behaviour replay runner (no real DEX work)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))

import core_playabledetail_check as runner  # noqa: E402

SMALI = (Path(__file__).resolve().parents[1] / 'out/source-s1-13-20261215/'
         'release13-s1-13c/release13/core-regression-evidence/reference-all-smali/'
         'com/github/tvbox/osc/viewmodel/SourceViewModel.smali')


def observation(case, **overrides):
    row = dict(name=case['name'], **runner.expected(case))
    row.update(overrides)
    return row


def origins_report(source, support, library):
    actual = {runner.SOURCE_CLASS: str(source)}
    for name in runner.SUPPORT_CLASSES:
        actual[name] = str(support)
    actual[runner.GSON_CLASS] = str(library)
    return dict(
        targetOriginsVerified=True,
        gsonOriginVerified=True,
        expectedJar=str(source),
        expectedSupportJar=str(support),
        expectedLibraryJar=str(library),
        origins=actual,
    )


def write_fake(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return path


class FixtureInventoryTests(unittest.TestCase):
    def test_case_inventory_is_unique_and_frozen(self):
        cases = runner.build_cases()
        names = [case['name'] for case in cases]
        self.assertEqual(len(cases), 33)
        self.assertEqual(len(names), len(set(names)))
        required = {
            'absxml-null', 'movie-null', 'video-list-null', 'video-list-empty',
            'first-video-null', 'urlbean-null', 'info-list-null', 'info-list-empty',
            'url-info-null-only', 'bean-list-null', 'bean-list-empty',
            'info-bean-null-only', 'url-null', 'url-empty', 'url-space-only',
            'url-tab-only', 'url-single-valid', 'valid-later-in-bean-list',
            'valid-later-in-second-info', 'first-video-unplayable-second-playable',
            'mixed-null-invalid-valid', 'exception-video-list-empty-false',
            'exception-info-list-null-iterator',
        }
        self.assertTrue(required <= set(names))

    def test_expected_field_inventory_and_assertion_count_are_frozen(self):
        cases = runner.build_cases()
        fields = sum(len(runner.expected(case)) for case in cases)
        self.assertEqual(fields, 165)
        self.assertEqual(fields + len(cases), 198)
        self.assertEqual(
            runner.compare(cases, [observation(c) for c in cases],
                           [observation(c) for c in cases])[1], 198)

    def test_fixture_json_is_deterministic(self):
        cases = runner.build_cases()
        first = json.dumps(cases, ensure_ascii=False, separators=(',', ':'))
        second = json.dumps(runner.build_cases(), ensure_ascii=False, separators=(',', ':'))
        self.assertEqual(first, second)
        self.assertEqual(len({case['name'] for case in cases}), len(cases))


class IndependentModelTests(unittest.TestCase):
    def outcome(self, spec):
        result = runner.expected({'name': 'synthetic', 'absXml': spec})
        return result['returned'], result['exception']

    def test_null_and_empty_boundaries_return_false(self):
        valid = runner.video(runner.url_bean([
            runner.info([runner.bean(runner.VALID_URL)])]))
        invalid = runner.video(runner.url_bean([
            runner.info([runner.bean('')])]))
        for spec in (
            None,
            {'movie': None},
            {'movie': {'videoList': None}},
            runner.movie([]),
            runner.movie([None]),
            runner.movie([None, valid]),
            runner.movie([runner.video(None)]),
            runner.movie([runner.video(None), valid]),
            runner.movie([runner.video(runner.url_bean(None))]),
            runner.movie([runner.video(runner.url_bean([]))]),
            runner.movie([runner.video(runner.url_bean([None]))]),
            runner.movie([runner.video(runner.url_bean([runner.info(None)]))]),
            runner.movie([runner.video(runner.url_bean([runner.info([])]))]),
            runner.movie([runner.video(runner.url_bean([runner.info([None])]))]),
            runner.movie([runner.video(runner.url_bean([runner.info([runner.bean(None)])]))]),
            runner.movie([runner.video(runner.url_bean([runner.info([runner.bean('')])]))]),
            runner.movie([invalid, valid]),
            runner.movie([invalid, valid, valid]),
        ):
            self.assertEqual(self.outcome(spec), (False, None), spec)

    def test_nonempty_url_without_trimming_is_true(self):
        for url in (' ', '   ', '\t', ' \t ', '\n',
                    runner.VALID_URL, '  ' + runner.VALID_URL + '  ', '\u4e2d\u6587'):
            spec = runner.movie([runner.video(runner.url_bean([
                runner.info([runner.bean(url)])]))])
            self.assertEqual(self.outcome(spec), (True, None), repr(url))

    def test_later_valid_url_and_only_first_video_rules(self):
        valid = runner.movie([runner.video(runner.url_bean([
            runner.info([runner.bean(runner.VALID_URL)])]))])
        later_bean = runner.movie([runner.video(runner.url_bean([
            runner.info([runner.bean(''), None, runner.bean(runner.VALID_URL)])]))])
        later_info = runner.movie([runner.video(runner.url_bean([
            runner.info([runner.bean('')]),
            runner.info([runner.bean(None), runner.bean(runner.VALID_URL)]),
        ]))])
        mixed = runner.movie([runner.video(runner.url_bean([
            None,
            runner.info([None, runner.bean(None), runner.bean('')]),
            None,
            runner.info([runner.bean(' '), runner.bean(runner.VALID_URL)]),
        ]))])
        first_true = runner.movie([
            runner.video(runner.url_bean([runner.info([runner.bean(runner.VALID_URL)])])),
            runner.video(runner.url_bean([runner.info([runner.bean('')])])),
        ])
        first_false = runner.movie([
            runner.video(runner.url_bean([runner.info([runner.bean('')])])),
            runner.video(runner.url_bean([runner.info([runner.bean(runner.VALID_URL)])])),
        ])
        for spec in (valid, later_bean, later_info, mixed, first_true):
            self.assertEqual(self.outcome(spec), (True, None), spec)
        self.assertEqual(self.outcome(first_false), (False, None))

    def test_hostile_list_exception_paths_are_modelled(self):
        self.assertEqual(
            self.outcome({'movie': {'videoList': {'hostile': 'empty-false-get-oob'}}}),
            (None, 'java.lang.IndexOutOfBoundsException'))
        self.assertEqual(
            self.outcome(runner.movie([runner.video(
                runner.url_bean({'hostile': 'null-iterator'}))])),
            (None, 'java.lang.NullPointerException'))

    def test_expected_input_snapshot_is_unchanged_and_canonical(self):
        for case in runner.build_cases():
            expected = runner.expected(case)
            self.assertIs(expected['inputUnchanged'], True, case['name'])
            self.assertEqual(expected['inputBefore'], expected['inputAfter'], case['name'])
        hostile = runner.expected({
            'name': 'hostile', 'absXml': {
                'movie': {'videoList': {'hostile': 'empty-false-get-oob'}}}})
        self.assertEqual(hostile['inputBefore'],
                         {'movie': {'videoList': {'hostile': 'empty-false-get-oob'}}})


class ComparisonTests(unittest.TestCase):
    def test_compare_reports_reference_expectation_and_differential(self):
        case = runner.build_cases()[0]
        good = observation(case)
        bad_return = observation(case, returned=True)
        failures, assertions = runner.compare([case], [good], [good])
        self.assertEqual(failures, [])
        self.assertEqual(assertions, len(runner.expected(case)) + 1)
        # Both sides agree on a wrong value: only the reference expectation fails.
        failures, _ = runner.compare([case], [bad_return], [bad_return])
        self.assertEqual([row['kind'] for row in failures], ['reference-expectation'])
        self.assertEqual(failures[0]['field'], 'returned')
        # Only the candidate drifts: only the differential fails.
        failures, _ = runner.compare([case], [good], [bad_return])
        self.assertEqual([row['kind'] for row in failures], ['differential'])
        # Input mutation is a field-level expectation failure on the reference.
        mutated = observation(case, inputUnchanged=False,
                              inputAfter={'movie': {'videoList': []}})
        failures, _ = runner.compare([case], [mutated], [good])
        kinds = [row['kind'] for row in failures]
        self.assertEqual(kinds, ['reference-expectation', 'reference-expectation',
                                 'differential'])

    def test_compare_rejects_truncated_or_reordered_results(self):
        cases = runner.build_cases()[:2]
        rows = [observation(case) for case in cases]
        self.assertEqual(runner.compare(cases, rows, rows)[0], [])
        with self.assertRaisesRegex(ValueError, 'Candidate result count differs'):
            runner.compare(cases, rows, rows[:1])
        with self.assertRaisesRegex(ValueError, 'Reference result count differs'):
            runner.compare(cases, rows[:1], rows)
        with self.assertRaisesRegex(ValueError, 'case order differs'):
            runner.compare(cases, [rows[1], rows[0]], rows)
        with self.assertRaisesRegex(ValueError, 'case order differs'):
            runner.compare(cases, rows, [rows[1], rows[0]])

    def test_case_rows_record_both_sides_and_expected(self):
        cases = runner.build_cases()[:2]
        reference = [observation(case) for case in cases]
        candidate = [observation(case, returned=False) for case in cases]
        rows = runner.case_rows(cases, reference, candidate)
        self.assertEqual(len(rows), 2)
        for index, row in enumerate(rows):
            self.assertEqual(set(row), {'name', 'expected', 'observed',
                                        'candidateObserved'})
            self.assertEqual(row['name'], cases[index]['name'])
            self.assertEqual(row['expected'], runner.expected(cases[index]))
            self.assertEqual(row['observed'], runner.normalise(reference[index]))
            self.assertEqual(row['candidateObserved'], runner.normalise(candidate[index]))

    def test_normalise_keeps_contract_fields_and_build_errors(self):
        case = runner.build_cases()[0]
        raw = observation(case)
        raw['unexpectedNoise'] = 1
        view = runner.normalise(raw)
        self.assertEqual(set(view), {'name'} | set(runner.OBSERVATION_FIELDS))
        error = runner.normalise(dict(raw, buildError='boom'))
        self.assertEqual(error['buildError'], 'boom')


class MutationTests(unittest.TestCase):
    def test_at_least_four_real_mutants_change_only_source_viewmodel(self):
        self.assertGreaterEqual(len(runner.MUTANTS), 4)
        for name, (owner, old, new) in runner.MUTANTS.items():
            self.assertEqual(owner, runner.OWNER, name)
            self.assertNotEqual(old, new, name)
            self.assertIn(name, runner.MUTANTS)

    def test_mutation_requires_a_unique_anchor_and_changes_only_that_owner(self):
        kind = 'playable-empty-url-inverted'
        old = runner.MUTANTS[kind][1]
        new = runner.MUTANTS[kind][2]
        tree = {runner.OWNER: 'prefix\n' + old + '\nsuffix\n', 'other/Class': 'keep'}
        changed = runner.mutate(tree, kind)
        self.assertEqual(changed['other/Class'], 'keep')
        self.assertIn(new, changed[runner.OWNER])
        self.assertNotIn(old, changed[runner.OWNER])
        with self.assertRaisesRegex(ValueError, 'not unique'):
            runner.mutate({runner.OWNER: old + '\n' + old}, kind)
        with self.assertRaisesRegex(ValueError, 'owner missing'):
            runner.mutate({'other/Class': old}, kind)
        with self.assertRaisesRegex(ValueError, 'Unknown mutation'):
            runner.mutate(tree, 'not-a-mutant')

    @unittest.skipUnless(SMALI.is_file(), 'frozen reference Smali is not present')
    def test_anchors_are_unique_in_frozen_reference_smali(self):
        text = SMALI.read_text()
        for name, (owner, old, new) in runner.MUTANTS.items():
            self.assertEqual(owner, runner.OWNER, name)
            self.assertEqual(text.count(old), 1, name)
            self.assertNotEqual(old, new, name)


class ReportAndBindingTests(unittest.TestCase):
    def test_initial_report_has_required_fields_and_safety_flags(self):
        report = runner.initial_report('ref-sha', 'cand-sha', 'apk-sha')
        self.assertTrue(set(runner.REPORT_FIELDS) <= set(report))
        self.assertEqual(report['status'], 'FAIL')
        for key in ('deviceTestsExecuted', 'networkExecuted', 'pluginExecuted',
                    'androidArtExecuted'):
            self.assertIs(report[key], False)
        for key in ('failures', 'cases', 'negativeControls', 'commands'):
            self.assertEqual(report[key], [])
        self.assertEqual(report['referenceDexSha256'], 'ref-sha')
        self.assertEqual(report['candidateDexSha256'], 'cand-sha')
        self.assertEqual(report['dependencyApkSha256'], 'apk-sha')

    def test_source_hashes_cover_runner_harness_doubles_and_frame_fix(self):
        hashes = runner.source_hashes()
        for name in (
            'host/tests/core_playabledetail_check.py',
            'host/tests/core_playabledetail_jvm/PlayableDetailHarness.java',
            'tools/test_core_playabledetail_check.py',
            'host/tests/core_search_check.py',
            'host/tests/core_search_jvm/SearchHarness.java',
            'host/tests/jvm/FrameFix.java',
        ):
            self.assertIn(name, hashes)
            self.assertEqual(len(hashes[name]), 64)
        self.assertTrue(all(len(digest) == 64 for digest in hashes.values()))

    def test_candidate_dex_or_jar_change_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-playable-unit-', dir='/tmp') as tmp:
            root = Path(tmp)
            candidate_dex = write_fake(root / 'candidate.dex', b'dex-one')
            locked = runner.sha(candidate_dex)
            self.assertEqual(runner.check_file_identity(
                'candidate core DEX', candidate_dex, locked), locked)
            write_fake(candidate_dex, b'dex-two')
            with self.assertRaisesRegex(ValueError, 'candidate core DEX changed'):
                runner.check_file_identity('candidate core DEX', candidate_dex, locked)
            with self.assertRaisesRegex(ValueError, 'missing'):
                runner.check_file_identity(
                    'candidate core DEX', root / 'missing.dex', locked)

            reference_jar = write_fake(root / 'reference.jar', b'ref-jar')
            candidate_jar = write_fake(root / 'candidate.jar', b'candidate-jar')
            core = dict(jar=candidate_jar, dexSha256=locked)
            self.assertTrue(runner.validate_replay_binding(
                'candidate', core, locked, candidate_jar))
            with self.assertRaisesRegex(ValueError, 'different JAR'):
                runner.validate_replay_binding(
                    'candidate', dict(core, jar=reference_jar), locked, candidate_jar)
            with self.assertRaisesRegex(ValueError, 'bound to another DEX'):
                runner.validate_replay_binding(
                    'candidate', core, 'other-dex', candidate_jar)
            missing_jar = root / 'missing.jar'
            with self.assertRaisesRegex(ValueError, 'missing'):
                runner.validate_replay_binding(
                    'candidate', dict(core, jar=missing_jar), locked, missing_jar)

    def test_origins_must_match_source_support_and_issued_gson(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-playable-unit-', dir='/tmp') as tmp:
            root = Path(tmp)
            source = write_fake(root / 'source.jar', b'source')
            support = write_fake(root / 'support.jar', b'support')
            library = write_fake(root / 'library.jar', b'library')
            report = origins_report(source, support, library)
            self.assertTrue(runner.validate_origins(report, source, support, library))

            wrong_source = dict(report, origins=dict(
                report['origins'], **{runner.SOURCE_CLASS: str(support)}))
            with self.assertRaisesRegex(ValueError, 'SourceViewModel origin differs'):
                runner.validate_origins(wrong_source, source, support, library)

            support_name = runner.SUPPORT_CLASSES[0]
            wrong_support = dict(report, origins=dict(
                report['origins'], **{support_name: str(source)}))
            with self.assertRaisesRegex(ValueError, 'Support origin differs'):
                runner.validate_origins(wrong_support, source, support, library)

            wrong_gson = dict(report, origins=dict(
                report['origins'], **{runner.GSON_CLASS: str(source)}))
            with self.assertRaisesRegex(ValueError, 'Gson origin differs'):
                runner.validate_origins(wrong_gson, source, support, library)

            missing_class = dict(report, origins=dict(report['origins']))
            missing_class['origins'].pop(runner.GSON_CLASS)
            with self.assertRaisesRegex(ValueError, 'origin set differs'):
                runner.validate_origins(missing_class, source, support, library)

            wrong_expected = dict(report, expectedJar=str(root / 'other.jar'))
            with self.assertRaisesRegex(ValueError, 'expected source JAR differs'):
                runner.validate_origins(wrong_expected, source, support, library)

            unverified = dict(report, targetOriginsVerified=False)
            with self.assertRaisesRegex(ValueError, 'did not verify target origins'):
                runner.validate_origins(unverified, source, support, library)

            gson_unverified = dict(report, gsonOriginVerified=False)
            with self.assertRaisesRegex(ValueError, 'did not verify issued Gson origin'):
                runner.validate_origins(gson_unverified, source, support, library)

            # A negative control's SourceViewModel comes from the mutant JAR
            # while support beans stay on the reference JAR.
            mutant = write_fake(root / 'mutant.jar', b'mutant')
            mutant_report = dict(
                report, expectedJar=str(mutant),
                origins=dict(report['origins'], **{runner.SOURCE_CLASS: str(mutant)}))
            self.assertTrue(runner.validate_origins(
                mutant_report, mutant, support, library))

    def test_replay_binding_records_executed_jar_digest_and_requires_origins(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-playable-unit-', dir='/tmp') as tmp:
            jar = write_fake(Path(tmp) / 'actual.jar', b'frame-fixed')
            binding = runner.replay_binding('dex-sha', jar, True)
            self.assertEqual(binding, dict(
                dexSha256='dex-sha', jarSha256=runner.sha(jar),
                targetOriginsVerified=True))
            with self.assertRaisesRegex(ValueError, 'not verified'):
                runner.replay_binding('dex-sha', jar, None)

    def test_replay_jars_keep_sides_separate_and_support_only_negatives(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-playable-unit-', dir='/tmp') as tmp:
            root = Path(tmp)
            libraries = dict(jar=root / 'libs.jar')
            reference = dict(jar=root / 'reference.jar')
            candidate = dict(jar=root / 'candidate.jar')
            mutant = dict(jar=root / 'mutant.jar')
            self.assertEqual(runner.replay_jars(reference, libraries),
                             [root / 'reference.jar', root / 'libs.jar'])
            self.assertEqual(runner.replay_jars(candidate, libraries),
                             [root / 'candidate.jar', root / 'libs.jar'])
            self.assertNotIn(root / 'reference.jar',
                             runner.replay_jars(candidate, libraries))
            self.assertEqual(runner.replay_jars(mutant, libraries, support=reference),
                             [root / 'mutant.jar', root / 'reference.jar',
                              root / 'libs.jar'])

    def test_validate_locations_rejects_stale_outputs_and_overlap(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-playable-unit-', dir='/tmp') as tmp:
            root = Path(tmp)
            reference = write_fake(root / 'reference.dex', b'ref')
            candidate = write_fake(root / 'candidate.dex', b'cand')
            work = root / 'work'
            report = root / 'report.json'
            self.assertTrue(runner.validate_locations(
                reference, candidate, work, report))
            work.mkdir()
            with self.assertRaisesRegex(ValueError, 'Work directory must be new'):
                runner.validate_locations(reference, candidate, work, report)
            work.rmdir()
            report.write_text('{}')
            with self.assertRaisesRegex(ValueError, 'Report must be new'):
                runner.validate_locations(reference, candidate, work, report)
            report.unlink()
            with self.assertRaisesRegex(ValueError, 'disjoint'):
                runner.validate_locations(reference, candidate, root / 'same',
                                          root / 'same')
        with tempfile.TemporaryDirectory(prefix='rev-kore-playable-unit-', dir='/tmp') as tmp:
            root = Path(tmp)
            reference = write_fake(root / 'reference.dex', b'ref')
            candidate = write_fake(root / 'candidate.dex', b'cand')
            with self.assertRaisesRegex(ValueError, 'In-tree intermediates'):
                runner.validate_locations(
                    reference, candidate,
                    Path(__file__).resolve().parents[1] / 'host' / 'not-build-work',
                    root / 'report.json')


if __name__ == '__main__':
    unittest.main()
