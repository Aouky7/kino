#!/usr/bin/env python3
"""Verify the assembled UI changes exactly two visibility methods and no ABI."""
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.append(str(PROJECT))
from prepare import DEX_SHA, WORK, REPORTS, sha
from patch import CHANGES
from path_check import P, method
from package_subtitles import dex_facts

spec = importlib.util.spec_from_file_location('resolved_progress_ui', PROJECT / 'native-panel/verify.py')
resolved = importlib.util.module_from_spec(spec)
spec.loader.exec_module(resolved)


def check_methods(before, after):
    assert before.keys() == after.keys(), 'UI method set changed'
    changed = sorted(key for key in before if before[key] != after[key])
    allowed = [(P + filename.removesuffix('.smali') + ';->' + name + '(') for filename, name, _, _ in CHANGES]
    assert len(changed) == 2 and all(any(key.startswith('L' + prefix) for prefix in allowed) for key in changed), changed
    return changed


def verify(before, after):
    assert sha(before) == DEX_SHA
    source, candidate = WORK / 'baseline/ui', WORK / 'build/ui-smali'
    original_files = {str(path.relative_to(source)): path for path in source.rglob('*.smali')}
    final_files = {str(path.relative_to(candidate)): path for path in candidate.rglob('*.smali')}
    assert original_files.keys() == final_files.keys(), 'Smali file set changed'
    changed_files = sorted(name for name in original_files if original_files[name].read_bytes() != final_files[name].read_bytes())
    assert changed_files == sorted(P + row[0] for row in CHANGES)
    for filename, name, register, label in CHANGES:
        old = original_files[P + filename].read_text()
        new = final_files[P + filename].read_text()
        needle = f'    move-result {register}\n\n    if-nez {register}, {label}'
        replacement = f'    move-result {register}\n\n    add-int/lit8 {register}, {register}, -0x2\n\n    if-eqz {register}, {label}'
        body = method(old, name)
        assert body.count(needle) == 1
        assert new == old.replace(body, body.replace(needle, replacement)), 'Unrelated source edit'
    old, new = resolved.methods(before), resolved.methods(after)
    changed = check_methods(old, new)
    bf, af = dex_facts(before, 'progress-controls/baseline'), dex_facts(after, 'progress-controls/candidate')
    assert bf['symbols'] == af['symbols'], 'UI declaration/ABI changed'
    assert bf['references'] == af['references'], 'UI reference set changed'
    mini = 'L' + P + 'PlayerOverlayLayoutKt;->showPlayerMiniProgress(IZZZJ)Z'
    mutation = dict(new)
    entry = mutation[mini]
    mutation[mini] = (*entry[:3], entry[3] + [('nop', '')])
    try:
        check_methods(old, mutation)
    except AssertionError:
        pass
    else:
        raise AssertionError('Isolation accepted unrelated mini-bar change')
    return {'baselineDexSha256': sha(before), 'candidateDexSha256': sha(after),
            'baselineMethods': len(old), 'unchangedMethods': len(old) - len(changed),
            'changedMethods': changed, 'changedSmaliFiles': changed_files,
            'noAddedOrRemovedMethods': True, 'allDeclarationsAndReferencesIdentical': True,
            'miniBarAndInlineAndPlayerSessionUnchanged': True,
            'subtitleAndViewportAndAudioAndResumeUnchanged': True,
            'unexpectedMiniMutationRejected': True,
            'verification': 'Full resolved DEX instruction comparison, exact source delta, DEX checksum/identifier order and declaration/reference comparison.',
            'harnessSha256': sha(Path(__file__).read_bytes())}


if __name__ == '__main__':
    result = verify((WORK / 'ui.dex').read_bytes(), (WORK / 'build/ui/classes.dex').read_bytes())
    (REPORTS / 'isolation.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
