#!/usr/bin/env python3
"""build.20 phase B host batches: source takeover for host ApiConfig owners.

Sources live in b-src20/host-src (Java owners + compile-only stubs).  Each batch
compiles its owners with javac/D8, then splices only the listed method bodies
into the frozen reference Smali tree; every other owner, method, field and class
shell stays byte-identical.  The seam is opt-in, so the default host20 build
keeps its existing behaviour.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools'), str(ROOT / 'mpv-channel')]
import patch_core13 as prior

METHOD = prior.METHOD
FIELD_WITH_VALUE = re.compile(r'^\.field ([^\n]*?)([A-Za-z$0-9_]+):(\S+?)(?: = [^\n]*)?$', re.M)
require = prior.require
digest = prior.digest
text_sha = prior.text_sha
methods = prior.methods
read_tree = prior.read_tree

SRC_ROOT = ROOT / 'b-src20'
API = 'com/github/tvbox/osc/api/'
OWNER = API + 'ApiConfig.smali'

BATCH_ORDER = ('B4', 'B5a', 'B5b')

# ---- B4: ApiConfig source management (16 methods) ---------------------------
B4_METHODS = frozenset({
    '<init>()V',
    '<clinit>()V',
    'get()Lcom/github/tvbox/osc/api/ApiConfig;',
    'getSource(Ljava/lang/String;)Lcom/github/tvbox/osc/bean/SourceBean;',
    'getSourceBeanList()Ljava/util/List;',
    'getHomeSourceBean()Lcom/github/tvbox/osc/bean/SourceBean;',
    'getPushSourceBean()Lcom/github/tvbox/osc/bean/SourceBean;',
    'getPushSourceBeanList()Ljava/util/List;',
    'getSwitchSourceBeanList()Ljava/util/List;',
    'copySources()Ljava/util/List;',
    'clearAllSources()V',
    'removeSource(Ljava/lang/String;)Z',
    'reorderSources(Ljava/util/List;)Z',
    'setSourceBean(Lcom/github/tvbox/osc/bean/SourceBean;)V',
    'getCurrentProxySource(Ljava/util/Map;)Lcom/github/tvbox/osc/bean/SourceBean;',
    'isNodeJsSource(Lcom/github/tvbox/osc/bean/SourceBean;)Z',
})
B4_OWNERS = {OWNER: B4_METHODS}
B4_SOURCES = {OWNER: 'host-src/java/com/github/tvbox/osc/api/ApiConfig.java'}

# ---- B5a: ApiConfig config text parsing and address helpers (13 methods) ----
B5A_METHODS = frozenset({
    'closeQuietly(Ljava/io/Closeable;)V',
    'jarLoadWarning(Lcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;'
    'Ljava/lang/String;)V',
    'clanContentFix(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
    'trimJsonObject(Ljava/lang/String;)Ljava/lang/String;',
    'resetConfigData()V',
    'extractQuotedAttr(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
    'clearApiLinesIfUnmatched(Ljava/lang/String;)V',
    'clanToAddress(Ljava/lang/String;)Ljava/lang/String;',
    'fixContentPath(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
    'switchApiCollectionIfNeeded(Ljava/lang/String;Ljava/lang/String;)Z',
    'configUrl(Ljava/lang/String;)Ljava/lang/String;',
    'parseApiCollection(Ljava/lang/String;)Ljava/util/ArrayList;',
    'FindResult(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
})
B5A_OWNERS = {OWNER: B5A_METHODS}
B5A_SOURCES = {OWNER: 'host-src/java/com/github/tvbox/osc/api/ApiConfig.java'}

# ---- B5b: ApiConfig config materialisation (2 methods) ----------------------
B5B_METHODS = frozenset({
    'parseJson(Ljava/lang/String;Ljava/lang/String;)V',
    'loadDefaultConfig()V',
})
B5B_OWNERS = {OWNER: B5B_METHODS}
B5B_SOURCES = {OWNER: 'host-src/java/com/github/tvbox/osc/api/ApiConfig.java'}

# The owner source carries the batch bodies; the other declarations it calls are
# compile-only stubs (never dexed).  SourceBean is the real Core source so the
# compiled bodies see the shipped method signatures.
HOST_STUBS = (
    'core-src/compile-stubs/android/os/Handler.java',
    'core-src/compile-stubs/android/util/Base64.java',
    'core-src/compile-stubs/com/github/tvbox/osc/player/MediaUriResolver.java',
    'core-src/compile-stubs/com/github/tvbox/osc/server/ControlManager.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/AES.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/DefaultConfig.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/HistoryHelper.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/LOG.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/RegexUtils.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/WebSniffRules.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/VideoParseRuler.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/M3u8.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/OkGoHelper.java',
    'core-src/compile-stubs/com/github/tvbox/osc/bean/ParseBean.java',
    'core-src/compile-stubs/com/github/tvbox/osc/bean/IJKCode.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/AdBlocker.java',
    'core-src/compile-stubs/com/github/tvbox/osc/bean/LiveSettingItem.java',
    'core-src/compile-stubs/com/github/tvbox/osc/bean/LiveSettingGroup.java',
    'core-src/compile-stubs/android/os/Looper.java',
    'core-src/compile-stubs/android/text/TextUtils.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/MD5.java',
    'core-src/compile-stubs/com/orhanobut/hawk/Hawk.java',
    'core-src/compile-stubs/com/google/gson/Gson.java',
    'core-src/compile-stubs/com/google/gson/JsonElement.java',
    'core-src/compile-stubs/com/google/gson/JsonObject.java',
    'core-src/compile-stubs/com/google/gson/JsonArray.java',
    'host-src/compile-stubs/com/github/tvbox/osc/viewmodel/SourceViewModel.java',
)
HOST_EXTRA = ('core-src/java/com/github/tvbox/osc/bean/SourceBean.java',)

BATCHES = {
    'B4': {'owners': B4_OWNERS, 'sources': B4_SOURCES, 'stubs': HOST_STUBS, 'extra': HOST_EXTRA},
    'B5a': {'owners': B5A_OWNERS, 'sources': B5A_SOURCES, 'stubs': HOST_STUBS, 'extra': HOST_EXTRA},
    'B5b': {'owners': B5B_OWNERS, 'sources': B5B_SOURCES, 'stubs': HOST_STUBS, 'extra': HOST_EXTRA},
}

ALL_SOURCES = tuple(sorted({path for name in BATCH_ORDER
                            for path in BATCHES[name]['sources'].values()}))


def source_snapshot(batch):
    spec = BATCHES[batch]
    paths = set(spec['sources'].values())
    paths |= set(spec['stubs'])
    paths |= set(spec['extra'])
    paths |= {'tools/b_host20.py'}
    return {name: digest((SRC_ROOT / name).read_bytes()) if not name.startswith('tools/')
            else digest((ROOT / name).read_bytes()) for name in sorted(paths)}


def compile_batch(ctx, work, batch):
    """Compile the batch owners from b-src20/host-src with javac/D8 and return the smali tree."""
    spec = BATCHES[batch]
    src = SRC_ROOT
    java = work / ('java-' + batch.lower())
    joint, stubs = java / 'joint', java / 'stubs'
    for folder in (joint, stubs):
        folder.mkdir(parents=True, exist_ok=True)
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    android = ctx.tools['android']
    stub_files = sorted(p for p in (src / 'core-src/compile-stubs').rglob('*.java')
                        if p.relative_to(src).as_posix() in set(spec['stubs']))
    stub_files += sorted(p for p in (src / 'host-src/compile-stubs').rglob('*.java')
                         if p.relative_to(src).as_posix() in set(spec['stubs']))
    require(len(stub_files) == len(spec['stubs']), 'Host batch stub set differs: ' + repr(
        sorted(set(spec['stubs']) ^ {p.relative_to(src).as_posix() for p in stub_files})))
    ctx.run([*common, '-bootclasspath', android, '-d', stubs, *stub_files],
            'b-host-javac-' + batch.lower() + '-stubs')
    owners = sorted(spec['sources'].values())
    joint_sources = sorted(set(owners) | set(spec['extra']))
    ctx.run([*common, '-bootclasspath', android, '-classpath', str(stubs),
             '-d', joint, *[src / path for path in joint_sources]],
            'b-host-javac-' + batch.lower() + '-owners')
    expected_joint = sorted(path.removeprefix('host-src/java/')[:-5] + '.class'
                            if path.startswith('host-src/') else
                            path.removeprefix('core-src/java/')[:-5] + '.class'
                            for path in joint_sources)
    actual = sorted(p.relative_to(joint).as_posix() for p in joint.rglob('*.class'))
    # A batch source may declare nested types (the shipped ApiConfig callbacks) so the
    # batch bodies compile against the real declarations.  They are scaffolding only:
    # exactly the listed owners are dexed, and every nested type must already exist in
    # the reference class file, which stage_batch re-checks against the Smali tree.
    owner_bases = {owner[:-6] for owner in spec['sources']}
    nested = [name for name in actual if name not in expected_joint
              and '$' in name and name.split('$', 1)[0] in owner_bases]
    unexpected = sorted(set(actual) - set(expected_joint) - set(nested))
    require(not unexpected, 'Host batch javac emitted an unexpected owner set: '
            + repr(unexpected))
    classes = java / 'classes'
    classes.mkdir()
    for owner in spec['sources']:
        path = classes / (owner[:-6] + '.class')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((joint / (owner[:-6] + '.class')).read_bytes())

    def pack(folder, name):
        path = java / name
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for item in sorted(folder.rglob('*.class')):
                info = zipfile.ZipInfo(item.relative_to(folder).as_posix(), (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, item.read_bytes())
        return path

    jars = [pack(classes, batch.lower() + '-source.jar'), pack(stubs, batch.lower() + '-stubs.jar'),
            pack(joint, batch.lower() + '-joint.jar')]
    dex_dir = java / (batch.lower() + '-dex')
    dex_dir.mkdir()
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android,
             '--classpath', str(jars[1]), '--classpath', str(jars[2]),
             '--output', dex_dir, jars[0]], 'b-host-d8-' + batch.lower())
    require({p.name for p in dex_dir.iterdir()} == {'classes.dex'},
            'Host batch D8 emitted unexpected files')
    dex = (dex_dir / 'classes.dex').read_bytes()
    tree = java / (batch.lower() + '-smali')
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree,
             dex_dir / 'classes.dex'], 'b-host-disassemble-' + batch.lower())
    compiled = read_tree(tree)
    require(set(compiled) == set(spec['sources']),
            'Host batch D8 contains a stub, nested or unrelated owner')
    return compiled, {
        'owners': sorted('L' + name[:-6] + ';' for name in compiled),
        'compileOnlyNested': sorted('L' + name[:-6] + ';' for name in nested),
        'sourceOwnerCount': len(compiled),
        'sourceDexSha256': digest(dex),
        'sourceJarSha256': digest(jars[0].read_bytes()),
        'compileStubJarSha256': digest(jars[1].read_bytes()),
        'classSha256': {owner[:-6] + '.class': digest((classes / (owner[:-6] + '.class')).read_bytes())
                        for owner in spec['sources']},
        'compileOnlyStubsExcluded': True,
    }


def stage_batch(tree, compiled, batch, nested=()):
    """Splice the batch's target methods into the frozen reference owners."""
    spec = BATCHES[batch]
    missing_nested = sorted(owner for owner in nested
                           if owner[1:-1] + '.smali' not in tree)
    require(not missing_nested,
            'Compile-only nested type is absent from the reference class set: '
            + repr(missing_nested))
    owners = {owner: set(names) for owner, names in spec['owners'].items()}
    require(set(compiled) == set(owners), 'Host batch owner set differs: '
            + repr(sorted(set(compiled) ^ set(owners))))
    require(set(owners) <= set(tree), 'Host batch reference owner missing')
    staged, migrated, frozen_extras, preserved = dict(tree), {}, {}, {}
    synthetic_restored = {}

    def shell(text):
        text = re.sub(r'^\.source [^\n]*\n?', '', text, flags=re.M)
        fields = []
        # Reference smali may carry a static initialiser suffix (` = null`); the
        # frozen field line stays untouched, so only name/type/flags are compared.
        for modifiers, name, descriptor in FIELD_WITH_VALUE.findall(text):
            fields.append((name, descriptor, frozenset(modifiers.split())))
        return (re.findall(r'^\.class [^\n]+$', text, re.M), re.findall(r'^\.super [^\n]+$', text, re.M),
                fields)

    def field_flags(owner, reference_fields, compiled_fields):
        restored, order = [], [name for name, _, _ in reference_fields]
        wanted_by_name = {name: (descriptor, modifiers) for name, descriptor, modifiers in reference_fields}
        positions = []
        for name, descriptor, compiled_modifiers in compiled_fields:
            require(name in wanted_by_name,
                    'Compiled host batch field is absent from the reference class: ' + owner + ' ' + name)
            wanted_descriptor, wanted = wanted_by_name[name]
            require(descriptor == wanted_descriptor,
                    'Compiled host batch field type differs from the reference class: ' + owner + ' ' + name)
            require(compiled_modifiers <= wanted,
                    'Compiled host batch field gained a modifier: ' + owner + ' ' + name)
            missing = wanted - compiled_modifiers
            require(missing <= {'synthetic'},
                    'Compiled host batch field lost a modifier the reference does not own: '
                    + owner + ' ' + name)
            if missing:
                restored.append(name + ':+' + '+'.join(sorted(missing)))
            positions.append(order.index(name))
        require(len(set(positions)) == len(positions) and positions == sorted(positions),
                'Compiled host batch field order differs from the reference class: ' + owner)
        return restored

    for owner in sorted(owners):
        targets = owners[owner]
        original, source = tree[owner], compiled[owner]
        original_shell, source_shell = shell(original), shell(source)
        require(original_shell[:2] == source_shell[:2], 'Host batch class shell differs: ' + owner)
        synthetic_restored['L' + owner[:-6] + ';'] = field_flags(owner, original_shell[2], source_shell[2])
        old, new = methods(original), methods(source)
        require(targets <= old.keys(), 'Reference host batch method missing: ' + owner)
        require(targets <= new.keys(), 'Compiled host batch method is missing: ' + owner)
        require(set(new) <= set(old),
                'Compiled host batch method is absent from the reference class: ' + owner
                + ' ' + repr(sorted(set(new) - set(old))))
        for identity in sorted(targets):
            require(old[identity].group().splitlines()[0] == new[identity].group().splitlines()[0],
                    'Host batch method declaration differs: ' + owner + ' ' + identity)
        staged_owner = METHOD.sub(
            lambda match: new[match.group().splitlines()[0].split()[-1]].group()
            if match.group().splitlines()[0].split()[-1] in targets else match.group(), original)
        require(METHOD.sub('', staged_owner) == METHOD.sub('', original),
                'Host batch splice changed the class shell or metadata: ' + owner)
        require(all(methods(staged_owner)[name].group() == body.group() for name, body in old.items()
                    if name not in targets), 'Host batch splice changed a non-target method: ' + owner)
        staged[owner] = staged_owner
        migrated['L' + owner[:-6] + ';'] = sorted(targets)
        frozen_extras['L' + owner[:-6] + ';'] = sorted(old.keys() - targets)
        preserved[owner] = {name: text_sha(body.group()) for name, body in old.items() if name not in targets}
    require(all(text == staged[name] for name, text in tree.items() if name not in owners),
            'Host batch staging changed a non-target owner')
    return staged, {
        'migratedMethodsByOwner': migrated,
        'migratedMethodCount': sum(len(rows) for rows in migrated.values()),
        'preservedMethodCount': sum(len(rows) for rows in preserved.values()),
        'preservedMethodsByOwner': {('L' + owner[:-6] + ';'): len(rows) for owner, rows in preserved.items()},
        'preservedMethodSha256': {('L' + owner[:-6] + ';'): rows for owner, rows in preserved.items()},
        'frozenExtrasByOwner': frozen_extras,
        'syntheticFieldFlagsRestored': synthetic_restored,
        'classShellAndFieldMetadataPreserved': True,
        'nonTargetOwnersPreserved': True,
    }


def _delta(before, after):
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
    """Stage the requested host batches and return (tree, report)."""
    work = Path(work)
    require(tuple(batches), 'At least one host batch is required')
    unknown = set(batches) - set(BATCH_ORDER)
    require(not unknown, 'Unknown host batch: ' + repr(sorted(unknown)))
    require(list(batches) == [name for name in BATCH_ORDER if name in batches],
            'Host batches must follow order: ' + ', '.join(BATCH_ORDER))
    state, report = dict(tree), {'batches': list(batches), 'stages': {}, 'sourceSha256': {}}
    for batch in batches:
        before = dict(state)
        bwork = work / ('b-host-' + batch.lower())
        compiled, facts = compile_batch(ctx, bwork, batch)
        state, rows = stage_batch(state, compiled, batch, facts['compileOnlyNested'])
        report['stages'][batch] = {
            'status': 'PASS', 'stage': rows, 'delta': _delta(before, state), 'compile': facts,
            'sourceSha256': source_snapshot(batch),
        }
    report['treeSha256'] = {name: text_sha(text) for name, text in sorted(state.items())}
    return state, report


def build_candidate(ctx, reference_dex, work, batches=('B4',), label='host'):
    """Disassemble the reference host DEX, apply host batches, assemble and read back."""
    reference_dex, work = Path(reference_dex).resolve(), Path(work).resolve()
    require(reference_dex.is_file(), 'Reference host DEX missing: ' + str(reference_dex))
    require(not (work / 'classes.dex').exists(), 'Host candidate output must be fresh')
    work.mkdir(parents=True, exist_ok=True)
    ref_tree = work / 'reference-smali'
    if not ref_tree.exists():
        ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', ref_tree,
                 reference_dex], 'b-host-disassemble-reference')
    tree = read_tree(ref_tree)
    merged, phase_b = apply(ctx, work, tree, batches)
    stage = work / 'merged-smali'
    for name, text in merged.items():
        path = stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    output = work / 'classes.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', output, stage],
            'b-host-assemble', expected=0)
    readback_tree = work / 'readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', readback_tree,
             output], 'b-host-readback', expected=0)
    actual = read_tree(readback_tree)
    require(actual.keys() == merged.keys(), 'Host readback class set changed')
    differing = [name for name in merged if actual[name] != merged[name]]
    require(not differing, 'Host readback body changed: ' + ', '.join(differing[:5]))
    blob = output.read_bytes()
    report = {
        'status': 'PASS',
        'artifact': str(output),
        'referenceDexSha256': digest(reference_dex.read_bytes()),
        'dexSha256': digest(blob),
        'dexBytes': len(blob),
        'classCount': len(merged),
        'bBatches': list(batches),
        'phaseB': phase_b,
        'readbackClasses': len(actual),
        'readbackTextIdentical': True,
        'deviceTestsExecuted': False,
    }
    return blob, report


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', required=True, type=Path)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--batches', default='B4')
    args = parser.parse_args(argv)
    import build as driver
    settings = driver.load_settings(manifest=ROOT / 'tools/build-inputs20.json')
    work = args.work.resolve()
    import shutil
    for name in ('logs', 'tmp', 'tool-bin', 'b-host-b4', 'merged-smali', 'readback-smali'):
        stale = work / name
        if stale.is_dir():
            shutil.rmtree(stale)
        elif stale.exists():
            stale.unlink()
    work.mkdir(parents=True, exist_ok=True)
    ctx = driver.Context(settings, work, work.parent / 'unused-out')
    blob, report = build_candidate(ctx, args.reference, work, tuple(args.batches.split(',')))
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'dexSha256': report['dexSha256'],
                      'dexBytes': report['dexBytes']}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
