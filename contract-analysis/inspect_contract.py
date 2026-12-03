#!/usr/bin/env python3
"""Read fixed Kore artifacts and print compact public contract facts; never mutates inputs."""
import base64
import collections
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path('/tmp/rev-kore-stage1/input/KORE-1201')
HOST = ROOT / 'Koreplay-mobile-universal-v1.0.9.apk'

def summary_manifest(m):
    brief = {k: v for k, v in m.items() if k not in ('signingCertificate', 'files', 'compatibility', 'plugins', 'pluginSystem')}
    if 'signingCertificate' in m:
        brief['certificateSha256'] = hashlib.sha256(base64.b64decode(m['signingCertificate'])).hexdigest()
    brief['filesCount'] = len(m.get('files', []))
    brief['fileCapabilities'] = dict(collections.Counter(x.get('capability', '') for x in m.get('files', [])))
    if 'compatibility' in m:
        brief['compatibility'] = {k: v for k, v in m['compatibility'].items() if k not in ('imports', 'exports', 'resources')}
        brief['compatibilitySymbolBlobLengths'] = {k: len(json.dumps(m['compatibility'].get(k, ''))) for k in ('imports', 'exports', 'resources')}
    if 'pluginSystem' in m:
        brief['pluginSystem'] = {k: v for k, v in m['pluginSystem'].items() if k not in ('imports', 'exports', 'resources')}
    if 'plugins' in m:
        brief['plugins'] = [{'id': p['id'], 'abi': p['abi'], 'embedded': p['path'], 'files': len(p.get('files', []))} for p in m['plugins']]
    return brief

result = {}
with zipfile.ZipFile(HOST) as z:
    m = json.loads(z.read('assets/koreplay/protection.json'))
    result['host'] = summary_manifest(m)
    result['host']['protectedFileSample'] = m['files'][:8]
result['plugins'] = []
for p in sorted(ROOT.glob('*.koreplugin')):
    with zipfile.ZipFile(p) as z:
        m = json.loads(z.read('plugin.json'))
        row = summary_manifest(m)
        row.update(file=p.name, zipEntries=z.namelist(), jsonBytes=z.getinfo('plugin.json').file_size,
                   signatureBytes=z.getinfo('plugin.sig').file_size, payloadBytes=z.getinfo('payload.kpg').file_size)
        result['plugins'].append(row)
print(json.dumps(result, indent=2, ensure_ascii=False))
