#!/usr/bin/env python3
"""Run real patched compatibility/installer bytecode plus production discovery on the JVM.

Android Context/identity and JSON APIs are test-boundary shims; Java RSA signatures,
actual installer/compatibility DEX, symbol decompression and production bridge run.
GCM and member-byte verification remain in unchanged Bootstrap and are not simulated
as a passing device test here.
"""
import base64
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import zipfile
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import pkcs12

HERE = Path(__file__).resolve().parents[1]
WORK = Path('/tmp/rev-kore-open-loader/contract')
HOST1 = Path('/tmp/kore-host1-smali/out')
HOST2 = Path('/tmp/rev-kore-audio/smali/host2')
APK = HERE.parent / 'out/audio-candidate/Kore-Own-MPV-Audio-arm64-20261205-084805-365324.apk'
SHA = '3da37746040b8f96224b737cd4867affde06c36a7655b48f2ffd5919c205cec8'
TOOLS = Path('/root/tools/dex-tools-v2.4')
KOTLIN = Path('/root/.gradle/caches/modules-2/files-2.1/org.jetbrains.kotlin/kotlin-stdlib/2.2.10/30de6faa127a4a012db8e71bf1b9c0a99b1402b2/kotlin-stdlib-2.2.10.jar')
JSR = TOOLS / 'lib/javax.json-1.0.4.jar'


def run(cmd):
    proc = subprocess.run([str(x) for x in cmd], capture_output=True, text=True)
    output = proc.stdout + proc.stderr
    if proc.returncode or 'There is already a label' in output or re.search(r'\[\d+,\d+\]', output):
        raise RuntimeError(' '.join(map(str, cmd)) + '\n' + output)
    return output


def put(name, content, root=None):
    target = (root or WORK / 'src') / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)
    return target


JSON = r'''package org.json;
import java.io.StringReader;import java.util.*;import javax.json.*;
public class JSONObject {
 public static final Object NULL=new Object();final Map<String,Object> m=new LinkedHashMap<>();
 public JSONObject(){}public JSONObject(String s)throws JSONException{try{javax.json.JsonObject o=javax.json.Json.createReader(new StringReader(s)).readObject();for(String k:o.keySet())m.put(k,convert(o.get(k)));}catch(Exception e){throw new JSONException(e.toString());}}
 static Object convert(JsonValue v){switch(v.getValueType()){case OBJECT:JSONObject o=new JSONObject();for(Map.Entry<String,JsonValue> e:((JsonObject)v).entrySet())o.m.put(e.getKey(),convert(e.getValue()));return o;case ARRAY:JSONArray a=new JSONArray();for(JsonValue e:(JsonArray)v)a.a.add(convert(e));return a;case STRING:return ((JsonString)v).getString();case NUMBER:JsonNumber n=(JsonNumber)v;if(n.isIntegral()){long l=n.longValue();if(l>=Integer.MIN_VALUE&&l<=Integer.MAX_VALUE)return Integer.valueOf((int)l);return Long.valueOf(l);}return Double.valueOf(n.doubleValue());case TRUE:return Boolean.TRUE;case FALSE:return Boolean.FALSE;default:return NULL;}}
 public JSONObject put(String k,Object v)throws JSONException{m.put(k,v);return this;}public Object opt(String k){return m.get(k);}public boolean has(String k){return m.containsKey(k);}public Iterator<String> keys(){return m.keySet().iterator();}public Object get(String k)throws JSONException{if(!m.containsKey(k))throw new JSONException(k);return m.get(k);}
 public String getString(String k)throws JSONException{Object v=get(k);if(v==NULL)throw new JSONException(k);return String.valueOf(v);}public String optString(String k){return optString(k,"");}public String optString(String k,String d){Object v=m.get(k);return v==null||v==NULL?d:String.valueOf(v);}
 public JSONObject getJSONObject(String k)throws JSONException{Object v=get(k);if(!(v instanceof JSONObject))throw new JSONException(k);return (JSONObject)v;}public JSONObject optJSONObject(String k){Object v=opt(k);return v instanceof JSONObject?(JSONObject)v:null;}public JSONArray getJSONArray(String k)throws JSONException{Object v=get(k);if(!(v instanceof JSONArray))throw new JSONException(k);return (JSONArray)v;}public JSONArray optJSONArray(String k){Object v=opt(k);return v instanceof JSONArray?(JSONArray)v:null;}
 public int getInt(String k)throws JSONException{return (int)getLong(k);}public long getLong(String k)throws JSONException{Object v=get(k);try{return v instanceof Number?((Number)v).longValue():Long.parseLong((String)v);}catch(Exception e){throw new JSONException(k);}}public int optInt(String k,int d){try{return getInt(k);}catch(Exception e){return d;}}public Object remove(String k){return m.remove(k);}
}'''
STUBS = {
 'org/json/JSONObject.java': JSON,
 'org/json/JSONArray.java': '''package org.json;import java.util.*;public class JSONArray{final List<Object>a=new ArrayList<>();public JSONArray(){}public int length(){return a.size();}public JSONArray put(Object v){a.add(v);return this;}public Object get(int i)throws JSONException{try{return a.get(i);}catch(Exception e){throw new JSONException("index");}}public String getString(int i)throws JSONException{return String.valueOf(get(i));}public JSONObject getJSONObject(int i)throws JSONException{Object v=get(i);if(!(v instanceof JSONObject))throw new JSONException("object");return (JSONObject)v;}}''',
 'org/json/JSONException.java': 'package org.json;public class JSONException extends Exception{public JSONException(String s){super(s);}}',
 'android/content/Context.java': '''package android.content;import java.io.File;import android.content.pm.ApplicationInfo;public class Context{public final File root;public final String apk;public Context(File r,String a){root=r;apk=a;}public File getNoBackupFilesDir(){return root;}public ApplicationInfo getApplicationInfo(){ApplicationInfo a=new ApplicationInfo();a.sourceDir=apk;return a;}public String getPackageName(){return "com.koreplay.ownapp";}}''',
 'android/content/pm/ApplicationInfo.java': 'package android.content.pm;public class ApplicationInfo{public String sourceDir;}',
 'android/os/Process.java':'package android.os;public class Process{public static boolean is64Bit(){return true;}}',
 'android/os/Build.java':'package android.os;public class Build{public static final String[] SUPPORTED_64_BIT_ABIS={"arm64-v8a"};public static final String[] SUPPORTED_32_BIT_ABIS={"armeabi-v7a"};}',
 'android/util/Base64.java':'package android.util;public class Base64{public static byte[] decode(String s,int flags){return java.util.Base64.getMimeDecoder().decode(s);}}',
 'android/util/Log.java':'package android.util;public class Log{public static int e(String a,String b){return 0;}public static int e(String a,String b,Throwable t){return 0;}}',
 'com/github/tvbox/osc/mobile/security/NativeIdentity.java':'''package com.github.tvbox.osc.mobile.security;import android.content.Context;public class NativeIdentity{public static final NativeIdentity INSTANCE=new NativeIdentity();public boolean verify(Context c){return true;}public byte[] pluginToken(Context c,String i,String a,String d){return null;}public byte[] pluginKey(Context c,String i,String a,String d,byte[]m,byte[]s){return new byte[32];}}''',
 'com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.java':'package com.github.tvbox.osc.mobile.bootstrap;public class CapabilityBootstrap{public static boolean hasCapability(String id){return true;}}',
 'com/github/tvbox/osc/base/App.java':'package com.github.tvbox.osc.base;public class App{public static android.content.Context getInstance(){throw new UnsupportedOperationException();}}',
 'xyz/doikki/videoplayer/player/PlayerFactory.java':'package xyz.doikki.videoplayer.player;public class PlayerFactory{}',
}
JAVA = r'''package com.koreplay.plugins.open;
import android.content.Context;import java.io.*;import java.nio.file.*;import java.util.*;import org.json.*;
import com.github.tvbox.osc.mobile.plugins.PluginPackageInstaller;
import com.github.tvbox.osc.mobile.plugins.manager.PluginCompatibility;
public class LoaderContractCheck{
 static int n;static File f;static String host;static void check(boolean b,String s){n++;if(!b)throw new AssertionError(s);}
 static JSONObject load(String s)throws Exception{return new JSONObject(new String(Files.readAllBytes(new File(f,s).toPath()),"UTF-8"));}
 static void bad(String s)throws Exception{boolean rejected=false;try{PluginPackageInstaller.validate(new Context(f,host),new File(f,s+".koreplugin"));}catch(Exception e){rejected=true;}check(rejected,"reject "+s);}
 static Map<String,JSONObject> scan(String dir,Map<String,String> fail)throws Exception{Map<String,JSONObject> m=new LinkedHashMap<>();OpenPluginLoader.scan(new Context(new File(f,dir),host),"arm64-v8a",m,new HashMap<>(),new HashMap<>(),new HashMap<>(),new HashMap<>(),new HashSet<>(),fail);return m;}
 public static void main(String[]args)throws Exception{f=new File(args[0]);host=new File(f,"host.apk").toString();Context c=new Context(f,host);
  for(String s:new String[]{"valid-new-runtime","valid-new-ui","valid-old-extension","valid-builtin-old","valid-independent-version"}){check(PluginPackageInstaller.validate(c,new File(f,s+".koreplugin"))!=null,"accept "+s);}
  for(String s:new String[]{"bad-signature","bad-abi","bad-schema","bad-host-range","bad-keyid","bad-host-symbol","bad-provider-symbol","bad-api","bad-category","bad-no-category","bad-order","bad-requires","bad-member-path","bad-guard","bad-payload-size"})bad(s);
  Map<String,String> errors=new LinkedHashMap<>();Map<String,JSONObject> m=scan("empty",errors);check(m.isEmpty()&&errors.isEmpty(),"empty clean startup");
  m=scan("mixed",errors);check(m.size()==1&&m.containsKey("freshruntime")&&errors.containsKey("broken"),"bad optional isolated, unknown builtin discovered");
  errors.clear();m=scan("same-native",errors);check(m.size()==2&&errors.isEmpty(),"identical native files shared");
  errors.clear();m=scan("bad-native",errors);check(m.isEmpty()&&errors.size()==2,"different native content isolates both providers");
  errors.clear();m=scan("bad-name",errors);check(m.isEmpty()&&errors.containsKey("mismatch"),"filename identity bound");
  m=new LinkedHashMap<>();m.put("ui",load("ui.json"));m.put("media3",load("media3.json"));errors.clear();OpenPluginLoader.prune(m,errors);check(m.size()==2&&errors.isEmpty(),"UI plus EXO without MPV, optional imports not required");
  m.put("first",load("requires-first.json"));m.put("second",load("requires-second.json"));OpenPluginLoader.prune(m,errors);check(!m.containsKey("first")&&!m.containsKey("second")&&m.containsKey("ui"),"requires removal cascades across all categories");
  JSONObject ui=load("ui.json"),mpv=load("mpv.json");PluginCompatibility.checkPair(ui,mpv);check(true,"actual existing provider pair valid");
  JSONObject bad=load("pair-bad.json");boolean rejected=false;try{PluginCompatibility.checkPair(ui,bad);}catch(Exception e){rejected=true;}check(rejected,"installed provider ABI still checked");
  check(OpenPluginLoader.installedManifests(new Context(new File(f,"mixed"),host)).size()==1,"shared metadata entry authenticates");
  System.out.println("LOADER_CONTRACT_PASS checks="+n);
 }
}'''


def fixture_data():
    f = WORK / 'fixtures'
    f.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(APK) as z:
        host = json.loads(z.read('assets/koreplay/protection.json'))
        metas = {}
        payloads = {}
        for name in ['java', 'ui', 'mpv', 'media3', 'zhuiju']:
            with zipfile.ZipFile(io.BytesIO(z.read(f'assets/kore-own/plugins/{name}-arm64-v8a.koreplugin'))) as k:
                metas[name] = json.loads(k.read('plugin.json'))
                payloads[name] = k.read('payload.kpg')
    host['pluginSystem']['categoryApis'] = {k: 1 for k in ['ui', 'runtime', 'player', 'extension']}
    with zipfile.ZipFile(f / 'host.apk', 'w') as z:
        z.writestr('assets/koreplay/protection.json', json.dumps(host))
    archive = Path('/root/archive/kore-own-stage1')
    key, _, _ = pkcs12.load_key_and_certificates((archive / 'kore-own.keystore').read_bytes(), (archive / 'keystore-password.txt').read_bytes().strip())
    new = copy.deepcopy(metas['java']);new.update(pluginId='freshruntime',category='runtime',displayOrder=50)
    def package(name, meta, payload=None, badsig=False):
        payload = payloads['java'] if payload is None else payload
        raw = json.dumps(meta, ensure_ascii=False, separators=(',', ':')).encode()
        sig = key.sign(raw, padding.PKCS1v15(), hashes.SHA256())
        if badsig: sig = bytes([sig[0] ^ 1]) + sig[1:]
        p = f / (name + '.koreplugin');p.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(p, 'w') as z:
            z.writestr('plugin.json', raw);z.writestr('plugin.sig', sig);z.writestr('payload.kpg', payload)
        return p
    package('valid-new-runtime', new)
    n = copy.deepcopy(new);n['category'] = 'ui';package('valid-new-ui', n)
    n = copy.deepcopy(metas['zhuiju']);n['pluginId'] = 'oldextension';package('valid-old-extension', n, payloads['zhuiju'])
    package('valid-builtin-old', metas['java'])
    n = copy.deepcopy(new);n['builtWithHostVersion'] = 99999999;package('valid-independent-version', n)
    package('bad-signature', new, badsig=True)
    mutations = {
        'bad-abi': lambda m: m.update(abis=['armeabi-v7a']),
        'bad-schema': lambda m: m.update(schema=1),
        'bad-host-range': lambda m: m['compatibility'].update(hostApiMin=10,hostApiMax=20),
        'bad-keyid': lambda m: m['compatibility'].update(keyId='0'*64),
        'bad-host-symbol': lambda m: m['compatibility']['imports'].update(host=packed('C|Lmissing/Host;|1|Ljava/lang/Object;|')),
        'bad-provider-symbol': lambda m: m['compatibility'].update(exports=packed('')),
        'bad-api': lambda m: m['compatibility'].update(pluginApi=999),
        'bad-category': lambda m: m.update(category='unrecognized'),
        'bad-no-category': lambda m: m.pop('category'),
        'bad-order': lambda m: m.update(displayOrder='1'),
        'bad-requires': lambda m: m.update(requires='node'),
        'bad-member-path': lambda m: m['files'][0].update(path='../classes.dex'),
        'bad-guard': lambda m: m.update(guardSha256='0'*64),
        'bad-payload-size': lambda m: m['payload'].update(size=m['payload']['size']+1),
    }
    # Bind the provider-symbol negative to an existing host imports entry.
    for name, change in mutations.items():
        n = copy.deepcopy(new)
        if name == 'bad-provider-symbol': n['pluginId'] = 'java'
        change(n);package(name, n)
    (f/'empty/plugins').mkdir(parents=True, exist_ok=True)
    package('mixed/plugins/freshruntime-arm64-v8a', new)
    broken = f/'mixed/plugins/broken-arm64-v8a.koreplugin';broken.write_bytes(b'bad zip')
    package('bad-name/plugins/mismatch-arm64-v8a', new)
    for name in ['same-native','bad-native']:
        for i in range(2):
            n = copy.deepcopy(new);n['pluginId'] = 'native'+str(i)
            n['files'].append({'path':'lib/arm64-v8a/libshared.so','size':10,'sha256': ('b' if i and name=='bad-native' else 'a')*64})
            package(name+'/plugins/'+n['pluginId']+'-arm64-v8a', n)
    for name in ['ui', 'mpv', 'media3']:(f/(name+'.json')).write_text(json.dumps(metas[name]))
    (f/'requires-first.json').write_text(json.dumps({'requires':['missing'],'category':'runtime'}))
    (f/'requires-second.json').write_text(json.dumps({'requires':['first'],'category':'player'}))
    n=copy.deepcopy(metas['mpv']);n['compatibility']['exports']=packed('');(f/'pair-bad.json').write_text(json.dumps(n))
    return f


def packed(s):
    import gzip
    return base64.b64encode(gzip.compress(s.encode())).decode()


def actual_bytecode(loader):
    tree = WORK / 'smali'
    if tree.exists(): shutil.rmtree(tree)
    queue = []
    for root, base in [(HOST1, 'com/github/tvbox/osc/mobile/plugins'), (HOST2, 'com/github/tvbox/osc/mobile/plugins/manager')]:
        queue += list((root/base).glob('PluginPackageInstaller*.smali' if root==HOST1 else 'PluginCompatibility*.smali'))
    visited = set()
    while queue:
        p=queue.pop();root=HOST1 if str(p).startswith(str(HOST1)) else HOST2
        rel=p.relative_to(root)
        if rel in visited: continue
        visited.add(rel);text=p.read_text()
        if rel.as_posix()==loader.COMPAT:text=loader.patch_compatibility(text)
        put(rel.as_posix(),text,tree)
        for descriptor in re.findall(r'L([^;\s]+);',text):
            if '$$ExternalSynthetic$' not in descriptor and not descriptor.startswith(('com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller','com/github/tvbox/osc/mobile/plugins/manager/PluginCompatibility')):continue
            for source_root in [HOST1,HOST2]:
                candidate=source_root/(descriptor+'.smali')
                if candidate.exists():queue.append(candidate);break
    dex=WORK/'actual.dex'
    run(['smali','a','--api','28','--jobs','2',tree,'-o',dex]);assert dex.is_file()
    converted = WORK/'converted.jar'
    run(['bash',TOOLS/'d2j-dex2jar.sh','--force','-o',converted,dex])
    # dex2jar emits no frames/max stack for the protected DEX. Match an old class
    # format then recompute max stack with ASM; JVM verification stays enabled.
    with zipfile.ZipFile(converted) as source, zipfile.ZipFile(WORK/'actual.jar','w') as target:
        for name in source.namelist():
            data=source.read(name)
            if name.endswith('.class'):data=data[:6]+struct.pack('>H',49)+data[8:]
            target.writestr(name,data)
    tool = WORK/'FrameFix.java'
    tool.write_text('''import org.objectweb.asm.*;import java.util.jar.*;import java.io.*;
public class FrameFix{public static void main(String[]a)throws Exception{try(JarFile in=new JarFile(a[0]);JarOutputStream out=new JarOutputStream(new FileOutputStream(a[1]))){for(java.util.Enumeration<JarEntry> e=in.entries();e.hasMoreElements();){JarEntry n=e.nextElement();byte[]b;try(InputStream s=in.getInputStream(n);ByteArrayOutputStream x=new ByteArrayOutputStream()){byte[]z=new byte[8192];int r;while((r=s.read(z))>=0)x.write(z,0,r);b=x.toByteArray();}if(n.getName().endsWith(".class")){ClassWriter w=new ClassWriter(a.length>2?0:ClassWriter.COMPUTE_MAXS);ClassVisitor v=a.length>2?new ClassVisitor(Opcodes.ASM9,w){public void visit(int z,int access,String n,String s,String p,String[]i){super.visit(z,(access&~(Opcodes.ACC_PRIVATE|Opcodes.ACC_PROTECTED))|Opcodes.ACC_PUBLIC,n,s,p,i);}}:w;new ClassReader(b).accept(v,a.length>2?0:ClassReader.SKIP_FRAMES);b=w.toByteArray();}out.putNextEntry(new JarEntry(n.getName()));out.write(b);out.closeEntry();}}}}''')
    asm=TOOLS/'lib/asm-9.5.jar'
    run(['javac','--release','8','-cp',asm,'-d',WORK,tool])
    run(['java','-cp',str(WORK)+':'+str(asm),'FrameFix',WORK/'actual.jar',WORK/'fixed.jar'])
    # R8 exposes Kotlin multifile implementation classes in the actual DEX.
    run(['java','-cp',str(WORK)+':'+str(asm),'FrameFix',KOTLIN,WORK/'kotlin-public.jar','public'])
    return WORK/'fixed.jar',len(visited)


def main():
    assert hashlib.sha256(APK.read_bytes()).hexdigest()==SHA
    spec=importlib.util.spec_from_file_location('patch_loader',HERE/'patch_loader.py');loader=importlib.util.module_from_spec(spec);spec.loader.exec_module(loader)
    WORK.mkdir(parents=True,exist_ok=True)
    before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in [HOST1/loader.BOOT,HOST2/loader.COMPAT]}
    plan=loader.apply(HOST1,HOST2,WORK/'unused',True)
    assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in before.items())
    b=(HOST1/loader.BOOT).read_text();patched=loader.patch_bootstrap(b)
    try:loader.patch_bootstrap(patched);raise AssertionError('Repeat patch accepted')
    except ValueError:pass
    drift=b.replace('    .line 179\n','    .line 17999\n',1)
    try:loader.patch_bootstrap(drift);raise AssertionError('Drift accepted')
    except ValueError:pass
    actual,count=actual_bytecode(loader)
    for name,text in STUBS.items():put(name,text)
    put('com/koreplay/plugins/open/LoaderContractCheck.java',JAVA)
    classes=WORK/'classes';classes.mkdir(exist_ok=True)
    sources=list((WORK/'src').rglob('*.java'))+[HERE/'loader-src/com/koreplay/plugins/open/OpenPluginLoader.java',HERE/'player-src/com/koreplay/plugins/open/OpenPlayers.java']
    cp=':'.join(map(str,[actual,WORK/'kotlin-public.jar',JSR,loader.ANDROID]))
    run(['javac','--release','8','-encoding','UTF-8','-cp',cp,'-d',classes,*sources])
    fixtures=fixture_data()
    output=run(['java','-ea','-cp',str(classes)+':'+cp,'com.koreplay.plugins.open.LoaderContractCheck',fixtures])
    assert 'LOADER_CONTRACT_PASS' in output
    report={'baselineSha256':SHA,'actualDexClassesExecuted':count,'output':output.strip(),'preflight':plan,
            'boundaries':['Android Context/identity platform shim','JSR-353-backed org.json adapter',
                          'Real original Installer.validate and patched PluginCompatibility from DEX via dex2jar',
                          'Real RSA signatures use archive owner identity; no private data in report',
                          'GCM/member byte validation code preserved but not executed as Android startup'],
            'patchGuards':['dry run leaves originals unchanged','repeat rejected','drift rejected']}
    report_path=HERE/'reports/loader-contract.json';report_path.parent.mkdir(parents=True,exist_ok=True);report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
