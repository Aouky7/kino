#!/usr/bin/env python3
"""Replay the v11 metadata-driven plugin catalogue seams; emit a host2 overlay only."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRATCH = Path('/tmp/rev-kore-open-catalog')
ANDROID = Path('/root/android-sdk/platforms/android-37.0/android.jar')
D8 = Path('/root/android-sdk/build-tools/37.0.0/d8')
P = 'com/github/tvbox/osc/mobile/plugins/manager/'
H = 'Lcom/koreplay/plugins/open/OpenPluginCatalog;'
S = 'L' + P + 'PluginManagerState;'
SCREEN = 'L' + P + 'PluginManagerScreenKt;'
MARKER = '# open-plugin-catalog-v1'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Anchor count {text.count(old)}: {old[:120]}')
    return text.replace(old, new, 1)


def method(text, name):
    matches = [m.group() for m in re.finditer(r'^\.method [^\n]*\n.*?^\.end method', text, re.M | re.S)
               if ' ' + name in m.group().split('\n', 1)[0]]
    if len(matches) != 1:
        raise ValueError('Expected method ' + name + ': ' + str(len(matches)))
    return matches[0]


def replace_body(text, name, body):
    old = method(text, name)
    header = old.split('\n', 1)[0]
    return once(text, old, header + '\n' + body.rstrip() + '\n.end method')


def public_abi(text):
    return sorted(line for line in text.splitlines() if
                  line.startswith(('.class ', '.method ', '.field ')) and
                  (' public ' in line or ' protected ' in line or line.startswith('.class ')))


def restore_tail_marker(text):
    body = method(text, '$r8$lambda$0xoomyUPxj9aOPGcJt-EbnMkk5c(')
    call = ('    .line 130\n'
            '    invoke-static {v0, v1, v4, v8, v7}, Landroidx/compose/foundation/layout/PaddingKt;'
            '->padding-VpY3zN4$default(Landroidx/compose/ui/Modifier;FFILjava/lang/Object;)Landroidx/compose/ui/Modifier;')
    fixed = call.replace('    invoke-static',
                         '    # The removed extension block also initialized this default-argument marker.\n'
                         '    const/4 v7, 0x0\n\n    invoke-static', 1)
    return once(text, body, once(body, call, fixed))


def patch_screen(text):
    if MARKER in text: raise ValueError('Catalogue patch already present')
    before = public_abi(text)
    # Snapshots are private UI state; no public PluginGroup/Spec/InstalledPlugin ABI changes.
    text = once(text, '.field private static final allPlugins:', '.field private static allPlugins:')
    text = once(text, '.field private static final pluginGroups:', '.field private static pluginGroups:')
    text = replace_body(text, '<clinit>()V', f'''    .registers 1
    {MARKER}
    invoke-static {{}}, Ljava/util/Collections;->emptyList()Ljava/util/List;
    move-result-object v0
    sput-object v0, {SCREEN}->allPlugins:Ljava/util/List;
    sput-object v0, {SCREEN}->pluginGroups:Ljava/util/List;
    return-void''')
    body = method(text, 'PluginManagerScreen(')
    anchor = '    .registers 46\n'
    code = f'''\n    invoke-static/range {{p0 .. p0}}, {H}->groups({S})Ljava/util/List;
    move-result-object v0
    sput-object v0, {SCREEN}->pluginGroups:Ljava/util/List;
    invoke-static/range {{p0 .. p0}}, {H}->specs({S})Ljava/util/List;
    move-result-object v0
    sput-object v0, {SCREEN}->allPlugins:Ljava/util/List;
'''
    text = once(text, body, once(body, anchor, anchor + code))
    # The first group loop now renders every category. Remove the extension-only second loop.
    body = method(text, '$r8$lambda$0xoomyUPxj9aOPGcJt-EbnMkk5c(')
    start = body.index('    .line 118\n    invoke-virtual/range {p0 .. p0}, ' + S + '->getInstalled()')
    end = body.index('    .line 129\n    :goto_242', start)
    text = once(text, body, body[:start] + body[end:])
    text = restore_tail_marker(text)
    body = method(text, 'OverviewCard(')
    start = body.index('    .line 231\n    :cond_a1')
    end = body.index('    const/high16 v11, 0x41a00000', start)
    summary = f'''    .line 231
    :cond_a1
    :goto_a1
    invoke-static {{v5}}, {H}->needsUi({S})Z
    move-result v0
    invoke-virtual {{v5}}, {S}->getLoading()Z
    move-result v11
    if-nez v11, :catalog_player_summary_done
    invoke-static {{}}, Lcom/koreplay/plugins/open/OpenPlayers;->hasInstalledPlayer()Z
    move-result v11
    if-nez v11, :catalog_player_summary_done
    move v4, v10
    :catalog_player_summary_done
'''
    text = once(text, body, body[:start] + summary + body[end:])
    # Empty host installations must render zero progress, not NaN from 0/0.
    old = '''    int-to-float v0, v0

    .line 244
    sget-object v2, ''' + SCREEN + '''->allPlugins:Ljava/util/List;

    invoke-interface {v2}, Ljava/util/List;->size()I

    move-result v3

    int-to-float v3, v3

    div-float/2addr v0, v3'''
    new = '''    .line 244
    sget-object v2, ''' + SCREEN + '''->allPlugins:Ljava/util/List;
    invoke-interface {v2}, Ljava/util/List;->size()I
    move-result v3
    invoke-static {v0, v3}, ''' + H + '''->progress(II)F
    move-result v0'''
    text = once(text, old, new)
    assert public_abi(text) == before
    return text


def patch_titles(text):
    before = public_abi(text)
    text = replace_body(text, 'pluginTitle(Ljava/lang/String;)', f'''    .registers 1
    invoke-static {{p0}}, {H}->title(Ljava/lang/String;)Ljava/lang/String;
    move-result-object p0
    return-object p0''')
    text = replace_body(text, 'rememberTitles(Ljava/util/List;)', f'''    .registers 1
    invoke-static {{p0}}, {H}->remember(Ljava/util/List;)V
    return-void''')
    assert public_abi(text) == before
    return text


def patch_refresh(text):
    before = public_abi(text)
    old = method(text, 'refreshInstalled(Lkotlin/coroutines/Continuation;)')
    block = '''    const/16 v10, 0xfc

    const/4 v11, 0x0

    const/4 v3, 0x0

    const/4 v4, 0x0

    const/4 v5, 0x0

    const/4 v6, 0x0

    const/4 v7, 0x0

    const/4 v8, 0x0

    const/4 v9, 0x0
'''
    replacement = f'''    invoke-virtual {{v1}}, {S}->getFailures()Ljava/util/Map;
    move-result-object v9
    invoke-static {{v9}}, {H}->failures(Ljava/util/Map;)Ljava/util/Map;
    move-result-object v9

    const/16 v10, 0x7c

    const/4 v11, 0x0

    const/4 v3, 0x0

    const/4 v4, 0x0

    const/4 v5, 0x0

    const/4 v6, 0x0

    const/4 v7, 0x0

    const/4 v8, 0x0
'''
    body = once(old, block, replacement)
    text = once(text, old, body)
    assert public_abi(text) == before
    return text


PATCHES = {P+'PluginManagerScreenKt.smali': patch_screen,
           P+'PluginManagerViewModelKt.smali': patch_titles,
           P+'PluginManagerViewModel.smali': patch_refresh}


def prepare(source):
    staged = {}
    for relative, function in PATCHES.items():
        path = source/relative
        text = path.read_text()
        staged[relative] = (text, function(text))
    return staged


STUBS = {
    'com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.java': '''package com.github.tvbox.osc.mobile.plugins;
import java.io.File; public final class PluginPackageInstaller { public static final class InstalledPlugin {
 private final String id, abi, version, title, description; private final File file; private final boolean extension;
 public InstalledPlugin(String id,String abi,String version,File file,boolean extension,String title,String description){
 this.id=id;this.abi=abi;this.version=version;this.file=file;this.extension=extension;this.title=title;this.description=description;}
 public String getId(){return id;} public String getVersion(){return version;} public String getTitle(){return title;}
 public String getDescription(){return description;} public boolean getExtension(){return extension;}
 }}''',
    P+'PluginSpec.java': '''package com.github.tvbox.osc.mobile.plugins.manager;
import androidx.compose.ui.graphics.vector.ImageVector; public final class PluginSpec {
 private final String id,description;private final ImageVector icon;
 public PluginSpec(String i,String d,ImageVector v){if(v==null)throw new NullPointerException();id=i;description=d;icon=v;}
 public String getId(){return id;} public String getDescription(){return description;} public ImageVector getIcon(){return icon;} }''',
    P+'PluginGroup.java': '''package com.github.tvbox.osc.mobile.plugins.manager;
import java.util.List; public final class PluginGroup {private final String title,hint;private final List<PluginSpec> plugins;
 public PluginGroup(String t,String h,List<PluginSpec> p){title=t;hint=h;plugins=p;}
 public String getTitle(){return title;}public String getHint(){return hint;}public List<PluginSpec> getPlugins(){return plugins;} }''',
    P+'PluginManagerState.java': '''package com.github.tvbox.osc.mobile.plugins.manager;
import java.util.*;import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller.InstalledPlugin;
public final class PluginManagerState {private final List<InstalledPlugin> installed; private final Map<String,String> failures;private final boolean loading;
 public PluginManagerState(List<InstalledPlugin> i,Map<String,String> f,boolean l){installed=i;failures=f;loading=l;}
 public List<InstalledPlugin> getInstalled(){return installed;}public Map<String,String> getFailures(){return failures;}
 public boolean getLoading(){return loading;} }''',
    'androidx/compose/ui/graphics/vector/ImageVector.java': 'package androidx.compose.ui.graphics.vector; public class ImageVector {}',
    'androidx/compose/material/icons/Icons.java': 'package androidx.compose.material.icons; public class Icons {public static class Rounded {public static final Rounded INSTANCE=new Rounded();}}',
    'com/github/tvbox/osc/mobile/extension/MobileExtensions.java': '''package com.github.tvbox.osc.mobile.extension;import java.util.*;
public class MobileExtensions {public static final MobileExtensions INSTANCE=new MobileExtensions(); public static final Map<String,String> failures=new LinkedHashMap<String,String>();
 public Map<String,String> getFailures(){return new LinkedHashMap<String,String>(failures);} }''',
    'com/koreplay/plugins/open/OpenPlayers.java': '''package com.koreplay.plugins.open;import java.util.*;public class OpenPlayers {
 public static boolean available=false;public static final Map<String,String> failures=new LinkedHashMap<String,String>();
 public static boolean hasInstalledPlayer(){return available;}public static Map<String,String> getFailures(){return new LinkedHashMap<String,String>(failures);} }''',
}
for icon in ('Dashboard', 'Extension', 'PlayCircle', 'Terminal'):
    STUBS['androidx/compose/material/icons/rounded/'+icon+'Kt.java'] = '''package androidx.compose.material.icons.rounded;
import androidx.compose.material.icons.Icons;import androidx.compose.ui.graphics.vector.ImageVector;
public class '''+icon+'''Kt {public static ImageVector get'''+icon+'''(Icons.Rounded r){return new ImageVector();}}'''


def run(command):
    subprocess.run([str(x) for x in command], check=True)


def jar_tree(directory, path):
    with zipfile.ZipFile(path, 'w') as archive:
        for file in sorted(directory.rglob('*.class')):
            archive.write(file, file.relative_to(directory))


def compile_bridge(build):
    build.mkdir(parents=True, exist_ok=True)
    for name in ('stub-src', 'stub-classes', 'classes', 'smali'):
        path = build/name
        if path.exists(): shutil.rmtree(path)
        path.mkdir()
    for relative, text in STUBS.items():
        target = build/'stub-src'/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text+'\n')
    run(['javac', '--release', '8', '-encoding', 'UTF-8', '-cp', ANDROID, '-d', build/'stub-classes',
         *sorted((build/'stub-src').rglob('*.java'))])
    jar_tree(build/'stub-classes', build/'stubs.jar')
    run(['javac', '--release', '8', '-encoding', 'UTF-8', '-cp', str(ANDROID)+':'+str(build/'stubs.jar'),
         '-d', build/'classes', *sorted((HERE/'catalog-src').rglob('*.java'))])
    jar_tree(build/'classes', build/'bridge.jar')
    with zipfile.ZipFile(build/'bridge.jar') as archive:
        assert all(n.startswith('com/koreplay/plugins/open/OpenPluginCatalog') for n in archive.namelist())
    run([D8, '--min-api', '26', '--lib', ANDROID, '--classpath', build/'stubs.jar', '--output', build, build/'bridge.jar'])
    run(['baksmali', 'd', '--jobs', '2', build/'classes.dex', '-o', build/'smali'])
    helpers = {p.relative_to(build/'smali').as_posix():p.read_text() for p in (build/'smali').rglob('*.smali')}
    assert helpers and all(n.startswith('com/koreplay/plugins/open/OpenPluginCatalog') for n in helpers)
    return helpers


def emit(source, output, build, check=False):
    staged = prepare(source)  # all anchors preflight before compiling or writing any overlay
    report = {'baselineApkSha256':'3da37746040b8f96224b737cd4867affde06c36a7655b48f2ffd5919c205cec8',
              'source':str(source), 'output':str(output), 'files':{relative:{'before':sha(a.encode()), 'after':sha(b.encode())}
                         for relative,(a,b) in staged.items()}, 'publicAbiPreserved':True}
    if check: return report
    helpers = compile_bridge(build)
    for relative, (_, text) in staged.items():
        target = output/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    for relative, text in helpers.items():
        target = output/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    report['helpers'] = sorted(helpers)
    report['bridgeDex'] = {'path':str(build/'classes.dex'), 'sha256':sha((build/'classes.dex').read_bytes())}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host2-smali', type=Path, required=True)
    parser.add_argument('--output-tree', type=Path, default=SCRATCH/'overlay')
    parser.add_argument('--build', type=Path, default=SCRATCH/'bridge')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    if args.host2_smali.resolve() == args.output_tree.resolve(): raise ValueError('Use a separate overlay tree')
    report = emit(args.host2_smali, args.output_tree, args.build, args.check)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()
