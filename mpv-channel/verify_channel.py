#!/usr/bin/env python3
"""Run the existing independent owner verifier against all ten channel-build plugins."""
import argparse
import gzip
import base64
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

PROJECT = Path(__file__).resolve().parent
sys.path.insert(0,str(PROJECT.parent))
import verify_build


def symbols(value):
    return set(gzip.decompress(base64.b64decode(value)).decode().splitlines())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tracks-candidate', action='store_true')
    parser.add_argument('--decoder-candidate', action='store_true')
    args = parser.parse_args()
    assert not (args.tracks_candidate and args.decoder_candidate)
    variant = 'decoder' if args.decoder_candidate else 'tracks' if args.tracks_candidate else None
    reports = PROJECT/('reports/'+variant if variant else 'reports')
    out = PROJECT/('out/'+variant+'-candidate' if variant else 'out')
    root = Path('/tmp/rev-kore-mpv-channel')
    if variant:
        root = root/variant
    build = json.loads((reports/'build-record.json').read_text())
    apk = Path(build['apk'])
    assert Path((root/'build/current-apk.txt').read_text().strip()) == apk
    verify_build.ROOT = root
    verify_build.OUT = out
    verify_build.EXPECTED_PLUGIN_COUNT = 10
    verify_build.main()
    with zipfile.ZipFile(apk) as package:
        host = json.loads(package.read('assets/koreplay/protection.json'))
        host_exports = symbols(host['pluginSystem']['exports'])
        assert host['pluginSystem']['apis']['mpv'] == 1
        with zipfile.ZipFile(io.BytesIO(package.read('assets/kore-own/plugins/mpv-arm64-v8a.koreplugin'))) as plugin:
            mpv = json.loads(plugin.read('plugin.json'))
        assert symbols(host['pluginSystem']['imports']['mpv']) <= symbols(mpv['compatibility']['exports'])
        assert symbols(mpv['compatibility']['imports']['host']) <= host_exports
        assert not symbols(mpv['compatibility']['resources'])
        assert mpv['compatibility']['hostApiMin'] <= host['pluginSystem']['hostApi'] <= mpv['compatibility']['hostApiMax']
        assert mpv['compatibility']['pluginApi'] == host['pluginSystem']['apis']['mpv']
        with zipfile.ZipFile(io.BytesIO(package.read('assets/kore-own/plugins/ui-arm64-v8a.koreplugin'))) as plugin:
            ui = json.loads(plugin.read('plugin.json'))
        ui_version = '1.0.16' if args.decoder_candidate else '1.0.13' if args.tracks_candidate else '1.0.12'
        assert ui['pluginVersion'] == ui_version
        if args.tracks_candidate:
            assert mpv['pluginVersion'] == '1.0.1'
            assert host['ownBuild']['pluginSeed'] == 'own-mpv-tracks-v1'
            imported = symbols(ui['compatibility']['imports']['mpv'])
            assert imported == set(build['payloads']['mpv']['trackImports'])
            assert len(imported) == 4
            assert imported <= symbols(mpv['compatibility']['exports'])
            imports_host = symbols(mpv['compatibility']['imports']['host'])
            for owner in ['Lcom/github/tvbox/osc/player/TrackInfo;',
                          'Lcom/github/tvbox/osc/player/TrackInfoBean;']:
                assert any(row.startswith('C|'+owner+'|') for row in imports_host)
            assert build['tracksCandidate'] and not build['deviceTestsExecuted']
        elif args.decoder_candidate:
            assert mpv['pluginVersion'] == '1.0.3'
            ui_dex_sha = hashlib.sha256((root/'build/ui/classes.dex').read_bytes()).hexdigest()
            assert ui_dex_sha == build['payloads']['ui']['dexSha256'] == '8c1c06dcbc66f9900d7b8eea0b8f0a56bf3b1d81c5202c5b22f73c8a3060eb3c'
            added = set(build['payloads']['ui']['addedDeclarations'])
            assert any(row.startswith('C|Lcom/github/tvbox/osc/mobile/ui/settings/MpvDecoderSettings;|') for row in added)
            assert any(row.startswith('C|Lcom/github/tvbox/osc/mobile/ui/settings/MpvDecoderSettings$OnSelected;|') for row in added)
            assert host['ownBuild']['feature'] == 'mpv-decoder-candidate'
            assert host['ownBuild']['pluginSeed'] == 'own-mpv-decoder-v4'
            imported = symbols(ui['compatibility']['imports']['mpv'])
            expected = set(build['payloads']['mpv']['trackImports']) | set(build['payloads']['mpv']['decoderImports'])
            assert imported == expected and len(imported) == 7
            assert imported <= symbols(mpv['compatibility']['exports'])
            decoder_imports = set(build['payloads']['mpv']['decoderImports'])
            assert decoder_imports == {
                'M|Lcom/koreplay/player/mpv/MpvPlayer;->getVideoDecodeMode(Landroid/content/Context;)I|9',
                'M|Lcom/koreplay/player/mpv/MpvPlayer;->setVideoDecodeMode(Landroid/content/Context;I)V|9',
                'M|Lcom/koreplay/player/mpv/MpvPlayer;->getDecoderInfo()Ljava/lang/String;|1',
            }
            imports_host = symbols(mpv['compatibility']['imports']['host'])
            for owner in ['Lcom/github/tvbox/osc/player/TrackInfo;',
                          'Lcom/github/tvbox/osc/player/TrackInfoBean;']:
                assert any(row.startswith('C|'+owner+'|') for row in imports_host)
            assert build['decoderCandidate'] and not build['tracksCandidate'] and not build['deviceTestsExecuted']
    print('MPV_SYMBOL_COMPATIBILITY_PASS hostApi=1 pluginApi=1 pluginCount=10 uiVersion='+ui_version)


if __name__ == '__main__':
    main()
