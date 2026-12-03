#!/usr/bin/env python3
"""Read authenticated payload ZIPs, verify every manifested file and scan DEX contract markers."""
import hashlib
import json
from pathlib import Path
import zipfile

SRC = Path('/tmp/rev-kore-stage1/input/KORE-1201')
PLAIN = Path('/tmp/rev-kore-stage1/native-worker')
MARKERS = ['Lcom/github/tvbox/osc/mobile/security/NativeIdentity;',
           'Lcom/github/tvbox/osc/mobile/security/ReleaseIntegrity;',
           'ce52c0dd685aca367dfaff9d372de688760a72a38f13e895e9bcbde431326bf9',
           'contentSha256', 'PluginRuntime', 'verifyEntry', 'com.koreplay.mobile',
           'Koreplay/', 'Koreplay.korebackup', 'http://127.0.0.1:9978']
rows = []
for apk in sorted(SRC.glob('*.koreplugin')):
    with zipfile.ZipFile(apk) as z:
        m = json.loads(z.read('plugin.json'))
    payload = PLAIN / (m['pluginId'] + '.plain.zip')
    actual_plain = hashlib.sha256(payload.read_bytes()).hexdigest()
    with zipfile.ZipFile(payload) as z:
        manifest_files = {f['path']: f for f in m['files']}
        actual_files = {i.filename for i in z.infolist() if not i.is_dir()}
        mismatches = []
        dex_markers = []
        stream_raw = hashlib.sha256()
        stream_named = {sep: hashlib.sha256() for sep in ['', '\0', '\n']}
        for name in sorted(actual_files):
            data = z.read(name)
            digest = hashlib.sha256(data).hexdigest()
            listed = manifest_files.get(name)
            if listed is None or listed['size'] != len(data) or listed['sha256'] != digest:
                mismatches.append(name)
            stream_raw.update(data)
            for sep, hasher in stream_named.items():
                hasher.update(name.encode() + sep.encode() + data)
            if name.endswith('.dex'):
                dex_markers.append({'path': name, 'size': len(data), 'sha256': digest,
                                    'markerHits': {s: data.count(s.encode()) for s in MARKERS if s.encode() in data}})
        actual_hashes = {'rawSortedBytes': stream_raw.hexdigest(),
                         **{f'nameThenBytes_sep={sep!r}': h.hexdigest() for sep, h in stream_named.items()}}
        rows.append({'id': m['pluginId'], 'plainSHAValid': actual_plain == m['payload']['plainSha256'],
                     'allManifestedFilesValid': not mismatches and actual_files == set(manifest_files),
                     'fileCount': len(actual_files), 'fileMismatches': mismatches,
                     'dex': dex_markers, 'contentSha256': m['contentSha256'],
                     'rawContentRecipesMatching': [k for k, v in actual_hashes.items() if v == m['contentSha256']]})
print(json.dumps(rows, indent=2, ensure_ascii=False))
