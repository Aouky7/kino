#!/usr/bin/env python3
"""Assemble/read back the implemented UI20 session seams in isolation.

This is a partial migration probe, not a complete UI build or device test.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import build20_config as cfg
import patch_ui13 as prior
import patch_ui20 as ui
from patch_core13 import methods, require

OWNER = prior.P + 'PlayerSession.smali'
TRACK_METHOD = 'selectTrack(' + ui.TRACK + ui.BEAN + ')V'
TARGETS = ('<init>(Landroid/content/Context;)V', 'bindSubtitle()V',
           'clearSubtitleOutput()V', 'releasePlayer()V', 'syncVideoSize()V',
           'updateSubtitleVisibility()V', TRACK_METHOD,
           'play(Lcom/github/tvbox/osc/mobile/data/PlayRequest;)V',
           'diagnosticReport()Ljava/lang/String;', 'playerInfo()Ljava/util/List;')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def probe(inputs, report_path):
    record = json.loads((inputs / 'input-record.json').read_text())
    require(record['status'] == 'PASS', 'Preparation did not pass')
    require(record['inputs']['new-ui']['sha256'] == cfg.BUILD20['ui']['sha256'],
            'Official plugin identity differs')
    source = inputs / 'new-ui/classes.dex'
    raw = source.read_bytes()
    auth = record['payloads']['new-ui']
    require(sha(raw) == auth['dexSha256'] and auth['aesGcmVerified'] is True
            and auth['rsa_signature'] is True, 'Prepared UI authentication differs')
    commands = []
    result = {'schemaVersion': 1, 'status': 'FAIL', 'scope': 'ten PlayerSession methods only',
              'fullUiMigrationComplete': False, 'deviceTestsExecuted': False,
              'inputDexSha256': sha(raw), 'patchSha256': sha(Path(ui.__file__).read_bytes())}

    def run(args):
        completed = subprocess.run(list(map(str, args)), capture_output=True, text=True)
        commands.append({'args': list(map(str, args)), 'exitCode': completed.returncode})
        require(completed.returncode == 0, completed.stdout + completed.stderr)
        require(not completed.stderr.strip(), 'Tool diagnostic: ' + completed.stderr)

    try:
        with tempfile.TemporaryDirectory(prefix='rev-kore-ui20-session-') as temporary:
            work = Path(temporary)
            tree = work / 'input'
            run(['/usr/bin/baksmali', 'disassemble', '-a', '26', '-j', '2',
                 '--classes', 'L' + OWNER[:-6] + ';', '-o', tree, source])
            original = (tree / OWNER).read_text()
            old = methods(original)
            require(set(TARGETS) <= old.keys(), 'Reviewed session target missing')
            replacement = {}
            for identity in TARGETS:
                body = old[identity].group()
                if identity.startswith('<init>'):
                    patched = ui.patch_constructor(body)
                elif identity == TRACK_METHOD:
                    patched = ui.patch_select_track(body)
                elif identity.startswith('play('):
                    patched = ui.patch_play(body)
                elif identity.startswith(('playerInfo(', 'diagnosticReport(')):
                    patched = ui.patch_info(identity, body)
                else:
                    patched = ui.patch_subtitle_lifecycle(identity, body)
                replacement[identity] = patched
            candidate = prior.METHOD.sub(
                lambda match: replacement.get(match.group().splitlines()[0].split()[-1], match.group()), original)
            before, after = prior.class_shape(original), prior.class_shape(candidate)
            require(before['header'] == after['header'] and before['fields'] == after['fields'],
                    'Non-target session metadata changed')
            require(before['methods'].keys() == after['methods'].keys(), 'Method declarations changed')
            unchanged = set(before['methods']) - set(TARGETS)
            require(all(before['methods'][name] == after['methods'][name] for name in unchanged),
                    'Non-target session method changed')
            (tree / OWNER).write_text(candidate)
            dex = work / 'session.dex'
            run(['/usr/bin/smali', 'assemble', '-a', '26', '-j', '1', '-o', dex, tree])
            require(dex.is_file() and dex.read_bytes().startswith(b'dex\n'), 'Assembler emitted no DEX')
            readback = work / 'readback'
            run(['/usr/bin/baksmali', 'disassemble', '-a', '26', '-j', '2', '-o', readback, dex])
            actual = (readback / OWNER).read_text()
            expected_shape, actual_shape = prior.class_shape(candidate), prior.class_shape(actual)
            differences = {}
            for section in ('header', 'fields', 'methods'):
                expected, observed = expected_shape[section], actual_shape[section]
                if expected == observed:
                    continue
                if section == 'header':
                    differences[section] = {'expected': expected, 'actual': observed}
                else:
                    differences[section] = {
                        name: list(difflib.unified_diff(expected.get(name, '').splitlines(),
                                                        observed.get(name, '').splitlines(), n=3))[:100]
                        for name in expected.keys() | observed.keys()
                        if expected.get(name) != observed.get(name)}
            result['readbackDifferences'] = differences
            require(expected_shape == actual_shape,
                    'Session assembly/readback changed semantics')
            result.update(status='PASS', patchedMethods=list(TARGETS),
                          upstreamMethodsPreserved=len(unchanged),
                          classAndFieldMetadataPreserved=True, fullClassReadbackMatches=True,
                          isolatedDexSha256=sha(dex.read_bytes()))
    except Exception as error:
        result['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        result['commands'] = commands
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    require(not args.report.exists(), 'Report must be fresh')
    print(json.dumps(probe(args.inputs, args.report), indent=2))
