#!/usr/bin/env python3
"""Assemble prepared open-plugin trees and record DEX integrity and baseline ABI preservation."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from package_split import WORK, dex_facts, preserved_declarations, sha, verify_no_seed


def assemble_one(work, part):
    output = work / 'build' / part / 'classes.dex'
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix('.assembling.dex')
    temporary.unlink(missing_ok=True)
    command = ['smali', 'assemble', str(work / 'smali' / part), '-o', str(temporary), '-j', '1']
    result = subprocess.run(command, capture_output=True, text=True)
    text = result.stdout + result.stderr
    log = work / 'build' / part / 'assembly.log'
    log.write_text(text)
    if result.returncode or re.search(r'\[\d+,\d+\]', text) or 'Exception' in text or not temporary.exists():
        raise RuntimeError(part + ' assembly failed; see ' + str(log))
    candidate = temporary.read_bytes()
    counts = {name: struct.unpack_from('<I', candidate, offset)[0]
              for name, offset in [('types', 64), ('fields', 80), ('methods', 88)]}
    if any(value > 65536 for value in counts.values()):
        raise RuntimeError(part + ' exceeds a 16-bit DEX identifier limit')
    before = (work / 'input' / ('host/classes.dex' if part == 'host' else
                              'host/classes2.dex' if part == 'host2' else part + '/classes.dex')).read_bytes()
    facts = dex_facts(candidate, part)
    original = dex_facts(before, 'baseline/' + part)
    additions = preserved_declarations(part, original['symbols'], facts['symbols'])
    if part == 'host2':
        verify_no_seed(candidate)
    temporary.replace(output)
    print(part + ' assembled and verified', flush=True)
    return part, {'bytes': len(candidate), 'sha256': sha(candidate), 'strings': facts['strings'],
                  'identifierCounts': counts, 'declarationsPreserved': True, 'addedDeclarations': sorted(additions),
                  'permittedPrivateFieldChanges': sorted(original['symbols'] - facts['symbols'])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, default=WORK)
    parser.add_argument('--parts', nargs='+', choices=['host', 'host2', 'core', 'ui'],
                        default=['host', 'host2', 'core', 'ui'])
    args = parser.parse_args()
    # Two independent assemblies at most; each assembler itself uses two workers.
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(lambda p: assemble_one(args.work, p), args.parts))
    destination = HERE / 'reports' / 'assembly.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    report = json.loads(destination.read_text()) if destination.exists() else {}
    report.update(dict(rows))
    destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({name: {k: v for k, v in row.items() if k != 'addedDeclarations'}
                      for name, row in rows}, indent=2))


if __name__ == '__main__':
    main()
