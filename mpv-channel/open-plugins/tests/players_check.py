#!/usr/bin/env python3
"""Execute the production registry on JVM and assemble focused v11 smali patches.

Only Android/host boundaries are test doubles. JSONObject uses an installed real
JSON parser; factory code is a separate jar and is not in the registry source.
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get('KORE_PLAYERS_WORK', '/tmp/rev-kore-open-players'))
ANDROID = Path(os.environ.get('KORE_ANDROID_JAR', '/root/android-sdk/platforms/android-37.0/android.jar'))
D8 = Path(os.environ.get('KORE_D8', '/root/android-sdk/build-tools/37.0.0/d8'))
JSON_JAR = Path(os.environ.get('KORE_JSON_JAR', '/root/tools/dex-tools-v2.4/lib/javax.json-1.0.4.jar'))
SOURCE = PROJECT / 'player-src/com/koreplay/plugins/open/OpenPlayers.java'

STUBS = {
'android/content/Context.java': '''package android.content; public class Context {
public java.io.File getNoBackupFilesDir(){return new java.io.File(System.getProperty("players.test.dir"));} }''',
'android/util/Log.java': 'package android.util; public class Log { public static int e(String t,String m){return 0;} }',
'com/github/tvbox/osc/base/App.java': '''package com.github.tvbox.osc.base;
public class App extends android.content.Context { private static final App A=new App(); public static App getInstance(){return A;} }''',
'com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.java': '''package com.github.tvbox.osc.mobile.bootstrap;
public class CapabilityBootstrap { public static final java.util.Set<String> ready=new java.util.HashSet<String>(); public static boolean hasCapability(String s){return ready.contains(s);} }''',
'com/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility.java': '''package com.github.tvbox.osc.mobile.plugins.manager;
public class PluginCompatibility { public static final PluginCompatibility INSTANCE=new PluginCompatibility();
public java.util.Set<String> symbols(String v){try {java.io.BufferedReader r=new java.io.BufferedReader(new java.io.InputStreamReader(new java.util.zip.GZIPInputStream(new java.io.ByteArrayInputStream(java.util.Base64.getDecoder().decode(v))),"UTF-8"));java.util.Set<String> s=new java.util.HashSet<String>();String l;while((l=r.readLine())!=null)if(!l.isEmpty())s.add(l);return s;}catch(Exception e){throw new IllegalArgumentException(e);}} }''',
'com/koreplay/plugins/open/OpenPluginLoader.java': '''package com.koreplay.plugins.open;
public class OpenPluginLoader { public static final java.util.Map<String,org.json.JSONObject> manifests=new java.util.LinkedHashMap<String,org.json.JSONObject>();
public static int scans;
public static java.util.Map<String,org.json.JSONObject> installedManifests(android.content.Context c){scans++;return new java.util.LinkedHashMap<String,org.json.JSONObject>(manifests);} }''',
'xyz/doikki/videoplayer/player/PlayerFactory.java': '''package xyz.doikki.videoplayer.player;
public abstract class PlayerFactory { public abstract AbstractPlayer createPlayer(android.content.Context c); }''',
'xyz/doikki/videoplayer/player/AbstractPlayer.java': '''package xyz.doikki.videoplayer.player;
public abstract class AbstractPlayer { public abstract String identity(); }''',
'kotlin/Pair.java': '''package kotlin; public final class Pair<A,B> { public final A a; public final B b; public Pair(A a,B b){this.a=a;this.b=b;} }''',
'org/json/JSONException.java': 'package org.json; public class JSONException extends Exception { public JSONException(String m){super(m);} }',
'org/json/JSONObject.java': '''package org.json;
public class JSONObject {
 private final java.util.Map<String,Object> map=new java.util.LinkedHashMap<String,Object>();
 public JSONObject(){}
 public JSONObject(String s){this(javax.json.Json.createReader(new java.io.StringReader(s)).readObject());}
 private JSONObject(javax.json.JsonObject j){for(String k:j.keySet()){javax.json.JsonValue v=j.get(k);Object o=v;
 if(v instanceof javax.json.JsonObject)o=new JSONObject((javax.json.JsonObject)v);
 else if(v instanceof javax.json.JsonString)o=((javax.json.JsonString)v).getString();
 else if(v instanceof javax.json.JsonNumber){javax.json.JsonNumber n=(javax.json.JsonNumber)v;if(n.isIntegral())o=Long.valueOf(n.longValue());else o=Double.valueOf(n.doubleValue());} map.put(k,o);}}
 public JSONObject put(String k,Object v){map.put(k,v);return this;}
 public Object get(String k)throws JSONException{if(!map.containsKey(k))throw new JSONException("Missing "+k);return map.get(k);}
 public String getString(String k)throws JSONException{Object v=get(k);if(!(v instanceof String))throw new JSONException(k+" string required");return(String)v;}
 public String optString(String k){return optString(k,"");}
 public String optString(String k,String d){Object v=map.get(k);return v instanceof String?(String)v:d;}
 public int optInt(String k,int d){Object v=map.get(k);return v instanceof Number?((Number)v).intValue():d;}
 public JSONObject optJSONObject(String k){Object v=map.get(k);return v instanceof JSONObject?(JSONObject)v:null;}
 public JSONObject getJSONObject(String k)throws JSONException{Object v=get(k);if(!(v instanceof JSONObject))throw new JSONException(k+" object required");return(JSONObject)v;}
}''',
}

FACTORIES = {
'fixture/player/Factory100.java': '''package fixture.player;
public final class Factory100 extends xyz.doikki.videoplayer.player.PlayerFactory {
 public static int created;
 public static Factory100 create(){created++;return new Factory100();}
 public xyz.doikki.videoplayer.player.AbstractPlayer createPlayer(android.content.Context c){return new xyz.doikki.videoplayer.player.AbstractPlayer(){public String identity(){return "new-player-100";}};}
}''',
'fixture/player/WrongType.java': '''package fixture.player;
public final class WrongType {static {System.setProperty("bad.initialized","yes");} public static WrongType create(){return new WrongType();}}''',
'fixture/player/WrongReturn.java': '''package fixture.player;
public final class WrongReturn extends xyz.doikki.videoplayer.player.PlayerFactory {
 public static Object create(){return new WrongReturn();}public xyz.doikki.videoplayer.player.AbstractPlayer createPlayer(android.content.Context c){return null;}}''',
'fixture/player/NullFactory.java': '''package fixture.player;
public final class NullFactory extends xyz.doikki.videoplayer.player.PlayerFactory {
 public static NullFactory create(){return null;}public xyz.doikki.videoplayer.player.AbstractPlayer createPlayer(android.content.Context c){return null;}}''',
'fixture/player/ThrowsFactory.java': '''package fixture.player;
public final class ThrowsFactory extends xyz.doikki.videoplayer.player.PlayerFactory {
 public static ThrowsFactory create(){throw new IllegalStateException("factory rejected");}public xyz.doikki.videoplayer.player.AbstractPlayer createPlayer(android.content.Context c){return null;}}''',
'fixture/player/FatalFactory.java': '''package fixture.player;
public final class FatalFactory extends xyz.doikki.videoplayer.player.PlayerFactory {
 public static FatalFactory create(){throw new OutOfMemoryError("fixture-fatal");}public xyz.doikki.videoplayer.player.AbstractPlayer createPlayer(android.content.Context c){return null;}}''',
}

HARNESS = r'''package com.koreplay.plugins.open;
import java.util.*;import org.json.*;import com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap;
public class PlayersHarness {
 static int checks;
 static void ok(boolean b,String m){checks++;if(!b)throw new AssertionError(m);}
 static void rejected(Runnable r,String m){boolean bad=false;try{r.run();}catch(IllegalArgumentException|IllegalStateException e){bad=true;}ok(bad,m);}
 static String symbols(String className,boolean own,boolean method,int flags)throws Exception {
 String d="L"+className.replace('.','/')+";";
 String s=(own?"C|"+d+"|17|Lxyz/doikki/videoplayer/player/PlayerFactory;|\n":"")+
 (method?"M|"+d+"->create()"+d+"|"+flags+"\n":"");
 java.io.ByteArrayOutputStream b=new java.io.ByteArrayOutputStream();java.util.zip.GZIPOutputStream z=new java.util.zip.GZIPOutputStream(b);z.write(s.getBytes("UTF-8"));z.close();return Base64.getEncoder().encodeToString(b.toByteArray());}
 static JSONObject custom(String id,int engine,String factory)throws Exception {return new JSONObject().put("pluginId",id).put("category","player").put("title","Test "+id).put("displayOrder",20).put("player",new JSONObject().put("engineId",engine).put("factoryClass",factory)).put("compatibility",new JSONObject().put("exports",symbols(factory,true,true,9)));}
 static JSONObject old(String id){return new JSONObject().put("pluginId",id);}
 static int revision;
 static void changed(){try{java.io.File d=new java.io.File(System.getProperty("players.test.dir"),"plugins");d.mkdirs();java.io.FileOutputStream o=new java.io.FileOutputStream(new java.io.File(d,"snapshot.koreplugin"));o.write(new byte[++revision]);o.close();}catch(Exception e){throw new AssertionError(e);}}
 static void clear(){OpenPluginLoader.manifests.clear();CapabilityBootstrap.ready.clear();changed();}
 static void install(JSONObject p){String id=p.optString("pluginId");OpenPluginLoader.manifests.put(id,p);CapabilityBootstrap.ready.add(id);changed();}
 static void remove(String id){OpenPluginLoader.manifests.remove(id);changed();}
 public static void main(String[] args)throws Exception {
 clear();ok(!OpenPlayers.hasInstalledPlayer(),"empty host no player");ok(OpenPlayers.choices().isEmpty(),"empty choices");
 ok(OpenPlayers.playersInfo().keySet().equals(new LinkedHashSet<Integer>(Arrays.asList(10,11,12,13,14))),"external entries retained");
 for(String id:new String[]{"ijk","media3","mpv"}){JSONObject p=old(id);OpenPlayers.validateRegistration(p);install(p);}
 ok(OpenPlayers.isAvailable(1)&&OpenPlayers.isAvailable(2)&&OpenPlayers.isAvailable(3),"three old capabilities");
 ok(OpenPlayers.choices().size()==3,"legacy choices without player metadata");
 int scans=OpenPluginLoader.scans;OpenPlayers.choices();OpenPlayers.playersInfo();OpenPlayers.isAvailable(2);OpenPlayers.hasInstalledPlayer();ok(OpenPluginLoader.scans==scans,"recomposition reads reuse authenticated snapshot");
 ok("IJK".equals(OpenPlayers.name(1))&&"EXO".equals(OpenPlayers.name(2))&&"MPV".equals(OpenPlayers.name(3)),"legacy labels");
 CapabilityBootstrap.ready.remove("mpv");ok(!OpenPlayers.isAvailable(3)&&OpenPlayers.choices().size()==2,"mpv stage failure filtered");
 remove("mpv");ok(OpenPlayers.isAvailable(2),"UI plus EXO no MPV registry works");
 JSONObject a=custom("sample100",100,"fixture.player.Factory100");OpenPlayers.validateRegistration(a);install(a);
 ok(OpenPlayers.isAvailable(100),"new 100 discovered by metadata only");
 ok(OpenPlayers.playersInfo().get(100).equals("Test sample100"),"new title exposed");
 xyz.doikki.videoplayer.player.PlayerFactory factory=OpenPlayers.createFactory(100);
 ok(factory.getClass().getName().equals("fixture.player.Factory100"),"real separately compiled factory selected");
 ok(factory.createPlayer(new android.content.Context()).identity().equals("new-player-100"),"factory creates real new player");
 ok(OpenPlayers.choices().get(2).a.equals(100),"display ordering is stable");
 remove("sample100");ok(!OpenPlayers.isAvailable(100),"removed plugin disappears even capability remains");
 rejected(()->OpenPlayers.createFactory(100),"missing plugin never falls back to EXO");install(a);
 CapabilityBootstrap.ready.remove("sample100");ok(!OpenPlayers.isAvailable(100),"unloaded new plugin filtered");CapabilityBootstrap.ready.add("sample100");
 JSONObject b=custom("other100",100,"fixture.player.Factory100");
 rejected(()->OpenPlayers.validatePair(a,b),"same number from different provider rejected");
 OpenPlayers.validatePair(a,a);install(b);ok(!OpenPlayers.isAvailable(100),"both conflict participants quarantined");
 ok(OpenPlayers.getFailures().containsKey("sample100")&&OpenPlayers.getFailures().containsKey("other100"),"both conflicts diagnosable");
 remove("other100");ok(OpenPlayers.isAvailable(100),"removing conflict restores incumbent");
 for(int reserved:new int[]{1,2,3,10,11,12,13,14,99,-1}){JSONObject p=custom("reserved",reserved,"fixture.player.Factory100");rejected(()->OpenPlayers.validateRegistration(p),"reserved id "+reserved);}
 JSONObject oldChange=old("ijk").put("player",new JSONObject().put("engineId",100).put("factoryClass","x.y"));rejected(()->OpenPlayers.validateRegistration(oldChange),"legacy number cannot change");
 JSONObject missing=new JSONObject().put("pluginId","new").put("category","player");rejected(()->OpenPlayers.validateRegistration(missing),"player metadata required");
 JSONObject fractional=custom("fractional",101,"fixture.player.Factory100");fractional.getJSONObject("player").put("engineId",Double.valueOf(101.5));rejected(()->OpenPlayers.validateRegistration(fractional),"fractional id rejected");
 JSONObject overflow=custom("overflow",101,"fixture.player.Factory100");overflow.getJSONObject("player").put("engineId",Long.valueOf(2147483648L));rejected(()->OpenPlayers.validateRegistration(overflow),"overflow id rejected");
 JSONObject fake=custom("fake",101,"fixture.player.Factory100");fake.getJSONObject("compatibility").put("exports",symbols("fixture.player.Factory100",false,true,9));rejected(()->OpenPlayers.validateRegistration(fake),"factory must belong to this exports");
 fake.getJSONObject("compatibility").put("exports",symbols("fixture.player.Factory100",true,true,1));rejected(()->OpenPlayers.validateRegistration(fake),"factory create must be static");
 for(String bad:new String[]{"WrongType","WrongReturn","NullFactory","ThrowsFactory"}){JSONObject p=custom("bad"+bad,102,"fixture.player."+bad);install(p);rejected(()->OpenPlayers.createFactory(102),"reject "+bad);remove(p.optString("pluginId"));}
 ok(System.getProperty("bad.initialized")==null,"wrong class rejected before static initialization");
 ok(!OpenPlayers.getFailures().isEmpty(),"factory failure exposed to manager merge");
 JSONObject fatal=custom("fatal",103,"fixture.player.FatalFactory");install(fatal);boolean fatalEscaped=false;try{OpenPlayers.createFactory(103);}catch(OutOfMemoryError e){fatalEscaped=true;}ok(fatalEscaped,"VM fatal error propagates through reflection");remove("fatal");
 JSONObject json=new JSONObject("{\"pluginId\":\"json100\",\"category\":\"player\",\"player\":{\"engineId\":100,\"factoryClass\":\"fixture.player.Factory100\"}}");json.put("compatibility",a.getJSONObject("compatibility"));OpenPlayers.validateRegistration(json);ok(true,"real JSON parser metadata accepted");
 clear();install(old("media3"));ok(OpenPlayers.isAvailable(2)&&!OpenPlayers.isAvailable(1)&&!OpenPlayers.isAvailable(3),"EXO-only install remains selectable");
 System.out.println("PLAYERS_CHECKS="+checks);
 }
}'''


def run(args, cwd=None):
    p = subprocess.run([str(x) for x in args], cwd=cwd, text=True, capture_output=True)
    if p.returncode:
        raise RuntimeError(' '.join(str(x) for x in args) + '\n' + p.stdout + p.stderr)
    return p.stdout.strip()


def write_sources(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


def jar(root, output, pattern='**/*.class'):
    with zipfile.ZipFile(output, 'w') as z:
        for path in sorted(root.glob(pattern)):
            z.write(path, path.relative_to(root).as_posix())


def java_check():
    build = ROOT / 'jvm'
    stubs, classes = build / 'stubs', build / 'classes'
    classes.mkdir(parents=True, exist_ok=True)
    write_sources(stubs, STUBS)
    run(['javac', '-source', '8', '-target', '8', '-cp', JSON_JAR, '-d', classes, *sorted(stubs.rglob('*.java'))])
    run(['javac', '-source', '8', '-target', '8', '-cp', str(classes) + ':' + str(JSON_JAR), '-d', classes, SOURCE])
    factory_src, factory_classes = build / 'factory-src', build / 'factory-classes'
    factory_classes.mkdir(exist_ok=True)
    write_sources(factory_src, FACTORIES)
    run(['javac', '-source', '8', '-target', '8', '-cp', classes, '-d', factory_classes, *sorted(factory_src.rglob('*.java'))])
    factory_jar = build / 'new-player.jar'
    jar(factory_classes, factory_jar)
    harness = build / 'harness/com/koreplay/plugins/open/PlayersHarness.java'
    harness.parent.mkdir(parents=True, exist_ok=True)
    harness.write_text(HARNESS)
    cp = str(classes) + ':' + str(JSON_JAR) + ':' + str(factory_jar)
    run(['javac', '-source', '8', '-target', '8', '-cp', cp, '-d', classes, harness])
    result = run(['java', '-Dplayers.test.dir=' + str(build / 'private'), '-cp', cp, 'com.koreplay.plugins.open.PlayersHarness'])
    bridge_jar = build / 'players-bridge.jar'
    jar(classes, bridge_jar, 'com/koreplay/plugins/open/OpenPlayers*.class')
    dex_dir = ROOT / 'build/bridge'
    dex_dir.mkdir(parents=True, exist_ok=True)
    run([D8, '--min-api', '26', '--lib', ANDROID, '--output', dex_dir, bridge_jar])
    output = ROOT / 'build/host2-bridge'
    run(['baksmali', 'disassemble', dex_dir / 'classes.dex', '-o', output, '-j', '2'])
    return {'jvm': result, 'factoryJar': str(factory_jar), 'bridgeDex': str(dex_dir / 'classes.dex'), 'host2Smali': str(output)}


def prepare_original():
    inputs = {
        'core': (Path('/tmp/rev-kore-audio/input/core/classes.dex'), '205cf61cef6953ba8b9087176c55d8f5150a7762b6caab63df0aad2d66864d73',
                 ['com/github/tvbox/osc/util/PlayerHelper', 'com/github/tvbox/osc/bean/LivePlayerManager']),
        'ui': (Path('/tmp/rev-kore-audio/build/ui/classes.dex'), 'dc0d1267846ee2d16b8dd0ff5b89625284fe795ed90a45e36066980e4ea95825',
               ['com/github/tvbox/osc/mobile/ui/player/' + n for n in ['PlayerSession', 'PlayerSheetsKt', 'PlayerSettingsSheetKt', 'ModernPlayerSettingsKt']]
               + ['com/github/tvbox/osc/mobile/ui/settings/PlaybackSettingScreenKt']),
    }
    result = {}
    for part, (path, expected, classes) in inputs.items():
        import hashlib
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        assert actual == expected, (path, actual)
        run(['baksmali', 'disassemble', path, '--classes', ','.join('L' + n + ';' for n in classes),
             '-o', ROOT / 'original' / part, '-j', '2'])
        result[part] = {'path': str(path), 'sha256': actual}
    return result


def patch_check():
    spec = importlib.util.spec_from_file_location('patch_players', PROJECT / 'patch_players.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    before = ROOT / 'original'
    work = ROOT / 'patched'
    work.mkdir(exist_ok=True)
    for part in ['core', 'ui']:
        shutil.copytree(before / part, work / part, dirs_exist_ok=True)
    hashes = {str(p): module.sha(p.read_bytes()) for p in work.rglob('*.smali')}
    planned = module.patch_trees(work / 'core', work / 'ui', check=True)
    assert hashes == {str(p): module.sha(p.read_bytes()) for p in work.rglob('*.smali')}
    applied = module.patch_trees(work / 'core', work / 'ui')
    assert planned == applied
    try:
        module.patch_trees(work / 'core', work / 'ui')
        raise AssertionError('second application accepted')
    except ValueError:
        pass
    helper = (work / 'core/com/github/tvbox/osc/util/PlayerHelper.smali').read_text()
    original = (before / 'core/com/github/tvbox/osc/util/PlayerHelper.smali').read_text()
    for signature in ['updateCfg(Lxyz/doikki/videoplayer/player/VideoView;)V',
                      'updateCfg(Lxyz/doikki/videoplayer/player/VideoView;Lorg/json/JSONObject;I)V']:
        # Subtract only the explicit new dispatch block: every old instruction remains.
        patched = module.method(helper, signature)
        a = patched.index('    const/16 ')
        # The first const/16 in these original v11 methods is the new dispatch.
        b = patched.index('    :open_player_legacy\n', a) + len('    :open_player_legacy\n')
        assert patched[:a] + patched[b:] == module.method(original, signature)
    session = (work / 'ui/com/github/tvbox/osc/mobile/ui/player/PlayerSession.smali').read_text()
    playback = module.method(session, 'play(Lcom/github/tvbox/osc/mobile/data/PlayRequest;)V')
    assert ':catch_open_factory' in playback and '->setMessage(Ljava/lang/String;)V' in playback
    assert 'if-ge v8, v9, :open_factory_message' in playback and 'throw v4' in playback
    for bridge in ['MpvAudioHost;', 'MpvSubtitleHost;']:
        assert session.count(bridge) == (before / 'ui/com/github/tvbox/osc/mobile/ui/player/PlayerSession.smali').read_text().count(bridge)
    out = ROOT / 'build/patched'
    out.mkdir(parents=True, exist_ok=True)
    for part in ['core', 'ui']:
        run(['smali', 'assemble', work / part, '-o', out / (part + '.dex'), '-j', '1'])
    # An anchor drift anywhere must fail before any file is written.
    settings = work / 'ui/com/github/tvbox/osc/mobile/ui/settings/PlaybackSettingScreenKt.smali'
    saved = settings.read_text()
    shutil.copytree(before / 'core', work / 'core', dirs_exist_ok=True)
    shutil.copytree(before / 'ui', work / 'ui', dirs_exist_ok=True)
    settings.write_text(settings.read_text().replace('    :goto_2f\n', '    :anchor_drift\n'))
    hashes = {str(p): module.sha(p.read_bytes()) for p in work.rglob('*.smali')}
    try:
        module.patch_trees(work / 'core', work / 'ui')
        raise AssertionError('drift accepted')
    except ValueError:
        pass
    assert hashes == {str(p): module.sha(p.read_bytes()) for p in work.rglob('*.smali')}
    shutil.copytree(before / 'ui', work / 'ui', dirs_exist_ok=True)
    module.patch_trees(work / 'core', work / 'ui')
    return {'patches': applied, 'smaliAssembly': ['core', 'ui'], 'legacyFactoryBodiesUnchanged': True,
            'doubleApplyRejected': True, 'lateDriftNoWrites': True, 'patchedTree': str(work)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--java-only', action='store_true')
    args = parser.parse_args()
    inputs = prepare_original() if not args.java_only else {}
    report = java_check()
    report['inputs'] = inputs
    if not args.java_only:
        report.update(patch_check())
    path = Path(os.environ.get('KORE_PLAYERS_REPORT', PROJECT / 'reports/player-check.json'))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
