#!/usr/bin/env python3
"""Assemble/read back the actual build.20 manager classes and bounded Own hooks."""
from __future__ import annotations

import argparse
import difflib
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

import build_host20 as host20


def probe(report_path):
    require = host20.require
    require(not report_path.exists(), 'Report must be fresh')
    apk = host20.ROOT / host20.probe.UPSTREAM
    require(host20.host._file_sha(apk) == host20.probe.UPSTREAM_SHA, 'Official APK digest changed')
    result = {'status': 'FAIL', 'scope': 'Manager slice assembly and readback only',
              'upstreamApkSha256': host20.probe.UPSTREAM_SHA,
              'patchSha256': host20.host._file_sha(Path(host20.__file__)),
              'deviceTestsExecuted': False, 'fullHostBuildComplete': False, 'commands': []}

    def run(args):
        args = list(map(str, args))
        completed = subprocess.run(args, capture_output=True, text=True)
        result['commands'].append({'args': args, 'exitCode': completed.returncode})
        require(completed.returncode == 0, completed.stdout + completed.stderr)
        require(not completed.stderr.strip(), completed.stderr)

    try:
        with tempfile.TemporaryDirectory(prefix='rev-kore-host20-manager-probe-') as temp:
            work = Path(temp)
            tree = work / 'smali'
            for member in host20.probe.MEMBERS:
                source = work / member
                with zipfile.ZipFile(apk) as archive:
                    source.write_bytes(archive.read(member))
                run(['/usr/bin/baksmali', 'disassemble', source, '--classes',
                     ','.join(sorted(host20.OFFICIAL_MANAGER)), '-o', tree, '-j', '2'])
            original = {owner: (tree / (owner[1:-1] + '.smali')).read_text()
                        for owner in host20.OFFICIAL_MANAGER}
            selected = work / 'selected.dex'
            run(['/usr/bin/smali', 'assemble', tree, '-o', selected, '-j', '2'])
            require(selected.is_file(), 'Input slice emitted no DEX')
            before = host20.probe.facts(selected.read_bytes(), 'manager-before')
            overlay = dict(original)
            expected_symbols, migration = host20.migrate_manager20(
                overlay, before['symbols'], original, before['symbols'])
            changed = {}
            preserved = 0
            for owner, text in overlay.items():
                before_methods = {m.group(1): m.group() for m in host20.METHOD.finditer(original[owner])}
                after_methods = {m.group(1): m.group() for m in host20.METHOD.finditer(text)}
                require(before_methods.keys() == after_methods.keys(), 'Method set changed')
                changed[owner] = [name for name in before_methods
                                  if not host20.smali_semantics_equal(before_methods[name], after_methods[name])]
                preserved += len(before_methods) - len(changed[owner])
                (tree / (owner[1:-1] + '.smali')).write_text(text)
            require(sum(map(len, changed.values())) == 6, 'Expected exactly six manager method patches')
            candidate = work / 'candidate.dex'
            run(['/usr/bin/smali', 'assemble', tree, '-o', candidate, '-j', '2'])
            require(candidate.is_file(), 'Manager assembly emitted no DEX')
            facts = host20.probe.facts(candidate.read_bytes(), 'manager-candidate')
            require(facts['symbols'] == expected_symbols == before['symbols'], 'Manager declarations changed')
            host20.validate_public_abi(before['symbols'], facts['symbols'])
            readback = work / 'readback'
            run(['/usr/bin/baksmali', 'disassemble', candidate, '-o', readback, '-j', '2'])
            for owner, text in overlay.items():
                actual = (readback / (owner[1:-1] + '.smali')).read_text()
                if not host20.smali_semantics_equal(text, actual):
                    result['readbackDifference'] = list(difflib.unified_diff(
                        [str(row) for method in host20.canonical_smali(text)['methods'] for row in method[2]],
                        [str(row) for method in host20.canonical_smali(actual)['methods'] for row in method[2]],
                        fromfile='staged', tofile='readback', n=2))
                require(host20.smali_semantics_equal(text, actual), 'Readback changed manager semantics: ' + owner)
            result.update(status='PASS', classCount=len(overlay), changedMethods=changed,
                          upstreamMethodsPreserved=preserved, migration=migration,
                          allDeclarationsPreserved=True, completeSliceSemanticRoundtripVerified=True,
                          isolatedDexSha256=host20.probe.digest(candidate.read_bytes()))
    except Exception as error:
        result['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    result = probe(args.report.resolve())
    print(json.dumps({key: result[key] for key in ('status', 'classCount', 'upstreamMethodsPreserved',
                                                 'isolatedDexSha256')}, indent=2))
