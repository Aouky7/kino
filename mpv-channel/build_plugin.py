#!/usr/bin/env python3
"""Compile only the new MPV classes against non-packaged, observed host ABI stubs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

PROJECT = Path(__file__).resolve().parent
BUILD = Path('/tmp/rev-kore-mpv-channel/build/mpv')
ANDROID = Path('/root/android-sdk/platforms/android-37.0/android.jar')
D8 = Path('/root/android-sdk/build-tools/37.0.0/d8')


def run(args):
    subprocess.run([str(arg) for arg in args],check=True)


def jar_tree(tree,target):
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as package:
        for path in sorted(tree.rglob('*.class')):
            package.write(path,path.relative_to(tree).as_posix())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tracks-candidate', action='store_true', help='Build isolated audio/video tracks candidate')
    parser.add_argument('--decoder-candidate', action='store_true', help='Build isolated decoder candidate')
    parser.add_argument('--subtitle-candidate', action='store_true', help='Build isolated subtitle candidate')
    args = parser.parse_args()
    assert sum([args.tracks_candidate, args.decoder_candidate, args.subtitle_candidate]) <= 1
    if args.subtitle_candidate:
        build = Path('/tmp/rev-kore-subtitles/build/mpv')
        report_path = PROJECT/'reports/subtitles/plugin-build.json'
    elif args.tracks_candidate:
        build = Path('/tmp/rev-kore-mpv-channel/tracks/build/mpv')
        report_path = PROJECT/'reports/tracks/plugin-build.json'
    elif args.decoder_candidate:
        build = Path('/tmp/rev-kore-mpv-channel/decoder/build/mpv')
        report_path = PROJECT/'reports/decoder/plugin-build.json'
    else:
        build = BUILD
        report_path = PROJECT/'reports/plugin-build.json'
    stubs,classes = build/'stubs',build/'classes'
    for path in [stubs,classes]:
        path.mkdir(parents=True,exist_ok=True)
        for old in path.rglob('*.class'):
            old.unlink()
    stub_java = sorted((PROJECT/'compile-stubs').rglob('*.java'))
    sources = sorted((PROJECT/'src').rglob('*.java'))
    assert stub_java and len(sources) == 4
    assert (PROJECT/'src/com/koreplay/player/mpv/SubtitleSource.java') in sources
    assert (PROJECT/'compile-stubs/xyz/doikki/videoplayer/player/AbstractPlayer.java') in stub_java
    assert (PROJECT/'compile-stubs/xyz/doikki/videoplayer/player/PlayerFactory.java') in stub_java
    run(['javac','--release','8','-encoding','UTF-8','-cp',ANDROID,'-d',stubs,*stub_java])
    stub_jar = build/'doikki-stubs.jar'
    jar_tree(stubs,stub_jar)
    run(['javac','--release','8','-encoding','UTF-8','-cp',str(ANDROID)+':'+str(stub_jar),'-d',classes,*sources])
    plugin_jar = build/'mpv-adapter.jar'
    jar_tree(classes,plugin_jar)
    stub_class_names = {path.relative_to(stubs).as_posix() for path in stubs.rglob('*.class')}
    with zipfile.ZipFile(plugin_jar) as package:
        names = set(package.namelist())
        assert not names.intersection(stub_class_names), 'Host compilation stub packaged'
        assert not any(name.startswith('xyz/doikki/') for name in names)
        assert not any(name.startswith('com/github/tvbox/osc/player/TrackInfo') for name in names)
    run([D8,'--min-api','24','--lib',ANDROID,'--classpath',stub_jar,'--output',build,plugin_jar])
    data = (build/'classes.dex').read_bytes()
    report = {'dex':str(build/'classes.dex'),'sha256':hashlib.sha256(data).hexdigest(),
              'bytes':len(data),'hostStubsPackaged':False,'tracksCandidate':args.tracks_candidate,
               'decoderCandidate':args.decoder_candidate,'subtitleCandidate':args.subtitle_candidate,
              'sources':{str(p.relative_to(PROJECT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}}
    report_path.parent.mkdir(parents=True,exist_ok=True)
    report_path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__ == '__main__':
    main()
