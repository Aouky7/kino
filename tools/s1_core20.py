#!/usr/bin/env python3
"""build.20 S1 source replay: stage the build.13 S1 source owners onto the build.20 tree.

The build.13 S1 sources live in s1-src20/ (a copy of core-src/ with the two
build.20 upstream ports: SourceBean.isPush and SourceViewModel.getSearch).
The compile helpers are reused from patch_core13; the stage gates are copied
here with the build.20 class counts and per-batch target selection.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools'), str(ROOT / 'mpv-channel')]
import patch_core13 as prior

METHOD = prior.METHOD
require = prior.require
digest = prior.digest
text_sha = prior.text_sha
methods = prior.methods
read_tree = prior.read_tree

SRC_ROOT = ROOT / 's1-src20'
USES_SPIDER = 'usesSpider(Lcom/github/tvbox/osc/bean/SourceBean;)Z'

# Batch order matches the build.13 batches (S1-0 is analysis only, no source).
BATCH_ORDER = ('S1-1', 'S1-2', 'S1-3', 'S1-4b', 'S1-6', 'S1-10', 'S1-11', 'S1-12', 'S1-13', 'S1-14')

SEARCH_4B = {
    'getSearch(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;)V',
    'getDetailFallbackSearch(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V',
}
SEARCH_6 = set(prior.SEARCH_METHODS) - SEARCH_4B
SEARCH_CALLBACK_6 = dict(prior.SEARCH_CALLBACK_METHODS)


class Shadow:
    """ctx wrapper that only overrides the source root."""

    def __init__(self, base, root):
        self._base, self.root = base, Path(root)

    def __getattr__(self, name):
        return getattr(self._base, name)


def source_snapshot():
    files = sorted((SRC_ROOT / 'core-src').rglob('*.java'))
    files += sorted((ROOT / 'tools').glob('s1_core20.py'))
    return {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in files}


def _class_shell(text):
    return (re.findall(r'^\.class [^\n]+$', text, re.M),
            re.findall(r'^\.super [^\n]+$', text, re.M),
            re.findall(r'^\.implements [^\n]+$', text, re.M))


def _field_lines(text):
    return re.findall(r'^\.field [^\n]+$', text, re.M)


def stage_sourcebean(tree, compiled):
    """Same splice as patch_core13.stage_sourcebean, with the build.20 owner count."""
    require(prior.SOURCE_BEAN in tree and set(compiled) == {prior.SOURCE_BEAN},
            'SourceBean model-only owner set differs')
    original, model_source = tree[prior.SOURCE_BEAN], compiled[prior.SOURCE_BEAN]
    old, new = methods(original), methods(model_source)
    require(len(old) == len(new) == 42 and old.keys() == new.keys(), 'SourceBean method ABI differs')
    require(len(_field_lines(original)) == 22 and _field_lines(original) == _field_lines(model_source),
            'SourceBean field order/ABI differs')
    require(all(old[name].group().splitlines()[0] == new[name].group().splitlines()[0] for name in old),
            'SourceBean method declarations differ')

    def shell(text):
        return re.sub(r'^\.source[^\n]*\n?', '', METHOD.sub('', text), flags=re.M)

    require(not re.search(r'^\.(?:annotation|implements)\b', original, re.M)
            and re.findall(r'^\.class[^\n]*', model_source, re.M) == ['.class public L' + prior.SOURCE_BEAN[:-6] + ';']
            and re.findall(r'^\.super[^\n]*', model_source, re.M) == ['.super Ljava/lang/Object;']
            and not re.search(r'^\.(?:annotation|implements)\b', model_source, re.M),
            'SourceBean class shell/metadata differs')
    original_shell = [line.strip() for line in shell(original).splitlines()
                      if line.strip() and not line.lstrip().startswith('#')]
    compiled_shell = [line.strip() for line in shell(model_source).splitlines()
                      if line.strip() and not line.lstrip().startswith('#')]
    require(original_shell == compiled_shell, 'SourceBean non-method declarations differ')
    model = METHOD.sub(lambda match: new[match.group().splitlines()[0].split()[-1]].group(), original)
    staged = dict(tree, **{prior.SOURCE_BEAN: model})
    require(all(text == staged[name] for name, text in tree.items() if name != prior.SOURCE_BEAN),
            'SourceBean staging changed a non-target owner')
    return staged, {'completeSourceOwners': ['L' + prior.SOURCE_BEAN[:-6] + ';'],
                    'fieldCount': 22, 'methodCount': 42, 'modelAbiPreserved': True,
                    'classAndFieldMetadataPreserved': True, 'fieldOrderPreserved': True,
                    'allFixedOwnersPreserved': True}


def stage_search(tree, compiled, main_targets, callback_targets):
    """Splice the selected SourceViewModel methods and callbacks into the frozen owners."""
    owners = {prior.SEARCH_OWNER: set(main_targets)}
    owners.update({owner: set(names) for owner, names in callback_targets.items()})
    owners = {owner: names for owner, names in owners.items() if names}
    require(set(compiled) >= set(owners) and set(owners) <= tree.keys(), 'Search owner set differs')
    staged, migrated, frozen_extras, preserved = dict(tree), {}, {}, {}
    synthetic_restored = {}

    def shell(text):
        text = re.sub(r'^\.source [^\n]*\n?', '', text, flags=re.M)
        fields = []
        for modifiers, name, descriptor in prior.FIELD.findall(text):
            fields.append((name, descriptor, frozenset(modifiers.split())))
        return (re.findall(r'^\.class [^\n]+$', text, re.M), re.findall(r'^\.super [^\n]+$', text, re.M),
                fields)

    def field_flags(owner, reference_fields, compiled_fields):
        restored, order = [], [name for name, _, _ in reference_fields]
        wanted_by_name = {name: (descriptor, modifiers) for name, descriptor, modifiers in reference_fields}
        positions = []
        for name, descriptor, compiled_modifiers in compiled_fields:
            require(name in wanted_by_name,
                    'Compiled search field is absent from the reference class: ' + owner + ' ' + name)
            wanted_descriptor, wanted = wanted_by_name[name]
            require(descriptor == wanted_descriptor,
                    'Compiled search field type differs from the reference class: ' + owner + ' ' + name)
            require(compiled_modifiers <= wanted, 'Compiled search field gained a modifier: ' + owner + ' ' + name)
            missing = wanted - compiled_modifiers
            allowance = {'synthetic', 'public'} if prior.CAPTURED_FIELD.match(name) else {'synthetic'}
            require(missing <= allowance,
                    'Compiled search field lost a modifier the reference does not own: ' + owner + ' ' + name)
            if missing:
                restored.append(name + ':+' + '+'.join(sorted(missing)))
            positions.append(order.index(name))
        require(len(set(positions)) == len(positions) and positions == sorted(positions),
                'Compiled search field order differs from the reference class: ' + owner)
        return restored

    for owner, targets in owners.items():
        original, source = tree[owner], compiled[owner]
        original_shell, source_shell = shell(original), shell(source)
        require(original_shell[:2] == source_shell[:2], 'Search class shell differs: ' + owner)
        synthetic_restored['L' + owner[:-6] + ';'] = field_flags(owner, original_shell[2], source_shell[2])
        old, new = methods(original), methods(source)
        require(targets <= old.keys(), 'Reference search method missing: ' + owner)
        require(targets <= new.keys(), 'Compiled search method is missing: ' + owner)
        require(set(new) <= set(old), 'Compiled search method is absent from the reference class: ' + owner)
        for identity in sorted(targets):
            require(old[identity].group().splitlines()[0] == new[identity].group().splitlines()[0],
                    'Search method declaration differs: ' + owner + ' ' + identity)
        staged_owner = METHOD.sub(
            lambda match: new[match.group().splitlines()[0].split()[-1]].group()
            if match.group().splitlines()[0].split()[-1] in targets else match.group(), original)
        require(METHOD.sub('', staged_owner) == METHOD.sub('', original),
                'Search splice changed the class shell or metadata: ' + owner)
        require(all(methods(staged_owner)[name].group() == body.group() for name, body in old.items()
                    if name not in targets), 'Search splice changed a non-target method: ' + owner)
        staged[owner] = staged_owner
        migrated['L' + owner[:-6] + ';'] = sorted(targets)
        frozen_extras['L' + owner[:-6] + ';'] = sorted(old.keys() - targets)
        preserved[owner] = {name: text_sha(body.group()) for name, body in old.items() if name not in targets}
    require(all(text == staged[name] for name, text in tree.items() if name not in owners),
            'Search staging changed a non-target owner')
    callbacks = ['L' + owner[:-6] + ';' for owner in owners if owner != prior.SEARCH_OWNER]
    return staged, {'completeSourceOwners': callbacks,
                    'partialSourceOwner': True, 'partialSourceOwners': ['L' + prior.SEARCH_OWNER[:-6] + ';'],
                    'migratedMethods': sorted(prior.SEARCH_MIGRATED & {
                        'L' + owner[:-6] + ';->' + name for owner, names in owners.items() for name in names}),
                    'migratedMethodsByOwner': migrated,
                    'preservedMethodCount': sum(len(rows) for rows in preserved.values()),
                    'preservedMethodsByOwner': {('L' + owner[:-6] + ';'): len(rows)
                                                for owner, rows in preserved.items()},
                    'preservedMethodSha256': {('L' + owner[:-6] + ';'): rows
                                              for owner, rows in preserved.items()},
                    'frozenExtrasByOwner': frozen_extras,
                    'syntheticFieldFlagsRestored': synthetic_restored,
                    'classShellAndFieldMetadataPreserved': True, 'nonTargetOwnersPreserved': True}


def stage_playabledetail(tree, compiled):
    return prior.stage_playabledetail(tree, compiled)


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
    """Stage the requested batches (in build.13 order) and return (tree, report)."""
    work = Path(work)
    require(tuple(batches), 'At least one S1 batch is required')
    unknown = set(batches) - set(BATCH_ORDER)
    require(not unknown, 'Unknown S1 batch: ' + repr(sorted(unknown)))
    require(list(batches) == [name for name in BATCH_ORDER if name in batches],
            'S1 batches must follow the build.13 order: ' + ', '.join(BATCH_ORDER))
    shadow = Shadow(ctx, SRC_ROOT)
    snapshot = source_snapshot()
    state, report = dict(tree), {'batches': list(batches), 'stages': {}, 'sourceSha256': snapshot,
                                 's1SourcesUsed': True}
    search_compiled = None

    def compiled_search():
        nonlocal search_compiled
        if search_compiled is None:
            saved = prior.SEARCH_DECLARED
            prior.SEARCH_DECLARED = saved | {USES_SPIDER}
            try:
                search_compiled = prior.compile_search(shadow, work / 's1-search')
            finally:
                prior.SEARCH_DECLARED = saved
        return search_compiled

    for batch in batches:
        before = dict(state)
        bwork = work / ('s1-' + batch.lower())
        if batch == 'S1-1':
            compiled, facts, info = prior.compile_collect(shadow, bwork)
            state, rows = prior.stage_collect(state, compiled)
        elif batch == 'S1-2':
            compiled, facts, info = prior.compile_history(shadow, bwork)
            state, rows = prior.stage_history(state, compiled)
        elif batch == 'S1-3':
            compiled, facts, info = prior.compile_sourcebean(shadow, bwork)
            state, rows = stage_sourcebean(state, compiled)
        elif batch == 'S1-4b':
            compiled, facts, info = compiled_search()
            state, rows = stage_search(state, compiled, SEARCH_4B, {})
        elif batch == 'S1-6':
            compiled, facts, info = compiled_search()
            state, rows = stage_search(state, compiled, SEARCH_6, SEARCH_CALLBACK_6)
        elif batch == 'S1-10':
            compiled, facts, info = prior.compile_appdata(shadow, bwork)
            state, rows = prior.stage_appdata(state, compiled)
        elif batch == 'S1-11':
            compiled, facts, info = prior.compile_historyhelper(shadow, bwork)
            state, rows = prior.stage_historyhelper(state, compiled)
        elif batch == 'S1-12':
            compiled, facts, info = prior.compile_roomdata(shadow, bwork)
            state, rows = prior.stage_roomdata(state, compiled)
        elif batch == 'S1-13':
            compiled, facts, info = prior.compile_vodinfo(shadow, bwork)
            state, rows = prior.stage_vodinfo(state, compiled)
        else:  # S1-14
            compiled, facts, info = compiled_search()
            state, rows = stage_playabledetail(
                state, {prior.SEARCH_OWNER: compiled[prior.SEARCH_OWNER]})
        delta = _delta(before, state)
        report['stages'][batch] = {'status': 'PASS', 'stage': rows, 'delta': delta,
                                   'sourceSha256': snapshot}
    report['treeSha256'] = {name: text_sha(text) for name, text in sorted(state.items())}
    return state, report
