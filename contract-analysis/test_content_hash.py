#!/usr/bin/env python3
"""Test contentSha256 candidate encodings against all fixed input packages (read-only)."""
import hashlib
import itertools
import json
from pathlib import Path
import zipfile

root = Path('/tmp/rev-kore-stage1/input/KORE-1201')
rows = []
for p in sorted(root.glob('*.koreplugin')):
    with zipfile.ZipFile(p) as z:
        rows.append((p.name, json.loads(z.read('plugin.json'))))


def candidates(m):
    files = m['files']
    for order_name, fs in [('original', files), ('path', sorted(files, key=lambda f: f['path']))]:
        for keys in [('path', 'size', 'sha256'), ('path', 'sha256', 'size'), ('path', 'sha256'), ('path', 'size'), ('sha256',), ('size', 'sha256'), ('sha256', 'path')]:
            for sep in ['', ':', '|', '\t', '\n', '\0', ' ', '=', ',', ';']:
                for row_sep in ['', '\n', '\0', '|', ',', ';']:
                    for trailing in ['', row_sep]:
                        text = row_sep.join(sep.join(str(f[k]) for k in keys) for f in fs) + trailing
                        yield f'{order_name};keys={keys};sep={sep!r};row={row_sep!r};tail={trailing!r}', text.encode()
        for sort in [False, True]:
            for separators in [(',', ':'), (', ', ': ')]:
                for ascii_ in [True, False]:
                    for tail in ['', '\n']:
                        text = json.dumps(fs, sort_keys=sort, separators=separators, ensure_ascii=ascii_) + tail
                        yield f'json-files;order={order_name};sort={sort};sep={separators};ascii={ascii_};tail={tail!r}', text.encode()
        for tail in [b'', b'\n']:
            yield f'raw-hashes;order={order_name};tail={tail!r}', b''.join(bytes.fromhex(f['sha256']) for f in fs) + tail
    for order_name, fs in [('original', files), ('path', sorted(files, key=lambda f: f['path']))]:
        forms = {'files-wrapper': {'files': fs}, 'path-sha-map': {f['path']: f['sha256'] for f in fs},
                 'path-info-map': {f['path']: {'size': f['size'], 'sha256': f['sha256']} for f in fs},
                 'tuples': [[f['path'], f['size'], f['sha256']] for f in fs],
                 'path-sha-tuples': [[f['path'], f['sha256']] for f in fs], 'files-list': fs}
        for title, obj in forms.items():
            for sort in [False, True]:
                for indent in [None, 2, 4]:
                    for tail in ['', '\n']:
                        text = json.dumps(obj, sort_keys=sort, indent=indent, ensure_ascii=False) + tail
                        yield f'json-form={title};order={order_name};sort={sort};indent={indent};tail={tail!r}', text.encode()
        for pattern in ['{path}={size}:{sha256}', '{path}:{size}={sha256}', '{sha256}  {path}', '{sha256} {path}',
                        '{path}\n{size}\n{sha256}', '{path}\0{sha256}', '{path}={sha256}', '{path}:{sha256}:{size}']:
            for line_sep in ['', '\n', '\0']:
                for tail in ['', '\n', '\0']:
                    text = line_sep.join(pattern.format(**f) for f in fs) + tail
                    yield f'pattern={pattern!r};order={order_name};sep={line_sep!r};tail={tail!r}', text.encode()
    for field in ['payload', 'compatibility']:
        if field in m:
            for sort in [False, True]:
                for sep in [(',', ':'), (', ', ': ')]:
                    text = json.dumps(m[field], sort_keys=sort, separators=sep, ensure_ascii=False)
                    yield f'json-{field};sort={sort};sep={sep}', text.encode()


matches = []
name, m = rows[0]
count = 0
for desc, data in candidates(m):
    count += 1
    if hashlib.sha256(data).hexdigest() == m['contentSha256']:
        matches.append(desc)
verified = []
for name, m in rows:
    hits = [desc for desc, data in candidates(m) if desc in matches and hashlib.sha256(data).hexdigest() == m['contentSha256']]
    verified.append({'file': name, 'contentSha256': m['contentSha256'], 'matchingRecipes': hits})
print(json.dumps({'candidateCount': count, 'firstFile': rows[0][0], 'candidateMatches': matches,
                  'verification': verified}, indent=2, ensure_ascii=False))
