#!/usr/bin/env python3
"""Build the current Own build.13 release through tools/build.py release13.

Host/core/UI are rebuilt from the pinned official inputs and current editable
seams. Every build executes all nine suites on its actual host DEX bytes before
packaging; reports are bound to those bytes and unchanged harness sources.
"""
from __future__ import annotations

import gc
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

import build as driver
import build_host13
import patch_core13
import patch_ui13
import prepare_build13
import package_build13


CACHE = 'Lcom/github/tvbox/osc/cache/'
HISTORY_BASELINE_SHA = patch_core13.S1_HISTORY_BASELINE_SHA
SOURCE_BEAN_BASELINE_SHA = patch_core13.S1_SOURCE_BEAN_BASELINE_SHA
COLLECTION_OWNERS = {CACHE + name + ';' for name in ('VodCollect', 'VodCollectStore')}
SOURCE_BEAN_OWNERS = {'Lcom/github/tvbox/osc/bean/SourceBean;'}
SEARCH_OWNER = 'Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
SEARCH_SMALI_OWNER = patch_core13.SEARCH_OWNER
SEARCH_METHODS = set(patch_core13.SEARCH_METHODS)
PLAYABLEDETAIL_METHODS = set(patch_core13.PLAYABLEDETAIL_METHODS)
SEARCH_VIEW_MODEL_METHODS = SEARCH_METHODS | PLAYABLEDETAIL_METHODS
SEARCH_CALLBACK_OWNERS = {'L' + owner[:-6] + ';' for owner in patch_core13.SEARCH_CALLBACK_METHODS}
SEARCH_OWNERS = {'L' + owner[:-6] + ';' for owner in patch_core13.SEARCH_OWNERS}
SEARCH_OWNER_PATHS = set(patch_core13.SEARCH_OWNERS)
SEARCH_MIGRATED = set(patch_core13.SEARCH_MIGRATED)
SEARCH_CALLBACK_OWNERS_INTERNAL = {owner[:-6] for owner in patch_core13.SEARCH_CALLBACK_METHODS}
SEARCH_CALLBACK_METHODS_INTERNAL = {owner[:-6]: set(targets)
                                    for owner, targets in patch_core13.SEARCH_CALLBACK_METHODS.items()}
SEARCH_MIGRATED_IDENTITIES = {name.split('->', 1)[1] for name in patch_core13.SEARCH_MIGRATED}
# 108 members are declared across the four search owners; the 12 migrated bodies leave 96 intact.
SEARCH_PRESERVED_METHOD_COUNT = 96
SEARCH_CASES, SEARCH_ASSERTIONS = 51, 222
SEARCH_NEGATIVES = {
    'absxml-split-limit', 'dispatch-quick-flag',
    'json-search-channel-branch', 'json-static-token',
    'minify-fallback-value', 'post-empty-search-channel',
    'post-result-fallback-direct', 'search-detail-flag-dropped',
    'search-empty-result-channel', 'search-no-source-guard',
    'search-wd-parameter-renamed', 'success-xml-uses-json',
}
SOURCE_BEAN_INTERNAL = 'com/github/tvbox/osc/bean/SourceBean'
SOURCE_BEAN_NEGATIVES = {
    'sourcebean-null-string-not-safe', 'sourcebean-timeout-no-lower-clamp',
    'sourcebean-timeout-no-upper-clamp', 'sourcebean-timeout-zero-default',
    'sourcebean-push-agent-fallback', 'sourcebean-searchable-nonzero',
}
SOURCE_BEAN_RUNNER_SOURCES = (
    'host/tests/core_sourcebean_check.py',
    'host/tests/core_sourcebean_jvm/SourceBeanHarness.java',
    'host/tests/jvm/FrameFix.java',
    'host/tests/compatibility_check.py',
    'host/tests/core_collect_check.py',
    'tools/build.py',
)
VODINFO = patch_core13.VODINFO_OWNER[:-6]
VODINFO_CLASSES = {VODINFO, patch_core13.PREFIX + 'bean/Movie', *patch_core13.VODINFO_STUB_CLASSES}
VODINFO_COVERAGE = {'extractNumber': 12, 'isReverse': 17, 'reverse': 6, 'setVideo': 13}
VODINFO_CASES, VODINFO_ASSERTIONS = sum(VODINFO_COVERAGE.values()), 869
VODINFO_FIXTURE_SHA = '5be7878698e18e5ff8751df6a52fbf99f3d8fa73b3a6cd028ea3cb30a8b794ec'
VODINFO_NEGATIVES = {
    'vodinfo-extract-number-inverted', 'vodinfo-isreverse-limit-5', 'vodinfo-isreverse-threshold-3',
    'vodinfo-reverse-noop', 'vodinfo-setvideo-year-from-tid', 'vodinfo-setvideo-six-flags-sort',
    'vodinfo-setvideo-empty-info-clears-old',
}
VODINFO_RUNNER_SOURCES = {
    'host/tests/core_vodinfo_check.py', 'host/tests/core_vodinfo_jvm/VodInfoHarness.java',
    'host/tests/core_collect_adapters.py', 'host/tests/core_collect_sqlite.py',
    *(name for name in SOURCE_BEAN_RUNNER_SOURCES if not name.endswith('SourceBeanHarness.java')),
}
PLAYABLEDETAIL_OWNER = 'L' + patch_core13.SEARCH_OWNER[:-6] + ';'
PLAYABLEDETAIL_BASELINE_SHA = patch_core13.S1_PLAYABLEDETAIL_BASELINE_SHA
PLAYABLEDETAIL_CASES, PLAYABLEDETAIL_ASSERTIONS = 33, 198
PLAYABLEDETAIL_NEGATIVES = {
    'playable-default-true', 'playable-empty-url-inverted',
    'playable-empty-video-list-inverted', 'playable-first-video-index-second',
    'playable-null-bean-skip-inverted', 'playable-null-info-skip-inverted',
    'playable-urlbean-null-skip-inverted', 'playable-valid-url-stays-false',
}
PLAYABLEDETAIL_CLASSES = {
    'com.github.tvbox.osc.viewmodel.SourceViewModel',
    'com.github.tvbox.osc.bean.AbsXml', 'com.github.tvbox.osc.bean.Movie',
    'com.github.tvbox.osc.bean.Movie$Video', 'com.github.tvbox.osc.bean.Movie$Video$UrlBean',
    'com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo',
    'com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo$InfoBean',
}
PLAYABLEDETAIL_RUNNER_FILES = (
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
PLAYABLEDETAIL_HARNESS_DIRS = ('host/tests/core_search_jvm', 'host/tests/core_playabledetail_jvm')
APPDATA_BASELINE_SHA = patch_core13.S1_APPDATA_BASELINE_SHA
APPDATA_OWNERS_INTERNAL = {owner[:-6] for owner in patch_core13.APPDATA_OWNERS}
APPDATA_CASES, APPDATA_ASSERTIONS = 12, 77
APPDATA_NEGATIVES = {
    'appdata-db-path-suffix', 'appdata-allow-uninitialized', 'appdata-rebuild-each-get',
    'appdata-skip-migration', 'appdata-backup-ignore-missing', 'appdata-restore-skip-copy',
    'appdata-callback-drops-super',
}
APPDATA_RUNNER_SOURCES = (
    'host/tests/core_appdata_check.py',
    'host/tests/core_appdata_jvm/AppDataHarness.java',
    'host/tests/core_appdata_jvm/fixtures/android/content/Context.java',
    'host/tests/core_appdata_jvm/fixtures/androidx/room/Room.java',
    'host/tests/core_appdata_jvm/fixtures/androidx/room/RoomDatabase.java',
    'host/tests/core_appdata_jvm/fixtures/androidx/room/migration/Migration.java',
    'host/tests/core_appdata_jvm/fixtures/androidx/sqlite/db/SupportSQLiteDatabase.java',
    'host/tests/core_appdata_jvm/fixtures/com/github/tvbox/osc/base/App.java',
    'host/tests/core_appdata_jvm/fixtures/com/github/tvbox/osc/data/FakeAppDataBase.java',
    'host/tests/core_appdata_jvm/fixtures/com/github/tvbox/osc/util/FileUtils.java',
    'host/tests/core_appdata_jvm/fixtures/fixture/FakeDb.java',
    'host/tests/core_appdata_jvm/fixtures/fixture/Trace.java',
    'host/tests/core_appdata_jvm/shapes/com/github/tvbox/osc/cache/CacheDao.java',
    'host/tests/core_appdata_jvm/shapes/com/github/tvbox/osc/cache/VodCollectDao.java',
    'host/tests/core_appdata_jvm/shapes/com/github/tvbox/osc/cache/VodRecordDao.java',
    'host/tests/core_appdata_jvm/shapes/com/github/tvbox/osc/data/AppDataBase.java',
    'host/tests/jvm/FrameFix.java',
    'host/tests/compatibility_check.py',
    'tools/build.py',
)
HISTORYHELPER_BASELINE_SHA = patch_core13.S1_HISTORYHELPER_BASELINE_SHA
HISTORYHELPER_OWNERS_INTERNAL = {patch_core13.HISTORYHELPER_OWNER[:-6]}
HISTORYHELPER_CASES, HISTORYHELPER_ASSERTIONS = 16, 175
HISTORYHELPER_NEGATIVES = {
    'historyhelper-clinit-limits', 'historyhelper-build-separator',
    'historyhelper-parse-name-chop', 'historyhelper-parse-url-no-trim',
    'historyhelper-merge-overwrites-duplicates', 'historyhelper-search-history-append',
    'historyhelper-search-history-cap-threshold', 'historyhelper-api-history-key',
    'historyhelper-live-api-history-key', 'historyhelper-clear-search-key',
    'historyhelper-clear-api-line-source',
}
HISTORYHELPER_RUNNER_SOURCES = (
    'host/tests/core_historyhelper_check.py',
    'host/tests/core_historyhelper_jvm/HistoryHelperHarness.java',
    'host/tests/core_historyhelper_jvm/fixtures/com/orhanobut/hawk/Hawk.java',
    'host/tests/jvm/FrameFix.java',
    'host/tests/compatibility_check.py',
    'tools/build.py',
)
ROOMDATA_BASELINE_SHA = patch_core13.S1_ROOMDATA_BASELINE_SHA
ROOMDATA_OWNERS_INTERNAL = {patch_core13.ROOMDATA_OWNER[:-6]}
ROOMDATA_SOURCE_METHODS = set(patch_core13.ROOMDATA_SOURCE_METHODS)
ROOMDATA_FROZEN_METHODS = set(patch_core13.ROOMDATA_FROZEN_METHODS)
ROOMDATA_CASES, ROOMDATA_ASSERTIONS = 17, 67
ROOMDATA_NEGATIVES = {
    'roomdata-current-api-key', 'roomdata-current-api-no-trim',
    'roomdata-record-name-no-trim', 'roomdata-collect-delete-all-dropped',
    'roomdata-history-lookup-dropped', 'roomdata-set-collect-inverted',
    'roomdata-insert-record-skips-transaction', 'roomdata-gson-drops-field-strategy',
}
ROOMDATA_RUNNER_SOURCES = (
    'host/tests/core_roomdata_check.py',
    'host/tests/core_roomdata_jvm/RoomDataMangerHarness.java',
    'host/tests/compatibility_check.py',
    'host/tests/jvm/FrameFix.java',
    'tools/build.py',
    'host/tests/core_roomdata_jvm/fixtures/androidx/room/RoomDatabase.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/bean/VodInfo.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/cache/FakeVodRecordDao.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/cache/VodCollectDao.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/cache/VodCollectStore.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/cache/VodHistoryStore.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/cache/VodRecordDao.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/data/AppDataBase.java',
    'host/tests/core_roomdata_jvm/fixtures/com/github/tvbox/osc/data/AppDataManager.java',
    'host/tests/core_roomdata_jvm/fixtures/com/google/gson/ExclusionStrategy.java',
    'host/tests/core_roomdata_jvm/fixtures/com/google/gson/FieldAttributes.java',
    'host/tests/core_roomdata_jvm/fixtures/com/google/gson/Gson.java',
    'host/tests/core_roomdata_jvm/fixtures/com/google/gson/GsonBuilder.java',
    'host/tests/core_roomdata_jvm/fixtures/com/orhanobut/hawk/Hawk.java',
    'host/tests/core_roomdata_jvm/fixtures/fixture/AltStrategy.java',
    'host/tests/core_roomdata_jvm/fixtures/fixture/Trace.java',
)
HISTORY_OWNERS = {CACHE + name + ';' for name in ('VodRecord', 'VodHistoryStore')}
HISTORY_WRAPPERS = {
    'getVodInfo(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/VodInfo;',
    'saveHistory(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
    'removeSameNameVodRecords(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
}
HISTORY_NEGATIVES = {
    'history-drop-playback-json-field', 'history-ignore-history-merge',
    'history-collapse-api-source-vod-key', 'history-delete-same-name-across-source',
    'history-propagate-caught-json-error', 'history-null-to-empty',
}
COLLECTION_WRAPPERS = {
    'insertVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
    'deleteVodCollect(I)V',
    'deleteVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
    'deleteVodCollectAll()V',
}
SOURCELINE_OWNERS = {'L' + name[:-6] + ';' for name in patch_ui13.LINE_STORE_OWNERS}
SOURCELINE_VIEWMODEL_METHODS = set(patch_ui13.LINE_STORE_METHODS)
SOURCELINE_MUTANTS = {
    'store-read-key-changed', 'store-write-key-changed', 'store-drop-write',
    'codec-build-fallback-removed', 'codec-url-skips-tab-split',
}
SOURCE_VISIBILITY_OWNERS = {'L' + patch_ui13.SOURCE_VISIBILITY + ';'}
SOURCE_VISIBILITY_METHOD = patch_ui13.SOURCE_VISIBILITY_METHOD
SOURCE_VISIBILITY_NEGATIVES = {'hide-branch-inverted'}
SOURCE_VISIBILITY_SOURCES = (patch_ui13.SOURCE_VISIBILITY_JAVA, patch_ui13.SOURCE_VISIBILITY_STUB)
SOURCE_VISIBILITY_RUNNER_SOURCES = (
    'host/tests/ui_source_visibility_check.py',
    'host/tests/ui_source_visibility_jvm/SourceVisibilityHarness.java',
    'host/tests/ui_source_visibility_jvm/com/github/tvbox/osc/bean/SourceBean.java',
    'host/tests/ui_source_visibility_jvm/kotlin/collections/CollectionsKt__CollectionsKt.java',
    'host/tests/jvm/FrameFix.java',
    'tools/patch_ui13.py',
    'tools/build_release13.py',
)
SEARCH_VIEW_OWNER = patch_ui13.SEARCH_VIEW_OWNER
SEARCH_VIEW_CLASS_OWNER = patch_ui13.SEARCH_VIEW
SEARCH_VIEW_METHODS = set(patch_ui13.SEARCH_VIEW_METHODS)
SEARCH_VIEW_SOURCES = (patch_ui13.SEARCH_VIEW_JAVA, *patch_ui13.SEARCH_VIEW_STUBS)
SEARCH_SCHEDULER_OWNERS = 8
SEARCH_SCHEDULER_CASES, SEARCH_SCHEDULER_ASSERTIONS = 75, 840
SEARCH_SCHEDULER_NEGATIVES = {
    'capacity-inverted', 'take-token-not-compared',
    'mark-finished-adds', 'finish-keeps-searching',
}
SEARCH_SCHEDULER_RUNNER = 'host/tests/ui_search_scheduler_check.py'
SEARCH_SCHEDULER_RUNNER_SOURCES = (
    SEARCH_SCHEDULER_RUNNER,
    'host/tests/ui_search_scheduler_jvm/SchedulerHarness.java',
    'host/tests/jvm/FrameFix.java',
)
SEARCH_HISTORY_CASES, SEARCH_HISTORY_ASSERTIONS = 10, 120
SEARCH_HISTORY_NEGATIVES = {
    'search-history-key', 'delete-history-mask', 'clear-history-mask', 'delete-null-check',
}
SEARCH_HISTORY_RUNNER = 'host/tests/ui_search_history_check.py'
SEARCH_HISTORY_HARNESS_DIR = 'host/tests/ui_search_history_jvm'
SEARCH_HISTORY_RUNNER_SOURCES = (SEARCH_HISTORY_RUNNER, 'host/tests/jvm/FrameFix.java')
SEARCH_HISTORY_OWNERS = 5
SEARCH_HISTORY_METHODS = {
    'searchHistory()Ljava/util/List;',
    'deleteHistoryItem(Ljava/lang/String;)V',
    'clearHistory()V',
}
SEARCH_AGGREGATE_CASES, SEARCH_AGGREGATE_STEPS, SEARCH_AGGREGATE_ASSERTIONS = 13, 15, 870
SEARCH_AGGREGATE_NEGATIVES = {
    'tab-dedup-removed', 'aggregated-sort-neutralized', 'items-filter-removed',
    'order-counter-read-only', 'empty-items-tab-guard-removed', 'copy-mask-widened',
}
SEARCH_AGGREGATE_RUNNER = 'host/tests/ui_search_aggregate_check.py'
SEARCH_AGGREGATE_HARNESS_DIR = 'host/tests/ui_search_aggregate_jvm'
SEARCH_AGGREGATE_RUNNER_SOURCES = (SEARCH_AGGREGATE_RUNNER, 'host/tests/jvm/FrameFix.java')
SEARCH_AGGREGATE_OWNERS = 7
SEARCH_AGGREGATE_FIELDS = 29
SEARCH_AGGREGATE_METHODS = {
    'publishResult(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;Ljava/util/List;)V',
}
SEARCH_AGGREGATE_COMPARATOR = ('com/github/tvbox/osc/mobile/data/SearchViewModel'
                               '$publishResult$lambda$1$$inlined$sortedBy$1')
SEARCH_PREFS_CASES, SEARCH_PREFS_ASSERTIONS = 16, 288
SEARCH_PREFS_NEGATIVES = {
    'blocked-key-renamed', 'toggle-always-add', 'toggle-blocked-key-renamed',
    'all-blocked-ignores-arg', 'only-default-key-renamed', 'result-view-mask-widened',
}
SEARCH_PREFS_RUNNER = 'host/tests/ui_search_prefs_check.py'
SEARCH_PREFS_HARNESS_DIR = 'host/tests/ui_search_prefs_jvm'
SEARCH_PREFS_RUNNER_SOURCES = (SEARCH_PREFS_RUNNER, 'host/tests/jvm/FrameFix.java')
SEARCH_PREFS_OWNERS = 5
SEARCH_PREFS_TRACKED_FIELDS = 9
SEARCH_PREFS_METHODS = {
    'blockedSources()Ljava/util/Set;',
    'toggleSourceBlocked(Ljava/lang/String;)V',
    'setAllSourcesBlocked(Z)V',
    'setOnlyDefaultSource(Z)V',
    'setTrendingViewMode(I)V',
    'toggleResultViewMode()V',
}
SEARCH_SCHEDULER_METHODS = (SEARCH_VIEW_METHODS - SEARCH_HISTORY_METHODS - SEARCH_AGGREGATE_METHODS
                            - SEARCH_PREFS_METHODS)
UI_STATE_CLASS_OWNER = patch_ui13.UI_STATE
UI_STATE_FROZEN_METHODS = set(patch_ui13.UI_STATE_FROZEN)
UI_STATE_METHODS = frozenset(patch_ui13.UI_STATE_METHODS)
UI_STATE_SOURCES = (patch_ui13.UI_STATE_JAVA, *patch_ui13.UI_STATE_STUBS)
UI_STATE_OWNERS = 3
UI_STATE_FIELDS = patch_ui13.UI_STATE_FIELDS
UI_STATE_METHOD_COUNT, UI_STATE_FROZEN_COUNT = 26, 3
UI_STATE_CASES, UI_STATE_ASSERTIONS = 50, 200
UI_STATE_NEGATIVES = {'input-getter-field-swapped', 'has-keyword-inverted',
                      'hash-multiplier-changed', 'to-string-separator-renamed',
                      'equals-input-field-swapped', 'trending-getter-field-swapped',
                      'copy-aggregated-field-swapped', 'equals-history-field-swapped',
                      'hash-results-field-swapped'}
UI_STATE_RUNNER = 'host/tests/ui_search_state_check.py'
UI_STATE_HARNESS_DIR = 'host/tests/ui_search_state_jvm'
UI_STATE_RUNNER_SOURCES = (UI_STATE_RUNNER, 'host/tests/jvm/FrameFix.java')


def require(value, message):
    if not value:
        raise ValueError(message)


def verify_regression(report, dex, root):
    require(report.get('status') == 'PASS' and report.get('passedSuiteCount') == 9
            and report.get('failedSuiteCount') == 0 and report.get('targetCount') == 45
            and report.get('candidateDexPatched') is False, 'Nine-suite actual DEX regression gate did not pass')
    for part, name in (('primary', 'candidatePrimary'), ('secondary', 'candidateSecondary')):
        require(report['inputs'][name]['sha256'] == package_build13.sha(dex[part]),
                'Regression candidate bytes differ from the rebuilt ' + part)
    for name, row in report['suites'].items():
        require(row['status'] == 'PASS' and row['targetOriginsVerified'] is True
                and row['caseCount'] > 0 and row['assertionCount'] > 0, 'Incomplete module regression: ' + name)
    checked = {}
    for name, digest in report['sourceHashes'].items():
        if name.startswith('host/tests/') or name in ('tools/regress_host13.py', 'tools/test_regress_host13.py'):
            path = Path(root) / name
            require(path.is_file() and driver.sha(path) == digest, 'Regression harness source changed: ' + name)
            checked[name] = digest
    require(any(name.startswith('host/tests/') for name in checked), 'Regression report has no bound harness source')
    return {'status': 'PASS', 'caseCount': report['caseCount'], 'assertionCount': report['assertionCount'],
            'suiteCount': 9, 'candidateDexBytesIdentical': True, 'candidateDexPatched': False,
            'harnessSourceCount': len(checked), 'observationsBoundToExactDex': True,
            'deviceTestsExecuted': False, 'boundaries': report['boundaries']}


def run_regression(ctx, candidate, dex):
    config = ctx.out / 'reports/regression-paths.json'
    config.parent.mkdir(parents=True, exist_ok=True)
    paths = {group: {name: str(path) for name, path in getattr(ctx, group).items()}
             for group in ('inputs', 'tools', 'libraries')}
    paths.update(archive=str(ctx.archive), dex2jarLibraries=str(ctx.dex2jarLibraries))
    config.write_text(json.dumps(paths, indent=2) + '\n', encoding='utf-8')
    with tempfile.TemporaryDirectory(prefix='rev-kore-host13-regression-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-host13-regression-')
                and not any(work.iterdir()), 'Regression work path differs from the allocated empty directory')
        work.rmdir()
        output = package_build13.BASE / 'regression' / work.name
        ctx.run([sys.executable, '-B', ctx.root / 'tools/regress_host13.py',
                 '--candidate-dir', candidate, '--work', work, '--out', output,
                 '--config', config], 'release13-regression')
        report = json.loads((output / 'summary.json').read_text())
        result = verify_regression(report, dex, ctx.root)
        result.update(freshSuitesExecuted=True, reusedObservationsForIdenticalDex=False,
                      evidenceDirectory=str(output))
        return report, result


def verify_canonical_baseline(baseline, reference_sha, class_count, label):
    canonical = baseline.get('canonicalizer', {})
    require(baseline.get('status') == 'PASS'
            and baseline.get('frozenReference', {}).get('sha256') == reference_sha
            and baseline.get('frozenReference', {}).get('classCount') == class_count
            and baseline.get('ownerSetEqual') is True
            and baseline.get('canonicalChangedOwners') == []
            and canonical.get('referenceOwnerAggregateSha256')
            and canonical['referenceOwnerAggregateSha256'] == canonical.get('rebuiltOwnerAggregateSha256')
            and all(baseline.get('dexFacts', {}).get(name) is True
                    for name in ('symbolsEqual', 'referencesEqual', 'budgetEqual')),
            label + ' canonical/DEX baseline differs from the frozen reference')


def retain_component_log(ctx, component, index, row):
    source = Path(row['log'])
    require(source.is_file(), 'Component command log missing after command: ' + str(source))
    logs = Path(ctx.work) / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    target = logs / (component + '-' + str(index) + '-' + row['label'] + '.log')
    if source.resolve() != target.resolve():
        shutil.copy2(source, target)
    return dict(row, log=str(target))


def retain_component_logs(ctx, child, component):
    run = child.run

    def run_and_retain(args, label, expected=0, env=None):
        try:
            output = run(args, label, expected, env)
        except BaseException:
            if child.commands:
                index = len(child.commands) - 1
                child.commands[index] = retain_component_log(ctx, component, index, child.commands[index])
            raise
        index = len(child.commands) - 1
        child.commands[index] = retain_component_log(ctx, component, index, child.commands[index])
        return output

    child.run = run_and_retain


def verify_file_records(records, label):
    require(records, label + ' identity records are empty')
    for name, row in records.items():
        path = Path(row['path'])
        require(path.is_file() and driver.sha(path) == row['sha256'], label + ' identity changed: ' + name)


def playabledetail_source_hashes(root):
    """Hash the PlayableDetail runner, harness, test doubles and FrameFix."""
    root = Path(root)
    paths = {root / name for name in PLAYABLEDETAIL_RUNNER_FILES}
    for directory in PLAYABLEDETAIL_HARNESS_DIRS:
        paths.update((root / directory).rglob('*.java'))
    result = {}
    for path in sorted(paths):
        require(path.is_file(), 'PlayableDetail runner source is missing: ' + str(path))
        result[path.relative_to(root).as_posix()] = driver.sha(path)
    return dict(sorted(result.items()))


def regression_snapshot(ctx):
    records = {group + '/' + name: {'path': str(path), 'sha256': driver.sha(path)}
               for group in ('tools', 'libraries') for name, path in getattr(ctx, group).items()}
    records.update({'dex2jar/' + path.name: {'path': str(path), 'sha256': driver.sha(path)}
                    for path in sorted(ctx.dex2jarLibraries.glob('*.jar'))})
    return {'sourceHashes': driver.source_inventory(ctx.root), 'tools': records,
            'dex2jarDirectory': str(ctx.dex2jarLibraries),
            'dex2jarJarNames': sorted(p.name for p in ctx.dex2jarLibraries.glob('*.jar'))}


def verify_regression_snapshot(snapshot, root):
    require(snapshot['sourceHashes'] == driver.source_inventory(root),
            'Core regression source snapshot changed')
    require(sorted(p.name for p in Path(snapshot['dex2jarDirectory']).glob('*.jar')) == snapshot['dex2jarJarNames'],
            'Core regression dex2jar library inventory changed')
    verify_file_records(snapshot['tools'], 'Core regression tool')


def verify_core_source(report, core, root, host_dex=None):
    core_sha = package_build13.sha(core)
    require(report.get('status') == 'PASS' and report.get('dexSha256') == core_sha,
            'Core source report differs from the exact release-consumed bytes')
    collection = report['collectionSource']
    require(collection.get('status') == 'PASS' and set(collection.get('completeSourceOwners', [])) == COLLECTION_OWNERS
            and set(collection.get('wrapperMethods', [])) == COLLECTION_WRAPPERS
            and collection.get('allFixedOwnersPreserved') is True
            and collection.get('facadeDeclarationsAndMetadataPreserved') is True
            and collection.get('facadeUnchangedMethodCount') == 11
            and collection.get('modelAbiPreserved') is True
            and set(collection['compilation'].get('owners', [])) == COLLECTION_OWNERS
            and collection['compilation'].get('sourceOwnerCount') == 2
            and collection['compilation'].get('compileOnlyStubsExcluded') is True
            and collection['sourceReferences'].get('status') == 'PASS',
            'Core collection source/ABI/reference preservation gate did not pass')
    verify_canonical_baseline(report['routeOnlyBaseline'], patch_core13.S1_BASELINE_SHA, 510, 'Route-only')
    verify_canonical_baseline(report['historyBaseline'], HISTORY_BASELINE_SHA, 511, 'Pre-history')
    history = report['historySource']
    require(history.get('status') == 'PASS' and set(history.get('completeSourceOwners', [])) == HISTORY_OWNERS
            and history.get('facadeOwner') == CACHE + 'RoomDataManger;'
            and set(history.get('wrapperMethods', [])) == HISTORY_WRAPPERS
            and history.get('facadeUnchangedMethodCount') == 12
            and history.get('facadeDeclarationsAndMetadataPreserved') is True
            and history.get('modelAbiPreserved') is True
            and set(history['compilation'].get('owners', [])) == HISTORY_OWNERS
            and history['compilation'].get('sourceOwnerCount') == 2
            and history['compilation'].get('compileOnlyStubsExcluded') is True
            and history['sourceReferences'].get('status') == 'PASS'
            and history['sourceReferences'].get('missingReferences', []) == [],
            'Core history source/ABI/reference preservation gate did not pass')
    baseline = report['historyBaseline']
    require(baseline.get('preHistoryRebuild', {}).get('classCount') == 511
            and baseline.get('comparedExistingClassCount') == 511
            and baseline.get('nonTargetOwnerCount') == 509
            and baseline.get('finalClassCount') == 512
            and set(baseline.get('allowedChangedExistingOwners', [])) ==
                {CACHE + 'VodRecord;', CACHE + 'RoomDataManger;'}
            and CACHE + 'RoomDataManger;' in baseline.get('actualChangedExistingOwners', [])
            and set(baseline.get('actualChangedExistingOwners', [])) <=
                {CACHE + 'VodRecord;', CACHE + 'RoomDataManger;'}
            and set(baseline.get('allowedAddedOwners', [])) == {CACHE + 'VodHistoryStore;'}
            and set(baseline.get('actualAddedOwners', [])) == {CACHE + 'VodHistoryStore;'}
            and baseline.get('facadeDeclarationsAndMetadataPreserved') is True
            and baseline.get('facadeUnchangedMethodCount') == 12
            and baseline.get('modelAbiPreserved') is True
            and baseline.get('allFixedOwnersPreserved') is True,
            'History baseline owner/method/non-target delta differs from the frozen contract')
    sourcebean_baseline = report['sourceBeanBaseline']
    verify_canonical_baseline(sourcebean_baseline, SOURCE_BEAN_BASELINE_SHA, 512, 'SourceBean')
    require(sourcebean_baseline.get('preSourceBeanRebuild', {}).get('classCount') == 512
            and sourcebean_baseline.get('comparedExistingClassCount') == 512
            and sourcebean_baseline.get('nonTargetOwnerCount') == 511
            and sourcebean_baseline.get('finalClassCount') == 512
            and set(sourcebean_baseline.get('allowedChangedExistingOwners', [])) == SOURCE_BEAN_OWNERS
            and set(sourcebean_baseline.get('actualChangedExistingOwners', [])) == SOURCE_BEAN_OWNERS
            and sourcebean_baseline.get('allowedAddedOwners') == []
            and sourcebean_baseline.get('actualAddedOwners') == []
            and sourcebean_baseline.get('modelAbiPreserved') is True
            and sourcebean_baseline.get('fieldCount') == 22
            and sourcebean_baseline.get('methodCount') == 42
            and sourcebean_baseline.get('classAndFieldMetadataPreserved') is True
            and sourcebean_baseline.get('fieldOrderPreserved') is True
            and sourcebean_baseline.get('allFixedOwnersPreserved') is True,
            'SourceBean baseline owner/ABI/non-target delta differs from the frozen contract')
    sourcebean = report['sourceBeanSource']
    require(sourcebean.get('status') == 'PASS'
            and set(sourcebean.get('completeSourceOwners', [])) == SOURCE_BEAN_OWNERS
            and sourcebean.get('ownerChangedOnly') is True
            and sourcebean.get('modelAbiPreserved') is True
            and sourcebean.get('compilation', {}).get('owners') == sorted(SOURCE_BEAN_OWNERS)
            and sourcebean.get('compilation', {}).get('sourceOwnerCount') == 1
            and sourcebean.get('compilation', {}).get('compileOnlyStubsExcluded') is True
            and sourcebean.get('sourceReferences', {}).get('status') == 'PASS'
            and sourcebean.get('sourceReferences', {}).get('missingReferences') == []
            and sourcebean.get('sourceBeanReferenceDexSha256') == SOURCE_BEAN_BASELINE_SHA,
            'SourceBean source/ABI/reference gate did not pass')
    sourcebean_reference = Path(report.get('sourceBeanReferenceArtifact', ''))
    require(sourcebean_reference.is_file()
            and package_build13.sha(sourcebean_reference.read_bytes()) == SOURCE_BEAN_BASELINE_SHA
            and report.get('sourceBeanReferenceDexSha256') == SOURCE_BEAN_BASELINE_SHA
            and Path(sourcebean.get('sourceBeanReferenceArtifact', '')).resolve() == sourcebean_reference.resolve(),
            'SourceBean reference artifact differs from the frozen baseline')
    search_baseline = report['searchBaseline']
    require(search_baseline.get('status') == 'PASS'
            and set(search_baseline.get('changedOwners', [])) <= SEARCH_OWNER_PATHS
            and SEARCH_SMALI_OWNER in search_baseline.get('changedOwners', [])
            and set(search_baseline.get('changedMethods', [])) <= SEARCH_MIGRATED_IDENTITIES
            and set(search_baseline.get('changedMembers', [])) |
                set(search_baseline.get('migratedMethodsIdenticalToReference', [])) == SEARCH_MIGRATED
            and set(search_baseline.get('migratedMethods', [])) == SEARCH_MIGRATED
            and search_baseline.get('preservedMethodCount') == SEARCH_PRESERVED_METHOD_COUNT
            and search_baseline.get('classShellAnnotationsAndFieldsPreserved') is True
            and search_baseline.get('ownerSetEqual') is True
            and all(search_baseline.get('dexFacts', {}).get(name) is True
                    for name in ('symbolsEqual', 'referencesEqual', 'budgetEqual')),
            'Core search baseline delta differs from the frozen contract')
    search = report['searchSource']
    require(search.get('status') == 'PASS'
            and set(search.get('completeSourceOwners', [])) == SEARCH_CALLBACK_OWNERS
            and search.get('partialSourceOwner') is True
            and search.get('partialSourceOwners') == [SEARCH_OWNER]
            and set(search.get('migratedMethods', [])) == SEARCH_MIGRATED
            and set(search.get('rebuiltFromSource', {})) == SEARCH_OWNERS
            and search.get('rebuiltFromSource', {}).get(SEARCH_OWNER) is True
            and search.get('classShellAndMetadataPreserved') is True
            and search.get('nonTargetOwnerPreserved') is True
            and set(search.get('compilation', {}).get('owners', [])) == SEARCH_OWNERS
            and search.get('compilation', {}).get('sourceOwnerCount') == len(SEARCH_OWNERS)
            and search.get('compilation', {}).get('compileOnlyStubsExcluded') is True
            and set(search.get('compilation', {}).get('migratedMethods', [])) == SEARCH_MIGRATED
            and {owner: sorted(methods) for owner, methods in
                 search.get('compilation', {}).get('migratedMethodsByOwner', {}).items()}
                == {('L' + name[:-6] + ';'): sorted(targets)
                    for name, targets in patch_core13.SEARCH_OWNERS.items()}
            and search.get('sourceReferences', {}).get('status') == 'PASS'
            and search.get('sourceReferences', {}).get('missingReferences') == [],
            'Core search source/ABI/reference gate did not pass')
    roomdata = report['roomDataSource']
    require(roomdata.get('status') == 'PASS'
            and set(roomdata.get('completeSourceOwners', [])) == {CACHE + 'RoomDataManger;'}
            and roomdata.get('wholeBusinessClassSourceRestored') is True
            and roomdata.get('classShellAndFieldMetadataPreserved') is True
            and roomdata.get('referenceSetUnchanged') is True
            and roomdata.get('nonTargetOwnerPreserved') is True
            and roomdata.get('clinitMigratedFromSource') is True
            and roomdata.get('frozenMethodsAreSyntheticLambdas') is True
            and roomdata.get('migratedMethodCount') == len(ROOMDATA_SOURCE_METHODS)
            and set(roomdata.get('migratedMethodsByOwner', {}).get(CACHE + 'RoomDataManger;', [])) ==
                ROOMDATA_SOURCE_METHODS
            and set(roomdata.get('frozenMethodsByOwner', {}).get(CACHE + 'RoomDataManger;', [])) ==
                ROOMDATA_FROZEN_METHODS
            and roomdata.get('frozenMethodCount') == len(ROOMDATA_FROZEN_METHODS)
            and set(roomdata.get('compilation', {}).get('owners', [])) == {CACHE + 'RoomDataManger;'}
            and roomdata.get('compilation', {}).get('sourceOwnerCount') == 1
            and roomdata.get('compilation', {}).get('compileOnlyStubsExcluded') is True
            and set(roomdata.get('compilation', {}).get('migratedMethods', [])) ==
                {'Lcom/github/tvbox/osc/cache/RoomDataManger;->' + name
                 for name in ROOMDATA_SOURCE_METHODS}
            and roomdata.get('sourceReferences', {}).get('status') == 'PASS'
            and roomdata.get('sourceReferences', {}).get('missingReferences') == [],
            'Core RoomDataManger source/ABI/reference gate did not pass')
    roomdata_reference = Path(report.get('roomDataReferenceArtifact', ''))
    require(roomdata_reference.is_file()
            and package_build13.sha(roomdata_reference.read_bytes()) == ROOMDATA_BASELINE_SHA
            and report.get('roomDataReferenceDexSha256') == ROOMDATA_BASELINE_SHA
            and report.get('roomDataReference', {}).get('canonicalTreeEquality') is True
            and report['roomDataReference'].get('classCount') ==
                report['roomDataReference'].get('rebuiltClassCount') == 512,
            'RoomDataManger reference artifact differs from the frozen baseline')
    roomdata_baseline = report['roomDataBaseline']
    require(roomdata_baseline.get('status') == 'PASS'
            and roomdata_baseline.get('comparedExistingClassCount') == 512
            and roomdata_baseline.get('nonTargetOwnerCount') == 511
            and roomdata_baseline.get('finalClassCount') == 512
            and roomdata_baseline.get('allowedChangedExistingOwners') == [CACHE + 'RoomDataManger;']
            and roomdata_baseline.get('actualChangedExistingOwners') == [CACHE + 'RoomDataManger;']
            and roomdata_baseline.get('allowedAddedOwners') == []
            and roomdata_baseline.get('actualAddedOwners') == []
            and roomdata_baseline.get('referenceSetUnchanged') is True
            and roomdata_baseline.get('clinitMigratedFromSource') is True
            and set(roomdata_baseline.get('changedMethodsByOwner', {}).get(CACHE + 'RoomDataManger;', [])) <=
                ROOMDATA_SOURCE_METHODS
            and set(roomdata_baseline.get('changedMethodsByOwner', {}).get(CACHE + 'RoomDataManger;', [])) |
                set(roomdata_baseline.get('byteIdenticalSourceMethods', [])) == ROOMDATA_SOURCE_METHODS
            and set(roomdata_baseline.get('frozenMethodsByteIdentical', {})) == ROOMDATA_FROZEN_METHODS
            and all(roomdata_baseline['frozenMethodsByteIdentical'].values()),
            'RoomDataManger baseline owner/method/non-target delta differs from the frozen contract')
    vodinfo = report.get('vodInfoSource', {})
    owner = 'L' + VODINFO + ';'
    compilation = vodinfo.get('compilation', {})
    methods = sorted(patch_core13.VODINFO_METHODS)
    reference_path = Path(root) / patch_core13.S1_VODINFO_BASELINE_PATH
    require(vodinfo.get('status') == 'PASS' and vodinfo.get('owner') == owner
            and vodinfo.get('migratedMethods') == vodinfo.get('changedMethods') == methods
            and vodinfo.get('frozenMethods') == sorted(patch_core13.VODINFO_FROZEN)
            and vodinfo.get('classShellAndFieldMetadataPreserved') is True
            and vodinfo.get('memberReferencesPreserved') is True
            and vodinfo.get('preSpliceTreeMatchesReference') is True
            and vodinfo.get('preservedOwnerCount') == 511
            and vodinfo.get('candidateCoreSha256') == core_sha
            and compilation.get('owners') == [owner] and compilation.get('sourceOwnerCount') == 1
            and compilation.get('compileStubClassCount') == len(patch_core13.VODINFO_STUB_CLASSES)
            and compilation.get('compileOnlyStubsExcluded') is True
            and compilation.get('migratedMethods') == [owner + '->' + name for name in methods],
            'VodInfo source owner, methods or preservation contract differs')
    require(Path(vodinfo.get('referenceArtifact', '')).resolve() == reference_path.resolve()
            and reference_path.is_file() and driver.sha(reference_path) == vodinfo.get('referenceSha256')
            == patch_core13.S1_VODINFO_BASELINE_SHA, 'VodInfo frozen S1-12 reference differs')
    playable = report.get('playableDetailSource', {})
    owner = 'L' + patch_core13.SEARCH_OWNER[:-6] + ';'
    methods = sorted(patch_core13.PLAYABLEDETAIL_METHODS)
    reference_path = Path(root) / patch_core13.S1_PLAYABLEDETAIL_BASELINE_PATH
    require(
        playable.get('status') == 'PASS' and playable.get('owner') == owner
        and playable.get('migratedMethods') == playable.get('changedMethods') == methods
        and playable.get('classShellAndFieldMetadataPreserved') is True
        and playable.get('memberReferencesPreserved') is True
        and playable.get('preSpliceTreeMatchesReference') is True
        and playable.get('preservedOwnerCount') == 511
        and playable.get('finalClassCount') == 512
        and playable.get('ownerSetEqual') is True
        and playable.get('referenceSetUnchanged') is True
        and playable.get('dexSymbolsPreserved') is True
        and playable.get('dexReferencesPreserved') is True
        and playable.get('dexBudgetPreserved') is True
        and playable.get('candidateCoreSha256') == core_sha
        and playable.get('referenceSha256') == PLAYABLEDETAIL_BASELINE_SHA
        and Path(playable.get('referenceArtifact', '')).resolve() == reference_path.resolve()
        and reference_path.is_file() and driver.sha(reference_path) == PLAYABLEDETAIL_BASELINE_SHA
        and report.get('playableDetailReferenceDexSha256') == PLAYABLEDETAIL_BASELINE_SHA
        and report.get('playableDetailReference', {}).get('smaliTextEquality') is True
        and report.get('playableDetailReference', {}).get('classCount') == 512
        and report.get('playableDetailReference', {}).get('rebuiltClassCount') == 512,
        'PlayableDetail source owner, methods or preservation contract differs')
    require(report.get('fullSmaliReadbackMatches') is True,
            'Core full Smali readback differs from assembled owners')
    require(report['sourceSha256'] == patch_core13.source_snapshot(Path(root)),
            'Core source or compile stub changed before packaging')
    reference = Path(report['referenceArtifact'])
    require(reference.is_file() and package_build13.sha(reference.read_bytes()) == patch_core13.S1_BASELINE_SHA
            == report['referenceDexSha256'], 'Core reference bytes differ from S1-0')
    history_reference = Path(report['historyReferenceArtifact'])
    require(history_reference.is_file() and package_build13.sha(history_reference.read_bytes()) == HISTORY_BASELINE_SHA
            == report['historyReferenceDexSha256'], 'Core history reference bytes differ from S1-1')
    verify_file_records(report['tools'], 'Core compiler tool')
    if host_dex is not None:
        providers = history['sourceReferences'].get('providers', {})
        require(set(host_dex) == set(providers) == {'primary', 'secondary'},
                'History source references must bind both actual host DEX providers')
        for name, path in host_dex.items():
            require(Path(providers[name]['path']).resolve() == Path(path).resolve()
                    and providers[name]['sha256'] == driver.sha(path),
                    'History source host DEX provider changed: ' + name)
    return {'status': 'PASS', 'coreDexSha256': core_sha,
            'sourceSha256': dict(report['sourceSha256']), 'tools': report['tools'],
            'completeSourceOwners': sorted(COLLECTION_OWNERS | HISTORY_OWNERS | SOURCE_BEAN_OWNERS),
            'collectionOwners': sorted(COLLECTION_OWNERS), 'collectionWrappers': sorted(COLLECTION_WRAPPERS),
            'wrapperMethods': sorted(COLLECTION_WRAPPERS),
            'historyOwners': sorted(HISTORY_OWNERS), 'historyWrappers': sorted(HISTORY_WRAPPERS),
            'historyBaseline': baseline, 'historyReferenceDexSha256': HISTORY_BASELINE_SHA,
            'sourceBeanOwners': sorted(SOURCE_BEAN_OWNERS),
             'sourceBeanReferenceArtifact': str(sourcebean_reference),
             'sourceBeanReferenceDexSha256': SOURCE_BEAN_BASELINE_SHA,
             'sourceBeanBaseline': sourcebean_baseline, 'sourceBeanSource': sourcebean,
             'searchOwners': sorted(SEARCH_OWNERS), 'searchMethods': sorted(SEARCH_MIGRATED),
             'searchBaseline': search_baseline, 'searchSource': search,
             'roomDataOwners': [CACHE + 'RoomDataManger;'],
             'roomDataMethods': sorted(ROOMDATA_SOURCE_METHODS),
             'roomDataReferenceDexSha256': ROOMDATA_BASELINE_SHA,
             'roomDataBaseline': roomdata_baseline, 'roomDataSource': roomdata,
             'vodInfoSource': vodinfo,
             'playableDetailSource': playable,
             'playableDetailReferenceArtifact': str(reference_path),
             'playableDetailReferenceDexSha256': PLAYABLEDETAIL_BASELINE_SHA,
             'playableDetailReference': report.get('playableDetailReference'),
             'exactReleaseBytesVerified': True, 'coreBehaviorTestsExecuted': False}


def verify_target_origins(report, required_owners):
    for side in ('reference', 'candidate'):
        origin = report['actualCoreOrigins'][side]
        owners = origin['owners']
        require(len(owners) == len(set(owners)) and required_owners[side] <= set(owners)
                and set(owners) == set(origin['origin']),
                'Core target origin owner set differs: ' + side)
        jar = Path(origin['jar'])
        require(jar.is_file() and driver.sha(jar) == origin['actualJarSha256'],
                'Core target origin JAR changed: ' + side)
        with zipfile.ZipFile(jar) as archive:
            for owner, row in origin['origin'].items():
                smali = Path(row['smaliPath'])
                require(row.get('fullClassUntrimmed') is True
                        and isinstance(row.get('methodDeclarations'), list)
                        and smali.is_file() and driver.sha(smali) == row['smaliSha256']
                        and package_build13.sha(archive.read(owner + '.class')) == row['classBytecodeSha256'],
                        'Core target origin/full-class evidence differs: ' + side + '/' + owner)
                declarations = [match.group().splitlines()[0]
                                for match in patch_core13.methods(smali.read_text()).values()]
                require(row['methodDeclarations'] == declarations,
                        'Core target method declarations differ: ' + side + '/' + owner)


def run_core_regression(ctx, core_report, core):
    runner = ctx.root / 'host/tests/core_collect_check.py'
    require(runner.is_file(), 'Independent core collection runner is missing')
    report_path = ctx.out / 'reports/actual-core-regression.json'
    work = ctx.work / 'core-collect-regression'
    evidence = ctx.out / 'core-regression-evidence'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(core_report['artifact'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(core),
            'Core regression candidate file differs from release bytes')
    try:
        ctx.run([sys.executable, '-B', runner, '--reference-core', core_report['referenceArtifact'],
                 '--candidate-core', candidate, '--work', work, '--report', report_path,
                 '--history-reference', core_report['historyReferenceArtifact'],
                 '--config', config], 'release13-core-regression')
    finally:
        if work.is_dir():
            shutil.copytree(work, evidence)
    report = json.loads(report_path.read_text())
    require(report.get('status') == 'PASS' and report.get('calibrationOnly') is False,
            'Core regression is failed or calibration-only')
    require(report['referenceCore']['sha256'] == core_report['referenceDexSha256']
            and report['candidateCore']['sha256'] == package_build13.sha(core), 'Core regression input SHA differs')
    for name in ('independentExpected', 'differential', 'nonTargetPreservation', 'sqliteProbes'):
        require(report[name].get('status') == 'PASS', 'Core regression gate did not pass: ' + name)
    require(report.get('caseCount', 0) > 0 and report.get('stepCount', 0) > 0, 'Core regression is empty')
    expected_negatives = {'duplicate-refresh-time', 'false-key-wide-delete', 'false-clear-all', 'null-coalesced-to-empty', 'name-pic-swapped'}
    negatives = report['negativeControls']
    require({row['name'] for row in negatives} == expected_negatives and len(negatives) == 5
            and all(row['detected'] is True for row in negatives), 'Core negative controls did not detect semantic changes')
    require(report.get('historyReferenceDexSha256') == HISTORY_BASELINE_SHA
            and report.get('historyBaseline', {}).get('status') == 'PASS'
            and report.get('historySource', {}).get('dynamicCandidateDexSha256') == package_build13.sha(core)
            and report.get('historySource', {}).get('dynamicCandidateUnmodified') is True
            and report.get('historySource', {}).get('staticProjectionOnly') is True,
            'Collection history projection is not bound to unmodified final candidate bytes')
    common = {CACHE[1:] + name for name in ('RoomDataManger', 'VodCollect', 'VodCollectDao')}
    common |= {CACHE[1:] + 'RoomDataManger$' + str(index) for index in range(1, 5)}
    common |= {CACHE[1:] + '$$ExternalSynthetic$kp$' + name for name in
               ('113ec91f8c0326b50903821e102e6c9f', 'c63fa0ff873f0af69e07720813413a61')}
    verify_target_origins(report, {'reference': common, 'candidate': common | {CACHE[1:] + 'VodCollectStore'}})
    report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work),
                  evidenceCopyPreservesOriginalRuntimePaths=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return {'status': 'PASS', 'candidateCoreSha256': report['candidateCore']['sha256'],
            'caseCount': report['caseCount'], 'stepCount': report['stepCount'],
            'independentExpected': True, 'differential': True, 'targetOriginsVerified': True,
            'negativeControlsDetected': len(negatives), 'sqliteEvidence': report['sqliteProbes']['evidenceType'],
            'actualDaoImplExecuted': report['sqliteProbes']['actualDaoImplExecuted'],
            'report': str(report_path), 'evidenceDirectory': str(evidence),
            'deviceTestsExecuted': False, 'boundaries': report['boundaries']}


def verify_history_regression(report, core_report, core, root):
    core_sha = package_build13.sha(core)
    require(report.get('status') == 'PASS' and report.get('calibrationOnly') is False
            and report['referenceCore']['sha256'] == core_report['historyReferenceDexSha256'] == HISTORY_BASELINE_SHA
            and report['candidateCore']['sha256'] == core_sha,
            'History regression reference/candidate identity or status differs')
    for name in ('independentExpected', 'differential', 'nonTargetPreservation', 'sqliteProbes'):
        require(report[name].get('status') == 'PASS', 'History regression gate did not pass: ' + name)
    require(report.get('caseCount', 0) > 0 and report.get('stepCount', 0) > 0,
            'History regression is empty')
    negatives = report['negativeControls']
    results = report['negativeControlResults']
    require(negatives.get('status') == 'PASS' and negatives.get('allDetected') is True
            and negatives.get('count') == len(HISTORY_NEGATIVES)
            and len(negatives.get('names', [])) == len(HISTORY_NEGATIVES)
            and set(negatives['names']) == HISTORY_NEGATIVES
            and len(results) == len(HISTORY_NEGATIVES)
            and {row['name'] for row in results} == HISTORY_NEGATIVES
            and all(row.get('detected') is True for row in results),
            'History negative controls did not detect all frozen semantic changes')
    source = report['historySource']
    require(source.get('dynamicCandidateDexSha256') == core_sha
            and source.get('dynamicCandidateUnmodified') is True
            and report['historyBaseline'].get('status') == 'PASS',
            'History behavior did not execute the unmodified final candidate')
    preserved = report['nonTargetPreservation']
    require(preserved.get('comparedClassCount') == 511
            and set(preserved.get('changedExistingOwners', [])) <=
                {CACHE[1:] + 'VodRecord', CACHE[1:] + 'RoomDataManger'}
            and set(preserved.get('candidateAddedOwners', [])) == {CACHE[1:] + 'VodHistoryStore'},
            'History regression non-target owner scope differs')
    targets = {CACHE[1:] + name for name in ('RoomDataManger', 'VodRecord', 'VodRecordDao')}
    verify_target_origins(report, {'reference': targets,
                                   'candidate': targets | {CACHE[1:] + 'VodHistoryStore'}})
    hashes = report['sourceHashes']
    require('host/tests/core_history_check.py' in hashes and hashes,
            'History regression has no bound runner source')
    for name, digest in hashes.items():
        path = Path(root) / name
        require(path.is_file() and driver.sha(path) == digest, 'History harness source changed: ' + name)
    inputs = report['inputsAndTools']
    require(inputs, 'History regression tool identity evidence is empty')
    for name, row in inputs.items():
        path = Path(row['path'])
        if path.is_dir():
            jars = sorted(path.glob('*.jar'))
            aggregate = package_build13.sha(b''.join(p.name.encode() + b'\0' + bytes.fromhex(driver.sha(p)) for p in jars))
            require(len(jars) == row['jarCount'] and aggregate == row['sha256'],
                    'History regression library set changed: ' + name)
        else:
            require(path.is_file() and driver.sha(path) == row['sha256'],
                    'History regression tool identity changed: ' + name)
    require(report['sqliteProbes'].get('evidenceType') == 'SQLite SQL-contract probe'
            and report['sqliteProbes'].get('actualDaoImplExecuted') is False,
            'History SQLite evidence boundary differs')
    return {'status': 'PASS', 'candidateCoreSha256': core_sha, 'referenceCoreSha256': HISTORY_BASELINE_SHA,
            'caseCount': report['caseCount'], 'stepCount': report['stepCount'],
            'independentExpected': True, 'differential': True, 'targetOriginsVerified': True,
            'negativeControlsDetected': len(results), 'sourceHashes': hashes, 'inputsAndTools': inputs,
            'sqliteEvidence': report['sqliteProbes']['evidenceType'], 'actualDaoImplExecuted': False,
            'deviceTestsExecuted': False, 'boundaries': report['boundaries']}


def run_history_regression(ctx, core_report, core):
    runner = ctx.root / 'host/tests/core_history_check.py'
    require(runner.is_file(), 'Independent core history runner is missing')
    report_path = ctx.out / 'reports/actual-history-regression.json'
    work, evidence = ctx.work / 'core-history-regression', ctx.out / 'history-regression-evidence'
    config = (ctx.out / 'reports/regression-paths.json').resolve()
    candidate = Path(core_report['artifact'])
    require(candidate.is_file() and driver.sha(candidate) == package_build13.sha(core),
            'History regression candidate file differs from release bytes')
    try:
        ctx.run([sys.executable, '-B', runner, '--reference-core', core_report['historyReferenceArtifact'],
                 '--candidate-core', candidate, '--work', work, '--report', report_path,
                 '--config', config], 'release13-history-regression')
    finally:
        if work.is_dir():
            shutil.copytree(work, evidence)
    report = json.loads(report_path.read_text())
    result = verify_history_regression(report, core_report, core, ctx.root)
    result.update(report=str(report_path), evidenceDirectory=str(evidence))
    report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work),
                  evidenceCopyPreservesOriginalRuntimePaths=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_sourcebean_regression(report, core_report, core, root):
    core_sha = package_build13.sha(core)
    candidate = Path(core_report['artifact']).resolve()
    reference = Path(core_report['sourceBeanReferenceArtifact']).resolve()
    require(report.get('status') == 'PASS' and report.get('calibrationOnly') is False,
            'SourceBean behavior replay is failed or calibration-only')
    require(report.get('referenceCore', {}).get('path') and
            Path(report['referenceCore']['path']).resolve() == reference and
            report['referenceCore'].get('sha256') == SOURCE_BEAN_BASELINE_SHA and
            package_build13.sha(reference.read_bytes()) == SOURCE_BEAN_BASELINE_SHA,
            'SourceBean behavior reference differs from the frozen pre-source baseline')
    require(report.get('candidateCore', {}).get('path') and
            Path(report['candidateCore']['path']).resolve() == candidate and
            report['candidateCore'].get('sha256') == core_sha and
            package_build13.sha(candidate.read_bytes()) == core_sha,
            'SourceBean behavior candidate differs from the release-consumed core bytes')
    baseline = report.get('sourceBeanBaseline', {})
    require(baseline.get('status') == 'PASS' and baseline.get('owner') == SOURCE_BEAN_INTERNAL
            and baseline.get('referenceClassCount') == baseline.get('candidateClassCount') == 512
            and baseline.get('comparedClassCount') == 512 and baseline.get('nonTargetOwnerCount') == 511
            and set(baseline.get('changedExistingOwners', [])) == (
                {SOURCE_BEAN_INTERNAL, SEARCH_SMALI_OWNER[:-6]} | SEARCH_CALLBACK_OWNERS_INTERNAL)
            and baseline.get('searchOwner') == SEARCH_SMALI_OWNER[:-6]
            and baseline.get('searchOwnerChanged') is True
            and set(baseline.get('searchChangedMethods', [])) <= SEARCH_VIEW_MODEL_METHODS
            and set(baseline.get('searchCallbackChangedMethods', {})) == SEARCH_CALLBACK_OWNERS_INTERNAL
            and all(set(methods) <= SEARCH_CALLBACK_METHODS_INTERNAL[owner]
                    for owner, methods in baseline.get('searchCallbackChangedMethods', {}).items())
            and baseline.get('candidateAddedOwners') == [] and baseline.get('modelAbiPreserved') is True
            and baseline.get('fieldCount') == 22 and baseline.get('methodCount') == 42,
            'SourceBean actual-DEX owner/ABI delta differs from the frozen contract')
    require(report.get('independentExpected', {}).get('status') == 'PASS'
            and report['independentExpected'].get('failures') == []
            and report.get('differential', {}).get('status') == 'PASS'
            and report['differential'].get('differences') == [],
            'SourceBean actual-bytecode behavior oracle or differential failed')
    case_count, step_count = report.get('caseCount', 0), report.get('stepCount', 0)
    require(case_count > 0 and step_count == case_count,
            'SourceBean actual-DEX behavior replay is empty or incomplete')
    negatives = report.get('negativeControls', {})
    rows = report.get('negativeControlResults', [])
    require(negatives.get('status') == 'PASS' and negatives.get('count') == len(SOURCE_BEAN_NEGATIVES)
            and negatives.get('allDetected') is True
            and set(negatives.get('names', [])) == SOURCE_BEAN_NEGATIVES
            and {row.get('name') for row in rows} == SOURCE_BEAN_NEGATIVES and len(rows) == len(SOURCE_BEAN_NEGATIVES)
            and all(row.get('detected') is True and row.get('candidateDexMutated') is False
                    and row.get('sourceCoreSha256') == SOURCE_BEAN_BASELINE_SHA for row in rows),
            'SourceBean actual-bytecode negative controls did not detect every mutation')
    source = report.get('sourceBeanSource', {})
    require(source.get('dynamicCandidateDexSha256') == core_sha and source.get('dynamicCandidateUnmodified') is True
            and source.get('completeDexReplay') is True and source.get('staticProjectionOnly') is False,
            'SourceBean behavior was not replayed from the unmodified complete candidate DEX')
    require(report.get('deviceTestsExecuted') is False and report.get('networkExecuted') is False
            and report.get('androidArtExecuted') is False,
            'SourceBean runner crossed its device/network/runtime boundary')
    require(set(report.get('sourceHashes', {})) == set(SOURCE_BEAN_RUNNER_SOURCES),
            'SourceBean runner source inventory is incomplete')
    for name, digest in report['sourceHashes'].items():
        path = Path(root) / name
        require(path.is_file() and driver.sha(path) == digest,
                'SourceBean runner source changed: ' + name)
    verify_target_origins(report, {'reference': {SOURCE_BEAN_INTERNAL}, 'candidate': {SOURCE_BEAN_INTERNAL}})
    origins = report['actualCoreOrigins']
    for side in ('reference', 'candidate'):
        expected_sha = SOURCE_BEAN_BASELINE_SHA if side == 'reference' else core_sha
        require(origins[side].get('fullDexSha256') == expected_sha
                and origins[side].get('completeDexReplay') is True,
                'SourceBean ' + side + ' origin did not use complete exact DEX bytes')
    gson = report.get('actualGson', {})
    gson_path = Path(gson.get('path', ''))
    require(gson_path.is_file() and driver.sha(gson_path) == gson.get('sha256'),
            'SourceBean runner Gson artifact changed')
    observations = report.get('behaviorObservations', {})
    require(set(observations) == {'reference', 'candidate'}, 'SourceBean observations omit a replay side')
    for side, row in observations.items():
        observation_path = Path(row.get('observations', ''))
        require(observation_path.is_file() and driver.sha(observation_path) == row.get('observationsSha256')
                and len(row.get('normalized', [])) == case_count
                and row.get('targetCodeSource') == str(Path(origins[side]['jar']).resolve())
                and row.get('gsonCodeSource') == str(gson_path.resolve())
                and row.get('isolatedPlatformParent') is True,
                'SourceBean ' + side + ' behavior observation provenance differs')
    for name, row in report.get('inputsAndTools', {}).items():
        path = Path(row['path'])
        if path.is_file():
            require(driver.sha(path) == row['sha256'], 'SourceBean runner input/tool changed: ' + name)
        else:
            jars = sorted(path.glob('*.jar'))
            digest = hashlib.sha256(
                b''.join(item.name.encode() + b'\0' + bytes.fromhex(driver.sha(item)) for item in jars)).hexdigest()
            require(path.is_dir() and len(jars) == row.get('jarCount') and digest == row['sha256'],
                    'SourceBean runner library inventory changed: ' + name)
    commands = report.get('commands', [])
    require(commands and all(row.get('exitCode') == 0 and row.get('timedOut') is False
                             and Path(row['log']).is_file() for row in commands),
            'SourceBean runner command evidence is incomplete')
    return {'status': 'PASS', 'candidateCoreSha256': core_sha, 'referenceCoreSha256': SOURCE_BEAN_BASELINE_SHA,
            'caseCount': case_count, 'stepCount': step_count, 'independentExpected': True, 'differential': True,
            'completeDexReplay': True, 'negativeControlsDetected': len(rows),
            'targetOriginsVerified': True, 'observationsBoundToExactDex': True,
            'deviceTestsExecuted': False, 'networkExecuted': False}


def run_sourcebean_regression(ctx, core_report, core):
    runner = ctx.root / 'host/tests/core_sourcebean_check.py'
    require(runner.is_file(), 'Independent SourceBean behavior runner is missing')
    report_path = ctx.out / 'reports/actual-sourcebean-regression.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(core_report['artifact'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(core),
            'SourceBean behavior candidate file differs from release bytes')
    require(Path(core_report['sourceBeanReferenceArtifact']).is_file(), 'Frozen SourceBean behavior reference is missing')
    with tempfile.TemporaryDirectory(prefix='rev-kore-sourcebean-final-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-sourcebean-')
                and not any(work.iterdir()), 'SourceBean replay work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'sourcebean-regression-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--reference-core', core_report['sourceBeanReferenceArtifact'],
                     '--candidate-core', candidate, '--work', work, '--report', report_path,
                     '--config', config], 'release13-sourcebean-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_sourcebean_regression(report, core_report, core, ctx.root)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work),
                      evidenceCopyPreservesOriginalRuntimePaths=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_appdata_regression(report, core_report, core, root):
    """Reject a stale, unbound or calibration-only AppData lifecycle replay."""
    core_sha = package_build13.sha(core)
    candidate = Path(core_report['artifact']).resolve()
    reference = Path(core_report.get('appDataReferenceArtifact', '')).resolve()
    require(report.get('status') == 'PASS' and report.get('calibrationOnly') is False,
            'AppData behavior replay is failed or calibration-only')
    require(reference.is_file() and package_build13.sha(reference.read_bytes()) == APPDATA_BASELINE_SHA
            and Path(report.get('referenceCore', {}).get('path', '')).resolve() == reference
            and report['referenceCore'].get('sha256') == APPDATA_BASELINE_SHA,
            'AppData behavior reference differs from the frozen pre-AppData core')
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == core_sha
            and Path(report.get('candidateCore', {}).get('path', '')).resolve() == candidate
            and report['candidateCore'].get('sha256') == core_sha,
            'AppData behavior candidate differs from the release-consumed core bytes')
    require(core_report.get('appDataReferenceDexSha256') == APPDATA_BASELINE_SHA
            and core_report.get('appDataReference', {}).get('canonicalTreeEquality') is True
            and core_report['appDataReference'].get('classCount') == core_report['appDataReference'].get(
                'rebuiltClassCount'),
            'AppData frozen reference is not the canonical pre-AppData rebuild')
    require(report.get('caseCount') == APPDATA_CASES and report.get('stepCount') == APPDATA_CASES
            and report.get('assertionCount') == APPDATA_ASSERTIONS,
            'AppData replay case or assertion inventory differs from the reviewed set')
    require(report.get('independentExpected', {}).get('status') == 'PASS'
            and report['independentExpected'].get('failures') == []
            and report.get('differential', {}).get('status') == 'PASS'
            and report['differential'].get('differences') == [],
            'AppData expected behavior or reference/candidate differential failed')
    require(set(report.get('sourceOwned', {})) == APPDATA_OWNERS_INTERNAL
            and all(report['sourceOwned'].values()),
            'AppData owners were not all spliced from source')
    negatives, rows = report.get('negativeControls', {}), report.get('negativeControlResults', [])
    require(negatives.get('status') == 'PASS' and negatives.get('count') == len(APPDATA_NEGATIVES)
            and negatives.get('allDetected') is True and set(negatives.get('names', [])) == APPDATA_NEGATIVES
            and {row.get('name') for row in rows} == APPDATA_NEGATIVES and len(rows) == len(APPDATA_NEGATIVES)
            and all(row.get('detected') is True and row.get('candidateDexMutated') is False
                    and row.get('sourceCoreSha256') == APPDATA_BASELINE_SHA for row in rows),
            'AppData negative controls did not detect every mutation')
    source = report.get('appDataSource', {})
    require(source.get('dynamicCandidateDexSha256') == core_sha and source.get('dynamicCandidateUnmodified') is True
            and source.get('completeDexReplay') is True and source.get('staticProjectionOnly') is False,
            'AppData behavior was not replayed from the unmodified complete candidate DEX')
    require(report.get('deviceTestsExecuted') is False and report.get('networkExecuted') is False
            and report.get('androidArtExecuted') is False,
            'AppData runner crossed its device/network/runtime boundary')
    require(set(report.get('sourceHashes', {})) == set(APPDATA_RUNNER_SOURCES),
            'AppData runner source inventory is incomplete')
    for name, digest in report['sourceHashes'].items():
        path = Path(root) / name
        require(path.is_file() and driver.sha(path) == digest, 'AppData runner source changed: ' + name)
    origins = report.get('actualCoreOrigins', {})
    for side, expected in (('reference', APPDATA_BASELINE_SHA), ('candidate', core_sha)):
        require(origins.get(side, {}).get('dexSha256') == expected
                and set(origins[side].get('origin', {})) == APPDATA_OWNERS_INTERNAL,
                'AppData ' + side + ' origin did not use the complete exact DEX bytes')
    observations = report.get('behaviorObservations', {})
    require(set(observations) == {'reference', 'candidate'}, 'AppData observations omit a replay side')
    for side, row in observations.items():
        path = Path(row.get('observations', ''))
        require(path.is_file() and driver.sha(path) == row.get('observationsSha256')
                and row.get('caseCount') == APPDATA_CASES,
                'AppData ' + side + ' behavior observation provenance differs')
    commands = report.get('commands', [])
    require(commands and all(row.get('exitCode') == 0 and row.get('timedOut') is False
                             and Path(row['log']).is_file() for row in commands),
            'AppData runner command evidence is incomplete')
    return {'status': 'PASS', 'candidateCoreSha256': core_sha, 'referenceCoreSha256': APPDATA_BASELINE_SHA,
            'caseCount': APPDATA_CASES, 'assertionCount': APPDATA_ASSERTIONS, 'independentExpected': True,
            'differential': True, 'completeDexReplay': True,
            'negativeControlsDetected': len(rows), 'targetOriginsVerified': True,
            'deviceTestsExecuted': False, 'networkExecuted': False}


def run_appdata_regression(ctx, core_report, core):
    runner = ctx.root / 'host/tests/core_appdata_check.py'
    require(runner.is_file(), 'Independent AppData behavior runner is missing')
    report_path = ctx.out / 'reports/actual-appdata-regression.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(core_report['artifact'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(core),
            'AppData behavior candidate file differs from release bytes')
    require(Path(core_report.get('appDataReferenceArtifact', '')).is_file(),
            'Frozen AppData behavior reference is missing')
    with tempfile.TemporaryDirectory(prefix='rev-kore-appdata-final-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-appdata-')
                and not any(work.iterdir()), 'AppData replay work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'appdata-regression-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--reference-core', core_report['appDataReferenceArtifact'],
                     '--candidate-core', candidate, '--work', work, '--report', report_path,
                     '--config', config], 'release13-appdata-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_appdata_regression(report, core_report, core, ctx.root)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_historyhelper_regression(report, core_report, core, root):
    """Reject a stale, unbound or calibration-only HistoryHelper replay."""
    core_sha = package_build13.sha(core)
    candidate = Path(core_report['artifact']).resolve()
    reference = Path(core_report.get('historyHelperReferenceArtifact', '')).resolve()
    require(report.get('status') == 'PASS' and report.get('calibrationOnly') is False,
            'HistoryHelper behavior replay is failed or calibration-only')
    require(reference.is_file() and package_build13.sha(reference.read_bytes()) == HISTORYHELPER_BASELINE_SHA
            and Path(report.get('referenceCore', {}).get('path', '')).resolve() == reference
            and report['referenceCore'].get('sha256') == HISTORYHELPER_BASELINE_SHA,
            'HistoryHelper behavior reference differs from the frozen pre-HistoryHelper core')
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == core_sha
            and Path(report.get('candidateCore', {}).get('path', '')).resolve() == candidate
            and report['candidateCore'].get('sha256') == core_sha,
            'HistoryHelper behavior candidate differs from the release-consumed core bytes')
    require(core_report.get('historyHelperReferenceDexSha256') == HISTORYHELPER_BASELINE_SHA
            and core_report.get('historyHelperReference', {}).get('canonicalTreeEquality') is True
            and core_report['historyHelperReference'].get('classCount') ==
                core_report['historyHelperReference'].get('rebuiltClassCount'),
            'HistoryHelper frozen reference is not the canonical pre-HistoryHelper rebuild')
    require(report.get('caseCount') == HISTORYHELPER_CASES
            and report.get('stepCount') == HISTORYHELPER_CASES
            and report.get('assertionCount') == HISTORYHELPER_ASSERTIONS,
            'HistoryHelper replay case or assertion inventory differs from the reviewed set')
    require(report.get('independentExpected', {}).get('status') == 'PASS'
            and report['independentExpected'].get('failures') == []
            and report.get('differential', {}).get('status') == 'PASS'
            and report['differential'].get('differences') == [],
            'HistoryHelper expected behavior or reference/candidate differential failed')
    require(set(report.get('sourceOwned', {})) == HISTORYHELPER_OWNERS_INTERNAL
            and all(report['sourceOwned'].values()),
            'HistoryHelper owner was not spliced from source')
    negatives, rows = report.get('negativeControls', {}), report.get('negativeControlResults', [])
    require(negatives.get('status') == 'PASS' and negatives.get('count') == len(HISTORYHELPER_NEGATIVES)
            and negatives.get('allDetected') is True
            and set(negatives.get('names', [])) == HISTORYHELPER_NEGATIVES
            and {row.get('name') for row in rows} == HISTORYHELPER_NEGATIVES
            and len(rows) == len(HISTORYHELPER_NEGATIVES)
            and all(row.get('detected') is True and row.get('candidateDexMutated') is False
                    and row.get('sourceCoreSha256') == HISTORYHELPER_BASELINE_SHA for row in rows),
            'HistoryHelper negative controls did not detect every mutation')
    source = report.get('historyHelperSource', {})
    require(source.get('dynamicCandidateDexSha256') == core_sha
            and source.get('dynamicCandidateUnmodified') is True
            and source.get('completeDexReplay') is True
            and source.get('staticProjectionOnly') is False,
            'HistoryHelper behavior was not replayed from the unmodified complete candidate DEX')
    require(report.get('deviceTestsExecuted') is False and report.get('networkExecuted') is False
            and report.get('androidArtExecuted') is False,
            'HistoryHelper runner crossed its device/network/runtime boundary')
    require(set(report.get('sourceHashes', {})) == set(HISTORYHELPER_RUNNER_SOURCES),
            'HistoryHelper runner source inventory is incomplete')
    for name, digest in report['sourceHashes'].items():
        path = Path(root) / name
        require(path.is_file() and driver.sha(path) == digest,
                'HistoryHelper runner source changed: ' + name)
    origins = report.get('actualCoreOrigins', {})
    for side, expected in (('reference', HISTORYHELPER_BASELINE_SHA), ('candidate', core_sha)):
        require(origins.get(side, {}).get('dexSha256') == expected
                and set(origins[side].get('origin', {})) == HISTORYHELPER_OWNERS_INTERNAL,
                'HistoryHelper ' + side + ' origin did not use the complete exact DEX bytes')
    observations = report.get('behaviorObservations', {})
    require(set(observations) == {'reference', 'candidate'},
            'HistoryHelper observations omit a replay side')
    for side, row in observations.items():
        path = Path(row.get('observations', ''))
        require(path.is_file() and driver.sha(path) == row.get('observationsSha256')
                and row.get('caseCount') == HISTORYHELPER_CASES,
                'HistoryHelper ' + side + ' behavior observation provenance differs')
    commands = report.get('commands', [])
    require(commands and all(row.get('exitCode') == 0 and row.get('timedOut') is False
                             and Path(row['log']).is_file() for row in commands),
            'HistoryHelper runner command evidence is incomplete')
    return {'status': 'PASS', 'candidateCoreSha256': core_sha,
            'referenceCoreSha256': HISTORYHELPER_BASELINE_SHA,
            'caseCount': HISTORYHELPER_CASES, 'assertionCount': HISTORYHELPER_ASSERTIONS,
            'independentExpected': True, 'differential': True, 'completeDexReplay': True,
            'negativeControlsDetected': len(rows), 'targetOriginsVerified': True,
            'deviceTestsExecuted': False, 'networkExecuted': False}


def run_historyhelper_regression(ctx, core_report, core):
    runner = ctx.root / 'host/tests/core_historyhelper_check.py'
    require(runner.is_file(), 'Independent HistoryHelper behavior runner is missing')
    report_path = ctx.out / 'reports/actual-historyhelper-regression.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(core_report['artifact'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(core),
            'HistoryHelper behavior candidate file differs from release bytes')
    require(Path(core_report.get('historyHelperReferenceArtifact', '')).is_file(),
            'Frozen HistoryHelper behavior reference is missing')
    with tempfile.TemporaryDirectory(prefix='rev-kore-historyhelper-final-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-historyhelper-')
                and not any(work.iterdir()),
                'HistoryHelper replay work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'historyhelper-regression-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--reference-core', core_report['historyHelperReferenceArtifact'],
                     '--candidate-core', candidate, '--work', work, '--report', report_path,
                     '--config', config], 'release13-historyhelper-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_historyhelper_regression(report, core_report, core, ctx.root)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_roomdata_regression(report, core_report, core, root):
    """Reject a stale, unbound or calibration-only RoomDataManger replay."""
    core_sha = package_build13.sha(core)
    candidate = Path(core_report['artifact']).resolve()
    reference = Path(core_report.get('roomDataReferenceArtifact', '')).resolve()
    require(report.get('status') == 'PASS' and report.get('calibrationOnly') is False,
            'RoomDataManger behavior replay is failed or calibration-only')
    require(reference.is_file() and package_build13.sha(reference.read_bytes()) == ROOMDATA_BASELINE_SHA
            and Path(report.get('referenceCore', {}).get('path', '')).resolve() == reference
            and report['referenceCore'].get('sha256') == ROOMDATA_BASELINE_SHA,
            'RoomDataManger behavior reference differs from the frozen pre-RoomDataManger core')
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == core_sha
            and Path(report.get('candidateCore', {}).get('path', '')).resolve() == candidate
            and report['candidateCore'].get('sha256') == core_sha,
            'RoomDataManger behavior candidate differs from the release-consumed core bytes')
    require(core_report.get('roomDataReferenceDexSha256') == ROOMDATA_BASELINE_SHA
            and core_report.get('roomDataReference', {}).get('canonicalTreeEquality') is True
            and core_report['roomDataReference'].get('classCount') ==
                core_report['roomDataReference'].get('rebuiltClassCount'),
            'RoomDataManger frozen reference is not the canonical pre-RoomDataManger rebuild')
    require(report.get('caseCount') == ROOMDATA_CASES
            and report.get('stepCount') == ROOMDATA_CASES
            and report.get('assertionCount') == ROOMDATA_ASSERTIONS,
            'RoomDataManger replay case or assertion inventory differs from the reviewed set')
    require(report.get('independentExpected', {}).get('status') == 'PASS'
            and report['independentExpected'].get('failures') == []
            and report.get('differential', {}).get('status') == 'PASS'
            and report['differential'].get('differences') == [],
            'RoomDataManger expected behavior or reference/candidate differential failed')
    require(set(report.get('sourceOwned', {})) == ROOMDATA_OWNERS_INTERNAL
            and all(report['sourceOwned'].values()),
            'RoomDataManger owner was not spliced from source')
    negatives, rows = report.get('negativeControls', {}), report.get('negativeControlResults', [])
    require(negatives.get('status') == 'PASS' and negatives.get('count') == len(ROOMDATA_NEGATIVES)
            and negatives.get('allDetected') is True
            and set(negatives.get('names', [])) == ROOMDATA_NEGATIVES
            and {row.get('name') for row in rows} == ROOMDATA_NEGATIVES
            and len(rows) == len(ROOMDATA_NEGATIVES)
            and all(row.get('detected') is True and row.get('candidateDexMutated') is False
                    and row.get('sourceCoreSha256') == ROOMDATA_BASELINE_SHA for row in rows),
            'RoomDataManger negative controls did not detect every mutation')
    source = report.get('roomDataSource', {})
    require(source.get('dynamicCandidateDexSha256') == core_sha
            and source.get('dynamicCandidateUnmodified') is True
            and source.get('completeDexReplay') is True
            and source.get('staticProjectionOnly') is False,
            'RoomDataManger behavior was not replayed from the unmodified complete candidate DEX')
    require(report.get('deviceTestsExecuted') is False and report.get('networkExecuted') is False
            and report.get('androidArtExecuted') is False,
            'RoomDataManger runner crossed its device/network/runtime boundary')
    require(set(report.get('sourceHashes', {})) == set(ROOMDATA_RUNNER_SOURCES),
            'RoomDataManger runner source inventory is incomplete')
    for name, digest in report['sourceHashes'].items():
        path = Path(root) / name
        require(path.is_file() and driver.sha(path) == digest,
                'RoomDataManger runner source changed: ' + name)
    origins = report.get('actualCoreOrigins', {})
    for side, expected in (('reference', ROOMDATA_BASELINE_SHA), ('candidate', core_sha)):
        require(origins.get(side, {}).get('dexSha256') == expected
                and set(origins[side].get('origin', {})) == ROOMDATA_OWNERS_INTERNAL,
                'RoomDataManger ' + side + ' origin did not use the complete exact DEX bytes')
    observations = report.get('behaviorObservations', {})
    require(set(observations) == {'reference', 'candidate'},
            'RoomDataManger observations omit a replay side')
    for side, row in observations.items():
        path = Path(row.get('observations', ''))
        require(path.is_file() and driver.sha(path) == row.get('observationsSha256')
                and row.get('caseCount') == ROOMDATA_CASES,
                'RoomDataManger ' + side + ' behavior observation provenance differs')
    commands = report.get('commands', [])
    require(commands and all(row.get('exitCode') == 0 and row.get('timedOut') is False
                             and Path(row['log']).is_file() for row in commands),
            'RoomDataManger runner command evidence is incomplete')
    return {'status': 'PASS', 'candidateCoreSha256': core_sha,
            'referenceCoreSha256': ROOMDATA_BASELINE_SHA,
            'caseCount': ROOMDATA_CASES, 'assertionCount': ROOMDATA_ASSERTIONS,
            'independentExpected': True, 'differential': True, 'completeDexReplay': True,
            'negativeControlsDetected': len(rows), 'targetOriginsVerified': True,
            'deviceTestsExecuted': False, 'networkExecuted': False}


def run_roomdata_regression(ctx, core_report, core):
    runner = ctx.root / 'host/tests/core_roomdata_check.py'
    require(runner.is_file(), 'Independent RoomDataManger behavior runner is missing')
    report_path = ctx.out / 'reports/actual-roomdata-regression.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(core_report['artifact'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(core),
            'RoomDataManger behavior candidate file differs from release bytes')
    require(Path(core_report.get('roomDataReferenceArtifact', '')).is_file(),
            'Frozen RoomDataManger behavior reference is missing')
    with tempfile.TemporaryDirectory(prefix='rev-kore-roomdata-final-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-roomdata-')
                and not any(work.iterdir()),
                'RoomDataManger replay work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'roomdata-regression-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--reference-core', core_report['roomDataReferenceArtifact'],
                     '--candidate-core', candidate, '--work', work, '--report', report_path,
                     '--config', config], 'release13-roomdata-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_roomdata_regression(report, core_report, core, ctx.root)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_vodinfo_regression(report, core_report, core, root, work):
    source = core_report['vodInfoSource']
    candidate_sha = package_build13.sha(core)
    reference_sha = patch_core13.S1_VODINFO_BASELINE_SHA
    require(report.get('status') == 'PASS' and report.get('calibrationOnly') is False
            and source['candidateCoreSha256'] == report.get('candidateCoreSha256') == candidate_sha
            and source['referenceSha256'] == report.get('referenceCoreSha256') == reference_sha
            and candidate_sha != reference_sha, 'VodInfo candidate or reference is unbound or calibration-only')
    gate = report.get('staticGate', {})
    require(gate.get('status') == 'PASS' and gate.get('targetChanged') is True
            and set(gate.get('changedOwners', [])) == {VODINFO, SEARCH_SMALI_OWNER[:-6]}
            and gate.get('preservedOwnerCount') == 510
            and {owner: set(methods) for owner, methods in
                 gate.get('playableDetailChangedMethods', {}).items()}
                == {SEARCH_SMALI_OWNER[:-6]: PLAYABLEDETAIL_METHODS}
            and gate.get('changedMethods') == source['changedMethods'] == sorted(patch_core13.VODINFO_METHODS)
            and gate.get('methodAbiPreserved') is True and gate.get('dependencyClassesIdentical') is True
            and gate.get('methodCount') == 6 and len(gate.get('referenceFieldDeclarations', [])) == 29
            and gate['referenceFieldDeclarations'] == gate.get('candidateFieldDeclarations'),
            'VodInfo replay changed a frozen declaration, method or owner')
    require(report.get('caseCount') == VODINFO_CASES and report.get('assertionCount') == VODINFO_ASSERTIONS
            and report.get('methodCoverage') == VODINFO_COVERAGE and report.get('profileFieldCount') == 14
            and report.get('independentExpected') == dict(status='PASS', assertionCount=VODINFO_ASSERTIONS, failures=[])
            and report.get('differential') == dict(status='PASS', caseCount=VODINFO_CASES, differences=[])
            and report.get('targetOriginsVerified') is True and report.get('noTargetShadows') is True
            and all(report.get(k) is False for k in ('androidArtExecuted', 'deviceTestsExecuted', 'networkExecuted')),
            'VodInfo coverage, provenance or differential failed')
    require(report.get('sourceHashes') == {name: driver.sha(root / name) for name in VODINFO_RUNNER_SOURCES},
            'VodInfo runner source inventory changed')
    verify_file_records(report['inputsAndTools'], 'VodInfo runner')
    verify_target_origins(report, dict.fromkeys(('reference', 'candidate'), VODINFO_CLASSES))
    origins = report['actualCoreOrigins']
    observations = report['behaviorObservations']
    for side, dex, digest in (('reference', source['referenceArtifact'], reference_sha),
                              ('candidate', core_report['artifact'], candidate_sha)):
        origin, row = origins[side], observations[side]
        jar = work / side / 'actual.jar'
        require(report[side + 'Core'] == dict(path=str(Path(dex).resolve()), sha256=digest)
                and driver.sha(Path(dex)) == origin['fullDexSha256'] == digest
                and origin['completeDexReplay'] is True and origin['fullDexClassCount'] == 512
                and set(origin['owners']) == VODINFO_CLASSES and origin['convertedClassCount'] == 9
                and origin['jar'] == row['targetCodeSource'] == str(jar)
                and driver.sha(jar.parent / 'selected.dex') == origin['selectedDexSha256'],
                'VodInfo ' + side + ' replay does not match the actual DEX or JAR')
        replay = work / ('replay-' + side)
        for path_key, hash_key, name in (('observations', 'observationsSha256', 'observations.json'),
                                         ('fixturePath', 'fixtureSha256', 'fixtures.json'),
                                         ('origins', 'originsSha256', 'origins.json')):
            require(row[path_key] == str(replay / name) and driver.sha(replay / name) == row[hash_key],
                    'VodInfo ' + side + ' replay file differs: ' + name)
        proof = json.loads((replay / 'origins.json').read_text())
        require(proof == row['originsReport'] and proof['targetOriginsVerified'] is True
                and proof['isolatedPlatformParent'] is True and proof['expectedJar'] == str(jar)
                and proof['origins'] == {name.replace('/', '.'): str(jar) for name in VODINFO_CLASSES},
                'VodInfo ' + side + ' JVM loaded classes from another origin')
        require(row['fixtureSha256'] == VODINFO_FIXTURE_SHA and row['caseCount'] == VODINFO_CASES
                and row['normalized'] == json.loads((replay / 'observations.json').read_text())
                and [item['name'] for item in row['normalized']] == report['caseNames']
                == [item['name'] for item in json.loads((replay / 'fixtures.json').read_text())],
                'VodInfo ' + side + ' actual observations or fixture inventory differs')
    targets = {side: origins[side]['origin'][VODINFO] for side in ('reference', 'candidate')}
    require(targets['candidate']['smaliSha256'] == source['finalOwnerSha256']
            and targets['candidate']['classBytecodeSha256'] != targets['reference']['classBytecodeSha256']
            and observations['candidate']['normalized'] == observations['reference']['normalized'],
            'VodInfo candidate source, executed bytecode or results differ from the contract')
    controls = report.get('negativeControls', [])
    require(len(controls) == len(VODINFO_NEGATIVES) and {r['name'] for r in controls} == VODINFO_NEGATIVES
            and all(r['detected'] is True and r['failures'] and r['candidateDexMutated'] is False
                    and r['targetOriginsVerified'] is True and r['sourceCoreSha256'] == reference_sha
                    and r['candidateCoreSha256'] == candidate_sha for r in controls),
            'VodInfo bytecode negative controls incomplete')
    commands = report.get('commands', [])
    require({'reference-jvm', 'candidate-jvm', *('mutant-' + name + '-jvm' for name in VODINFO_NEGATIVES)}
            <= {row['label'] for row in commands}
            and all(row['exitCode'] == 0 and row['timedOut'] is False for row in commands),
            'VodInfo replay command evidence incomplete')
    return dict(status='PASS', referenceCoreSha256=reference_sha, candidateCoreSha256=candidate_sha,
                caseCount=VODINFO_CASES, assertionCount=VODINFO_ASSERTIONS, methodCoverage=VODINFO_COVERAGE,
                targetOriginsVerified=True, negativeControls=sorted(VODINFO_NEGATIVES),
                targetClassSha256={side: row['classBytecodeSha256'] for side, row in targets.items()})


def run_vodinfo_regression(ctx, core_report, core):
    runner = ctx.root / 'host/tests/core_vodinfo_check.py'
    reports = ctx.out / 'reports'
    path = reports / 'actual-vodinfo-regression.json'
    with tempfile.TemporaryDirectory(prefix='rev-kore-vodinfo-final-', dir='/tmp') as directory:
        folder = Path(directory).resolve()
        work, raw = folder / 'work', folder / 'report.json'
        evidence = ctx.out / 'vodinfo-regression-evidence' / folder.name
        try:
            ctx.run([sys.executable, '-B', runner, '--reference-core', core_report['vodInfoSource']['referenceArtifact'],
                     '--candidate-core', core_report['artifact'], '--work', work, '--report', raw,
                     '--config', reports / 'regression-paths.json'], 'release13-vodinfo-regression')
        finally:
            if raw.is_file():
                shutil.copy2(raw, path)
            if work.is_dir():
                shutil.copytree(work, evidence)
        report = json.loads(path.read_text())
        result = verify_vodinfo_regression(report, core_report, core, ctx.root, work)
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        result.update(report=str(path), evidenceDirectory=str(evidence))
    return result


def verify_playabledetail_regression(report, core_report, core, root, work=None):
    """Reject a stale, unbound or non-differential hasPlayableDetail replay."""
    core_sha = package_build13.sha(core)
    source = core_report.get('playableDetailSource', {})
    require(report.get('status') == 'PASS' and report.get('failures') == [],
            'PlayableDetail behavior differential failed')
    reference = Path(core_report.get('playableDetailReferenceArtifact', ''))
    require(report.get('referenceDexSha256') == source.get('referenceSha256')
            == PLAYABLEDETAIL_BASELINE_SHA and reference.is_file()
            and driver.sha(reference) == PLAYABLEDETAIL_BASELINE_SHA,
            'PlayableDetail behavior reference differs from the frozen S1-13 core')
    candidate = Path(core_report.get('artifact', ''))
    require(report.get('candidateDexSha256') == source.get('candidateCoreSha256') == core_sha
            and candidate.is_file() and driver.sha(candidate) == core_sha,
            'PlayableDetail behavior candidate differs from the release-consumed core bytes')
    require(report.get('referenceDexSha256') != report.get('candidateDexSha256'),
            'PlayableDetail candidate equals the pre-migration reference')
    require(report.get('caseCount') == PLAYABLEDETAIL_CASES
            and report.get('assertionCount') == PLAYABLEDETAIL_ASSERTIONS,
            'PlayableDetail behavior case/assertion count differs from the frozen contract')
    require(all(report.get(key) is False for key in
                ('deviceTestsExecuted', 'networkExecuted', 'pluginExecuted', 'androidArtExecuted')),
            'PlayableDetail replay crossed its runtime boundary')
    cases = report.get('cases') or []
    require(len(cases) == PLAYABLEDETAIL_CASES
            and all(isinstance(row, dict) and 'candidateObserved' in row for row in cases),
            'PlayableDetail behavior replay lacks both-side candidate observations')

    def observation_matches(row, key):
        observed = row.get(key)
        return (isinstance(observed, dict)
                and {name: value for name, value in observed.items() if name != 'name'}
                == row.get('expected')
                and observed.get('name', row.get('name')) == row.get('name'))

    require(all(observation_matches(row, 'observed')
                and observation_matches(row, 'candidateObserved') for row in cases),
            'PlayableDetail behavior replay did not reproduce every recorded expectation')
    replays = report.get('replays')
    require(isinstance(replays, dict), 'PlayableDetail behavior replay lacks both-side replay provenance')
    for side, dex_sha in (('reference', report.get('referenceDexSha256')),
                          ('candidate', report.get('candidateDexSha256'))):
        row = replays.get(side)
        require(isinstance(row, dict),
                'PlayableDetail behavior replay lacks ' + side + ' replay provenance')
        require(row.get('dexSha256') == dex_sha,
                'PlayableDetail behavior ' + side + ' replay DEX differs from its fixed DEX digest')
        digest = row.get('jarSha256')
        require(isinstance(digest, str) and len(digest) == 64
                and all(char in '0123456789abcdef' for char in digest),
                'PlayableDetail behavior ' + side + ' replay JAR digest is not a valid SHA-256')
        require(row.get('targetOriginsVerified') is True and row.get('gsonOriginVerified') is True,
                'PlayableDetail behavior ' + side + ' class or Gson origins were not verified')
        origins = row.get('origins')
        require(isinstance(origins, dict)
                and set(origins) == PLAYABLEDETAIL_CLASSES | {'com.google.gson.Gson'},
                'PlayableDetail behavior ' + side + ' origin owner set differs')
    require(replays['reference']['jarSha256'] != replays['candidate']['jarSha256'],
            'PlayableDetail behavior reference and candidate replay JAR digests are not distinct')
    if work is not None:
        work = Path(work)
        library = (work / 'libraries' / 'libs.jar').resolve()
        require(library.is_file() and driver.sha(library) == report.get('libraryJarSha256'),
                'PlayableDetail behavior library JAR differs from the actual work file')
        for side, directory, digest in (('reference', 'reference-core', replays['reference']['jarSha256']),
                                        ('candidate', 'candidate-core', replays['candidate']['jarSha256'])):
            jar = (work / directory / 'actual.jar').resolve()
            require(jar.is_file() and driver.sha(jar) == digest,
                    'PlayableDetail behavior ' + side + ' replay JAR differs from the actual work file')
            row = replays[side]
            origins = row['origins']
            require(Path(row.get('expectedJar', '')).resolve() == jar
                    and all(Path(origins[name]).resolve() == jar for name in PLAYABLEDETAIL_CLASSES)
                    and Path(origins['com.google.gson.Gson']).resolve() == library,
                    'PlayableDetail behavior ' + side + ' origin paths differ from the work JARs')
    controls = report.get('negativeControls') or []
    require(len(controls) == len(PLAYABLEDETAIL_NEGATIVES)
            and {row.get('name') for row in controls} == PLAYABLEDETAIL_NEGATIVES
            and all(row.get('detected') is True and row.get('divergedCount', 0) > 0 for row in controls),
            'PlayableDetail bytecode negative controls did not detect every mutation')
    require(report.get('sourceHashes') == playabledetail_source_hashes(root),
            'PlayableDetail runner source inventory changed')
    require(all(report.get(key) is True for key in
                ('referenceDexUnchanged', 'candidateDexUnchanged', 'dependencyApkUnchanged',
                 'sourceHashesUnchanged')),
            'PlayableDetail replay inputs were not proven unchanged')
    return {'status': 'PASS', 'referenceDexSha256': PLAYABLEDETAIL_BASELINE_SHA,
            'candidateCoreSha256': core_sha, 'caseCount': PLAYABLEDETAIL_CASES,
            'assertionCount': PLAYABLEDETAIL_ASSERTIONS,
            'replays': {side: {'dexSha256': replays[side]['dexSha256'],
                               'jarSha256': replays[side]['jarSha256'],
                               'targetOriginsVerified': True,
                               'gsonOriginVerified': True}
                        for side in ('reference', 'candidate')},
            'negativeControls': {row['name']: row['divergedCount'] for row in controls},
            'fixtureSha256': report.get('fixtureSha256'),
            'runnerSha256': driver.sha(Path(root) / 'host/tests/core_playabledetail_check.py'),
            'dependencyApkSha256': report.get('dependencyApkSha256'),
            'deviceTestsExecuted': False, 'networkExecuted': False,
            'pluginExecuted': False, 'androidArtExecuted': False}


def run_playabledetail_regression(ctx, core_report, core):
    runner = ctx.root / 'host/tests/core_playabledetail_check.py'
    require(runner.is_file(), 'Independent PlayableDetail behavior runner is missing')
    reports = ctx.out / 'reports'
    path = reports / 'actual-playabledetail-regression.json'
    config = reports / 'regression-paths.json'
    candidate = Path(core_report['artifact'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(core),
            'PlayableDetail behavior candidate file differs from release bytes')
    reference = Path(core_report['playableDetailReferenceArtifact'])
    require(reference.is_file() and driver.sha(reference) == PLAYABLEDETAIL_BASELINE_SHA,
            'Frozen S1-13 PlayableDetail behavior reference is missing')
    with tempfile.TemporaryDirectory(prefix='rev-kore-playabledetail-final-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-playabledetail-')
                and not any(work.iterdir()),
                'PlayableDetail replay work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'playabledetail-regression-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--reference-core', reference, '--candidate-core', candidate,
                     '--work', work, '--report', path, '--config', config, '--negatives'],
                    'release13-playabledetail-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(path.read_text())
        result = verify_playabledetail_regression(report, core_report, core, ctx.root, work=work)
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        result.update(report=str(path), evidenceDirectory=str(evidence))
    return result


def run_search_regression(ctx, core_report, core):
    runner = ctx.root / 'host/tests/core_search_check.py'
    require(runner.is_file(), 'Independent search behavior runner is missing')
    report_path = ctx.out / 'reports/actual-search-regression.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(core_report['artifact'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(core),
            'Search behavior candidate file differs from release bytes')
    reference = Path(core_report['referenceArtifact'])
    require(reference.is_file() and package_build13.sha(reference.read_bytes()) == patch_core13.S1_BASELINE_SHA,
            'Frozen S1-0 search behavior reference is missing')
    with tempfile.TemporaryDirectory(prefix='rev-kore-search-final-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-search-')
                and not any(work.iterdir()), 'Search replay work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'search-regression-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--reference-dex', reference, '--candidate-dex', candidate,
                     '--work', work, '--report', report_path, '--config', config, '--negatives'],
                    'release13-search-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_search_regression(report, core_report, core, ctx.root, work=work)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_search_regression(report, core_report, core, root, work=None):
    """Reject a stale, unbound or non-differential search behavior replay."""
    core_sha = package_build13.sha(core)
    require(report.get('status') == 'PASS' and report.get('failures') == [],
            'Search behavior differential failed')
    reference = Path(core_report['referenceArtifact'])
    require(report.get('referenceDexSha256') == patch_core13.S1_BASELINE_SHA and reference.is_file()
            and package_build13.sha(reference.read_bytes()) == patch_core13.S1_BASELINE_SHA,
            'Search behavior reference differs from the frozen S1-0 core')
    candidate = Path(core_report['artifact'])
    require(report.get('candidateDexSha256') == core_sha and candidate.is_file()
            and package_build13.sha(candidate.read_bytes()) == core_sha,
            'Search behavior candidate differs from the release-consumed core bytes')
    require(report.get('caseCount') == SEARCH_CASES and report.get('assertionCount') == SEARCH_ASSERTIONS,
            'Search behavior case/assertion count differs from the frozen contract')
    require(report.get('deviceTestsExecuted') is False and report.get('networkExecuted') is False
            and report.get('pluginExecuted') is False,
            'Search runner crossed its device/network/plugin boundary')
    cases = report.get('cases') or []
    require(len(cases) == SEARCH_CASES
            and all(isinstance(row, dict) and 'candidateObserved' in row for row in cases),
            'Search behavior replay lacks both-side candidate observations')
    require(all(row.get('expected') == row.get('observed') == row.get('candidateObserved')
                for row in cases),
            'Search behavior replay did not reproduce every recorded expectation')
    replays = report.get('replays')
    require(isinstance(replays, dict), 'Search behavior replay lacks both-side replay provenance')
    for side, dex_sha in (('reference', report.get('referenceDexSha256')),
                          ('candidate', report.get('candidateDexSha256'))):
        row = replays.get(side)
        require(isinstance(row, dict),
                'Search behavior replay lacks ' + side + ' replay provenance')
        require(row.get('dexSha256') == dex_sha,
                'Search behavior ' + side + ' replay DEX differs from its fixed DEX digest')
        digest = row.get('jarSha256')
        require(isinstance(digest, str) and len(digest) == 64
                and all(char in '0123456789abcdef' for char in digest),
                'Search behavior ' + side + ' replay JAR digest is not a valid SHA-256')
        require(row.get('targetOriginsVerified') is True,
                'Search behavior ' + side + ' target origins were not verified')
    reference_jar = replays['reference']['jarSha256']
    candidate_jar = replays['candidate']['jarSha256']
    require(reference_jar != candidate_jar,
            'Search behavior reference and candidate replay JAR digests are not distinct')
    if work is not None:
        work = Path(work)
        for side, directory, digest in (('reference', 'core', reference_jar),
                                        ('candidate', 'candidate-core', candidate_jar)):
            jar = work / directory / 'actual.jar'
            require(jar.is_file() and package_build13.sha(jar.read_bytes()) == digest,
                    'Search behavior ' + side + ' replay JAR differs from the actual work file')
    controls = report.get('negativeControls') or []
    require(len(controls) == len(SEARCH_NEGATIVES)
            and {row.get('name') for row in controls} == SEARCH_NEGATIVES
            and all(row.get('detected') is True and row.get('divergedCount', 0) > 0 for row in controls),
            'Search bytecode negative controls did not detect every mutation')
    runner = Path(root) / 'host/tests/core_search_check.py'
    return {'status': 'PASS', 'referenceDexSha256': patch_core13.S1_BASELINE_SHA,
            'candidateCoreSha256': core_sha, 'caseCount': SEARCH_CASES,
            'assertionCount': SEARCH_ASSERTIONS,
            'replays': {side: {'dexSha256': replays[side]['dexSha256'],
                               'jarSha256': replays[side]['jarSha256'],
                               'targetOriginsVerified': True}
                        for side in ('reference', 'candidate')},
            'negativeControls': {row['name']: row['divergedCount'] for row in controls},
            'fixtureSha256': report.get('fixtureSha256'),
            'runnerSha256': package_build13.sha(runner.read_bytes()),
            'dependencyApkSha256': report.get('dependencyApkSha256'),
            'deviceTestsExecuted': False, 'networkExecuted': False, 'pluginExecuted': False}


def verify_ui_source(report, ui, root):
    """Gate the source-config seam: the three owners exist only here, two methods delegate."""
    require(report.get('status') == 'PASS', 'UI source build did not pass')
    require(package_build13.sha(ui) == report['dexSha256'], 'UI bytes differ from the reported build')
    store = report.get('lineStore', {})
    require(store.get('preferenceKey') == 'api_line_list', 'Source-config preference key changed')
    require(set(store.get('owners', [])) == set(patch_ui13.LINE_STORE_OWNERS),
            'Source-config owner set differs from the staged seam')
    require(store.get('viewModelMethodsDelegating') == len(patch_ui13.LINE_STORE_METHODS),
            'ViewModel does not delegate both source-config methods')
    require({row['method'] for row in store.get('methodMigrations', [])} == SOURCELINE_VIEWMODEL_METHODS
            and all(row['resolution'] == 'source-owner-delegation' for row in store['methodMigrations']),
            'Source-config ViewModel migration set differs')
    for name in patch_ui13.LINE_STORE_JAVA:
        digest = report['sourceSha256'].get(name)
        require(digest is not None and package_build13.sha((Path(root) / name).read_bytes()) == digest,
                'Source-config Java input changed: ' + name)
    require(report['sourceSha256'].get(patch_ui13.HAWK_STUB) ==
            package_build13.sha((Path(root) / patch_ui13.HAWK_STUB).read_bytes()),
            'Source-config compile stub changed')
    visibility = report.get('sourceVisibility', {})
    require(visibility.get('owner') == patch_ui13.SOURCE_VISIBILITY_OWNER
            and visibility.get('javaSource') == patch_ui13.SOURCE_VISIBILITY_JAVA
            and visibility.get('compileStub') == patch_ui13.SOURCE_VISIBILITY_STUB
            and visibility.get('compileStubExcludedFromDex') is True,
            'SourceVisibility owner/source/stub contract changed')
    require(visibility.get('methodMigration', {}).get('method') == SOURCE_VISIBILITY_METHOD
            and visibility.get('methodMigration', {}).get('resolution') ==
                patch_ui13.SOURCE_VISIBILITY_RESOLUTION
            and visibility.get('methodMigration', {}).get('compiledMethodSha256'),
            'SourceVisibility target method migration differs')
    migrations = [row for row in report.get('methodMigrations', [])
                  if row.get('class') == patch_ui13.SOURCE_VISIBILITY_OWNER
                  and row.get('method') == SOURCE_VISIBILITY_METHOD]
    require(len(migrations) == 1 and migrations[0] == visibility['methodMigration'],
            'SourceVisibility migration inventory differs')
    for name in SOURCE_VISIBILITY_SOURCES:
        digest = report['sourceSha256'].get(name)
        require(digest is not None and package_build13.sha((Path(root) / name).read_bytes()) == digest,
                'SourceVisibility Java/stub input changed: ' + name)
    visibility_reference = Path(visibility.get('preSourceVisibilityDex', ''))
    require(visibility_reference.is_file()
            and package_build13.sha(visibility_reference.read_bytes()) ==
                visibility.get('preSourceVisibilityDexSha256'),
            'Pre-SourceVisibility reference DEX is missing or changed')
    search_view = report.get('sourceSearchView', {})
    require(search_view.get('owner') == SEARCH_VIEW_OWNER
            and search_view.get('javaSource') == patch_ui13.SEARCH_VIEW_JAVA
            and search_view.get('compileOnlyStubs') == list(patch_ui13.SEARCH_VIEW_STUBS)
            and search_view.get('compileStubExcludedFromDex') is True
            and set(search_view.get('migratedMethods', [])) == SEARCH_VIEW_METHODS
            and set(search_view.get('compiledMethodSha256', {})) == SEARCH_VIEW_METHODS,
            'SearchViewModel owner/source/stub/method contract changed')
    scheduler_migrations = search_view.get('methodMigrations') or []
    require(len(scheduler_migrations) == len(SEARCH_VIEW_METHODS)
            and {row.get('method') for row in scheduler_migrations} == SEARCH_VIEW_METHODS
            and all(row.get('class') == SEARCH_VIEW_OWNER
                    and row.get('resolution') == patch_ui13.SEARCH_VIEW_RESOLUTION
                    and all(isinstance(row.get(name), str) and len(row.get(name)) == 64
                            for name in ('originalCanonicalSha256', 'compiledMethodSha256',
                                         'mergedCanonicalSha256'))
                    for row in scheduler_migrations),
            'SearchViewModel scheduler method migrations differ')
    for name in SEARCH_VIEW_SOURCES:
        digest = report['sourceSha256'].get(name)
        require(digest is not None and package_build13.sha((Path(root) / name).read_bytes()) == digest,
                'SearchViewModel Java/stub input changed: ' + name)
    search_reference = Path(search_view.get('preSearchViewDex', ''))
    require(search_reference.is_file()
            and package_build13.sha(search_reference.read_bytes()) ==
                search_view.get('preSearchViewDexSha256'),
            'Pre-SearchViewModel reference DEX is missing or changed')
    ui_state = report.get('sourceSearchUiState', {})
    require(ui_state.get('owner') == 'L' + UI_STATE_CLASS_OWNER + ';'
            and ui_state.get('javaSource') == patch_ui13.UI_STATE_JAVA
            and ui_state.get('compileOnlyStubs') == list(patch_ui13.UI_STATE_STUBS)
            and ui_state.get('compileStubExcludedFromDex') is True
            and set(ui_state.get('frozenSyntheticMethods', [])) == UI_STATE_FROZEN_METHODS
            and set(ui_state.get('migratedMethods', [])) == UI_STATE_METHODS
            and set(ui_state.get('compiledMethodSha256', {})) == UI_STATE_METHODS
            and ui_state.get('fieldCount') == UI_STATE_FIELDS,
            'SearchUiState owner/source/stub/method/field contract changed')
    require(set(patch_ui13.UI_STATE_METHODS) == UI_STATE_METHODS
            and len(UI_STATE_METHODS) == UI_STATE_METHOD_COUNT
            and not UI_STATE_METHODS & UI_STATE_FROZEN_METHODS,
            'SearchUiState member list diverges from the frozen state owner inventory')
    state_migrations = ui_state.get('methodMigrations') or []
    require(len(state_migrations) == UI_STATE_METHOD_COUNT
            and {row.get('method') for row in state_migrations} == UI_STATE_METHODS
            and all(row.get('class') == patch_ui13.UI_STATE_OWNER
                    and row.get('resolution') == patch_ui13.UI_STATE_RESOLUTION
                    and all(isinstance(row.get(name), str) and len(row.get(name)) == 64
                            for name in ('originalCanonicalSha256', 'compiledMethodSha256',
                                         'mergedCanonicalSha256'))
                    for row in state_migrations),
            'SearchUiState method migrations differ')
    for name in UI_STATE_SOURCES:
        digest = report['sourceSha256'].get(name)
        require(digest is not None and package_build13.sha((Path(root) / name).read_bytes()) == digest,
                'SearchUiState Java/stub input changed: ' + name)
    state_reference = Path(ui_state.get('preSearchUiStateDex', ''))
    require(state_reference.is_file()
            and package_build13.sha(state_reference.read_bytes()) ==
                ui_state.get('preSearchUiStateDexSha256'),
            'Pre-SearchUiState reference DEX is missing or changed')
    reference = Path(store.get('preLineStoreDex', ''))
    require(reference.is_file() and package_build13.sha(reference.read_bytes()) == store.get('preLineStoreDexSha256'),
            'Pre-line-store reference DEX is missing or changed')
    counts = report['classCounts']
    require(counts['candidate'] == counts['upstream'] + len(patch_ui13.OWN_HELPERS) + len(patch_ui13.LINE_STORE_OWNERS),
            'UI class count is not upstream plus the reviewed helper and source-config owners')
    allowed = patch_ui13.allowed_added_owners()
    require(all(row.split('|', 2)[1].split('->', 1)[0] in allowed for row in report['addedDeclarations']),
            'UI added a declaration outside the reviewed owner set')
    require(all(value <= 65536 for value in report['budget'].values()), 'UI DEX budget exceeded')
    method_migration = visibility['methodMigration']
    return {'status': 'PASS', 'uiDexSha256': report['dexSha256'],
            'uiDexPath': report['artifact'],
            'sourceConfigOwners': sorted(SOURCELINE_OWNERS),
            'viewModelDelegatingMethods': sorted(SOURCELINE_VIEWMODEL_METHODS),
            'preferenceKey': 'api_line_list',
            'preLineStoreDex': str(reference),
            'preLineStoreDexSha256': store['preLineStoreDexSha256'],
            'sourceVisibility': {'owner': patch_ui13.SOURCE_VISIBILITY_OWNER,
                                 'method': SOURCE_VISIBILITY_METHOD,
                                 'preSourceVisibilityDex': str(visibility_reference),
                                 'preSourceVisibilityDexSha256': visibility['preSourceVisibilityDexSha256'],
                                 'referenceMethodCanonicalSha256': method_migration['originalCanonicalSha256'],
                                 'candidateMethodCanonicalSha256': method_migration['mergedCanonicalSha256']},
            'sourceSearchView': {'owner': SEARCH_VIEW_OWNER,
                                 'methods': sorted(SEARCH_VIEW_METHODS),
                                 'preSearchViewDex': str(search_reference),
                                 'preSearchViewDexSha256': search_view['preSearchViewDexSha256'],
                                 'compiledMethodSha256': search_view['compiledMethodSha256'],
                                 'mergedMethodSha256': {row['method']: row['mergedCanonicalSha256']
                                                        for row in scheduler_migrations}},
            'sourceSearchUiState': {'owner': patch_ui13.UI_STATE_OWNER,
                                    'methods': sorted(UI_STATE_METHODS),
                                    'frozenMethods': sorted(UI_STATE_FROZEN_METHODS),
                                    'fields': UI_STATE_FIELDS,
                                    'preSearchUiStateDex': str(state_reference),
                                    'preSearchUiStateDexSha256': ui_state['preSearchUiStateDexSha256'],
                                    'compiledMethodSha256': ui_state['compiledMethodSha256'],
                                    'frozenMethodSha256': ui_state['frozenMethodSha256'],
                                    'mergedMethodSha256': {row['method']: row['mergedCanonicalSha256']
                                                           for row in state_migrations}},
            'classCounts': counts, 'sourceJavaInputs': list(patch_ui13.LINE_STORE_JAVA),
            'deviceTestsExecuted': False}


def verify_sourceline_regression(report, ui_source, ui, root):
    """Reject a stale or unbound source-config replay."""
    require(report.get('status') == 'PASS', 'Source-config replay is not PASS')
    require(report['candidateUi']['sha256'] == package_build13.sha(ui) == ui_source['uiDexSha256'],
            'Source-config replay candidate differs from the built UI DEX')
    require(report['referenceUi']['sha256'] == ui_source['preLineStoreDexSha256'],
            'Source-config replay reference differs from the pre-line-store DEX')
    # The runner reports dotted class names; the build tracks type descriptors.
    reported = {'L' + name.replace('.', '/') + ';' for name in report.get('sourceOwners', [])}
    require(reported == SOURCELINE_OWNERS, 'Source-config replay owner set differs')
    require(report.get('behaviourChecks', 0) >= 20, 'Source-config replay executed too few checks')
    gates = report.get('structuralGates', {})
    require(set(gates.get('candidateViewModelDelegates', [])) == SOURCELINE_VIEWMODEL_METHODS,
            'Source-config replay did not observe both delegations')
    require(gates.get('candidateViewModelOnlyTwoMethodsChanged') is True
            and gates.get('referenceViewModelInlinePreferencePreserved') is True,
            'Source-config structural gate did not hold')
    controls = report.get('negativeControls', {})
    require(controls.get('count') == len(SOURCELINE_MUTANTS) and controls.get('allDetected') is True,
            'Source-config negative controls are incomplete')
    require({row['name'] for row in controls.get('results', [])} == SOURCELINE_MUTANTS,
            'Source-config negative control names differ')
    require(all(row['detected'] for row in controls['results']), 'A source-config mutant escaped')
    for name, row in report.get('inventory', {}).items():
        require(Path(row['path']).is_file() and package_build13.sha(Path(row['path']).read_bytes()) == row['sha256'],
                'Source-config replay tool changed: ' + name)
    for boundary in ('deviceTestsExecuted', 'androidArtExecuted', 'networkExecuted'):
        require(report.get(boundary) is False, 'Source-config replay crossed its boundary: ' + boundary)
    return {'status': 'PASS', 'behaviourChecks': report['behaviourChecks'],
            'negativeControlsDetected': controls['count'], 'candidateUiSha256': report['candidateUi']['sha256'],
            'referenceUiSha256': report['referenceUi']['sha256'], 'structuralGates': gates,
            'deviceTestsExecuted': False, 'androidArtExecuted': False, 'networkExecuted': False}


def run_sourceline_regression(ctx, ui_source, ui):
    runner = ctx.root / 'host/tests/core_sourceline_check.py'
    require(runner.is_file(), 'Independent source-config behavior runner is missing')
    report_path = ctx.out / 'reports/actual-sourceline-regression.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(ui_source['uiDexPath'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(ui)
            == ui_source['uiDexSha256'], 'Source-config candidate differs from UI bytes')
    reference = Path(ui_source['preLineStoreDex'])
    require(reference.is_file(), 'Pre-line-store reference DEX is missing before replay')
    with tempfile.TemporaryDirectory(prefix='rev-kore-sourceline-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-sourceline-')
                and not any(work.iterdir()), 'Source-config work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'sourceline-regression-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--candidate-ui', ui_source['uiDexPath'], '--reference-ui', reference,
                     '--work', work, '--report', report_path, '--config', config],
                    'release13-sourceline-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_sourceline_regression(report, ui_source, ui, ctx.root)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_packaged_core(result, core_source, collection, history, sourcebean, appdata,
                         historyhelper, roomdata, search, vodinfo, playable):
    require(result['dexSha256']['core'] == core_source['coreDexSha256']
            == collection['candidateCoreSha256'] == history['candidateCoreSha256']
            == sourcebean['candidateCoreSha256'] == appdata['candidateCoreSha256']
            == historyhelper['candidateCoreSha256']
            == roomdata['candidateCoreSha256']
            == search['candidateCoreSha256']
            == vodinfo['candidateCoreSha256']
            == playable['candidateCoreSha256']
            and result['authentication']['finalHostAndCore'] is True,
            'Packaged/readback core differs from source-built and independently behavior-tested bytes')


def verify_visibility_regression(report, ui_source, ui, root):
    """Reject a stale or unbound source-visibility replay."""
    require(report.get('status') == 'PASS', 'Source-visibility replay is not PASS')
    visibility = ui_source['sourceVisibility']
    require(report['candidateOwner']['fullDexSha256'] == package_build13.sha(ui)
            == ui_source['uiDexSha256'], 'Source-visibility candidate differs from the built UI DEX')
    require(report['referenceOwner']['fullDexSha256'] == visibility['preSourceVisibilityDexSha256'],
            'Source-visibility reference differs from the pre-source-visibility DEX')
    require(report.get('owner') == patch_ui13.SOURCE_VISIBILITY
            and report.get('method') == SOURCE_VISIBILITY_METHOD,
            'Source-visibility replay owner/method differs')
    require(report['candidateOwner']['methodCanonicalSha256'] ==
            visibility['candidateMethodCanonicalSha256']
            and report['referenceOwner']['methodCanonicalSha256'] ==
            visibility['referenceMethodCanonicalSha256'],
            'Source-visibility replay method hash differs from the build migration')
    cases = report.get('caseNames') or []
    require(len(cases) > 0 and report.get('caseCount') == len(cases),
            'Source-visibility replay case inventory is empty or inconsistent')
    require(report.get('differential', {}).get('outputsEqual') is True
            and report.get('independentExpected', {}).get('status') == 'PASS',
            'Source-visibility reference/candidate behavior differs')
    controls = report.get('negativeControls', {})
    require(controls.get('count') == len(SOURCE_VISIBILITY_NEGATIVES)
            and controls.get('allDetected') is True,
            'Source-visibility negative controls are incomplete')
    require({row['name'] for row in controls.get('results', [])} == SOURCE_VISIBILITY_NEGATIVES,
            'Source-visibility negative control names differ')
    require(all(row['detected'] for row in controls['results']), 'A source-visibility mutant escaped')
    for name in SOURCE_VISIBILITY_RUNNER_SOURCES:
        digest = report.get('sourceHashes', {}).get(name)
        require(digest is not None and package_build13.sha((Path(root) / name).read_bytes()) == digest,
                'Source-visibility runner input changed: ' + name)
    for boundary in ('deviceTestsExecuted', 'androidArtExecuted', 'networkExecuted'):
        require(report.get(boundary) is False, 'Source-visibility replay crossed its boundary: ' + boundary)
    return {'status': 'PASS', 'caseCount': report['caseCount'], 'behaviorChecks': report['behaviorChecks'],
            'negativeControlsDetected': controls['count'],
            'candidateUiSha256': report['candidateOwner']['fullDexSha256'],
            'referenceUiSha256': report['referenceOwner']['fullDexSha256'],
            'deviceTestsExecuted': False, 'androidArtExecuted': False, 'networkExecuted': False}


def run_visibility_regression(ctx, ui_source, ui):
    runner = ctx.root / 'host/tests/ui_source_visibility_check.py'
    require(runner.is_file(), 'Independent source-visibility behavior runner is missing')
    report_path = ctx.out / 'reports/actual-ui-source-visibility.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(ui_source['uiDexPath'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(ui)
            == ui_source['uiDexSha256'], 'Source-visibility candidate differs from UI bytes')
    reference = Path(ui_source['sourceVisibility']['preSourceVisibilityDex'])
    require(reference.is_file(), 'Pre-source-visibility reference DEX is missing before replay')
    with tempfile.TemporaryDirectory(prefix='rev-kore-ui-source-visibility-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-ui-source-visibility-')
                and not any(work.iterdir()), 'Source-visibility work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'ui-source-visibility-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--candidate-ui', ui_source['uiDexPath'], '--reference-ui', reference,
                     '--work', work, '--report', report_path, '--config', config,
                     '--expected-reference-method-sha256',
                     ui_source['sourceVisibility']['referenceMethodCanonicalSha256'],
                     '--expected-candidate-method-sha256',
                     ui_source['sourceVisibility']['candidateMethodCanonicalSha256']],
                    'release13-ui-source-visibility-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_visibility_regression(report, ui_source, ui, ctx.root)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def run_search_scheduler_regression(ctx, ui_source, ui):
    runner = ctx.root / SEARCH_SCHEDULER_RUNNER
    require(runner.is_file(), 'Independent SearchViewModel scheduler behavior runner is missing')
    report_path = ctx.out / 'reports/actual-ui-search-scheduler.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(ui_source['uiDexPath'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(ui)
            == ui_source['uiDexSha256'], 'Scheduler candidate differs from UI bytes')
    reference = Path(ui_source['sourceSearchView']['preSearchViewDex'])
    require(reference.is_file(), 'Pre-SearchViewModel reference DEX is missing before replay')
    with tempfile.TemporaryDirectory(prefix='rev-kore-ui-search-scheduler-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-ui-search-scheduler-')
                and not any(work.iterdir()), 'Scheduler work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'ui-search-scheduler-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--reference-dex', reference, '--candidate-dex', candidate,
                     '--work', work, '--report', report_path, '--config', config,
                     '--expected-reference-sha256',
                     ui_source['sourceSearchView']['preSearchViewDexSha256'], '--negatives'],
                    'release13-ui-search-scheduler-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_search_scheduler_regression(report, ui_source, ui, ctx.root)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_search_scheduler_regression(report, ui_source, ui, root):
    """Reject a stale, unbound or non-differential SearchViewModel scheduler replay."""
    require(report.get('status') == 'PASS', 'SearchViewModel scheduler replay is not PASS')
    search_view = ui_source['sourceSearchView']
    require(report['candidateDexSha256'] == package_build13.sha(ui) == ui_source['uiDexSha256'],
            'Scheduler candidate differs from the built UI DEX')
    require(report['referenceDexSha256'] == search_view['preSearchViewDexSha256']
            and package_build13.sha(Path(search_view['preSearchViewDex']).read_bytes()) ==
                search_view['preSearchViewDexSha256'],
            'Scheduler reference differs from the pre-search-view DEX')
    require(report.get('classCount') == SEARCH_SCHEDULER_OWNERS
            and SEARCH_VIEW_CLASS_OWNER in report.get('owners', [])
            and set(report.get('migratedMethods', [])) == SEARCH_SCHEDULER_METHODS,
            'Scheduler owner/method inventory differs')
    require(report.get('caseCount') == SEARCH_SCHEDULER_CASES
            and report.get('assertionCount') == SEARCH_SCHEDULER_ASSERTIONS,
            'Scheduler case/assertion count differs from the frozen contract')
    require(report.get('targetOwnerChanged') is True
            and SEARCH_VIEW_CLASS_OWNER in report.get('changedOwners', [])
            and set(report.get('changedOwners', [])) <= {SEARCH_VIEW_CLASS_OWNER, UI_STATE_CLASS_OWNER},
            'Scheduler replay changed a non-target owner or nothing at all')
    require(report.get('fixtureSha256'), 'Scheduler fixture hash is missing')
    for name in SEARCH_SCHEDULER_RUNNER_SOURCES:
        digest = report.get('sourceHashes', {}).get(name)
        require(digest is not None and package_build13.sha((Path(root) / name).read_bytes()) == digest,
                'Scheduler runner input changed: ' + name)
    controls = report.get('negatives') or []
    require(len(controls) == len(SEARCH_SCHEDULER_NEGATIVES)
            and {row.get('mutation') for row in controls} == SEARCH_SCHEDULER_NEGATIVES
            and all(row.get('detected') is True and row.get('cases') for row in controls),
            'Scheduler bytecode negative controls did not detect every mutation')
    for boundary in ('deviceTestsExecuted', 'networkExecuted', 'pluginExecuted', 'dispatcherExecuted'):
        require(report.get(boundary) is False, 'Scheduler replay crossed its boundary: ' + boundary)
    return {'status': 'PASS', 'caseCount': report['caseCount'],
            'assertionCount': report['assertionCount'],
            'negativeControlsDetected': len(controls),
            'candidateUiSha256': report['candidateDexSha256'],
            'referenceUiSha256': report['referenceDexSha256'],
            'fixtureSha256': report['fixtureSha256'],
            'runnerSha256': package_build13.sha((Path(root) / SEARCH_SCHEDULER_RUNNER).read_bytes()),
            'deviceTestsExecuted': False, 'networkExecuted': False,
            'pluginExecuted': False, 'dispatcherExecuted': False}


def run_search_history_regression(ctx, ui_source, ui):
    runner = ctx.root / SEARCH_HISTORY_RUNNER
    require(runner.is_file(), 'Independent SearchViewModel history behavior runner is missing')
    report_path = ctx.out / 'reports/actual-ui-search-history.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(ui_source['uiDexPath'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(ui)
            == ui_source['uiDexSha256'], 'History candidate differs from UI bytes')
    reference = Path(ui_source['sourceSearchView']['preSearchViewDex'])
    require(reference.is_file(), 'Pre-SearchViewModel reference DEX is missing before history replay')
    with tempfile.TemporaryDirectory(prefix='rev-kore-ui-search-history-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-ui-search-history-')
                and not any(work.iterdir()), 'History work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'ui-search-history-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--reference-dex', reference, '--candidate-dex', candidate,
                     '--work', work, '--report', report_path, '--config', config,
                     '--expected-reference-sha256',
                     ui_source['sourceSearchView']['preSearchViewDexSha256'], '--negatives'],
                    'release13-ui-search-history-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_search_history_regression(report, ui_source, ui, ctx.root)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_search_history_regression(report, ui_source, ui, root):
    """Reject a stale, unbound or non-differential SearchViewModel history replay."""
    require(report.get('status') == 'PASS', 'SearchViewModel history replay is not PASS')
    search_view = ui_source['sourceSearchView']
    require(report['candidateDexSha256'] == package_build13.sha(ui) == ui_source['uiDexSha256'],
            'History candidate differs from the built UI DEX')
    require(report['referenceDexSha256'] == search_view['preSearchViewDexSha256']
            and package_build13.sha(Path(search_view['preSearchViewDex']).read_bytes()) ==
                search_view['preSearchViewDexSha256'],
            'History reference differs from the pre-search-view DEX')
    require(report.get('classCount') == SEARCH_HISTORY_OWNERS
            and len(set(report.get('owners', []))) == SEARCH_HISTORY_OWNERS
            and SEARCH_VIEW_CLASS_OWNER in report.get('owners', [])
            and set(report.get('migratedMethods', [])) == SEARCH_HISTORY_METHODS,
            'History owner/method inventory differs')
    require(report.get('caseCount') == SEARCH_HISTORY_CASES
            and report.get('assertionCount') == SEARCH_HISTORY_ASSERTIONS,
            'History case/assertion count differs from the frozen contract')
    require(report.get('targetOwnerChanged') is True
            and SEARCH_VIEW_CLASS_OWNER in report.get('changedOwners', [])
            and set(report.get('changedOwners', [])) <= {SEARCH_VIEW_CLASS_OWNER, UI_STATE_CLASS_OWNER},
            'History replay changed a non-target owner or nothing at all')
    harness = sorted(path.relative_to(root).as_posix()
                     for path in (Path(root) / SEARCH_HISTORY_HARNESS_DIR).rglob('*.java'))
    require(len(harness) >= 20, 'History harness double inventory is incomplete')
    for name in [*SEARCH_HISTORY_RUNNER_SOURCES, *harness]:
        digest = report.get('sourceHashes', {}).get(name)
        require(digest is not None and package_build13.sha((Path(root) / name).read_bytes()) == digest,
                'History runner input changed: ' + name)
    controls = report.get('negatives') or []
    require(len(controls) == len(SEARCH_HISTORY_NEGATIVES)
            and {row.get('mutation') for row in controls} == SEARCH_HISTORY_NEGATIVES
            and all(row.get('detected') is True and row.get('steps') for row in controls),
            'History bytecode negative controls did not detect every mutation')
    for boundary in ('deviceTestsExecuted', 'networkExecuted', 'pluginExecuted',
                     'dispatcherExecuted', 'androidArtExecuted'):
        require(report.get(boundary) is False, 'History replay crossed its boundary: ' + boundary)
    return {'status': 'PASS', 'caseCount': report['caseCount'],
            'assertionCount': report['assertionCount'],
            'negativeControlsDetected': len(controls),
            'candidateUiSha256': report['candidateDexSha256'],
            'referenceUiSha256': report['referenceDexSha256'],
            'runnerSha256': package_build13.sha((Path(root) / SEARCH_HISTORY_RUNNER).read_bytes()),
            'deviceTestsExecuted': False, 'networkExecuted': False, 'pluginExecuted': False,
            'dispatcherExecuted': False, 'androidArtExecuted': False}

def run_search_aggregate_regression(ctx, ui_source, ui):
    runner = ctx.root / SEARCH_AGGREGATE_RUNNER
    require(runner.is_file(), 'Independent SearchViewModel aggregate runner is missing')
    report_path = ctx.out / 'reports/actual-ui-search-aggregate.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(ui_source['uiDexPath'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(ui)
            == ui_source['uiDexSha256'], 'Aggregate candidate differs from UI bytes')
    reference = Path(ui_source['sourceSearchView']['preSearchViewDex'])
    require(reference.is_file(), 'Pre-SearchViewModel reference DEX is missing before aggregate replay')
    with tempfile.TemporaryDirectory(prefix='rev-kore-ui-search-aggregate-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-ui-search-aggregate-')
                and not any(work.iterdir()), 'Aggregate work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'ui-search-aggregate-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--reference-dex', reference, '--candidate-dex', candidate,
                     '--work', work, '--report', report_path, '--config', config,
                     '--expected-reference-sha256',
                     ui_source['sourceSearchView']['preSearchViewDexSha256'], '--negatives'],
                    'release13-ui-search-aggregate-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_search_aggregate_regression(report, ui_source, ui, ctx.root)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_search_aggregate_regression(report, ui_source, ui, root):
    """Reject a stale, unbound or non-differential SearchViewModel aggregate replay."""
    require(report.get('status') == 'PASS', 'SearchViewModel aggregate replay is not PASS')
    search_view = ui_source['sourceSearchView']
    require(report['candidateDexSha256'] == package_build13.sha(ui) == ui_source['uiDexSha256'],
            'Aggregate candidate differs from the built UI DEX')
    require(report['referenceDexSha256'] == search_view['preSearchViewDexSha256']
            and package_build13.sha(Path(search_view['preSearchViewDex']).read_bytes()) ==
                search_view['preSearchViewDexSha256'],
            'Aggregate reference differs from the pre-search-view DEX')
    owners = report.get('owners', [])
    require(report.get('classCount') == SEARCH_AGGREGATE_OWNERS
            and len(set(owners)) == SEARCH_AGGREGATE_OWNERS
            and SEARCH_VIEW_CLASS_OWNER in owners
            and SEARCH_AGGREGATE_COMPARATOR in owners
            and set(report.get('migratedMethods', [])) == SEARCH_AGGREGATE_METHODS,
            'Aggregate owner/method inventory differs')
    require(report.get('caseCount') == SEARCH_AGGREGATE_CASES
            and report.get('stepCount') == SEARCH_AGGREGATE_STEPS
            and report.get('assertionCount') == SEARCH_AGGREGATE_ASSERTIONS
            and report.get('checkedFields') == SEARCH_AGGREGATE_FIELDS,
            'Aggregate case/step/field count differs from the frozen contract')
    require(report.get('targetOwnerChanged') is True
            and SEARCH_VIEW_CLASS_OWNER in report.get('changedOwners', [])
            and set(report.get('changedOwners', [])) <= {SEARCH_VIEW_CLASS_OWNER, UI_STATE_CLASS_OWNER},
            'Aggregate replay changed a non-target owner or nothing at all')
    require(report.get('referenceComparatorSha256') and report.get('candidateComparatorSha256'),
            'Aggregate comparator is missing from one side of the replay')
    harness = sorted(path.relative_to(root).as_posix()
                     for path in (Path(root) / SEARCH_AGGREGATE_HARNESS_DIR).rglob('*.java'))
    require(len(harness) >= 20, 'Aggregate harness double inventory is incomplete')
    for name in [*SEARCH_AGGREGATE_RUNNER_SOURCES, *harness]:
        digest = report.get('sourceHashes', {}).get(name)
        require(digest is not None and package_build13.sha((Path(root) / name).read_bytes()) == digest,
                'Aggregate runner input changed: ' + name)
    controls = report.get('negatives') or []
    require(len(controls) == len(SEARCH_AGGREGATE_NEGATIVES)
            and {row.get('mutation') for row in controls} == SEARCH_AGGREGATE_NEGATIVES
            and all(row.get('detected') is True and row.get('steps') for row in controls),
            'Aggregate bytecode negative controls did not detect every mutation')
    for boundary in ('deviceTestsExecuted', 'networkExecuted', 'pluginExecuted',
                     'dispatcherExecuted', 'androidArtExecuted'):
        require(report.get(boundary) is False, 'Aggregate replay crossed its boundary: ' + boundary)
    return {'status': 'PASS', 'caseCount': report['caseCount'],
            'assertionCount': report['assertionCount'],
            'negativeControlsDetected': len(controls),
            'candidateUiSha256': report['candidateDexSha256'],
            'referenceUiSha256': report['referenceDexSha256'],
            'runnerSha256': package_build13.sha((Path(root) / SEARCH_AGGREGATE_RUNNER).read_bytes()),
            'deviceTestsExecuted': False, 'networkExecuted': False, 'pluginExecuted': False,
            'dispatcherExecuted': False, 'androidArtExecuted': False}


def run_search_prefs_regression(ctx, ui_source, ui):
    runner = ctx.root / SEARCH_PREFS_RUNNER
    require(runner.is_file(), 'Independent SearchViewModel source-blocking runner is missing')
    report_path = ctx.out / 'reports/actual-ui-search-prefs.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(ui_source['uiDexPath'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(ui)
            == ui_source['uiDexSha256'], 'Source-blocking candidate differs from UI bytes')
    reference = Path(ui_source['sourceSearchView']['preSearchViewDex'])
    require(reference.is_file(), 'Pre-SearchViewModel reference DEX is missing before prefs replay')
    with tempfile.TemporaryDirectory(prefix='rev-kore-ui-search-prefs-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-ui-search-prefs-')
                and not any(work.iterdir()), 'Prefs work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'ui-search-prefs-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--reference-dex', reference, '--candidate-dex', candidate,
                     '--work', work, '--report', report_path, '--config', config,
                     '--expected-reference-sha256',
                     ui_source['sourceSearchView']['preSearchViewDexSha256'], '--negatives'],
                    'release13-ui-search-prefs-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_search_prefs_regression(report, ui_source, ui, ctx.root)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_search_prefs_regression(report, ui_source, ui, root):
    """Reject a stale, unbound or non-differential SearchViewModel source-blocking replay."""
    require(report.get('status') == 'PASS', 'SearchViewModel source-blocking replay is not PASS')
    search_view = ui_source['sourceSearchView']
    require(report['candidateDexSha256'] == package_build13.sha(ui) == ui_source['uiDexSha256'],
            'Source-blocking candidate differs from the built UI DEX')
    require(report['referenceDexSha256'] == search_view['preSearchViewDexSha256']
            and package_build13.sha(Path(search_view['preSearchViewDex']).read_bytes()) ==
                search_view['preSearchViewDexSha256'],
            'Source-blocking reference differs from the pre-search-view DEX')
    owners = report.get('owners', [])
    require(report.get('classCount') == SEARCH_PREFS_OWNERS
            and len(set(owners)) == SEARCH_PREFS_OWNERS
            and SEARCH_VIEW_CLASS_OWNER in owners
            and set(report.get('migratedMethods', [])) == SEARCH_PREFS_METHODS,
            'Source-blocking owner/method inventory differs')
    require(report.get('caseCount') == SEARCH_PREFS_CASES
            and report.get('assertionCount') == SEARCH_PREFS_ASSERTIONS,
            'Source-blocking case/assertion count differs from the frozen contract')
    require(report.get('targetOwnerChanged') is True
            and SEARCH_VIEW_CLASS_OWNER in report.get('changedOwners', [])
            and set(report.get('changedOwners', [])) <= {SEARCH_VIEW_CLASS_OWNER, UI_STATE_CLASS_OWNER},
            'Source-blocking replay changed a non-target owner or nothing at all')
    harness = sorted(path.relative_to(root).as_posix()
                     for path in (Path(root) / SEARCH_PREFS_HARNESS_DIR).rglob('*.java'))
    require(len(harness) >= 20, 'Source-blocking harness double inventory is incomplete')
    for name in [*SEARCH_PREFS_RUNNER_SOURCES, *harness]:
        digest = report.get('sourceHashes', {}).get(name)
        require(digest is not None and package_build13.sha((Path(root) / name).read_bytes()) == digest,
                'Source-blocking runner input changed: ' + name)
    controls = report.get('negatives') or []
    require(len(controls) == len(SEARCH_PREFS_NEGATIVES)
            and {row.get('mutation') for row in controls} == SEARCH_PREFS_NEGATIVES
            and all(row.get('detected') is True and row.get('steps') for row in controls),
            'Source-blocking bytecode negative controls did not detect every mutation')
    for boundary in ('deviceTestsExecuted', 'networkExecuted', 'pluginExecuted',
                     'dispatcherExecuted', 'androidArtExecuted'):
        require(report.get(boundary) is False, 'Source-blocking replay crossed its boundary: ' + boundary)
    return {'status': 'PASS', 'caseCount': report['caseCount'],
            'assertionCount': report['assertionCount'],
            'trackedFields': SEARCH_PREFS_TRACKED_FIELDS,
            'negativeControlsDetected': len(controls),
            'candidateUiSha256': report['candidateDexSha256'],
            'referenceUiSha256': report['referenceDexSha256'],
            'runnerSha256': package_build13.sha((Path(root) / SEARCH_PREFS_RUNNER).read_bytes()),
            'deviceTestsExecuted': False, 'networkExecuted': False, 'pluginExecuted': False,
            'dispatcherExecuted': False, 'androidArtExecuted': False}


def run_search_state_regression(ctx, ui_source, ui):
    runner = ctx.root / UI_STATE_RUNNER
    require(runner.is_file(), 'Independent SearchUiState behavior runner is missing')
    report_path = ctx.out / 'reports/actual-ui-search-state.json'
    config = ctx.out / 'reports/regression-paths.json'
    candidate = Path(ui_source['uiDexPath'])
    require(candidate.is_file() and package_build13.sha(candidate.read_bytes()) == package_build13.sha(ui)
            == ui_source['uiDexSha256'], 'SearchUiState candidate differs from UI bytes')
    reference = Path(ui_source['sourceSearchUiState']['preSearchUiStateDex'])
    require(reference.is_file(), 'Pre-SearchUiState reference DEX is missing before state replay')
    with tempfile.TemporaryDirectory(prefix='rev-kore-ui-search-state-', dir='/tmp') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path('/tmp') and work.name.startswith('rev-kore-ui-search-state-')
                and not any(work.iterdir()), 'State work path differs from the allocated empty directory')
        work.rmdir()
        evidence = ctx.out / 'ui-search-state-evidence' / work.name
        try:
            ctx.run([sys.executable, '-B', runner,
                     '--reference-dex', reference, '--candidate-dex', candidate,
                     '--work', work, '--report', report_path, '--config', config,
                     '--expected-reference-sha256',
                     ui_source['sourceSearchUiState']['preSearchUiStateDexSha256'], '--negatives'],
                    'release13-ui-search-state-regression')
        finally:
            if work.is_dir():
                evidence.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(work, evidence)
        report = json.loads(report_path.read_text())
        result = verify_search_state_regression(report, ui_source, ui, ctx.root)
        result.update(report=str(report_path), evidenceDirectory=str(evidence))
        report.update(evidenceDirectory=str(evidence), originalWorkDirectory=str(work))
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return result


def verify_search_state_regression(report, ui_source, ui, root):
    """Reject a stale, unbound or non-differential SearchUiState owner replay."""
    require(report.get('status') == 'PASS', 'SearchUiState replay is not PASS')
    ui_state = ui_source['sourceSearchUiState']
    require(report['candidateDexSha256'] == package_build13.sha(ui) == ui_source['uiDexSha256'],
            'SearchUiState candidate differs from the built UI DEX')
    require(report['referenceDexSha256'] == ui_state['preSearchUiStateDexSha256']
            and package_build13.sha(Path(ui_state['preSearchUiStateDex']).read_bytes()) ==
                ui_state['preSearchUiStateDexSha256'],
            'SearchUiState reference differs from the pre-SearchUiState DEX')
    owners = report.get('owners', [])
    require(report.get('classCount') == UI_STATE_OWNERS
            and len(set(owners)) == UI_STATE_OWNERS
            and patch_ui13.UI_STATE_OWNER[:-len('.smali')] in owners
            and set(report.get('migratedMethods', [])) == UI_STATE_METHODS,
            'SearchUiState owner/method inventory differs')
    require(report.get('caseCount') == UI_STATE_CASES
            and report.get('assertionCount') == UI_STATE_ASSERTIONS,
            'SearchUiState case/assertion count differs from the frozen contract')
    require(report.get('targetOwnerChanged') is True
            and set(report.get('changedOwners', [])) == {UI_STATE_CLASS_OWNER},
            'SearchUiState replay changed a non-target owner or nothing at all')
    harness = sorted(path.relative_to(root).as_posix()
                     for path in (Path(root) / UI_STATE_HARNESS_DIR).rglob('*.java'))
    require(len(harness) == 1, 'SearchUiState harness inventory is not the single pinned harness')
    for name in [*UI_STATE_RUNNER_SOURCES, *harness]:
        digest = report.get('sourceHashes', {}).get(name)
        require(digest is not None and package_build13.sha((Path(root) / name).read_bytes()) == digest,
                'SearchUiState runner input changed: ' + name)
    controls = report.get('negatives') or []
    require(len(controls) == len(UI_STATE_NEGATIVES)
            and {row.get('mutation') for row in controls} == UI_STATE_NEGATIVES
            and all(row.get('detected') is True and row.get('steps') for row in controls),
            'SearchUiState bytecode negative controls did not detect every mutation')
    for boundary in ('deviceTestsExecuted', 'networkExecuted', 'pluginExecuted',
                     'dispatcherExecuted', 'androidArtExecuted'):
        require(report.get(boundary) is False, 'SearchUiState replay crossed its boundary: ' + boundary)
    return {'status': 'PASS', 'caseCount': report['caseCount'],
            'assertionCount': report['assertionCount'],
            'negativeControlsDetected': len(controls),
            'candidateUiSha256': report['candidateDexSha256'],
            'referenceUiSha256': report['referenceDexSha256'],
            'runnerSha256': package_build13.sha((Path(root) / UI_STATE_RUNNER).read_bytes()),
            'deviceTestsExecuted': False, 'networkExecuted': False, 'pluginExecuted': False,
            'dispatcherExecuted': False, 'androidArtExecuted': False}


def build(ctx):
    settings = {name: getattr(ctx, name) for name in
                ('root', 'inputs', 'tools', 'libraries', 'archive', 'dex2jarLibraries', 'manifest')}
    reports = ctx.out / 'reports'
    reports.mkdir(parents=True, exist_ok=True)
    prepared = ctx.work / 'inputs'
    preparation = prepare_build13.prepare(prepared, ctx.inputs, ctx.archive)
    (reports / 'input-preparation.json').write_text(json.dumps(preparation, ensure_ascii=False, indent=2) + '\n')

    def run_component(name, action):
        component_out = ctx.out / 'dex' / name
        component_out.mkdir(parents=True)
        with tempfile.TemporaryDirectory(prefix=name + '-', dir=ctx.work) as temporary:
            child = driver.Context(settings, Path(temporary) / 'work', component_out)
            retain_component_logs(ctx, child, name)
            try:
                value = action(child)
                if isinstance(value, tuple):
                    blob, report = value
                    target = component_out / 'classes.dex'
                    target.write_bytes(blob)
                    report['artifact'] = str(target)
                else:
                    report = value
                    blob = None
            finally:
                failure_report = component_out / 'host13-build.json'
                report_for_logs = locals().get('report')
                if report_for_logs is None and failure_report.is_file():
                    report_for_logs = json.loads(failure_report.read_text())
                commands = (report_for_logs or {}).get('commands', child.commands)
                retained = []
                for index, row in enumerate(commands):
                    source = Path(row['log'])
                    require(source.is_file(), 'Component command log missing before cleanup: ' + str(source))
                    label = name + '-' + str(index) + '-' + row['label']
                    log = ctx.work / 'logs' / (label + '.log')
                    if source.resolve() != log.resolve():
                        shutil.copy2(source, log)
                    ctx.commands.append(dict(row, label=label, log=str(log)))
                    retained.append(dict(row, label=label, log=str(ctx.out / 'logs' / log.name)))
            report['commands'] = retained
            (reports / (name + '.json')).write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
            if name == 'host13':
                for member in ('classes.dex', 'classes2.dex'):
                    require((component_out / member).is_file(), 'Host component did not emit ' + member)
                # Keep the migration report beside its DEX files for the independent runner.
                (component_out / 'host13-build.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
            gc.collect()
            return blob, report

    _, host = run_component('host13', lambda child: build_host13.build_dex(child, prepared))
    host_dex = {'primary': ctx.out / 'dex/host13/classes.dex',
                'secondary': ctx.out / 'dex/host13/classes2.dex'}
    core, core_report = run_component('core13', lambda child: patch_core13.build_dex(child, prepared, host_dex=host_dex))
    core_source = verify_core_source(core_report, core, ctx.root, host_dex)
    ui, ui_report = run_component('ui13', lambda child: patch_ui13.build_dex(child, prepared))
    ui_source = verify_ui_source(ui_report, ui, ctx.root)
    dex = {**{name: path.read_bytes() for name, path in host_dex.items()}, 'core': core, 'ui': ui}
    regression_report, regression = run_regression(ctx, ctx.out / 'dex/host13', dex)
    (reports / 'actual-dex-regression.json').write_text(json.dumps(regression_report, ensure_ascii=False, indent=2) + '\n')
    snapshot = regression_snapshot(ctx)
    core_regression = run_core_regression(ctx, core_report, core)
    history_regression = run_history_regression(ctx, core_report, core)
    sourcebean_regression = run_sourcebean_regression(ctx, core_report, core)
    appdata_regression = run_appdata_regression(ctx, core_report, core)
    historyhelper_regression = run_historyhelper_regression(ctx, core_report, core)
    roomdata_regression = run_roomdata_regression(ctx, core_report, core)
    search_regression = run_search_regression(ctx, core_report, core)
    vodinfo_regression = run_vodinfo_regression(ctx, core_report, core)
    playabledetail_regression = run_playabledetail_regression(ctx, core_report, core)
    sourceline_regression = run_sourceline_regression(ctx, ui_source, ui)
    visibility_regression = run_visibility_regression(ctx, ui_source, ui)
    scheduler_regression = run_search_scheduler_regression(ctx, ui_source, ui)
    history_ui_regression = run_search_history_regression(ctx, ui_source, ui)
    aggregate_ui_regression = run_search_aggregate_regression(ctx, ui_source, ui)
    prefs_ui_regression = run_search_prefs_regression(ctx, ui_source, ui)
    state_ui_regression = run_search_state_regression(ctx, ui_source, ui)
    verify_regression_snapshot(snapshot, ctx.root)
    verify_core_source(core_report, core, ctx.root, host_dex)
    verify_ui_source(ui_report, ui, ctx.root)
    result = package_build13.package_release(ctx, dex)
    verify_packaged_core(result, core_source, core_regression, history_regression,
                         sourcebean_regression, appdata_regression, historyhelper_regression, roomdata_regression,
                         search_regression, vodinfo_regression, playabledetail_regression)
    require(result['dexSha256']['ui'] == ui_source['uiDexSha256'],
            'Packaged UI DEX differs from the source-built and behavior-tested bytes')
    require(result['authentication']['finalUiAndMedia3'] is True, 'Packaged UI authentication failed')
    verify_core_source(core_report, core, ctx.root, host_dex)
    verify_ui_source(ui_report, ui, ctx.root)
    verify_regression_snapshot(snapshot, ctx.root)
    core_regression.update(releaseSnapshot=snapshot)
    history_regression.update(releaseSnapshot=snapshot)
    core_source.update(coreBehaviorTestsExecuted=True, coreHistoryBehaviorTestsExecuted=True,
                       coreSourceBeanBehaviorTestsExecuted=True, coreAppDataBehaviorTestsExecuted=True,
                       coreHistoryHelperBehaviorTestsExecuted=True,
                       coreRoomDataBehaviorTestsExecuted=True, coreSearchBehaviorTestsExecuted=True,
                       coreVodInfoBehaviorTestsExecuted=True,
                       corePlayableDetailBehaviorTestsExecuted=True,
                       packagedCoreBytesIdentical=True, authenticatedContainerReadback=True)
    result.update(regression=regression, coreRegression=core_regression,
                  historyRegression=history_regression, sourceBeanRegression=sourcebean_regression,
                  appDataRegression=appdata_regression,
                  historyHelperRegression=historyhelper_regression,
                  roomDataRegression=roomdata_regression,
                  vodInfoRegression=vodinfo_regression,
                  playableDetailRegression=playabledetail_regression,
                  searchRegression=search_regression,
                  sourceLineRegression=sourceline_regression,
                  sourceVisibilityRegression=visibility_regression,
                  searchSchedulerRegression=scheduler_regression,
                  searchHistoryRegression=history_ui_regression,
                  searchAggregateRegression=aggregate_ui_regression,
                  searchPrefsRegression=prefs_ui_regression,
                  searchUiStateRegression=state_ui_regression,
                  coreSource=core_source, uiSource=ui_source,
                  currentSourceRebuilt=True, sourceModules=11,
                  sourceModuleCountScope='Existing host module groups; source core owners are counted separately.',
                  sourceCoreClasses=9, coreCollectionWrapperMethods=4, coreHistoryWrapperMethods=3,
                  coreVodInfoMigratedMethods=len(patch_core13.VODINFO_METHODS),
                  coreVodInfoBehaviorCases=VODINFO_CASES, coreVodInfoNegativeControls=len(VODINFO_NEGATIVES),
                  corePlayableDetailMigratedMethods=len(patch_core13.PLAYABLEDETAIL_METHODS),
                  corePlayableDetailBehaviorCases=PLAYABLEDETAIL_CASES,
                  corePlayableDetailNegativeControls=len(PLAYABLEDETAIL_NEGATIVES),
                  coreHistoryHelperSourceOwners=1,
                  coreHistoryHelperMigratedMethods=len(patch_core13.HISTORYHELPER_METHODS),
                  coreHistoryHelperBehaviorCases=HISTORYHELPER_CASES,
                  coreHistoryHelperNegativeControls=len(HISTORYHELPER_NEGATIVES),
                  coreRoomDataMigratedMethods=len(patch_core13.ROOMDATA_SOURCE_METHODS),
                  coreRoomDataFrozenSynthetics=len(patch_core13.ROOMDATA_FROZEN_METHODS),
                  coreRoomDataBehaviorCases=ROOMDATA_CASES,
                  coreRoomDataNegativeControls=len(ROOMDATA_NEGATIVES),
                  coreSearchSourceOwners=len(SEARCH_OWNERS),
                  coreSearchMigratedMethods=len(SEARCH_MIGRATED),
                  uiSearchSchedulerSourceOwners=1, uiSearchSchedulerMigratedMethods=len(SEARCH_SCHEDULER_METHODS),
                  uiSearchHistorySourceOwners=1,
                  uiSearchHistoryMigratedMethods=len(SEARCH_HISTORY_METHODS),
                  uiSearchHistoryBehaviorCases=SEARCH_HISTORY_CASES,
                  uiSearchAggregateSourceOwners=1,
                  uiSearchAggregateMigratedMethods=len(SEARCH_AGGREGATE_METHODS),
                  uiSearchAggregateBehaviorCases=SEARCH_AGGREGATE_CASES,
                  uiSearchAggregateNegativeControls=len(SEARCH_AGGREGATE_NEGATIVES),
                  uiSearchPrefsSourceOwners=1,
                  uiSearchPrefsMigratedMethods=len(SEARCH_PREFS_METHODS),
                  uiSearchPrefsBehaviorCases=SEARCH_PREFS_CASES,
                  uiSearchPrefsNegativeControls=len(SEARCH_PREFS_NEGATIVES),
                  uiSearchSchedulerBehaviorCases=SEARCH_SCHEDULER_CASES,
                  uiSourceStateOwners=UI_STATE_OWNERS, uiSourceStateFields=UI_STATE_FIELDS,
                  uiSourceStateMigratedMethods=len(UI_STATE_METHODS),
                  uiSourceStateFrozenSynthetics=UI_STATE_FROZEN_COUNT,
                  uiSourceStateBehaviorCases=UI_STATE_CASES,
                  uiSourceStateNegativeControls=len(UI_STATE_NEGATIVES),
                  wholeRoomDataMangerSourceRestored=True, screenRawSmaliClasses=5,
                  versionsChangedFromPinnedOwnInputs=True)
    return result
