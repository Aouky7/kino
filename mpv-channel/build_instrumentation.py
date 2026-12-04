#!/usr/bin/env python3
"""Build a separate same-signer instrumentation APK, not a production host change."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile

PROJECT = Path(__file__).resolve().parent
DEFAULT_BUILD = Path('/tmp/rev-kore-mpv-channel/build/instrumentation')
DECODER_BUILD = Path('/tmp/rev-kore-mpv-channel/decoder/build/instrumentation')
ARCHIVE = Path('/root/archive/kore-own-stage1')
ANDROID = Path('/root/android-sdk/platforms/android-37.0/android.jar')
D8 = Path('/root/android-sdk/build-tools/37.0.0/d8')
FIXTURE = Path('/root/workspace/kore-mpv-p0/build/assets/sample.mp4')
FIXTURE_SHA256 = 'f6863173c19ebc6dba5c427f611056455b24720d26e1aa10840f02d6ebda062e'


def run(args, **options):
    return subprocess.run([str(arg) for arg in args], check=True, **options)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def build_paths(decoder_candidate):
    if decoder_candidate:
        return (DECODER_BUILD,
                PROJECT/'reports/decoder/instrumentation-build.json',
                PROJECT/'reports/decoder/native-aliases.json')
    return (DEFAULT_BUILD,
            PROJECT/'reports/instrumentation-build.json',
            PROJECT/'reports/native-aliases.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--decoder-candidate', action='store_true')
    args = parser.parse_args()
    build,report_path,native_path = build_paths(args.decoder_candidate)
    classes, dex, assets = build/'classes', build/'dex', build/'assets'
    for directory in [classes,dex,assets]:
        directory.mkdir(parents=True,exist_ok=True)
    source = PROJECT/'instrumentation/src/com/koreplay/mpvcheck/PlayerInstrumentation.java'
    run(['javac','--release','8','-encoding','UTF-8','-cp',ANDROID,'-d',classes,source])
    jar = build/'input.jar'
    with zipfile.ZipFile(jar,'w',zipfile.ZIP_DEFLATED) as package:
        for path in sorted(classes.rglob('*.class')):
            package.write(path,path.relative_to(classes).as_posix())
    run([D8,'--min-api','24','--lib',ANDROID,'--output',dex,jar])
    shutil.copy2(FIXTURE,assets/'sample.mp4')
    assert sha(assets/'sample.mp4') == FIXTURE_SHA256
    native = json.loads(native_path.read_text())
    (assets/'native-hashes.json').write_text(json.dumps({name:info['sha256'] for name,info in native['libraries'].items()}))
    unsigned,aligned,signed = build/'unsigned.apk',build/'aligned.apk',build/'Kore-MPV-check.apk'
    run(['aapt','package','-f','-M',PROJECT/'instrumentation/AndroidManifest.xml',
         '-I','/usr/share/java/com.android.android-23.jar','-A',assets,'-F',unsigned])
    with zipfile.ZipFile(unsigned,'a') as package:
        package.write(dex/'classes.dex','classes.dex',compress_type=zipfile.ZIP_DEFLATED)
    run(['zipalign','-f','-p','4',unsigned,aligned])
    run(['apksigner','sign','--ks',ARCHIVE/'kore-own.keystore','--ks-type','PKCS12',
         '--ks-pass','file:'+str(ARCHIVE/'keystore-password.txt'),'--ks-key-alias','kore-own',
         '--v4-signing-enabled','false','--out',signed,aligned])
    signature = run(['apksigner','verify','--verbose','--print-certs',signed],capture_output=True,text=True).stdout
    signer = json.loads((ARCHIVE/'signer-public.json').read_text())
    assert ('Signer #1 certificate SHA-256 digest: '+signer['certificate_sha256']) in signature
    assert 'Verified using v2 scheme (APK Signature Scheme v2): true' in signature
    result = {'apk':str(signed),'sha256':sha(signed),'bytes':signed.stat().st_size,'sourceSha256':sha(source),
              'targetPackage':'com.koreplay.ownapp','sameSignerSha256':signer['certificate_sha256'],
              'targetDebuggableChanged':False,'fixtureSha256':sha(assets/'sample.mp4'),
              'decoderCandidate':args.decoder_candidate,'nativeAliases':str(native_path.resolve()),
              'sameSignerVerified':True,'signatureSchemesVerified':['v2']}
    report_path.parent.mkdir(parents=True,exist_ok=True)
    report_path.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
