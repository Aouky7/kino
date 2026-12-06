#!/usr/bin/env python3
"""Let expanded fullscreen controls show progress in modes 0 and 1, as inline does."""
import json
from pathlib import Path
import shutil
from prepare import WORK, REPORTS, prepare, sha
from path_check import method, P, run

HERE = Path(__file__).resolve().parent
CHANGES = [
    ('PlayerHostKt.smali', 'FullscreenChrome-4y9YqzQ', 'v0', ':cond_dea'),
    ('PlayerChromeCinemaKt.smali', 'CinemaFullscreenChrome-JLIJb5c', 'v18', ':cond_3b0'),
]


def main():
    prepare()
    source = WORK / 'baseline/ui'
    target = WORK / 'build/ui-smali'
    assert not target.exists(), 'Candidate tree already exists; inspect before rebuilding'
    shutil.copytree(source, target)
    changed = []
    for filename, name, register, label in CHANGES:
        path = target / P / filename
        text = path.read_text()
        before = method(text, name)
        old = f'    move-result {register}\n\n    if-nez {register}, {label}'
        # The mode result is dead after this condition; retain all other registers.
        new = f'    move-result {register}\n\n    add-int/lit8 {register}, {register}, -0x2\n\n    if-eqz {register}, {label}'
        assert before.count(old) == 1
        after = before.replace(old, new)
        assert text.count(before) == 1
        path.write_text(text.replace(before, after))
        assert method(path.read_text(), name) == after
        changed.append({'class': P + filename.removesuffix('.smali'), 'method': before.splitlines()[0],
                        'beforeSha256': sha(before.encode()), 'afterSha256': sha(after.encode()),
                        'conditionBefore': 'mode == 0', 'conditionAfter': 'mode != 2',
                        'sourceDelta': {'old': old, 'new': new}})
    dex = WORK / 'build/ui/classes.dex'
    dex.parent.mkdir(exist_ok=True)
    assembly = run(['smali', 'a', '--jobs', '2', target, '-o', dex])
    assert not assembly.strip(), assembly
    assert dex.exists() and dex.read_bytes().startswith(b'dex\n')
    report = {'changedMethods': changed, 'candidateDexSha256': sha(dex.read_bytes()),
              'patcherSha256': sha(Path(__file__).read_bytes()), 'policy': 'Only always-hide mode 2 hides expanded control progress; mini-bar policy unchanged.',
              'deviceOperations': False}
    (REPORTS / 'patch.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
