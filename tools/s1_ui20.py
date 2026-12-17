#!/usr/bin/env python3
"""build.20 S1 UI replay: stage the build.13 S1 UI source owners onto the build.20 tree.

The build.13 S1 UI sources live in ui-src/ and source-config/ and are unchanged for
build.20: the build.20 UI 1.0.19 upstream diff touches only the ApiConfigViewModel
shell and its own method set, not the two line-store delegates or any search owner
method body. This module reuses patch_ui13's compile helpers and the per-batch
splices, in the build.13 UI batch order.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools'), str(ROOT / 'mpv-channel')]
import patch_ui13 as prior
import patch_core13 as core

METHOD = core.METHOD
require = core.require
digest = core.digest
text_sha = core.text_sha
methods = core.methods

UI_BATCH_ORDER = ('S1-3', 'S1-4a', 'S1-5', 'S1-6b', 'S1-7b', 'S1-8', 'S1-9')
SEARCH_SCHEDULER_METHODS = (
    'submitTask(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)Z',
    'takeNextTask(Ljava/lang/String;)Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;',
    'startNextTask(Ljava/lang/String;)Z',
    'markFinished(Ljava/lang/String;Ljava/lang/String;)Z',
    'finishIfDone(Ljava/lang/String;)V',
)
SEARCH_HISTORY_METHODS = (
    'searchHistory()Ljava/util/List;',
    'deleteHistoryItem(Ljava/lang/String;)V',
    'clearHistory()V',
)
SEARCH_PUBLISH_METHODS = (
    'publishResult(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;Ljava/util/List;)V',
)
SEARCH_PREF_METHODS = (
    'blockedSources()Ljava/util/Set;',
    'toggleSourceBlocked(Ljava/lang/String;)V',
    'setAllSourcesBlocked(Z)V',
    'setOnlyDefaultSource(Z)V',
    'setTrendingViewMode(I)V',
    'toggleResultViewMode()V',
)
SEARCH_BATCH_METHODS = {
    'S1-5': SEARCH_SCHEDULER_METHODS,
    'S1-6b': SEARCH_HISTORY_METHODS,
    'S1-7b': SEARCH_PUBLISH_METHODS,
    'S1-8': SEARCH_PREF_METHODS,
}


def source_snapshot():
    files = [ROOT / 'tools/patch_ui13.py', ROOT / 'tools/s1_ui20.py']
    for name in (*prior.LINE_STORE_JAVA, prior.HAWK_STUB, prior.SOURCE_VISIBILITY_JAVA,
                 prior.SOURCE_VISIBILITY_STUB, prior.SEARCH_VIEW_JAVA, *prior.SEARCH_VIEW_STUBS,
                 prior.UI_STATE_JAVA, *prior.UI_STATE_STUBS):
        files.append(ROOT / name)
    return {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in files}


def stage_search_view_subset(merged, compiled, targets):
    """Splice only the requested SearchViewModel methods from compiled Java."""
    require(prior.SEARCH_VIEW_OWNER in merged, 'SearchViewModel owner missing before staging')
    require(set(compiled) == {prior.SEARCH_VIEW_OWNER}, 'Compiled SearchViewModel owner set differs')
    original, source = merged[prior.SEARCH_VIEW_OWNER], compiled[prior.SEARCH_VIEW_OWNER]
    old, new = methods(original), methods(source)
    rows = []
    for identity in targets:
        require(identity in old, 'SearchViewModel target method missing: ' + identity)
        require(identity in new, 'Compiled SearchViewModel method missing: ' + identity)
        require(old[identity].group().splitlines()[0] == new[identity].group().splitlines()[0],
                'SearchViewModel method declaration differs: ' + identity)
        rows.append({'class': prior.SEARCH_VIEW_OWNER, 'method': identity,
                     'resolution': prior.SEARCH_VIEW_RESOLUTION,
                     'originalCanonicalSha256': text_sha(prior.canonical_method(old[identity].group())),
                     'compiledMethodSha256': text_sha(new[identity].group()),
                     'mergedCanonicalSha256': text_sha(prior.canonical_method(new[identity].group()))})
    staged_owner = METHOD.sub(
        lambda match: new[match.group().splitlines()[0].split()[-1]].group()
        if match.group().splitlines()[0].split()[-1] in targets else match.group(), original)
    require(METHOD.sub('', staged_owner) == METHOD.sub('', original),
            'SearchViewModel splice changed the class shell or metadata')
    require(all(methods(staged_owner)[name].group() == body.group() for name, body in old.items()
                if name not in targets), 'SearchViewModel splice changed a non-target method')
    staged = dict(merged, **{prior.SEARCH_VIEW_OWNER: staged_owner})
    require(all(text == staged[name] for name, text in merged.items()
                if name != prior.SEARCH_VIEW_OWNER),
            'SearchViewModel staging changed a non-target owner')
    return staged, {'partialSourceOwner': True, 'migratedMethods': sorted(targets),
                    'methodMigrations': rows,
                    'preservedMethodCount': len(old) - len(targets),
                    'classShellAndMetadataPreserved': True, 'nonTargetOwnerPreserved': True}


def _delta(before, after):
    """Return {owner: sorted changed method names} plus added/removed owners."""
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    changed = {}
    for owner in sorted(set(before) & set(after)):
        if before[owner] == after[owner]:
            continue
        old, new = methods(before[owner]), methods(after[owner])
        rows = []
        for name in sorted(set(old) | set(new)):
            if name not in old or name not in new or old[name].group() != new[name].group():
                rows.append(name)
        changed[owner] = rows
    return {'addedOwners': added, 'removedOwners': removed, 'changedMethods': changed}


def apply(ctx, work, tree, batches):
    """Stage the requested UI batches (in build.13 order) and return (tree, report)."""
    work = Path(work)
    require(tuple(batches), 'At least one S1 UI batch is required')
    unknown = set(batches) - set(UI_BATCH_ORDER)
    require(not unknown, 'Unknown S1 UI batch: ' + repr(sorted(unknown)))
    require(list(batches) == [name for name in UI_BATCH_ORDER if name in batches],
            'S1 UI batches must follow the build.13 order: ' + ', '.join(UI_BATCH_ORDER))
    snapshot = source_snapshot()
    state, report = dict(tree), {'batches': list(batches), 'stages': {},
                                 'sourceSha256': snapshot, 's1SourcesUsed': True}
    search_compiled = None

    def compiled_search():
        nonlocal search_compiled
        if search_compiled is None:
            search_compiled, info = prior.compile_search_view(ctx, work / 's1-search-view')
            report['searchViewCompile'] = info
        return search_compiled

    for batch in batches:
        before = dict(state)
        bwork = work / ('s1-' + batch.lower())
        bwork.mkdir(parents=True, exist_ok=True)
        if batch == 'S1-3':
            compiled, info = prior.compile_line_store(ctx, bwork)
            staged = dict(state)
            rows = prior.stage_line_store(staged, compiled)
            state, detail = staged, {'compile': info, 'methodMigrations': rows}
        elif batch == 'S1-4a':
            compiled, info = prior.compile_source_visibility(ctx, bwork)
            staged = dict(state)
            rows = prior.stage_source_visibility(staged, compiled)
            state, detail = staged, {'compile': info, 'methodMigrations': rows}
        elif batch == 'S1-9':
            compiled, facts, info = prior.compile_search_ui_state(ctx, bwork)
            staged, result = prior.stage_search_ui_state(state, compiled)
            state = staged
            detail = {'compile': dict(info, dexFacts=facts), **result}
        else:
            compiled = compiled_search()
            staged, result = stage_search_view_subset(state, compiled, SEARCH_BATCH_METHODS[batch])
            state = staged
            detail = result
        delta = _delta(before, state)
        report['stages'][batch] = {'status': 'PASS', 'stage': detail, 'delta': delta,
                                   'sourceSha256': snapshot}
        report.setdefault('methodMigrations', []).extend(detail['methodMigrations'])
    report['treeSha256'] = {name: text_sha(text) for name, text in sorted(state.items())}
    return state, report
