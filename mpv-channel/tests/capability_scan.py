#!/usr/bin/env python3
"""Read-only capability scan: what libmpv ships versus what the Kore shell wires.

Inputs are never modified. Output is deterministic JSON (sorted keys, no clock).
"""
import hashlib
import json
import re
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
SRC = PROJECT / 'src/com/koreplay/player/mpv/MpvPlayer.java'
FACADE = PROJECT / 'src/is/xyz/mpv/MPVLib.java'
REFERENCE_APK = PROJECT / 'out/reference-20261204/MPV-runtime-1.1.4-114-arm64.apk'
FALLBACK_NATIVE = Path('/root/workspace/kore-mpv-p0/build/native/arm64-v8a')
SCRATCH = Path('/tmp/rev-mpv-scan/native')
OUT = PROJECT / 'reports/capability-scan.json'

# v8 packaged identity, from reports/decoder/native-aliases.json
EXPECTED = {
    'libmpv.so': (18323960, 'ce100787a2ac8eb95adefc4e00cc8f0b1d1bc3e05ca8b4c893b6f789a185cac4'),
    'libplayer.so': (60232, '0fcaca5bf16db4f1f25679afaad691785572b39443d09c05b6924423634db392'),
}

GROUPS = {
    'subtitle': ['sub-add', 'sub-remove', 'sub-reload', 'sid', 'secondary-sid', 'sub-font',
                 'sub-font-size', 'sub-border-size', 'sub-color', 'sub-pos', 'sub-ass-override',
                 'sub-delay', 'sub-codepage', 'sub-auto', 'sub-file-paths'],
    'audio': ['audio-delay', 'pitch', 'audio-device', 'audio-exclusive', 'audio-spdif',
              'audio-file', 'aid', 'audio-channels'],
    'video': ['deinterlace', 'interpolation', 'tscale', 'video-sync', 'video-aspect-override',
              'video-zoom', 'video-pan-x', 'vf', 'lavfi', 'cscale', 'video-rotate'],
    'playback': ['chapter', 'edition', 'ab-loop-a', 'ab-loop-b', 'loop-file', 'keep-open',
                 'start', 'end', 'screenshot', 'screenshot-raw'],
    'input': ['ytdl', 'http-proxy', 'cookies', 'http-header-fields', 'stream-lavf',
              'media3iso', 'edl', 'dvdnav', 'bluray', 'demuxer-lavf-buffersize'],
    'cache': ['cache', 'demuxer-max-bytes', 'demuxer-max-back-bytes', 'cache-secs',
              'cache-pause', 'demuxer-cache-time', 'cache-speed'],
    'render': ['vo', 'gpu-context', 'gpu-api', 'gpu-next', 'libplacebo', 'osd-dimensions',
               'android-surface-frame', 'hwdec', 'hwdec-current', 'videotoolbox', 'mediacodec'],
    'diagnostics': ['decoder-frame-drop-count', 'frame-drop-count', 'avsync', 'video-codec-name',
                    'current-vo', 'estimated-frame-number', 'mistimed-frame-count'],
    'drm': ['drm', 'clearKey', 'widevine'],
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def native_files():
    """Prefer the v8 runtime APK; fall back to the 1.1.3 working copy."""
    if REFERENCE_APK.exists():
        SCRATCH.mkdir(parents=True, exist_ok=True)
        found = {}
        with zipfile.ZipFile(REFERENCE_APK) as apk:
            for name in apk.namelist():
                if name.startswith('lib/arm64-v8a/') and name.endswith('.so'):
                    target = SCRATCH / Path(name).name
                    data = apk.read(name)
                    if not target.exists() or target.read_bytes() != data:
                        target.write_bytes(data)
                    found[target.name] = target
        libs = {name: found[name] for name in EXPECTED if name in found}
        if len(libs) == len(EXPECTED):
            return libs, {'source': str(REFERENCE_APK), 'version': '1.1.4-114', 'fallback': False}
    if FALLBACK_NATIVE.is_dir():
        libs = {name: FALLBACK_NATIVE / name for name in EXPECTED}
        if all(p.exists() for p in libs.values()):
            return libs, {'source': str(FALLBACK_NATIVE), 'version': '1.1.3', 'fallback': True}
    raise SystemExit('no MPV native libraries found')


def shell_usage(text):
    """String literals the shell passes to option/command/observe/getProperty."""
    patterns = [
        r'option\("([^"]+)"',
        r'command\("([^"]+)"',
        r'observe\("([^"]+)"',
        r'MPVLib\.getProperty\w+\("([^"]+)"',
    ]
    used = {}
    for pattern in patterns:
        for name in re.findall(pattern, text):
            used[name] = used.get(name, 0) + 1
    # command("set", "x", ...) second argument is a property name
    for name in re.findall(r'command\("set",\s*"([^"]+)"', text):
        used[name] = used.get(name, 0) + 1
    return used


def main():
    libs, provenance = native_files()
    library_rows = []
    blobs = {}
    for name, path in sorted(libs.items()):
        data = path.read_bytes()
        blobs[name] = data
        row = {'name': name, 'bytes': len(data), 'sha256': sha(data)}
        if name in EXPECTED:
            row['matchesV8Identity'] = (len(data), sha(data)) == EXPECTED[name]
        library_rows.append(row)

    mpv = blobs['libmpv.so']
    shell = SRC.read_text(encoding='utf-8')
    facade = FACADE.read_text(encoding='utf-8')
    used = shell_usage(shell)
    used.update(shell_usage(facade))

    counts = {}
    all_tokens = sorted({t for tokens in GROUPS.values() for t in tokens}, key=len, reverse=True)
    alternation = rb'|'.join(re.escape(t.encode()) for t in all_tokens)
    for match in re.finditer(rb'(?<![a-z0-9_-])(' + alternation + rb')(?![a-z0-9_-])', mpv):
        name = match.group(1).decode()
        counts[name] = counts.get(name, 0) + 1

    groups = {}
    for group, tokens in GROUPS.items():
        rows = []
        for token in tokens:
            hits = counts.get(token, 0)
            rows.append({'token': token, 'libHits': hits,
                         'shellUses': used.get(token, 0),
                         'state': 'wired' if used.get(token) else ('native-only' if hits else 'absent')})
        groups[group] = sorted(rows, key=lambda r: r['token'])

    wired = sorted(name for name, count in used.items() if count > 0)
    unwired_native = sorted(
        token for group in GROUPS.values() for token in group
        if token not in used and counts.get(token, 0) > 0)

    result = {
        'method': 'read-only scan; libHits counts word-boundary name occurrences, which proves the binary ships the name, not that the device honours it',
        'native': provenance,
        'libraries': library_rows,
        'sources': {
            'MpvPlayer.java': sha(shell.encode()),
            'MPVLib.java': sha(facade.encode()),
        },
        'shellWiredNames': wired,
        'groups': groups,
        'nativeOnlyTokens': unwired_native,
        'counts': {
            'shellWiredNames': len(wired),
            'nativeOnlyTokens': len(unwired_native),
            'nativeOnlyByGroup': {g: sum(1 for r in rows if r['state'] == 'native-only')
                                  for g, rows in groups.items()},
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'wired': len(wired), 'nativeOnly': len(unwired_native),
                      'byGroup': result['counts']['nativeOnlyByGroup'],
                      'libs': [(r['name'], r['bytes'], r.get('matchesV8Identity')) for r in library_rows]},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
