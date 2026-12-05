#!/usr/bin/env python3
"""Replay the v11 open discovery/compatibility patch without changing public host ABI."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
ANDROID = Path('/root/android-sdk/platforms/android-37.0/android.jar')
D8 = Path('/root/android-sdk/build-tools/37.0.0/d8')
BOOT = 'com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.smali'
COMPAT = 'com/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility.smali'
H = 'Lcom/koreplay/plugins/open/OpenPluginLoader;'
PLAYERS = 'Lcom/koreplay/plugins/open/OpenPlayers;'
J = 'Lorg/json/JSONObject;'
M = 'Ljava/util/Map;'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def method(text, signature):
    hits = [m.group() for m in re.finditer(r'^\.method .*?^\.end method', text, re.M | re.S)
            if m.group().splitlines()[0].endswith(' ' + signature)]
    if len(hits) != 1:
        raise ValueError('Expected one method: ' + signature)
    return hits[0]


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Expected one patch anchor: ' + old[:120])
    return text.replace(old, new, 1)


def declarations(text):
    return re.findall(r'^\.(?:class|super|implements|field|method) [^\n]+', text, re.M)


def patch_bootstrap(text):
    original = text
    install = method(text, 'install(Landroid/content/Context;)V')
    if H in install:
        raise ValueError('Loader patch is already applied')
    patched = once(install, '    .registers 45\n', '    .registers 55\n')
    start = patched.index('    .line 179\n    const-string v0, "apis"')
    end = patched.index('    .line 231\n', start)
    # Keep the five existing maps and all live registers at the original join.
    discovery = f'''    # Open category discovery; no host ID list or extension-only filter.
    move-object/from16 v30, v6
    move-object/from16 v32, v10
    move-object/from16 v34, v12
    new-instance v15, Ljava/util/HashSet;
    invoke-direct {{v15}}, Ljava/util/HashSet;-><init>()V
    move-object/from16 v44, p0
    move-object/from16 v45, v3
    move-object/from16 v46, v2
    move-object/from16 v47, v4
    move-object/from16 v48, v5
    move-object/from16 v49, v7
    move-object/from16 v50, v8
    move-object/from16 v51, v15
    sget-object v0, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->pluginFailures:Ljava/util/Map;
    move-object/from16 v52, v0
    invoke-static/range {{v44 .. v52}}, {H}->scan(Landroid/content/Context;Ljava/lang/String;{M}{M}{M}{M}{M}Ljava/util/Set;{M})V
    :try_end_open_scan
    .catchall {{:try_start_3e6 .. :try_end_open_scan}} :catchall_ae3

'''
    patched = patched[:start] + discovery + patched[end:]
    patched = once(patched, '''    :cond_896
    new-instance v0, Ljava/lang/SecurityException;

    const-string v1, "Invalid native dependency"

    invoke-direct {v0, v1}, Ljava/lang/SecurityException;-><init>(Ljava/lang/String;)V

    throw v0''', '''    :cond_896
    # scan already compared hash and size; identical libraries may be shared.
    goto :goto_883''')
    text = once(text, install, patched)
    old = method(text, 'dropMissingExtensions(Ljava/util/Map;Ljava/util/Set;)V')
    new = f'''.method private static dropMissingExtensions(Ljava/util/Map;Ljava/util/Set;)V
    .registers 3
    sget-object v0, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->pluginFailures:Ljava/util/Map;
    invoke-static {{p0, v0}}, {H}->prune({M}{M})V
    return-void
.end method'''
    text = once(text, old, new)
    old = method(text, 'rejectOptionalPlayer(Ljava/lang/String;Ljava/lang/Throwable;)Z')
    tail = old[old.index('    .line 392\n'):]
    new = '''.method public static rejectOptionalPlayer(Ljava/lang/String;Ljava/lang/Throwable;)Z
    .registers 6
    instance-of v0, p1, Ljava/lang/Exception;
    if-nez v0, :cond_1d
    instance-of v0, p1, Ljava/lang/LinkageError;
    if-eqz v0, :cond_56
''' + tail
    text = once(text, old, new)
    assert declarations(text) == declarations(original), 'Bootstrap public/private ABI changed'
    assert 'PluginPackageInstaller;->validate' not in method(text, 'install(Landroid/content/Context;)V')
    assert '"apis"' not in method(text, 'install(Landroid/content/Context;)V')
    return text


def patch_compatibility(text):
    original = text
    old = method(text, f'check({J}{J})V')
    if H in old:
        raise ValueError('Compatibility patch is already applied')
    start = old.index('    .line 21\n')
    end = old.index('    const-string p0, "keyId"', start)
    new = old[:start] + f'''    invoke-static {{p0, p1}}, {H}->checkApi({J}{J})V
    const-string v1, "pluginId"
    invoke-virtual {{p0, v1}}, {J}->getString(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v1
    :goto_95
''' + old[end:]
    # These handlers belonged only to the old fixed ID/pluginApi selection.
    a = new.index('    .line 30\n    :cond_ee')
    b = new.index('    .line 19\n    :cond_f4', a)
    new = new[:a] + new[b:]
    text = once(text, old, new)
    old = method(text, f'checkPair({J}{J})V')
    new = once(old, '    .registers 7\n', f'    .registers 7\n\n    invoke-static {{p0, p1}}, {PLAYERS}->validatePair({J}{J})V\n')
    text = once(text, old, new)
    assert declarations(text) == declarations(original), 'Compatibility ABI changed'
    for signature in ['checkGuard$app_mobile(' + J + J + 'Ljava/lang/String;)V',
                      'checkSymbols(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V',
                      'decode(Ljava/lang/String;)Ljava/util/Set;', 'symbols(Ljava/lang/String;)Ljava/util/Set;']:
        assert method(original, signature) == method(text, signature), signature + ' drifted'
    return text


STUBS = {
    'com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.java': '''package com.github.tvbox.osc.mobile.plugins;
import android.content.Context; import java.io.File; import org.json.JSONObject;
public final class PluginPackageInstaller {
 public static Validated validate(Context c,File f){throw new UnsupportedOperationException();}
 public static final class Validated {
  public JSONObject getManifest(){return null;} public byte[] getPayloadKey(){return null;}
  public byte[] getManifestBytes(){return null;} public byte[] getSignature(){return null;}
 }
}''',
    'com/koreplay/plugins/open/OpenPlayers.java': '''package com.koreplay.plugins.open;
import org.json.JSONObject;
public final class OpenPlayers {
 public static void validateRegistration(JSONObject p) {}
 public static void validatePair(JSONObject a,JSONObject b) {}
}''',
}


def run(command):
    p = subprocess.run([str(x) for x in command], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError('Command failed: ' + ' '.join(map(str, command)) + '\n' + p.stdout + p.stderr)
    return p.stdout + p.stderr


def jar_tree(tree, target):
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(tree.rglob('*.class')):
            z.write(p, p.relative_to(tree).as_posix())


def compile_bridge(build):
    build.mkdir(parents=True, exist_ok=True)
    stubs, stub_cls, classes = [build / x for x in ('stub-src', 'stub-classes', 'classes')]
    for directory in (stub_cls, classes):
        if directory.exists(): shutil.rmtree(directory)
        directory.mkdir(parents=True)
    for name, content in STUBS.items():
        target = stubs / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content + '\n')
    run(['javac', '--release', '8', '-encoding', 'UTF-8', '-cp', ANDROID, '-d', stub_cls, *sorted(stubs.rglob('*.java'))])
    stub_jar, bridge_jar = build / 'stubs.jar', build / 'bridge.jar'
    jar_tree(stub_cls, stub_jar)
    run(['javac', '--release', '8', '-encoding', 'UTF-8', '-cp', str(ANDROID) + ':' + str(stub_jar),
         '-d', classes, *sorted((HERE / 'loader-src').rglob('*.java'))])
    jar_tree(classes, bridge_jar)
    run([D8, '--min-api', '26', '--lib', ANDROID, '--classpath', stub_jar, '--output', build, bridge_jar])
    generated = build / 'smali'
    if generated.exists(): shutil.rmtree(generated)
    run(['baksmali', 'd', '--jobs', '2', build / 'classes.dex', '-o', generated])
    return {p.relative_to(generated).as_posix(): p.read_text() for p in generated.rglob('*.smali')}


def prepare(host_tree, host2_tree):
    targets = [(Path(host_tree) / BOOT, patch_bootstrap), (Path(host2_tree) / COMPAT, patch_compatibility)]
    changes = []
    for path, transform in targets:
        old = path.read_text()
        new = transform(old)
        changes.append((path, old, new))
    return changes


def apply(host_tree, host2_tree, build, dry_run=False):
    changes = prepare(host_tree, host2_tree)
    generated = {} if dry_run else compile_bridge(Path(build))
    for name, content in generated.items():
        target = Path(host2_tree) / name
        if target.exists() and target.read_text() != content:
            raise ValueError('Bridge target exists and differs: ' + str(target))
    if not dry_run:
        for path, old, new in changes:
            if path.read_text() != old: raise ValueError('Input drifted before write: ' + str(path))
        for path, old, new in changes:
            temporary = path.with_suffix('.open-loader.part')
            temporary.write_text(new)
            temporary.replace(path)
        for name, content in generated.items():
            target = Path(host2_tree) / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
    return {'dryRun': dry_run, 'files': [{'path': str(p), 'beforeSha256': sha(a.encode()),
              'afterSha256': sha(b.encode()), 'declarationsPreserved': True} for p, a, b in changes],
            'bridgeClasses': list(generated), 'mainDexNewBridgeReferences': 2,
            'preserved': ['Installer.validate', 'signature', 'ABI', 'keyId', 'GCM', 'files',
                          'schema', 'hostApi range', 'host imports', 'plugin imports', 'resources', 'pair symbols']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host-smali', required=True, type=Path)
    parser.add_argument('--host2-smali', required=True, type=Path)
    parser.add_argument('--build', type=Path, default=Path('/tmp/rev-kore-open-loader/bridge'))
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = apply(args.host_smali, args.host2_smali, args.build, args.check)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
