#!/usr/bin/env python3
"""Independent dual-DEX JVM replay of SourceViewModel.hasPlayableDetail(AbsXml).

The frozen reference Core DEX and the candidate Core DEX are each fully
disassembled, converted with dex2jar and frame-fixed into separate JARs.
SourceViewModel and the AbsXml/Movie bean graph execute from each side's own
JAR; Android/LiveData types are test doubles from core_search_jvm and the
issued Gson/XStream libraries are extracted from the pinned host APK
classes2.dex.  Expected results are computed independently in Python from the
frozen Smali contract, never by executing the reference DEX.  Optional
negative controls mutate only the disassembled reference SourceViewModel and
never modify either input DEX.  No Android, device, network or plugin code is
executed.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_search_check as search  # noqa: E402
import core_sourcebean_check as sourcebean  # noqa: E402

require, sha = search.require, search.sha

OWNER = 'com/github/tvbox/osc/viewmodel/SourceViewModel'
SUPPORT_OWNERS = (
    'com/github/tvbox/osc/bean/AbsXml',
    'com/github/tvbox/osc/bean/Movie',
    'com/github/tvbox/osc/bean/Movie$Video',
    'com/github/tvbox/osc/bean/Movie$Video$UrlBean',
    'com/github/tvbox/osc/bean/Movie$Video$UrlBean$UrlInfo',
    'com/github/tvbox/osc/bean/Movie$Video$UrlBean$UrlInfo$InfoBean',
)
SELECTED = (OWNER,) + SUPPORT_OWNERS
TARGET_CLASSES = tuple(owner.replace('/', '.') for owner in SELECTED)
SOURCE_CLASS = TARGET_CLASSES[0]
SUPPORT_CLASSES = TARGET_CLASSES[1:]
GSON_CLASS = 'com.google.gson.Gson'
REFERENCE_SHA = '43dadb8c514dcb970621c79e0ccf853729323a32d955de40979e7faa35515b75'
HARNESS_DIRS = (HERE / 'core_search_jvm', HERE / 'core_playabledetail_jvm')
VALID_URL = 'https://fixture.invalid/play.m3u8'

REPORT_FIELDS = (
    'status', 'failures', 'referenceDexSha256', 'candidateDexSha256',
    'dependencyApkSha256', 'caseCount', 'assertionCount', 'cases',
    'negativeControls', 'replays', 'fixtureSha256', 'sourceHashes', 'commands',
    'deviceTestsExecuted', 'networkExecuted', 'pluginExecuted',
    'androidArtExecuted',
)

# Each control changes exactly one unique fragment of the frozen
# SourceViewModel Smali method.  At least four real bytecode mutations are
# kept; all are assembled and converted separately from the reference tree.
MUTANTS = {
    'playable-default-true': (
        OWNER,
        '.method public final hasPlayableDetail(Lcom/github/tvbox/osc/bean/AbsXml;)Z\n'
        '    .registers 4\n\n    const/4 p0, 0x0',
        '.method public final hasPlayableDetail(Lcom/github/tvbox/osc/bean/AbsXml;)Z\n'
        '    .registers 4\n\n    const/4 p0, 0x1',
    ),
    'playable-empty-url-inverted': (
        OWNER,
        '    invoke-static {v1}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z\n\n'
        '    move-result v1\n\n    if-nez v1, :cond_42',
        '    invoke-static {v1}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z\n\n'
        '    move-result v1\n\n    if-eqz v1, :cond_42',
    ),
    'playable-null-bean-skip-inverted': (
        OWNER,
        '    check-cast v1, Lcom/github/tvbox/osc/bean/Movie$Video$UrlBean$UrlInfo$InfoBean;\n\n'
        '    if-eqz v1, :cond_42',
        '    check-cast v1, Lcom/github/tvbox/osc/bean/Movie$Video$UrlBean$UrlInfo$InfoBean;\n\n'
        '    if-nez v1, :cond_42',
    ),
    'playable-null-info-skip-inverted': (
        OWNER,
        '    check-cast v0, Lcom/github/tvbox/osc/bean/Movie$Video$UrlBean$UrlInfo;\n\n'
        '    if-eqz v0, :cond_2b',
        '    check-cast v0, Lcom/github/tvbox/osc/bean/Movie$Video$UrlBean$UrlInfo;\n\n'
        '    if-nez v0, :cond_2b',
    ),
    'playable-urlbean-null-skip-inverted': (
        OWNER,
        '    iget-object p1, p1, Lcom/github/tvbox/osc/bean/Movie$Video;->urlBean:'
        'Lcom/github/tvbox/osc/bean/Movie$Video$UrlBean;\n\n    if-eqz p1, :cond_59',
        '    iget-object p1, p1, Lcom/github/tvbox/osc/bean/Movie$Video;->urlBean:'
        'Lcom/github/tvbox/osc/bean/Movie$Video$UrlBean;\n\n    if-nez p1, :cond_59',
    ),
    'playable-first-video-index-second': (
        OWNER,
        '    iget-object p1, p1, Lcom/github/tvbox/osc/bean/Movie;->videoList:Ljava/util/List;\n\n'
        '    invoke-interface {p1, p0}, Ljava/util/List;->get(I)Ljava/lang/Object;',
        '    iget-object p1, p1, Lcom/github/tvbox/osc/bean/Movie;->videoList:Ljava/util/List;\n\n'
        '    const/4 v1, 0x1\n\n'
        '    invoke-interface {p1, v1}, Ljava/util/List;->get(I)Ljava/lang/Object;',
    ),
    'playable-valid-url-stays-false': (
        OWNER,
        '    .line 1098\n'
        '    iget-object v1, v1, Lcom/github/tvbox/osc/bean/Movie$Video$UrlBean$UrlInfo$InfoBean;'
        '->url:Ljava/lang/String;\n\n'
        '    invoke-static {v1}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z\n\n'
        '    move-result v1\n\n    if-nez v1, :cond_42\n\n    const/4 p0, 0x1',
        '    .line 1098\n'
        '    iget-object v1, v1, Lcom/github/tvbox/osc/bean/Movie$Video$UrlBean$UrlInfo$InfoBean;'
        '->url:Ljava/lang/String;\n\n'
        '    invoke-static {v1}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z\n\n'
        '    move-result v1\n\n    if-nez v1, :cond_42\n\n    const/4 p0, 0x0',
    ),
    'playable-empty-video-list-inverted': (
        OWNER,
        '    invoke-interface {v0}, Ljava/util/List;->isEmpty()Z\n\n'
        '    move-result v0\n\n    if-eqz v0, :cond_12\n\n    goto :goto_59',
        '    invoke-interface {v0}, Ljava/util/List;->isEmpty()Z\n\n'
        '    move-result v0\n\n    if-nez v0, :cond_12\n\n    goto :goto_59',
    ),
}

SOURCE_FILES = (
    'host/tests/core_playabledetail_check.py',
    'host/tests/core_playabledetail_jvm/PlayableDetailHarness.java',
    'tools/test_core_playabledetail_check.py',
    'host/tests/core_search_check.py',
    'host/tests/core_sourcebean_check.py',
    'host/tests/compatibility_check.py',
    'host/tests/core_collect_check.py',
    'host/tests/core_collect_sqlite.py',
    'host/tests/core_collect_adapters.py',
    'host/tests/jvm/FrameFix.java',
)


def source_hashes():
    """SHA-256 of the runner, harness, test doubles and FrameFix sources."""
    paths = [ROOT / name for name in SOURCE_FILES]
    for directory in HARNESS_DIRS:
        paths.extend(sorted(directory.rglob('*.java')))
    result = {}
    for path in paths:
        require(path.is_file(), 'Missing source for hashing: ' + str(path))
        result[path.relative_to(ROOT).as_posix()] = sha(path)
    return dict(sorted(result.items()))


def initial_report(reference_sha=None, candidate_sha=None, apk_sha=None):
    report = dict(
        status='FAIL', failures=[], referenceDexSha256=reference_sha,
        candidateDexSha256=candidate_sha, dependencyApkSha256=apk_sha,
        caseCount=0, assertionCount=0, cases=[], negativeControls=[],
        replays={}, fixtureSha256=None, sourceHashes={}, commands=[],
        deviceTestsExecuted=False, networkExecuted=False,
        pluginExecuted=False, androidArtExecuted=False,
    )
    return report


def bean(url):
    return {'url': url}


def info(bean_list):
    return {'beanList': bean_list}


def url_bean(info_list):
    return {'infoList': info_list}


def video(url_bean_spec):
    return {'urlBean': url_bean_spec}


def movie(video_list):
    return {'movie': {'videoList': video_list}}


def build_cases():
    """Independent fixtures covering every null/empty/whitespace boundary."""
    cases = []

    def add(name, abs_xml):
        cases.append({'name': name, 'absXml': abs_xml})

    def valid_video():
        return video(url_bean([info([bean(VALID_URL)])]))

    def invalid_video():
        return video(url_bean([info([bean('')])]))

    add('absxml-null', None)
    add('movie-null', {'movie': None})
    add('video-list-null', {'movie': {'videoList': None}})
    add('video-list-empty', movie([]))
    add('first-video-null', movie([None]))
    add('first-video-null-second-valid', movie([None, valid_video()]))
    add('urlbean-null', movie([video(None)]))
    add('urlbean-null-second-valid', movie([video(None), valid_video()]))
    add('info-list-null', movie([video(url_bean(None))]))
    add('info-list-empty', movie([video(url_bean([]))]))
    add('url-info-null-only', movie([video(url_bean([None]))]))
    add('url-info-null-then-valid',
        movie([video(url_bean([None, info([bean(VALID_URL)])]))]))
    add('bean-list-null', movie([video(url_bean([info(None)]))]))
    add('bean-list-empty', movie([video(url_bean([info([])]))]))
    add('info-bean-null-only', movie([video(url_bean([info([None])]))]))
    add('info-bean-null-then-valid',
        movie([video(url_bean([info([None, bean(VALID_URL)])]))]))
    add('url-null', movie([video(url_bean([info([bean(None)])]))]))
    add('url-empty', movie([video(url_bean([info([bean('')])]))]))
    add('url-space-only', movie([video(url_bean([info([bean('   ')])]))]))
    add('url-tab-only', movie([video(url_bean([info([bean('\t')])]))]))
    add('url-space-tab-mixed', movie([video(url_bean([info([bean(' \t ')])]))]))
    add('url-single-valid', movie([video(url_bean([info([bean(VALID_URL)])]))]))
    add('url-valid-padded',
        movie([video(url_bean([info([bean('  ' + VALID_URL + '  ')])]))]))
    add('valid-later-in-bean-list',
        movie([video(url_bean([info([bean(''), None, bean(VALID_URL)])]))]))
    add('valid-later-in-second-info',
        movie([video(url_bean([
            info([bean('')]),
            info([bean(None), bean(VALID_URL)]),
        ]))]))
    add('first-video-unplayable-second-playable',
        movie([invalid_video(), valid_video()]))
    add('first-video-playable-second-unplayable',
        movie([valid_video(), invalid_video()]))
    add('first-video-valid-second-unplayable-null',
        movie([valid_video(), invalid_video(), video(None)]))
    add('mixed-null-invalid-valid',
        movie([video(url_bean([
            None,
            info([None, bean(None), bean('')]),
            None,
            info([bean(' '), bean(VALID_URL)]),
        ]))]))
    add('all-invalid-nested',
        movie([video(url_bean([
            None, info([]), info([None]), info([bean(''), bean(None)]),
        ]))]))
    add('multiple-videos-first-invalid',
        movie([invalid_video(), valid_video(), valid_video()]))
    add('exception-video-list-empty-false',
        {'movie': {'videoList': {'hostile': 'empty-false-get-oob'}}})
    add('exception-info-list-null-iterator',
        movie([video(url_bean({'hostile': 'null-iterator'}))]))
    require(len({case['name'] for case in cases}) == len(cases),
            'Duplicate hasPlayableDetail fixture name')
    return cases


def _dump_list(items, dump_item):
    if items is None:
        return None
    if isinstance(items, dict):
        return {'hostile': items['hostile']}
    return [None if item is None else dump_item(item) for item in items]


def _dump_bean(spec):
    return {'url': spec.get('url')}


def _dump_info(spec):
    return {'beanList': _dump_list(spec.get('beanList'), _dump_bean)}


def _dump_url_bean(spec):
    return {'infoList': _dump_list(spec.get('infoList'), _dump_info)}


def _dump_video(spec):
    return {'urlBean': None if spec.get('urlBean') is None
            else _dump_url_bean(spec['urlBean'])}


def dump_absxml(spec):
    if spec is None:
        return None
    movie_spec = spec.get('movie')
    if movie_spec is None:
        return {'movie': None}
    return {'movie': {'videoList': _dump_list(movie_spec.get('videoList'), _dump_video)}}


def evaluate(spec):
    """Independent model of the frozen method: (returned, exceptionClass)."""
    if spec is None:
        return False, None
    movie_spec = spec.get('movie')
    if movie_spec is None:
        return False, None
    video_list = movie_spec.get('videoList')
    if video_list is None:
        return False, None
    if isinstance(video_list, dict):
        require(video_list.get('hostile') == 'empty-false-get-oob',
                'Unsupported hostile video list in fixture')
        # isEmpty() lies false, so List.get(0) is invoked and throws.
        return None, 'java.lang.IndexOutOfBoundsException'
    if len(video_list) == 0:
        return False, None
    first = video_list[0]
    if first is None:
        return False, None
    url_bean_spec = first.get('urlBean')
    if url_bean_spec is None:
        return False, None
    info_list = url_bean_spec.get('infoList')
    if info_list is None:
        return False, None
    if isinstance(info_list, dict):
        require(info_list.get('hostile') == 'null-iterator',
                'Unsupported hostile info list in fixture')
        # List.iterator() returns null, then Iterator.hasNext() throws.
        return None, 'java.lang.NullPointerException'
    for info_spec in info_list:
        if info_spec is None:
            continue
        bean_list = info_spec.get('beanList')
        if bean_list is None:
            continue
        require(not isinstance(bean_list, dict),
                'Unsupported hostile bean list in fixture')
        for bean_spec in bean_list:
            if bean_spec is None:
                continue
            url = bean_spec.get('url')
            # TextUtils.isEmpty is true only for null or zero-length strings.
            if url is not None and len(url) > 0:
                return True, None
    return False, None


def expected(case):
    before = dump_absxml(case.get('absXml'))
    returned, exception = evaluate(case.get('absXml'))
    return dict(returned=returned, exception=exception, inputUnchanged=True,
                inputBefore=before, inputAfter=before)


OBSERVATION_FIELDS = ('returned', 'exception', 'inputUnchanged', 'inputBefore', 'inputAfter')


def normalise(observation):
    require(isinstance(observation, dict), 'Observation must be an object')
    view = {'name': observation.get('name')}
    for key in OBSERVATION_FIELDS:
        view[key] = observation.get(key)
    if 'buildError' in observation:
        view['buildError'] = observation['buildError']
    return view


def check_results(cases, reference, candidate):
    require(isinstance(reference, list) and isinstance(candidate, list),
            'JVM results must be case lists')
    require(len(reference) == len(cases), 'Reference result count differs from case count')
    require(len(candidate) == len(cases), 'Candidate result count differs from case count')
    for index, case in enumerate(cases):
        require(isinstance(reference[index], dict) and isinstance(candidate[index], dict)
                and reference[index].get('name') == case['name']
                and candidate[index].get('name') == case['name'],
                'JVM case order differs at index ' + str(index))


def compare(cases, reference, candidate):
    check_results(cases, reference, candidate)
    failures, assertions = [], 0
    for case, ref, cand in zip(cases, reference, candidate):
        exp = expected(case)
        ref_view, cand_view = normalise(ref), normalise(cand)
        for key, value in exp.items():
            assertions += 1
            if ref_view.get(key) != value:
                failures.append(dict(case=case['name'], kind='reference-expectation',
                                     field=key, expected=value, actual=ref_view.get(key)))
        assertions += 1
        if ref_view != cand_view:
            failures.append(dict(case=case['name'], kind='differential',
                                 reference=ref_view, candidate=cand_view))
    return failures, assertions


def case_rows(cases, reference, candidate):
    check_results(cases, reference, candidate)
    return [dict(name=case['name'], expected=expected(case),
                 observed=normalise(reference[index]),
                 candidateObserved=normalise(candidate[index]))
            for index, case in enumerate(cases)]


def validate_origins(origins, expected_source, expected_support, expected_library):
    require(isinstance(origins, dict) and origins.get('targetOriginsVerified') is True,
            'PlayableDetailHarness did not verify target origins')
    require(origins.get('gsonOriginVerified') is True,
            'PlayableDetailHarness did not verify issued Gson origin')
    actual = origins.get('origins')
    expected_keys = set(TARGET_CLASSES) | {GSON_CLASS}
    require(isinstance(actual, dict) and set(actual) == expected_keys,
            'PlayableDetailHarness origin set differs')
    expected_source = Path(expected_source).resolve()
    expected_support = Path(expected_support).resolve()
    expected_library = Path(expected_library).resolve()
    require(Path(origins.get('expectedJar', '')).resolve() == expected_source,
            'PlayableDetailHarness expected source JAR differs')
    require(Path(origins.get('expectedSupportJar', '')).resolve() == expected_support,
            'PlayableDetailHarness expected support JAR differs')
    require(Path(origins.get('expectedLibraryJar', '')).resolve() == expected_library,
            'PlayableDetailHarness expected library JAR differs')
    require(Path(actual[SOURCE_CLASS]).resolve() == expected_source,
            'SourceViewModel origin differs: ' + str(actual[SOURCE_CLASS]))
    for name in SUPPORT_CLASSES:
        require(Path(actual[name]).resolve() == expected_support,
                'Support origin differs for ' + name + ': ' + str(actual[name]))
    require(Path(actual[GSON_CLASS]).resolve() == expected_library,
            'Gson origin differs: ' + str(actual[GSON_CLASS]))
    return True


def replay_jars(core, libraries, support=None):
    jars = [Path(core['jar'])]
    if support is not None:
        jars.append(Path(support['jar']))
    jars.append(Path(libraries['jar']))
    return jars


def validate_replay_binding(side, core, dex_sha, expected_jar):
    require(core.get('dexSha256') == dex_sha,
            side + ' core conversion is bound to another DEX')
    expected = Path(expected_jar).resolve()
    require(Path(core['jar']).resolve() == expected,
            side + ' replay uses a different JAR than its converted DEX')
    require(Path(core['jar']).is_file(), side + ' converted JAR is missing: ' + str(core['jar']))
    return True


def replay_binding(dex_sha, jar, origins_verified):
    require(origins_verified is True, 'Target origins were not verified')
    require(Path(jar).is_file(), 'Converted JAR is missing: ' + str(jar))
    return dict(dexSha256=dex_sha, jarSha256=sha(jar), targetOriginsVerified=True)


def check_file_identity(label, path, expected_sha):
    path = Path(path)
    require(path.is_file(), label + ' is missing: ' + str(path))
    actual = sha(path)
    require(actual == expected_sha, label + ' changed from its locked SHA-256')
    return actual


def mutate(tree, kind):
    require(kind in MUTANTS, 'Unknown mutation: ' + str(kind))
    owner, old, new = MUTANTS[kind]
    require(owner in tree, 'Mutation owner missing: ' + owner)
    text = tree[owner]
    require(text.count(old) == 1, 'Mutation anchor is not unique: ' + kind)
    changed = dict(tree)
    changed[owner] = text.replace(old, new, 1)
    return changed


def compile_harness(runner, work, classpath, json_jar):
    classes = work / 'harness-classes'
    if classes.exists():
        shutil.rmtree(classes)
    classes.mkdir(parents=True)
    sources = sorted(str(path) for directory in HARNESS_DIRS
                     for path in directory.rglob('*.java'))
    require(sources, 'No harness or test-double sources found')
    runner.javac(['-cp', os.pathsep.join((classpath, str(json_jar))),
                  '-d', str(classes)] + sources, 'javac-harness')
    for owner in SELECTED:
        require(not (classes / (owner + '.class')).exists(),
                'Target shadow in harness classes: ' + owner)
    require(not (classes / 'com/google/gson/Gson.class').exists(),
            'Gson shadow in harness classes')
    return classes


def run_replay(runner, harness_classes, jars, cases, out, label, json_jar,
               source_jar, support_jar, library_jar):
    out.mkdir(parents=True, exist_ok=False)
    fixture = out / 'fixtures.json'
    result = out / 'observations.json'
    origins = out / 'origins.json'
    fixture.write_text(json.dumps(cases, ensure_ascii=False, separators=(',', ':')) + '\n')
    classpath = os.pathsep.join(
        [str(harness_classes)] + [str(jar) for jar in jars] + [str(json_jar)])
    runner.run([runner.tools['java'], '-ea', '-Xmx512m', '-cp', classpath,
                'PlayableDetailHarness', str(fixture), str(result), str(source_jar),
                str(support_jar), str(library_jar), str(origins)], label + '-jvm')
    require(result.is_file() and origins.is_file(),
            'PlayableDetailHarness output missing: ' + label)
    observations = json.loads(result.read_text())
    require(isinstance(observations, list), 'PlayableDetailHarness result is not a case list')
    origin_report = json.loads(origins.read_text())
    validate_origins(origin_report, source_jar, support_jar, library_jar)
    return observations, fixture, result, origin_report


def build_mutant(runner, reference_tree, kind, directory):
    tree = {OWNER: reference_tree[OWNER]}
    mutated = mutate(tree, kind)
    directory.mkdir(parents=True, exist_ok=False)
    smali_dir = directory / 'smali'
    source = smali_dir / (OWNER + '.smali')
    source.parent.mkdir(parents=True)
    source.write_text(mutated[OWNER])
    mutant_dex = directory / 'mutant.dex'
    runner.run([runner.tools['smali'], 'assemble', str(smali_dir), '-o', str(mutant_dex), '-j', '1'],
               'mutant-smali-' + kind)
    converted = directory / 'converted.jar'
    runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', str(converted),
                str(mutant_dex)], 'mutant-dex2jar-' + kind)
    require(not list(directory.glob('*error*.zip')), 'dex2jar error archive: ' + kind)
    mutant_jar = runner.run_frame(converted, directory / 'actual.jar')
    require(OWNER in sourcebean.jar_classes(mutant_jar),
            'Mutant JAR is missing SourceViewModel: ' + kind)
    require(not (set(SUPPORT_OWNERS) & sourcebean.jar_classes(mutant_jar)),
            'Mutant JAR unexpectedly defines support classes: ' + kind)
    return mutant_dex, mutant_jar


def validate_locations(reference_dex, candidate_dex, work, report_path):
    require(reference_dex.is_file() and candidate_dex.is_file(),
            'Both core DEX inputs must exist')
    require(not work.exists(), 'Work directory must be new: ' + str(work))
    require(not report_path.exists(), 'Report must be new: ' + str(report_path))
    require(work != report_path and work not in report_path.parents
            and report_path not in work.parents,
            'Work and report must be disjoint')
    for path in (reference_dex, candidate_dex):
        require(path != work and path != report_path
                and path not in work.parents and path not in report_path.parents,
                'Outputs must not overlap core inputs: ' + str(path))
    require(ROOT not in work.parents or (ROOT / 'build').resolve() in work.parents,
            'In-tree intermediates belong in build/')
    return True


def load_settings(config=None):
    spec = importlib.util.spec_from_file_location('playabledetail_build', ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    return build.load_settings(config)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-core', required=True, type=Path)
    parser.add_argument('--candidate-core', type=Path)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--negatives', action='store_true')
    parser.add_argument('--expected-reference-sha256',
                        help='Expected reference core SHA-256; overrides the frozen S1-13 constant for phase-2 replay')
    args = parser.parse_args(argv)
    reference_dex = args.reference_core.resolve()
    candidate_dex = (args.candidate_core or args.reference_core).resolve()
    work = args.work.resolve()
    report_path = args.report.resolve()

    validate_locations(reference_dex, candidate_dex, work, report_path)
    initial_sources = source_hashes()
    report = initial_report()
    report['sourceHashes'] = initial_sources
    report['boundaries'] = [
        'Every side is fully disassembled, reassembled, dex2jar-converted and frame-fixed from its own Core DEX; no handwritten target class is substituted.',
        'SourceViewModel, AbsXml, Movie and its nested beans report that side JAR as CodeSource; issued Gson reports the library JAR extracted from the pinned APK classes2.dex.',
        'Android/LiveData and Handler types are test doubles from host/tests/core_search_jvm; JDK java.* classes are standard.',
        'Expected values are computed independently in Python from the frozen Smali contract, never by executing the reference DEX.',
        'Negative controls mutate only the disassembled frozen reference SourceViewModel; the candidate DEX and reference DEX are hashed before and after and must stay unchanged.',
        'No Android ART, device, network, plugin provider or real app UI is executed.',
    ]
    runner = None
    exit_code = 1
    try:
        settings = load_settings(args.config)
        apk = Path(settings['inputs']['host']).resolve()
        require(apk.is_file(), 'Dependency APK missing: ' + str(apk))
        reference_sha = sha(reference_dex)
        candidate_sha = sha(candidate_dex)
        apk_sha = sha(apk)
        report.update(referenceDexSha256=reference_sha,
                      candidateDexSha256=candidate_sha,
                      dependencyApkSha256=apk_sha)
        require(reference_sha == (args.expected_reference_sha256 or REFERENCE_SHA),
                'Reference core DEX is not the frozen hasPlayableDetail baseline')

        work.mkdir(parents=True)
        (work / 'logs').mkdir()
        (work / 'tmp').mkdir()
        runner = search.Runner(settings, work)
        frame_classes = work / 'frame-classes'
        frame_classes.mkdir()
        asm = Path(settings['dex2jarLibraries']).resolve() / 'asm-9.5.jar'
        runner.javac(['-cp', str(asm), '-d', str(frame_classes),
                      str(HERE / 'jvm/FrameFix.java')], 'javac-frame-fix')
        runner.frame_cp = os.pathsep.join(map(str, (frame_classes, asm)))

        reference_core = search.convert_dex(runner, reference_dex,
                                            work / 'reference-core', 'reference')
        candidate_core = search.convert_dex(runner, candidate_dex,
                                            work / 'candidate-core', 'candidate')
        reference_jar = work / 'reference-core' / 'actual.jar'
        candidate_jar = work / 'candidate-core' / 'actual.jar'
        validate_replay_binding('reference', reference_core, reference_sha, reference_jar)
        validate_replay_binding('candidate', candidate_core, candidate_sha, candidate_jar)
        require(reference_jar.resolve() != candidate_jar.resolve(),
                'Reference and candidate cannot replay the same JAR')

        provided = set(reference_core['tree']) | set(candidate_core['tree'])
        libraries = search.extract_libraries(runner, apk, work / 'libraries', provided)
        library_jar = Path(libraries['jar']).resolve()
        library_jar_sha = sha(library_jar)
        require('com/google/gson/Gson' in libraries['owners'],
                'Issued Gson classes missing from extracted libraries')
        require('com/google/gson/Gson' in sourcebean.jar_classes(library_jar),
                'Issued Gson class missing from library JAR')
        require(not (set(SELECTED) & sourcebean.jar_classes(library_jar)),
                'Target class shadow in library JAR')
        report['libraryJarSha256'] = library_jar_sha
        report['libraryClassCount'] = libraries['classCount']
        report['gsonClassCount'] = sum(
            1 for owner in libraries['owners'] if owner.startswith('com/google/gson/'))

        json_jar = Path(settings['libraries']['json']).resolve()
        classpath = os.pathsep.join(map(str, (library_jar, reference_jar)))
        classes = compile_harness(runner, work, classpath, json_jar)

        reference_jar_sha = sha(reference_jar)
        candidate_jar_sha = sha(candidate_jar)
        cases = build_cases()
        report['caseCount'] = len(cases)

        reference_obs, reference_fixture, _, reference_origins = run_replay(
            runner, classes, replay_jars(reference_core, libraries), cases,
            work / 'reference', 'reference', json_jar,
            source_jar=reference_jar, support_jar=reference_jar,
            library_jar=library_jar)
        candidate_obs, candidate_fixture, _, candidate_origins = run_replay(
            runner, classes, replay_jars(candidate_core, libraries), cases,
            work / 'candidate', 'candidate', json_jar,
            source_jar=candidate_jar, support_jar=candidate_jar,
            library_jar=library_jar)
        require(sha(reference_fixture) == sha(candidate_fixture),
                'Reference and candidate fixture bytes differ')

        failures, assertions = compare(cases, reference_obs, candidate_obs)
        report['assertionCount'] = assertions
        report['fixtureSha256'] = sha(reference_fixture)
        report['cases'] = case_rows(cases, reference_obs, candidate_obs)
        report['replays'] = dict(
            reference=dict(
                replay_binding(reference_sha, reference_jar, True),
                origins=reference_origins['origins'],
                expectedJar=reference_origins['expectedJar'],
                gsonOriginVerified=True),
            candidate=dict(
                replay_binding(candidate_sha, candidate_jar, True),
                origins=candidate_origins['origins'],
                expectedJar=candidate_origins['expectedJar'],
                gsonOriginVerified=True),
        )
        report['coreClassCount'] = dict(reference=reference_core['classCount'],
                                        candidate=candidate_core['classCount'])

        controls = []
        if args.negatives:
            for kind in MUTANTS:
                directory = work / ('mutant-' + kind)
                mutant_dex, mutant_jar = build_mutant(
                    runner, reference_core['tree'], kind, directory)
                mutant_core = dict(jar=mutant_jar, dexSha256=sha(mutant_dex))
                jars = replay_jars(mutant_core, libraries, support=reference_core)
                observed, _, _, mutant_origins = run_replay(
                    runner, classes, jars, cases, directory / 'run',
                    'mutant-' + kind, json_jar, source_jar=mutant_jar,
                    support_jar=reference_jar, library_jar=library_jar)
                diverged = [case['name'] for index, case in enumerate(cases)
                            if normalise(observed[index]) != normalise(reference_obs[index])]
                row = dict(
                    name=kind,
                    detected=bool(diverged),
                    divergedCount=len(diverged),
                    divergedCases=diverged,
                    owner=OWNER,
                    mutantDexSha256=sha(mutant_dex),
                    mutantJarSha256=sha(mutant_jar),
                    targetOriginsVerified=True,
                    origins=mutant_origins['origins'],
                )
                controls.append(row)
                if not row['detected']:
                    failures.append(dict(case=kind, kind='negative-control-survived',
                                         divergedCount=0))
            report['negativeControls'] = controls
            report['negativeControlSummary'] = dict(
                count=len(controls),
                allDetected=all(row['detected'] for row in controls),
                names=[row['name'] for row in controls])

        # Neither side's DEX, converted JARs, library JAR, APK nor runner
        # sources may change during replay or negative controls.
        check_file_identity('reference core DEX', reference_dex, reference_sha)
        check_file_identity('candidate core DEX', candidate_dex, candidate_sha)
        check_file_identity('dependency APK', apk, apk_sha)
        check_file_identity('reference converted JAR', reference_jar, reference_jar_sha)
        check_file_identity('candidate converted JAR', candidate_jar, candidate_jar_sha)
        check_file_identity('library JAR', library_jar, library_jar_sha)
        require(source_hashes() == initial_sources, 'Runner/harness sources changed during replay')
        report['candidateDexUnchanged'] = True
        report['referenceDexUnchanged'] = True
        report['dependencyApkUnchanged'] = True
        report['sourceHashesUnchanged'] = True
        report['failures'] = failures
        report['status'] = 'PASS' if not failures else 'FAIL'
        exit_code = 0 if report['status'] == 'PASS' else 1
    except Exception as error:
        report['error'] = type(error).__name__ + ': ' + str(error)
        report['status'] = 'FAIL'
        exit_code = 1
    finally:
        report['commands'] = runner.commands if runner is not None else []
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({key: report.get(key) for key in
                      ('status', 'caseCount', 'assertionCount', 'fixtureSha256')}
                     | {'negativeControls': len(report.get('negativeControls', [])),
                        'report': str(report_path)}, ensure_ascii=False))
    return exit_code


if __name__ == '__main__':
    sys.exit(main())
