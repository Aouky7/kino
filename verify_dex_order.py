#!/usr/bin/env python3
"""Check DEX string_ids ordering required by Android's structural verifier."""
import argparse
import json
from pathlib import Path
import struct
import zipfile


def violations(data):
    count, table = struct.unpack_from('<II', data, 56)
    previous, problems = None, []
    for index in range(count):
        position = struct.unpack_from('<I', data, table + index * 4)[0]
        while data[position] & 0x80:
            position += 1
        position += 1
        raw = data[position:data.index(b'\0', position)]
        text = raw.replace(b'\xc0\x80', b'\0').decode('utf-8', 'surrogatepass')
        key = text.encode('utf-16be', 'surrogatepass')
        if previous is not None and previous[0] >= key:
            problems.append({'index': index, 'previous': previous[1][:180], 'current': text[:180]})
        previous = key, text
    return {'strings': count, 'violations': len(problems), 'examples': problems[:8]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('path', type=Path)
    args = parser.parse_args()
    if args.path.suffix == '.dex':
        report = {args.path.name: violations(args.path.read_bytes())}
    else:
        with zipfile.ZipFile(args.path) as archive:
            report = {n: violations(archive.read(n)) for n in archive.namelist()
                      if n.startswith('classes') and n.endswith('.dex') and '/' not in n}
    print(json.dumps({'path': str(args.path), 'dex': report}, ensure_ascii=True, indent=2))
    if any(r['violations'] for r in report.values()):
        raise SystemExit(1)

if __name__ == '__main__':
    main()
