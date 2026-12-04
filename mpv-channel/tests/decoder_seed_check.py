#!/usr/bin/env python3
"""Check exact seed migration with actual smali and deterministic I/O doubles.

Assemble/round-trip the whole host2 DEX; no Android or device operations.
"""
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

sys.dont_write_bytecode = True
PROJECT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PROJECT), str(PROJECT.parent)]
spec = importlib.util.spec_from_file_location('decoder_seed', PROJECT / 'patch_decoder_seed.py')
patch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch)
OWNER = 'Lcom/github/tvbox/osc/mobile/security/NativeIdentity;'
METHODS = re.compile(r'^\.method ([^\n]+)\n(.*?)^\.end method', re.M | re.S)
MPV = 'mpv-arm64-v8a.koreplugin'
UI = 'ui-arm64-v8a.koreplugin'
PLUGINS = '/data/plugins/'


def methods(text):
    return {head.split()[-1]: (head, body) for head, body in METHODS.findall(text)}


class Obj:
    def __init__(self, cls, **fields):
        self.cls, self.fields = cls, fields


def file(path):
    return Obj('Ljava/io/File;', path=path)


class VM:
    """Only the two real smali methods run; unsupported code fails closed."""
    def __init__(self, text, installed=None, assets=None, hash_overrides=None):
        self.methods = methods(text)
        self.files = {PLUGINS + name: data for name, data in (installed or {}).items()}
        self.assets = assets or {}
        self.hash_overrides = hash_overrides or {}
        self.active_hash_override = None
        self.dirs = {'/data', PLUGINS.rstrip('/')}
        self.opened = []
        self.commits = []
        self.trials = 0
        self.before_commit = None

    def invoke(self, owner, sig, args):
        name = sig.split('(')[0]
        if owner == OWNER:
            if name == 'hex': return args[0].hex()
            assert name == 'brokenTrial', sig
            self.trials += 1
            if self.before_commit and self.trials == 2:
                self.before_commit(self)
            return self.run(sig, args)
        if owner == 'Ljava/lang/String;':
            if name == 'equals': return int(args[0] == args[1])
            if name == 'matches': return int(re.fullmatch(args[1], args[0]) is not None)
        if owner == 'Ljava/lang/StringBuilder;':
            if name == '<init>': args[0].fields['text'] = ''; return
            if name == 'append': args[0].fields['text'] += args[1]; return args[0]
            if name == 'toString': return args[0].fields['text']
        if owner == 'Landroid/content/Context;':
            if name == 'getNoBackupFilesDir': return file('/data')
            if name == 'getAssets': return Obj('Assets')
        if owner == 'Landroid/content/res/AssetManager;':
            if name == 'list':
                assert args[1] == 'kore-own/plugins'; return list(self.assets)
            if name == 'open':
                key = args[1].removeprefix('kore-own/plugins/')
                return Obj('Stream', stream=io.BytesIO(self.assets[key]))
        if owner == 'Ljava/io/File;':
            if name == '<init>':
                args[0].fields['path'] = args[1].fields['path'].rstrip('/') + '/' + args[2]; return
            if name == 'createTempFile':
                path = args[2].fields['path'] + '/own-' + str(len(self.files)) + '.part'
                assert path not in self.files
                self.files[path] = b''; return file(path)
            path = args[0].fields['path']
            if name == 'getName': return path.rsplit('/', 1)[-1]
            if name == 'isFile': return int(path in self.files)
            if name == 'isDirectory': return int(path in self.dirs)
            if name == 'exists': return int(path in self.files or path in self.dirs)
            if name == 'mkdirs': self.dirs.add(path); return 1
            if name == 'delete': return int(self.files.pop(path, None) is not None)
            if name == 'deleteOnExit': raise AssertionError('unexpected deleteOnExit')
            if name == 'renameTo':
                destination = args[1].fields['path']
                self.files[destination] = self.files.pop(path)
                self.commits.append(destination); return 1
        if owner == 'Ljava/security/MessageDigest;':
            if name == 'getInstance':
                assert args == ['SHA-256']; return hashlib.sha256()
            if name == 'update': args[0].update(args[1][args[2]:args[2] + args[3]]); return
            if name == 'digest':
                if self.active_hash_override is not None:
                    digest = bytes.fromhex(self.active_hash_override)
                    self.active_hash_override = None
                    return digest
                return args[0].digest()
        if owner in ('Ljava/io/FileInputStream;', 'Ljava/io/FileOutputStream;') and name == '<init>':
            path = args[1].fields['path']
            if owner == 'Ljava/io/FileInputStream;':
                args[0].fields['stream'] = io.BytesIO(self.files[path]); self.opened.append(path)
                self.active_hash_override = self.hash_overrides.get(path)
            else:
                self.files[path] = b''
                args[0].fields.update(stream=io.BytesIO(), output=path)
            return
        if owner in ('Ljava/io/FileInputStream;', 'Ljava/io/FileOutputStream;', 'Ljava/io/InputStream;'):
            stream = args[0].fields['stream']
            if name == 'read':
                data = stream.read(len(args[1]))
                if not data: return -1
                args[1][:len(data)] = data; return len(data)
            if name == 'write': stream.write(args[1][args[2]:args[2] + args[3]]); return
            if name == 'getFD': return Obj('FD')
            if name == 'close':
                if 'output' in args[0].fields:
                    self.files[args[0].fields['output']] = stream.getvalue()
                stream.close(); return
        if owner == 'Ljava/io/FileDescriptor;' and name == 'sync': return
        raise AssertionError(('unsupported invoke', owner, sig))

    def run(self, signature, args):
        _, body = self.methods[signature]
        code, labels, annotation = [], {}, False
        for line in body.splitlines():
            line = line.strip()
            if line.startswith('.annotation'): annotation = True
            if annotation:
                if line == '.end annotation': annotation = False
                continue
            if not line or line.startswith(('.', '#')): continue
            if line.startswith(':'): labels[line] = len(code)
            else: code.append(line)
        count = int(re.search(r'\.registers (\d+)', body).group(1))
        registers = {'v' + str(count - len(args) + i): value for i, value in enumerate(args)}
        def key(reg): return 'v' + str(count - len(args) + int(reg[1:])) if reg.startswith('p') else reg
        def read(reg): return registers[key(reg)]
        def put(reg, value): registers[key(reg)] = value
        pc, steps, pending, monitors = 0, 0, None, 0
        while pc < len(code):
            steps += 1
            assert steps < 100000, 'smali did not terminate'
            row = code[pc]; pc += 1
            op, _, tail = row.partition(' ')
            parts = [part.strip() for part in tail.split(',')]
            if op.startswith('invoke-'):
                group, target = tail.split('}, ', 1)
                values = [read(reg.strip()) for reg in group[1:].split(',') if reg.strip()]
                owner, sig = target.split('->', 1)
                pending = self.invoke(owner, sig, values)
            elif op.startswith('move-result'): put(parts[0], pending)
            elif op.startswith('move'): put(parts[0], read(parts[1]))
            elif op == 'const-string': put(parts[0], json.loads(tail.split(', ', 1)[1]))
            elif op == 'const-class': put(parts[0], parts[1])
            elif op.startswith('const'): put(parts[0], int(parts[1], 0))
            elif op == 'new-instance': put(parts[0], Obj(parts[1]))
            elif op == 'new-array':
                assert parts[2] == '[B'; put(parts[0], bytearray(read(parts[1])))
            elif op == 'array-length': put(parts[0], len(read(parts[1])))
            elif op == 'aget-object': put(parts[0], read(parts[1])[read(parts[2])])
            elif op == 'add-int/lit8': put(parts[0], read(parts[1]) + int(parts[2], 0))
            elif op == 'monitor-enter': monitors += 1
            elif op == 'monitor-exit': monitors -= 1; assert monitors >= 0
            elif op.startswith('goto'): pc = labels[parts[0]]
            elif op.startswith('if-'):
                a = read(parts[0])
                if op.endswith('z'): b, dest, test = 0, parts[1], op[3:-1]
                else: b, dest, test = read(parts[1]), parts[2], op[3:]
                take = {'eq': lambda: a == b, 'ne': lambda: a != b, 'ge': lambda: a >= b}[test]
                if take(): pc = labels[dest]
            elif op.startswith('return'):
                assert monitors == 0
                return None if op == 'return-void' else read(parts[0])
            else: raise AssertionError(('unsupported instruction', row))
        raise AssertionError('smali fell through')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host2-smali', type=Path, default=Path('/tmp/rev-kore-mpv-channel/decoder/host2-smali'))
    parser.add_argument('--host2-dex', type=Path, default=Path('/tmp/rev-kore-mpv-channel/materials-tracks/build-inputs/host2/classes.dex'))
    parser.add_argument('--tracks-record', type=Path, default=PROJECT / 'reports/tracks/build-record.json')
    parser.add_argument('--report', type=Path, default=PROJECT / 'reports/decoder/seed-check.json')
    args = parser.parse_args()
    record = json.loads(args.tracks_record.read_text())
    baseline = args.host2_dex.read_bytes()
    assert patch.sha(baseline) == record['seedMigrationDex']['sha256']
    old, evidence = {}, {}
    apk = Path(record['apk'])
    with zipfile.ZipFile(apk) as package:
        assert package.read('classes2.dex') == baseline
        for kind, version, expected in [('mpv', '1.0.1', patch.KNOWN_MPV), ('ui', '1.0.13', patch.KNOWN_UI)]:
            name = kind + '-arm64-v8a.koreplugin'
            artifact = apk.parent / 'plugins' / f'{kind}-arm64-v8a-own-{version}.koreplugin'
            data = artifact.read_bytes()
            assert patch.sha(data) == record['payloads'][kind]['containerSha256'] == expected
            assert package.read('assets/kore-own/plugins/' + name) == data
            with zipfile.ZipFile(io.BytesIO(data)) as plugin:
                manifest = json.loads(plugin.read('plugin.json'))
            assert manifest['pluginId'] == kind and manifest['pluginVersion'] == version
            old[name] = data
            evidence[kind] = {'version': version, 'bytes': len(data), 'sha256': expected,
                              'file': str(artifact), 'apkOriginalIdentical': True}
    original = (args.host2_smali / patch.CLASS).read_bytes()
    original_methods = methods(original.decode())
    checks = []
    def ok(name, condition):
        assert condition, name
        checks.append(name)
    temp_root = patch.OUTPUT.parents[2]
    temp_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='seed-check-', dir=temp_root) as temporary:
        work = Path(temporary) / 'host2'
        shutil.copytree(args.host2_smali, work)
        target = work / patch.CLASS
        patch.patch_seed(work, dry_run=True)
        ok('dry_run_preserves_bytes', target.read_bytes() == original)
        cli = subprocess.run([sys.executable, str(PROJECT / 'patch_decoder_seed.py'),
                              '--host2-smali', str(work)], check=True, capture_output=True, text=True)
        build = json.loads(cli.stdout)
        updated = target.read_text()
        updated_methods = methods(updated)
        ok('only_two_method_bodies_changed', set(original_methods) == set(updated_methods) and
           {name for name in original_methods if original_methods[name] != updated_methods[name]} ==
           {'brokenTrial(Ljava/io/File;)Z', 'seedBundled(Landroid/content/Context;)V'})
        ok('seed_only_marker_changed', updated_methods[patch.SEED.split()[-1]][1] ==
           original_methods[patch.SEED.split()[-1]][1].replace(patch.OLD_MARKER, patch.NEW_MARKER))
        ok('only_one_decoder_marker', updated.count(patch.NEW_MARKER) == 1 and patch.OLD_MARKER not in updated)
        for label, raw in [('duplicate_apply', updated.encode()),
                           ('seed_anchor_drift', original.replace(b'Expected ten bundled plugins', b'Unexpected ten bundled plugins')),
                           ('trial_anchor_drift', original.replace(b'const/4 v0, 0x0', b'const/4 v0, 0x1', 1)),
                           ('missing_method', original.replace(b'.method private static brokenTrial', b'.method private static otherTrial')),
                           ('duplicate_method', original + b'\n.method ' + patch.TRIAL.encode() + b'\n.end method\n')]:
            target.write_bytes(raw)
            try:
                patch.patch_seed(work)
            except ValueError:
                ok(label + '_fails_before_write', target.read_bytes() == raw and not target.with_suffix('.decoder-tmp').exists())
            else: raise AssertionError(label + ' unexpectedly accepted')
        target.write_text(updated)
        signature = 'brokenTrial(Ljava/io/File;)Z'
        for kind, name, expected in [
                ('tracks-mpv', MPV, patch.KNOWN_MPV), ('tracks-ui', UI, patch.KNOWN_UI),
                ('interim-mpv', MPV, patch.INTERIM_MPV), ('interim-ui', UI, patch.INTERIM_UI),
                ('decoder-v1-mpv', MPV, patch.DECODER_V1_MPV),
                ('decoder-v1-ui', UI, patch.DECODER_V1_UI),
                ('decoder-v2-ui', UI, patch.DECODER_V2_UI)]:
            vm = VM(updated, {name: b'fixed hash fixture'}, hash_overrides={PLUGINS + name: expected})
            ok(kind + '_matching_hash_upgrades', vm.run(signature, [file(PLUGINS + name)]) == 1)
            for other in [UI if name == MPV else MPV, 'custom-arm64-v8a.koreplugin', 'zhuiju-arm64-v8a.koreplugin']:
                vm = VM(updated, {other: b'fixed hash fixture'}, hash_overrides={PLUGINS + other: expected})
                ok(kind + '_wrong_filename_' + other, vm.run(signature, [file(PLUGINS + other)]) == 0)
            vm = VM(updated, {name: b'near-match'}, hash_overrides={PLUGINS + name: '0' * 64})
            ok(kind + '_nonmatching_hash_preserved', vm.run(signature, [file(PLUGINS + name)]) == 0)
        for kind, version in [('mpv', '1.0.0'), ('ui', '1.0.12')]:
            legacy = apk.parent.parent / 'plugins' / f'{kind}-arm64-v8a-own-{version}.koreplugin'
            name = kind + '-arm64-v8a.koreplugin'
            vm = VM(updated, {name: legacy.read_bytes()})
            ok(kind + '_basic_version_preserved', vm.run(signature, [file(PLUGINS + name)]) == 0)
        vm = VM(updated)
        ok('missing_file_not_selected', vm.run(signature, [file(PLUGINS + MPV)]) == 0)
        vm.dirs.add(PLUGINS + UI)
        ok('directory_not_selected', vm.run(signature, [file(PLUGINS + UI)]) == 0)
        names = [MPV, UI] + [kind + '-arm64-v8a.koreplugin' for kind in
                            ['ijk', 'java', 'media3', 'node', 'nodeprojects', 'python', 'quickjs', 'zhuiju']]
        assets = {name: ('new bundled ' + name).encode() for name in names}
        installed = {name: ('user installed ' + name).encode() for name in names}
        installed.update(old)
        installed['custom-arm64-v8a.koreplugin'] = old[MPV]
        installed[patch.OLD_MARKER] = b'original tracks marker'
        installed[patch.OLDER_MARKER] = b'previous decoder v1 marker'
        installed[patch.PREVIOUS_MARKER] = b'previous decoder v2 marker'
        installed[patch.PREVIOUS_DECODER_V3_MARKER] = b'previous decoder v3 marker'
        vm = VM(updated, installed, assets)
        seed_sig = patch.SEED.split()[-1]
        vm.run(seed_sig, [Obj('Context')])
        ok('exact_two_commits', set(vm.commits) == {PLUGINS + MPV, PLUGINS + UI} and len(vm.commits) == 2)
        ok('matching_files_reseeded', all(vm.files[PLUGINS + name] == assets[name] for name in old))
        ok('unknown_plugins_and_old_markers_preserved', all(vm.files[PLUGINS + name] == data for name, data in installed.items() if name not in old))
        ok('new_marker_written_after_migration', PLUGINS + patch.NEW_MARKER in vm.files)
        interim = {name: ('user installed ' + name).encode() for name in names}
        interim.update({MPV: b'interim MPV 1.0.2 candidate', UI: b'interim UI 1.0.14 candidate',
                        patch.OLDER_MARKER: b'previous decoder v1 marker'})
        interim_overrides = {PLUGINS + MPV: patch.INTERIM_MPV, PLUGINS + UI: patch.INTERIM_UI}
        vm = VM(updated, interim, assets, hash_overrides=interim_overrides)
        vm.run(seed_sig, [Obj('Context')])
        ok('decoder_v1_marker_does_not_block_v4_migration', set(vm.commits) == {PLUGINS + MPV, PLUGINS + UI})
        ok('interim_candidate_pair_reseeded', all(vm.files[PLUGINS + name] == assets[name] for name in (MPV, UI)))
        ok('previous_decoder_v1_marker_preserved', vm.files[PLUGINS + patch.OLDER_MARKER] == b'previous decoder v1 marker')
        decoder_v1 = {name: ('installed ' + name).encode() for name in names}
        decoder_v1.update({MPV: b'installed MPV 1.0.2', UI: b'installed UI 1.0.14',
                           patch.OLDER_MARKER: b'previous decoder v1 marker',
                           patch.PREVIOUS_DECODER_V3_MARKER: b'previous decoder v3 marker'})
        vm = VM(updated, decoder_v1, assets,
                hash_overrides={PLUGINS + MPV: patch.DECODER_V1_MPV,
                                PLUGINS + UI: patch.DECODER_V1_UI})
        vm.run(seed_sig, [Obj('Context')])
        ok('decoder_v1_pair_reseeded', vm.commits == [PLUGINS + MPV, PLUGINS + UI] and
           vm.files[PLUGINS + MPV] == assets[MPV] and vm.files[PLUGINS + UI] == assets[UI])
        ok('decoder_v1_old_markers_preserved_v4_written',
           vm.files[PLUGINS + patch.OLDER_MARKER] == b'previous decoder v1 marker' and
           vm.files[PLUGINS + patch.PREVIOUS_DECODER_V3_MARKER] == b'previous decoder v3 marker' and
           PLUGINS + patch.NEW_MARKER in vm.files)
        decoder_v2 = {name: ('installed ' + name).encode() for name in names}
        decoder_v2.update({MPV: b'installed MPV 1.0.3', UI: b'installed UI 1.0.15',
                           patch.PREVIOUS_MARKER: b'previous decoder v2 marker'})
        vm = VM(updated, decoder_v2, assets,
                hash_overrides={PLUGINS + UI: patch.DECODER_V2_UI})
        vm.run(seed_sig, [Obj('Context')])
        ok('decoder_v2_ui_only_reseeded', vm.commits == [PLUGINS + UI] and vm.files[PLUGINS + UI] == assets[UI])
        ok('decoder_v2_mpv_preserved', vm.files[PLUGINS + MPV] == b'installed MPV 1.0.3')
        ok('previous_decoder_v2_marker_preserved', vm.files[PLUGINS + patch.PREVIOUS_MARKER] == b'previous decoder v2 marker')
        snapshot = dict(vm.files)
        vm.run(seed_sig, [Obj('Context')])
        ok('decoder_v2_runtime_repeat_is_noop', snapshot == vm.files and len(vm.commits) == 1)
        installed.update({MPV: b'user mpv revision', UI: b'user ui revision'})
        vm = VM(updated, installed, assets)
        vm.run(seed_sig, [Obj('Context')])
        ok('all_nonmatching_installs_preserved', not vm.commits and all(vm.files[PLUGINS + name] == data for name, data in installed.items()))
        vm = VM(updated, {name: data for name, data in installed.items() if name != MPV}, assets)
        vm.run(seed_sig, [Obj('Context')])
        ok('missing_bundled_plugin_seeded', vm.commits == [PLUGINS + MPV] and vm.files[PLUGINS + MPV] == assets[MPV])
        vm = VM(updated, assets=assets)
        vm.run(seed_sig, [Obj('Context')])
        ok('fresh_install_seeds_ten', len(vm.commits) == 10 and all(vm.files[PLUGINS + name] == data for name, data in assets.items()))
        vm = VM(updated, {MPV: old[MPV], **{name: b'keep' for name in names if name != MPV}}, assets)
        vm.before_commit = lambda state: state.files.update({PLUGINS + MPV: b'concurrent user update'})
        vm.run(seed_sig, [Obj('Context')])
        ok('commit_rechecks_installed_hash', not vm.commits and vm.files[PLUGINS + MPV] == b'concurrent user update')
        from binary_patch import valid_dex
        from verify_dex_order import violations
        from package_channel import dex_symbols
        candidate = patch.OUTPUT.read_bytes()
        ok('dex_checksum_and_signature', valid_dex(candidate))
        ok('dex_id_order', violations(candidate)['violations'] == 0)
        ok('all_dex_declarations_preserved', dex_symbols(candidate) == dex_symbols(baseline))
        roundtrip = Path(temporary) / 'roundtrip'
        subprocess.run(['baksmali', 'disassemble', '--api', '26', '--jobs', '2', '-o', str(roundtrip), str(patch.OUTPUT)], check=True, capture_output=True)
        rt_text = (roundtrip / patch.CLASS).read_text()
        rt_methods = methods(rt_text)
        ok('assembled_other_identity_methods_unchanged', all(rt_methods[name] == value for name, value in original_methods.items()
           if name not in {'brokenTrial(Ljava/io/File;)Z', 'seedBundled(Landroid/content/Context;)V'}))
        ok('assembled_decoder_marker', patch.NEW_MARKER in rt_text and patch.OLD_MARKER not in rt_text)
        vm = VM(rt_text, old)
        ok('assembled_actual_hash_decisions', all(vm.run(signature, [file(PLUGINS + name)]) == 1 for name in old))
        vm = VM(rt_text, {UI: b'installed UI 1.0.15'},
                hash_overrides={PLUGINS + UI: patch.DECODER_V2_UI})
        ok('assembled_decoder_v2_ui_hash_decision', vm.run(signature, [file(PLUGINS + UI)]) == 1)
        vm = VM(rt_text, {MPV: b'installed MPV 1.0.2'},
                hash_overrides={PLUGINS + MPV: patch.DECODER_V1_MPV})
        ok('assembled_decoder_v1_mpv_hash_decision', vm.run(signature, [file(PLUGINS + MPV)]) == 1)
        vm = VM(rt_text, {UI: b'installed UI 1.0.14'},
                hash_overrides={PLUGINS + UI: patch.DECODER_V1_UI})
        ok('assembled_decoder_v1_ui_hash_decision', vm.run(signature, [file(PLUGINS + UI)]) == 1)
        vm = VM(rt_text, installed, assets)
        vm.run(seed_sig, [Obj('Context')])
        ok('assembled_nonmatching_installs_preserved', not vm.commits)
        others = []
        for source in args.host2_smali.rglob('*.smali'):
            rel = source.relative_to(args.host2_smali)
            if str(rel) == patch.CLASS:
                continue
            assert source.read_bytes() == (roundtrip / rel).read_bytes(), str(rel)
            others.append(str(rel))
        ok('all_other_classes_byte_identical_after_roundtrip', bool(others))
    result = {'status': 'PASS', 'checks': len(checks), 'passed': checks,
              'tracksSource': {'record': str(args.tracks_record), 'apk': str(apk),
                               'host2Sha256': patch.sha(baseline), 'containers': evidence},
              'build': build, 'otherClassesByteIdentical': len(others),
              'sourceSha256': {str(PROJECT / 'patch_decoder_seed.py'): patch.sha((PROJECT / 'patch_decoder_seed.py').read_bytes()),
                               str(Path(__file__).resolve()): patch.sha(Path(__file__).read_bytes())},
              'deviceTestsExecuted': False,
              'limitations': ['I/O and digest boundaries use host doubles; Android failure paths and on-device migration are not exercised.',
                              'New bundled bytes are test fixtures; Lead separately seals and verifies the real decoder containers.']}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2) + '\n')
    print('DECODER_SEED_CHECK_PASS checks=' + str(len(checks)) + '; dex=' + str(patch.OUTPUT))


if __name__ == '__main__':
    main()
