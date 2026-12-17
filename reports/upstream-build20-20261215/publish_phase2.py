#!/usr/bin/env python3
"""Publish the audited phase-2 build.20 artifacts under the fixed delivery policy."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FINAL = ROOT / 'out/upstream-build20-20261217/phase2-final1'
RELEASE = FINAL / 'release20'
AUDIT = ROOT / 'out/upstream-build20-20261217/phase2-audit'
AUDIT_PATH = AUDIT / 'phase2-independent-audit.json'
FOLDERS = {'host': Path('/sdcard/Download/DSH-Go/kore'),
           'plugins': Path('/sdcard/Download/DSH-Go/kore插件')}
ARTIFACT_PATTERN = re.compile(r'^(Kore-Own-[A-Za-z0-9._-]+\.apk|[a-z0-9]+-arm64-v8a-own-[0-9.]+\.koreplugin)$')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def inventory(folder):
    assert folder.resolve() == folder and folder.is_dir() and not folder.is_symlink(), folder
    rows = []
    for path in sorted(folder.iterdir()):
        assert path.is_file() and not path.is_symlink(), path
        rows.append(dict(name=path.name, bytes=path.stat().st_size, sha256=sha(path)))
    return rows


def occupied(paths):
    found = []
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit() or int(proc.name) == os.getpid():
            continue
        try:
            values = [os.fsdecode(a) for a in (proc / 'cmdline').read_bytes().split(b'\0') if a]
            values.append(os.readlink(proc / 'cwd'))
            for fd in (proc / 'fd').iterdir():
                try:
                    values.append(os.readlink(fd))
                except OSError:
                    pass
            for path in paths:
                if str(path) in values:
                    found.append(dict(pid=proc.name, path=str(path)))
        except (OSError, PermissionError):
            pass
    return found


def publish():
    assert ROOT == Path('/root/workspace/kore-own-stage1/.agents/worktrees/add-mpv-channel')
    result_path = AUDIT / 'phase2-delivery-verification.json'
    before_path = AUDIT / 'phase2-delivery-before.json'
    progress_path = AUDIT / 'phase2-delivery-progress.json'
    assert AUDIT.is_dir(), 'Run the phase-2 independent audit before publishing'
    assert not result_path.exists(), 'Preserve the completed phase-2 publication record'
    assert not progress_path.exists(), 'Inspect the prior publication attempt before retrying'
    audit_sum = AUDIT_PATH.with_suffix('.sha256').read_text(encoding='utf-8').strip()
    assert audit_sum == sha(AUDIT_PATH) + '  ' + AUDIT_PATH.name
    audit = load(AUDIT_PATH)
    assert audit['status'] == 'PASS' and audit['phase1Only'] is False and audit['s1SourcesUsed'] is True
    assert audit['s1Batches'] == {'core': ['S1-1', 'S1-2', 'S1-3', 'S1-4b', 'S1-6', 'S1-10',
                                           'S1-11', 'S1-12', 'S1-13', 'S1-14'],
                                  'ui': ['S1-3', 'S1-4a', 'S1-5', 'S1-6b', 'S1-7b', 'S1-8', 'S1-9']}
    assert sha(audit['verifier']['path']) == audit['verifier']['sha256']
    packaged = load(RELEASE / 'package-record.json')
    assert load(FINAL / 'build-record.json')['status'] == 'passed'
    assert load(RELEASE / 'build-record.json')['status'] == 'passed'
    assert load(RELEASE / 'release20-gates.json')['status'] == packaged['status'] == 'PASS'
    assert packaged['artifacts'] == audit['artifacts'] and len(audit['artifacts']) == 11
    assert packaged['bundledPlugins'] == 0 and packaged['startupSeeding'] is False
    assert packaged['ownBuildFeature'] == 'build20-phase2-s1'
    assert all(sha(row['path']) == row['sha256'] for row in audit['evidence'])
    for key, folder in FOLDERS.items():
        assert folder.resolve() == folder and folder.is_dir() and not folder.is_symlink(), folder
    if before_path.is_file():
        before = load(before_path)['directories']
    else:
        before = {key: {'directory': str(folder), 'files': inventory(folder)}
                  for key, folder in FOLDERS.items()}
        before_path.write_text(json.dumps({'status': 'PASS', 'directories': before},
                                          ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for key, folder in FOLDERS.items():
        assert before[key]['directory'] == str(folder)
        assert inventory(folder) == before[key]['files'], 'Delivery changed since snapshot: ' + key
    expected = {'host': {}, 'plugins': {}}
    sources = {}
    for name, row in packaged['artifacts'].items():
        assert name == Path(name).name
        source = RELEASE / name
        assert source.resolve() == source and row['path'] == str(source)
        assert source.stat().st_size == row['bytes'] and sha(source) == row['sha256']
        key = 'host' if name.endswith('.apk') else 'plugins'
        assert name.endswith('.apk' if key == 'host' else '.koreplugin')
        expected[key][name] = dict(name=name, bytes=row['bytes'], sha256=row['sha256'])
        sources[name] = source
    assert len(expected['host']) == 1 and len(expected['plugins']) == 10
    removed = [(FOLDERS[key] / row['name'], row) for key in FOLDERS
               for row in before[key]['files'] if row['name'] not in expected[key]]
    for path, row in removed:
        assert ARTIFACT_PATTERN.match(path.name), 'Refuse to delete a non-Kore file: ' + str(path)
    assert not occupied([path for path, _ in removed]), 'A superseded artifact is in use'
    for key, folder in FOLDERS.items():
        old = {row['name']: row for row in before[key]['files']}
        for name, row in expected[key].items():
            target = folder / name
            assert target.resolve() == target and target.parent == folder
            if name in old:
                if old[name]['sha256'] == row['sha256']:
                    continue
                raise AssertionError('Refuse same-name replacement with different bytes: ' + str(target))
            assert not target.exists(), target
    state = dict(status='COPYING', copied=[], removed=[], independentAuditSha256=sha(AUDIT_PATH))
    progress_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for key, folder in FOLDERS.items():
        for name, row in expected[key].items():
            target = folder / name
            if not target.exists():
                with target.open('xb') as stream:
                    stream.write(sources[name].read_bytes())
                state['copied'].append(str(target))
                progress_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n',
                                         encoding='utf-8')
            assert target.stat().st_size == row['bytes'] and sha(target) == row['sha256']
    assert not occupied([path for path, _ in removed]), 'A superseded artifact became active'
    state['status'] = 'REMOVING_VERIFIED_SUPERSEDED_FILES'
    progress_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for path, row in removed:
        assert path.resolve() == path and path.parent in FOLDERS.values() and not path.is_symlink()
        assert path.stat().st_size == row['bytes'] and sha(path) == row['sha256']
        path.unlink()
        state['removed'].append(dict(path=str(path), **row))
        progress_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n',
                                 encoding='utf-8')
    delivered = {}
    for key, folder in FOLDERS.items():
        actual = inventory(folder)
        assert actual == [expected[key][name] for name in sorted(expected[key])]
        delivered[key] = dict(directory=str(folder), files=actual)
    result = dict(status='PASS', phase1Only=False, s1SourcesUsed=True, s1Batches=audit['s1Batches'],
                  independentAuditSha256=sha(AUDIT_PATH),
                  packageReportSha256=sha(RELEASE / 'package-record.json'),
                  publicationScriptSha256=sha(__file__), directories=delivered,
                  copied=state['copied'], removed=state['removed'],
                  authorizationRecord='docs/distribution.md (user-confirmed latest-only policy)',
                  installedAutomatically=False, deviceTestsExecuted=False, userDataChanged=False)
    with result_path.open('x', encoding='utf-8') as stream:
        stream.write(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    state['status'] = 'PASS'
    progress_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(status='PASS', copied=len(state['copied']), removed=len(state['removed']),
                          report=str(result_path), sha256=sha(result_path)), ensure_ascii=False))


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-check']:
        with tempfile.TemporaryDirectory(prefix='rev-kore-publish-check-') as temporary:
            folder = Path(temporary).resolve()
            (folder / 'sample.apk').write_bytes(b'publication-self-check')
            assert inventory(folder) == [dict(name='sample.apk', bytes=22,
                                              sha256=hashlib.sha256(b'publication-self-check').hexdigest())]
            (folder / 'link.apk').symlink_to(folder / 'sample.apk')
            try:
                inventory(folder)
            except AssertionError:
                pass
            else:
                raise AssertionError('Symlink negative control failed')
        print('Publication self-check PASS; delivery and final artifacts untouched')
    else:
        assert not sys.argv[1:]
        publish()
