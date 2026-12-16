#!/usr/bin/env python3
"""Pinned, isolated engineering rebuilds of the existing host, UI and MPV targets."""
import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version as package_version
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
MANIFEST = Path(__file__).with_name('build-inputs.json')
PRIVATE_FILES = ('payload-root.key', 'kore-own.keystore', 'keystore-password.txt', 'signer-public.json')


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def resolve(path, root=ROOT):
    value = Path(path).expanduser()
    return (value if value.is_absolute() else root / value).resolve()


def load_settings(config=None, root=ROOT, manifest=MANIFEST):
    spec = json.loads(Path(manifest).read_text())
    local = json.loads(Path(config).read_text()) if config else {}
    if set(local) - {'inputs', 'tools', 'libraries', 'archive', 'dex2jarLibraries'}:
        raise ValueError('Local config accepts path overrides only')
    result = {'manifest': spec, 'root': root, 'manifestPath': Path(manifest)}
    for group in ('inputs', 'tools', 'libraries'):
        overrides = local.get(group, {})
        if set(overrides) - set(spec[group]):
            raise ValueError('Unknown ' + group + ' override: ' + repr(sorted(set(overrides) - set(spec[group]))))
        result[group] = {name: resolve(overrides.get(name, row['path']), root)
                         for name, row in spec[group].items()}
    result['archive'] = resolve(local.get('archive', spec['archive']), root)
    result['dex2jarLibraries'] = resolve(local.get('dex2jarLibraries', spec['dex2jarLibraries']['path']), root)
    return result


def preflight(settings, targets):
    spec = settings['manifest']
    errors, checked = [], {}
    needed_inputs = set().union(*(spec['targets'][name]['inputs'] for name in targets))
    needed_tools = set().union(*(spec['targets'][name]['tools'] for name in targets))
    for group, names in (('inputs', needed_inputs), ('tools', needed_tools),
                         ('libraries', {n for n, row in spec['libraries'].items() if set(row['targets']) & set(targets)})):
        checked[group] = {}
        for name in sorted(names):
            path = settings[group][name]
            if not path.is_file():
                errors.append('Missing ' + group + '/' + name + ': ' + str(path))
                continue
            digest = sha(path)
            if digest != spec[group][name]['sha256']:
                errors.append('SHA-256 mismatch for ' + group + '/' + name + ': ' + str(path))
            checked[group][name] = {'path': str(path), 'sha256': digest, 'bytes': path.stat().st_size}
    if 'dex2jar' in needed_tools:
        directory = settings['dex2jarLibraries']
        jars = sorted(directory.glob('*.jar'))
        digest = hashlib.sha256()
        for path in jars:
            digest.update(path.name.encode() + b'\0' + bytes.fromhex(sha(path)))
        lock = spec['dex2jarLibraries']
        if len(jars) != lock['jarCount'] or digest.hexdigest() != lock['sha256']:
            errors.append('dex2jar library set changed: ' + str(directory))
        checked['dex2jarLibraries'] = {'path': str(directory), 'jarCount': len(jars), 'sha256': digest.hexdigest()}
    current_python = sys.version.split()[0]
    if current_python != spec['pythonVersion']:
        errors.append('Python version changed: ' + current_python)
    packages = {}
    for name, expected in spec['pythonPackages'].items():
        try:
            packages[name] = package_version(name)
            if packages[name] != expected:
                errors.append('Python package version changed: ' + name + '=' + packages[name])
        except importlib.metadata.PackageNotFoundError:
            errors.append('Missing Python package: ' + name)
    checked['python'] = {'version': current_python, 'packages': packages}
    missing_private = [name for name in PRIVATE_FILES if not (settings['archive'] / name).is_file()]
    if missing_private:
        errors.append('Missing signing inputs: ' + ', '.join(missing_private))
    if errors:
        raise ValueError('\n'.join(errors))
    # Authenticate the signing identity before creating build/output directories.
    from cryptography.hazmat.primitives.serialization import Encoding, pkcs12
    try:
        archive = settings['archive']
        key, cert, _ = pkcs12.load_key_and_certificates(
            (archive / 'kore-own.keystore').read_bytes(),
            (archive / 'keystore-password.txt').read_bytes().strip())
        public = json.loads((archive / 'signer-public.json').read_text())['certificate_sha256']
        digest = hashlib.sha256(cert.public_bytes(Encoding.DER)).hexdigest()
        if key is None or digest != spec['signerSha256'] or public != digest:
            raise ValueError('Signing certificate identity mismatch')
        if len((archive / 'payload-root.key').read_bytes()) != 32:
            raise ValueError('Payload root has an unexpected length')
    except Exception as exc:
        raise ValueError('Signing inputs failed validation: ' + type(exc).__name__) from None
    checked['signerSha256'] = digest
    return checked


def source_inventory(root):
    result = {}
    skip = {'out', 'build', 'reports', 'evidence', '__pycache__', '.git', '.agents', 'node_modules'}
    sources = list(root.glob('*.py')) + list(root.glob('*.in'))
    sources.append(root / 'native-recovery/recover_kore.py')
    for directory in ('tools', 'host', 'core-src', 'mpv-channel'):
        sources.extend((root / directory).rglob('*'))
    for path in sorted(set(sources)):
        relative = path.relative_to(root)
        if path.is_file() and path.suffix in {'.py', '.java', '.smali', '.in', '.json'} and not set(relative.parts) & skip:
            result[relative.as_posix()] = sha(path)
    return result


def validate_destinations(root, work, out, settings):
    if work.exists() or out.exists():
        raise ValueError('Build work and output directories must both be new: ' + str(work) + ' / ' + str(out))
    if work == out or work in out.parents or out in work.parents:
        raise ValueError('Work and output directories must be separate')
    for path, allowed in ((work, root / 'build'), (out, root / 'out')):
        if path == root or (root in path.parents and allowed not in path.parents):
            raise ValueError('Use build/ and out/ for directories inside the source tree')
        archive = settings['archive']
        if path == archive or archive in path.parents or path in archive.parents:
            raise ValueError('Build paths must stay separate from signing archives')
        for source in settings['inputs'].values():
            if source == path or path in source.parents:
                raise ValueError('Build directory contains a fixed input: ' + str(source))


class Context:
    def __init__(self, settings, work, out):
        self.root = settings['root']
        self.inputs = settings['inputs']
        self.tools = settings['tools']
        self.libraries = settings['libraries']
        self.dex2jarLibraries = settings['dex2jarLibraries']
        self.archive = settings['archive']
        self.manifest = settings['manifest']
        self.work, self.out = work, out
        self.commands = []
        (work / 'logs').mkdir(parents=True)
        (work / 'tmp').mkdir()
        tool_bin = work / 'tool-bin'
        tool_bin.mkdir()
        for name, path in self.tools.items():
            if name not in {'android', 'dex2jar'}:
                (tool_bin / name).symlink_to(path)
        java_home = self.tools['java'].resolve().parent.parent
        java_bin = java_home / 'bin'
        self.env = dict(os.environ, PATH=os.pathsep.join((str(java_bin), str(tool_bin), os.environ.get('PATH', ''))),
                        PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(work / 'tmp'),
                        JAVA_HOME=str(java_home),
                        JAVA_TOOL_OPTIONS='-Djava.io.tmpdir="' + str(work / 'tmp') + '"')
        self.env.pop('_JAVA_OPTIONS', None)
        self.env.pop('JDK_JAVA_OPTIONS', None)

    def run(self, args, label, expected=0, env=None):
        if not label or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in label):
            raise ValueError('Invalid command log label')
        arguments = list(map(str, args))
        process = subprocess.run(arguments, cwd=self.root, env=dict(self.env, **(env or {})),
                                 text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log = self.work / 'logs' / (label + '.log')
        # Append because reused old helpers can execute several commands for one phase.
        with log.open('a') as stream:
            stream.write('$ ' + repr(arguments) + '\n' + process.stdout + '\n[exit code: ' + str(process.returncode) + ']\n')
        self.commands.append({'label': label, 'exitCode': process.returncode, 'log': str(log)})
        print(label + ': exit ' + str(process.returncode), flush=True)
        if process.returncode != expected:
            raise RuntimeError('Command failed: ' + label + '; see ' + str(log))
        return process.stdout


def execute(settings, targets, work, out):
    root = settings['root']
    validate_destinations(root, work, out, settings)
    identity = preflight(settings, targets)
    sources = source_inventory(root)
    work.mkdir(parents=True)
    out.mkdir(parents=True)
    record = {'schemaVersion': 1, 'status': 'building', 'package': settings['manifest']['package'],
              'startedAt': datetime.now(timezone.utc).isoformat(), 'targets': {}, 'inputsAndTools': identity,
              'sourceSha256': sources, 'manifestSha256': sha(settings['manifestPath']),
              'workDirectory': str(work), 'outputDirectory': str(out),
              'engineeringRebuildOnly': True, 'versionsIncremented': False,
              'installedAutomatically': False, 'deviceTestsExecuted': False}
    try:
        for target in targets:
            target_work, target_out = work / target, out / target
            target_out.mkdir()
            ctx = Context(settings, target_work, target_out)
            result = {'status': 'building'}
            record['targets'][target] = result
            try:
                backend = importlib.import_module('build_' + target)
                result.update(backend.build(ctx), status='passed')
                record['versionsIncremented'] |= bool(result.get('versionsChangedFromPinnedOwnInputs'))
            except Exception as exc:
                result.update(status='failed', error=str(exc))
                raise
            finally:
                logs = target_out / 'logs'
                shutil.copytree(ctx.work / 'logs', logs)
                result['commands'] = [dict(command, log=str(logs / Path(command['log']).name))
                                      for command in ctx.commands]
                (target_out / 'build-record.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        if sources != source_inventory(root):
            raise RuntimeError('Source files changed during the build')
        record['status'] = 'passed'
    except Exception as exc:
        record.update(status='failed', error=str(exc))
        raise
    finally:
        record['finishedAt'] = datetime.now(timezone.utc).isoformat()
        (out / 'build-record.json').write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('check', 'build'))
    parser.add_argument('target', choices=('host', 'ui', 'mpv', 'all', 'release13', 'release20'))
    parser.add_argument('--manifest', type=Path,
                        help='Pinned input manifest; release20 defaults to build-inputs20.json')
    parser.add_argument('--config', type=Path, help='Local path-only overrides; hashes remain pinned')
    parser.add_argument('--work', type=Path, help='New temporary build root')
    parser.add_argument('--out', type=Path, help='New artifact/report root')
    args = parser.parse_args(argv)
    manifest = args.manifest or (MANIFEST.with_name('build-inputs20.json') if args.target == 'release20' else MANIFEST)
    settings = load_settings(args.config, manifest=manifest.resolve())
    targets = ['host', 'ui', 'mpv'] if args.target == 'all' else [args.target]
    if args.command == 'check':
        result = preflight(settings, targets)
        print(json.dumps({'status': 'passed', 'targets': targets, 'checked': result}, ensure_ascii=False, indent=2))
        return 0
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    work = resolve(args.work or '/tmp/rev-kore-p2d/' + stamp)
    out = resolve(args.out or ROOT / 'out/p2d' / stamp)
    result = execute(settings, targets, work, out)
    print(json.dumps({'status': result['status'], 'targets': targets, 'record': str(out / 'build-record.json')}, indent=2))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError) as error:
        print('BUILD_FAILED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
