#!/usr/bin/env python3
"""Inspect host20 overlay placement; --assemble compiles and checks temporary DEX files.

The default command reads pinned APKs and current source metadata only. Assembly
reuses build_host's Hotfix2 source compiler, then overlays its 48 owned classes
onto official build.20. It never packages/signs an APK or reads signing keys.
All intermediate files are private temporary files, removed before returning.
"""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import gc
import hashlib
import json
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import build as driver
import build_host as host
import build20_config as cfg

UPSTREAM = cfg.BUILD20['host']['path']
UPSTREAM_SHA = cfg.BUILD20['host']['sha256']
MEMBERS = ('classes.dex', 'classes2.dex')
OVERLAYS = (host.HOST2_JAVA_OWNERS | {host.CACHE_OWNER} | host.PRIMARY_OWNERS
            | host.SCREEN_PRIMARY_OWNERS | host.SCREEN_SECONDARY_OWNERS)
LIMIT = 65536
require = host._require


def digest(data):
    return hashlib.sha256(data).hexdigest()


def facts(data, label):
    # Reuse the actual DEX checksum, sorted table and declaration validator.
    sys.path.insert(0, str(ROOT / 'mpv-channel'))
    from package_subtitles import dex_facts
    result = dex_facts(data, label)
    result['budget'] = {'bytes': len(data), 'sha256': digest(data)}
    for name, offset in (('types', 64), ('protos', 72), ('fields', 80),
                         ('methods', 88), ('classes', 96)):
        result['budget'][name] = struct.unpack_from('<I', data, offset)[0]
    result['budget']['methodHeadroom'] = LIMIT - result['budget']['methods']
    return result


def within_limits(budget):
    return all(budget[name] <= LIMIT for name in ('types', 'protos', 'fields', 'methods', 'classes'))


def locations(dex_facts):
    result = {}
    for member, info in dex_facts.items():
        for row in info['symbols']:
            if row.startswith('C|'):
                owner = host._owner(row)
                require(owner not in result, 'Duplicate class across DEX files: ' + owner)
                result[owner] = member
    return result


def placement(official, owners, mode):
    require(mode in ('official', 'all-secondary'), 'Unknown placement: ' + mode)
    return {owner: (official.get(owner, MEMBERS[1]) if mode == 'official' else MEMBERS[1])
            for owner in sorted(owners)}


def apk_input(path, expected_sha):
    path = path.resolve()
    require(path.is_file() and host._file_sha(path) == expected_sha,
            'Pinned APK changed: ' + str(path))
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), 'Duplicate APK member: ' + str(path))
        dex_names = {name for name in names if name.endswith('.dex')}
        require(dex_names == set(MEMBERS), 'Expected exactly two top-level DEX files')
        data = {name: archive.read(name) for name in MEMBERS}
        meta = json.loads(archive.read('assets/koreplay/protection.json'))
    parsed = {name: facts(value, path.name + '/' + name) for name, value in data.items()}
    gc.collect()
    return data, parsed, {'path': str(path), 'sha256': expected_sha,
                          'applicationId': meta['applicationId'], 'versionCode': meta['versionCode'],
                          'dex': {name: value['budget'] for name, value in parsed.items()}}


def source_inventory():
    sources = {**host.SOURCE_MODULES, **host.MANAGER_SOURCES, **host.DOWNLOADER_SOURCES,
               **host.MODELS_SOURCES, **host.PRIMARY_SOURCES, **host.SCREEN_SOURCES}
    paths = {ROOT / value for value in sources.values()}
    paths.update((ROOT / 'host/compile-stubs').rglob('*.java'))
    paths.update((ROOT / 'tools' / name) for name in
                 ('build.py', 'build_host.py', 'build-inputs20.json',
                  'migrate_host20.py', 'build_host20.py'))
    return {path.relative_to(ROOT).as_posix(): host._file_sha(path) for path in sorted(paths)}


class ProbeContext(driver.Context):
    def run(self, args, label, expected=0, env=None):
        count = len(self.commands)
        try:
            return super().run(args, label, expected, env)
        finally:
            if len(self.commands) > count:
                row = self.commands[-1]
                row['args'] = list(map(str, args))
                if row['exitCode'] != expected:
                    row['failureTail'] = Path(row['log']).read_text()[-5000:]


def check_tools(settings):
    checked = {}
    for name in ('java', 'javac', 'd8', 'smali', 'baksmali', 'android'):
        path = settings['tools'][name]
        sha = host._file_sha(path)
        require(sha == settings['manifest']['tools'][name]['sha256'], 'Pinned tool changed: ' + name)
        checked[name] = {'path': str(path), 'sha256': sha}
    return checked


def compile_overlays(settings, reference, expected_sources, report, log_dir=None, *, synchronize_installer=False):
    with tempfile.TemporaryDirectory(prefix='rev-kore-host20-compile-') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path(tempfile.gettempdir()).resolve(), 'Unexpected temporary root')
        ctx = ProbeContext(settings, work / 'compile', work / 'unused-output')
        try:
            with redirect_stdout(sys.stderr):
                host._compile_host_sources(ctx, reference[MEMBERS[0]], reference[MEMBERS[1]],
                                           ctx.work, settings['tools']['android'])
                host._compile_primary_sources(ctx, reference[MEMBERS[0]], ctx.work,
                                              settings['tools']['android'],
                                              synchronize_installer=synchronize_installer)
            overlay = {}
            for owner in sorted(OVERLAYS):
                group = 'primary' if owner in host.PRIMARY_OWNERS | host.SCREEN_PRIMARY_OWNERS else 'host2'
                path = ctx.work / 'smali' / group / (owner[1:-1] + '.smali')
                text = path.read_text(encoding='utf-8')
                require(host._screen_contract(text, owner)['class'][0].split()[-1] == owner,
                        'Compiled overlay declares a different owner')
                overlay[owner] = text
            compiled = {}
            for member, relative in zip(MEMBERS, ('build/host-primary/classes.dex', 'build/host2/classes.dex')):
                compiled[member] = facts((ctx.work / relative).read_bytes(), 'compiled/' + member)
            declarations = {row for value in compiled.values() for row in value['symbols']
                            if host._owner(row) in OVERLAYS}
            require(len(overlay) == 48 and set(overlay) == OVERLAYS, 'Source overlay boundary changed')
            require(source_inventory() == expected_sources, 'Sources changed while compiling overlays')
            report['compiledOverlayCount'] = len(overlay)
            report['compiledOverlaySmaliSha256'] = {owner: digest(text.encode()) for owner, text in overlay.items()}
            return overlay, declarations
        finally:
            if log_dir is not None:
                destination = Path(log_dir).resolve()
                require(not destination.is_relative_to(work), 'Persistent logs overlap temporary compiler work')
                destination.mkdir(parents=True, exist_ok=True)
                for row in ctx.commands:
                    target = destination / ('compile-' + Path(row['log']).name)
                    shutil.copy2(row['log'], target)
                    row['log'] = str(target)
            report.setdefault('commands', []).extend(ctx.commands)
            require(work.parent == Path(tempfile.gettempdir()).resolve(), 'Temporary cleanup escaped its root')


def verify_candidate(before, after, overlays, declarations, mapping, added=None, retired=()):
    """Check the three class-placement and declaration invariants of the finished build.

    A phase B batch may replace a shipped anonymous class with a named one, so `added` maps
    the classes it introduces onto the DEX that hosts them and `retired` lists the classes it
    removes.  Everything else has to sit exactly where it sat in the official build.
    """
    added, retired = dict(added or {}), set(retired)
    actual = locations(after)
    expected = {owner: member for owner, member in locations(before).items()
                if owner not in overlays and owner not in retired}
    expected.update(mapping)
    expected.update(added)
    require(actual == expected, 'Actual candidate class placement differs from its plan')
    previous = {row for value in before.values() for row in value['symbols']
                if host._owner(row) not in overlays and host._owner(row) not in retired}
    current = {row for value in after.values() for row in value['symbols']
               if host._owner(row) not in overlays and host._owner(row) not in added}
    require(previous == current, 'Candidate changed a non-overlay declaration')
    replaced = {row for value in after.values() for row in value['symbols'] if host._owner(row) in overlays}
    require(replaced == declarations, 'Candidate overlay declarations differ from the compiled current sources')
    require(all(within_limits(value['budget']) for value in after.values()), 'Candidate exceeds a DEX identifier limit')
    return {'classUniquenessVerified': True, 'actualPartitionVerified': True,
            'nonOverlayDeclarationsUnchanged': True, 'compiledOverlayDeclarationsVerified': True}


def assemble(settings, upstream, baseline, overlay, declarations, report, emit_dir=None):
    outcomes = []
    with tempfile.TemporaryDirectory(prefix='rev-kore-host20-layout-') as directory:
        work = Path(directory).resolve()
        require(work.parent == Path(tempfile.gettempdir()).resolve(), 'Unexpected temporary root')
        ctx = ProbeContext(settings, work / 'commands', work / 'unused-output')
        trees = {}
        try:
            with redirect_stdout(sys.stderr):
                for member, data in upstream.items():
                    source = work / member
                    source.write_bytes(data)
                    tree = work / 'official-smali' / member
                    host._run(ctx, [settings['tools']['baksmali'], 'disassemble', source,
                                    '-o', tree, '-j', '2'], 'host20-disassemble-' + member.replace('.', '-'))
                    trees[member] = tree
            keep = {member: {path.relative_to(tree).as_posix(): host._file_sha(path)
                             for path in tree.rglob('*.smali')
                             if 'L' + path.relative_to(tree).with_suffix('').as_posix() + ';' not in OVERLAYS}
                    for member, tree in trees.items()}
            official_locations = locations(baseline)
            for mode in ('official', 'all-secondary'):
                result = {'placement': mode, 'status': 'checking',
                          'mapping': placement(official_locations, OVERLAYS, mode)}
                outcomes.append(result)
                # Each attempt is discarded before the next; only owned temporary files are changed.
                with tempfile.TemporaryDirectory(prefix='attempt-', dir=work) as attempt:
                    attempt = Path(attempt).resolve()
                    require(attempt.parent == work, 'Unexpected attempt directory')
                    staged = {}
                    for member, tree in trees.items():
                        destination = attempt / 'smali' / member
                        shutil.copytree(tree, destination)
                        staged[member] = destination
                        for owner in OVERLAYS:
                            path = destination / (owner[1:-1] + '.smali')
                            if path.is_file():
                                require(path.resolve().is_relative_to(attempt), 'Overlay target escaped temporary tree')
                                path.unlink()
                    for owner, text in overlay.items():
                        path = staged[result['mapping'][owner]] / (owner[1:-1] + '.smali')
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text(text, encoding='utf-8')
                    for member, tree in staged.items():
                        after = {path.relative_to(tree).as_posix(): host._file_sha(path)
                                 for path in tree.rglob('*.smali')
                                 if 'L' + path.relative_to(tree).with_suffix('').as_posix() + ';' not in OVERLAYS}
                        require(keep[member] == after, 'Non-overlay official Smali changed during staging')
                    result['nonOverlaySmaliUnchanged'] = True
                    candidate, failed = {}, []
                    for member, tree in staged.items():
                        output = attempt / member
                        label = 'host20-' + mode + '-' + member.replace('.', '-')
                        try:
                            with redirect_stdout(sys.stderr):
                                host._run(ctx, [settings['tools']['smali'], 'assemble', tree, '-o', output, '-j', '1'], label)
                            require(output.is_file(), 'Assembler produced no DEX')
                            candidate[member] = facts(output.read_bytes(), mode + '/' + member)
                        except (RuntimeError, ValueError) as error:
                            failed.append({'member': member, 'error': str(error)})
                    result['dex'] = {member: value['budget'] for member, value in candidate.items()}
                    if failed:
                        result.update(status='FAIL', failures=failed)
                    else:
                        result.update(verify_candidate(baseline, candidate, OVERLAYS, declarations, result['mapping']),
                                      status='PASS')
                    print(mode + ': ' + result['status'], file=sys.stderr, flush=True)
                    del candidate
                    gc.collect()
        finally:
            report.setdefault('commands', []).extend(ctx.commands)
            require(work.parent == Path(tempfile.gettempdir()).resolve(), 'Temporary cleanup escaped its root')
    return outcomes


def self_test():
    owner, added = 'Lfixture/Existing;', 'Lfixture/Added;'
    official = {owner: MEMBERS[0]}
    assert placement(official, {owner, added}, 'official') == {owner: MEMBERS[0], added: MEMBERS[1]}
    assert placement(official, {owner, added}, 'all-secondary') == {owner: MEMBERS[1], added: MEMBERS[1]}
    budget = dict.fromkeys(('types', 'protos', 'fields', 'methods', 'classes'), LIMIT)
    assert within_limits(budget)
    for key in budget:
        assert not within_limits(dict(budget, **{key: LIMIT + 1}))
    try:
        locations({name: {'symbols': {'C|' + owner + '|1|Ljava/lang/Object;|'}} for name in MEMBERS})
    except ValueError:
        pass
    else:
        raise AssertionError('Duplicate class was accepted')
    before = {MEMBERS[0]: {'symbols': {'C|' + owner + '|1|Ljava/lang/Object;|'}, 'budget': budget},
              MEMBERS[1]: {'symbols': set(), 'budget': budget}}
    after = {name: {'symbols': set(value['symbols']), 'budget': budget} for name, value in before.items()}
    assert verify_candidate(before, after, set(), set(), {})['classUniquenessVerified']
    after[MEMBERS[0]]['symbols'].add('M|' + owner + '->added()V|1')
    try:
        verify_candidate(before, after, set(), set(), {})
    except ValueError:
        pass
    else:
        raise AssertionError('Non-overlay declaration drift was accepted')
    return {'status': 'PASS', 'checks': ['official-placement', 'new-class-secondary', 'all-secondary-placement',
                                       '65536-inclusive', 'each-identifier-overflow', 'duplicate-class',
                                       'candidate-readback', 'non-overlay-drift']}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assemble', action='store_true', help='Compile current sources and actually assemble both DEX layouts')
    parser.add_argument('--self-test', action='store_true', help='Run the small partition/limit assertion checks only')
    args = parser.parse_args(argv)
    if args.self_test:
        print(json.dumps(self_test(), indent=2))
        return 0
    report = {'schemaVersion': 1, 'scope': 'DEX-only migration probe; no APK candidate is produced',
              'status': 'checking', 'readOnly': not args.assemble, 'signingKeysRead': False,
              'deviceTestsExecuted': False, 'temporaryFilesRemoved': False,
              'limitations': ['No core payload migration, package identity rewriting or resealing.',
                              'No Android execution or JVM behavioral regression.',
                              'Existing source semantics are overlaid unchanged; Bootstrap/ReleaseIntegrity version constants are patched by build_host20.',
                              'A DEX layout PASS does not establish full application compatibility.']}
    try:
        settings = driver.load_settings(manifest=ROOT / 'tools/build-inputs20.json')
        reference, reference_facts, ref_summary = apk_input(settings['inputs']['host'], host.REFERENCE_SHA)
        upstream, upstream_facts, up_summary = apk_input(ROOT / UPSTREAM, UPSTREAM_SHA)
        require(up_summary['applicationId'] == 'com.koreplay.mobile'
                and up_summary['versionCode'] == cfg.UPSTREAM_VERSION_CODE,
                'Unexpected official build.20 identity')
        sources = source_inventory()
        expected = locations(upstream_facts)
        report.update(inputs={'reference': ref_summary, 'official': up_summary}, sourceSha256=sources,
                      sourceOverlayCount=len(OVERLAYS), identifierLimit=LIMIT,
                      placementPlan=placement(expected, OVERLAYS, 'official'),
                      newClasses=sorted(OVERLAYS - expected.keys()))
        for data, info in ((reference, reference_facts), (upstream, upstream_facts)):
            require(all(within_limits(value['budget']) for value in info.values()), 'Input DEX already exceeds a limit')
        if args.assemble:
            report['tools'] = check_tools(settings)
            overlay, declarations = compile_overlays(settings, reference, sources, report)
            report['layouts'] = assemble(settings, upstream, upstream_facts, overlay, declarations, report)
            require(source_inventory() == sources, 'Sources changed during migration probe')
            passed = [row['placement'] for row in report['layouts'] if row['status'] == 'PASS']
            report.update(status='PASS' if passed else 'FAIL', passingLayouts=passed)
        else:
            report['status'] = 'PLAN_ONLY'
    except Exception as error:
        report.update(status='ERROR', error=type(error).__name__ + ': ' + str(error))
    finally:
        report['temporaryFilesRemoved'] = True
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['status'] in ('PASS', 'PLAN_ONLY') else 1


if __name__ == '__main__':
    raise SystemExit(main())
