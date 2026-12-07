#!/usr/bin/env python3
"""Compare actual issued/candidate Installer DEX, real JCA signatures and file I/O.

Android and NativeIdentity are controlled boundaries. The authorized owner key is
loaded solely to sign synthetic fixtures in memory; no key material is exported.
"""
from __future__ import annotations
import argparse
import base64
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import warnings
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compatibility_check as compat
from compatibility_check import ROOT, HOST_SHA, METHODS, Runner, dependencies, require, sha, packed, slice_methods

REFERENCE_SHA = '0108c099252d322f5fc647c92b0bad1e3d9f840dbe3d3fb4754804b730c50d8d'
OWNER = 'com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller'
TARGETS = (OWNER, OWNER + '$Validated', OWNER + '$InstalledPlugin')
INSTALLER_DEPS = (
    OWNER + '$installedPlugins$$inlined$sortedBy$1',
    'com/github/tvbox/osc/mobile/plugins/$$ExternalSynthetic$kp$e2cd206275ff7c90c99c90ad3d3dea84',
    'com/github/tvbox/osc/mobile/plugins/$$ExternalSynthetic$kp$729212ffd217c2f72b6945b6732f13ee',
    'com/github/tvbox/osc/mobile/plugins/$$ExternalSynthetic$kp$70546b2f546533a4b722d1e90f420040',
    'com/github/tvbox/osc/mobile/plugins/$$ExternalSynthetic$kp$74f77e2b7a7f1b1829fdc70b050f7356',
    'com/github/tvbox/osc/mobile/plugins/$$ExternalSynthetic$kp$f7e65cb3504b8bc72f03d59914fc822e',
    'okio/$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf',
)
COMMON = tuple(dict.fromkeys(INSTALLER_DEPS + compat.DEPENDENCIES + compat.TARGETS))
STUBS = {
'android/content/pm/ApplicationInfo.java': '''package android.content.pm;
public final class ApplicationInfo { public String sourceDir; }''',
'android/content/Context.java': '''package android.content;
import java.io.File;
import android.content.pm.ApplicationInfo;
public final class Context {
 public final File root; public final String apk;
 public final ContentResolver resolver = new ContentResolver();
 public Context(File root,String apk) { this.root=root;this.apk=apk; }
 public File getNoBackupFilesDir() { return root; }
 public ApplicationInfo getApplicationInfo() { ApplicationInfo a=new ApplicationInfo();a.sourceDir=apk;return a; }
 public ContentResolver getContentResolver() { return resolver; }
 public String getPackageName() { return "com.koreplay.ownapp"; }
}''',
'android/content/ContentResolver.java': '''package android.content;
import java.io.*;import android.net.Uri;
public final class ContentResolver {
 public InputStream stream; public IOException error; public int calls;
 public InputStream openInputStream(Uri uri) throws IOException { calls++;if(error!=null)throw error;return stream; }
}''',
'android/net/Uri.java': '''package android.net;
public final class Uri { public static Uri parse(String text) { return new Uri(); } }''',
'android/os/Build.java': '''package android.os;
public final class Build {
 public static String[] SUPPORTED_64_BIT_ABIS={"arm64-v8a"};
 public static String[] SUPPORTED_32_BIT_ABIS={"armeabi-v7a"};
}''',
'android/os/Process.java': '''package android.os;
public final class Process { public static boolean bit64=true; public static boolean is64Bit(){return bit64;} }''',
'android/util/Base64.java': '''package android.util;
public final class Base64 { public static byte[] decode(String text,int flags) {return java.util.Base64.getMimeDecoder().decode(text);} }''',
'android/util/Log.java': '''package android.util;
public final class Log {
 public static boolean failInfo;
 public static int i(String tag,String message){if(failInfo)throw new IllegalStateException("fixture post-move failure");return 0;}
 public static int e(String tag,String message){return 0;}
 public static int e(String tag,String message,Throwable error){return 0;}
}''',
'com/github/tvbox/osc/mobile/security/NativeIdentity.java': '''package com.github.tvbox.osc.mobile.security;
import android.content.Context;import java.util.*;
public final class NativeIdentity {
 public static final NativeIdentity INSTANCE=new NativeIdentity();
 public static boolean verified=true,tokenEnabled,keyEnabled=true;
 public static final List<String> calls=new ArrayList<>();
 public boolean verify(Context context){calls.add("verify");return verified;}
 public byte[] pluginToken(Context context,String id,String abi,String digest){calls.add("token:"+id+":"+abi);return tokenEnabled?new byte[]{18,52}:null;}
 public byte[] pluginKey(Context context,String id,String abi,String digest,byte[] manifest,byte[] signature){calls.add("key:"+id+":"+abi);if(!keyEnabled)return null;byte[] key=new byte[32];for(int i=0;i<key.length;i++)key[i]=(byte)i;return key;}
}''',
}


def fixtures(settings, directory):
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.serialization import pkcs12, Encoding
    # This task explicitly permits these two known archive files for fixture signing.
    archive = settings['archive']
    key, certificate, _ = pkcs12.load_key_and_certificates(
        (archive / 'kore-own.keystore').read_bytes(),
        (archive / 'keystore-password.txt').read_bytes().strip())
    der = certificate.public_bytes(Encoding.DER)
    signer = hashlib.sha256(der).hexdigest()
    require(signer == settings['manifest']['signerSha256'], 'Fixture signer differs from pinned owner identity')
    with zipfile.ZipFile(settings['inputs']['host']) as apk:
        host = json.loads(apk.read('assets/koreplay/protection.json'))
    with zipfile.ZipFile(directory / 'host.apk', 'w') as output:
        output.writestr('assets/koreplay/protection.json', json.dumps(host, ensure_ascii=False))
    guard = next(row['sha256'] for row in host['files'] if row['path'] == 'lib/arm64-v8a/libmobile_guard.so')
    system = host['pluginSystem']
    payload = b'synthetic encrypted payload boundary\x00\x01'
    base = dict(schema=2, applicationId='com.koreplay.ownapp', variant='universal', pluginId='alpha',
                pluginVersion='1.0.0', kind='builtin', category='runtime', title='Fixture', description='Synthetic only',
                signingCertificate=base64.b64encode(der).decode(), signerSha256=signer, abis=['arm64-v8a'],
                guardSha256=guard,
                payload=dict(path='payload.kpg', size=len(payload), sha256=hashlib.sha256(payload).hexdigest(),
                             plainSha256='0'*64, iv=base64.b64encode(bytes(12)).decode()),
                files=[dict(path='classes.dex', size=3, sha256='a'*64)],
                compatibility=dict(hostApiMin=system['hostApi'],hostApiMax=system['hostApi'],pluginApi=1,
                                   keyId=system['keyId'], imports={}, exports=packed(''), resources=packed('')))
    cases = []
    def package(name, manifest=None, signature=None, content=payload, extra=(), omit=(), raw=None):
        manifest = copy.deepcopy(base) if manifest is None else manifest
        raw = json.dumps(manifest,ensure_ascii=False,separators=(',',':')).encode() if raw is None else raw
        sig = key.sign(raw,padding.PKCS1v15(),hashes.SHA256()) if signature is None else signature
        path = directory / (name + '.koreplugin')
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', UserWarning)
            with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as output:
                for member,data in [('plugin.json',raw),('plugin.sig',sig),('payload.kpg',content),*extra]:
                    if member not in omit: output.writestr(member,data)
        return path.name
    def add(name,op='validate',file=None,result=None,exception=None,message=None,**params):
        expected={'accepted':exception is None}
        if exception:
            expected['exception']=exception
            if message is not None:expected['message']=message
        elif result is not None:expected['result']=result
        cases.append(dict(name=name,op=op,file=file or 'valid.koreplugin',expected=expected,**params))
    valid_result=dict(id='alpha',version='1.0.0',key=list(range(32)),rawMatches=True,signatureMatches=True)
    package('valid')
    add('validate-real-jca',result=valid_result)
    package('with-directory',extra=[('ignored/',b'')]);add('validate-directory-entry-ignored',file='with-directory.koreplugin',result=valid_result)
    illegal='java.lang.IllegalArgumentException'
    for name,path,value,message in [
        ('schema','schema',3,'不支持的插件格式'),('application','applicationId','other','插件不适用于此软件'),
        ('variant','variant','other','插件与本体版本不匹配'),('id','pluginId','UPPER','插件编号无效'),
        ('version','pluginVersion','1.2','插件版本无效'),('kind','kind','other','不支持的插件类型'),
        ('title','title','x'*41,'插件说明过长'),('description','description','x'*201,'插件说明过长'),
        ('signer','signerSha256','0'*64,'插件签发者信息无效'),
        ('certificate','signingCertificate',base64.b64encode(b'not-owner-certificate').decode(),'插件不是官方发行版本'),
        ('abi','abis',['armeabi-v7a'],'请选择与设备匹配的插件版本'),
        ('multi-abi','abis',['arm64-v8a','armeabi-v7a'],'请选择与设备匹配的插件版本'),
        ('guard','guardSha256','0'*64,'alpha 插件与当前本体的原生库不匹配，请从同一发布页选择对应架构的插件'),
        ('payload-path','payload.path','other','插件载荷路径无效'),('payload-size','payload.size',len(payload)+1,'插件文件已损坏或被修改'),
        ('iv','payload.iv',base64.b64encode(bytes(11)).decode(),'插件加密信息无效'),
        ('empty-files','files',[],'插件没有可安装内容'),
        ('absolute-file','files.0.path','/classes.dex','插件文件清单无效'),
        ('traversal','files.0.path','dir/../classes.dex','插件文件清单无效'),
        ('file-size','files.0.size',-1,'插件文件摘要无效'),('file-hash','files.0.sha256','A'*64,'插件文件摘要无效'),
        ('plugin-api','compatibility.pluginApi',99,'此插件分类接口版本不受本体支持'),
    ]:
        value_manifest=copy.deepcopy(base);obj=value_manifest;parts=path.split('.')
        for part in parts[:-1]:obj=obj[int(part)] if isinstance(obj,list) else obj[part]
        obj[parts[-1]]=value
        filename=package('bad-'+name,value_manifest)
        add('validate-'+name,file=filename,exception=illegal,message=message)
    duplicate=copy.deepcopy(base);duplicate['files']*=2
    add('validate-duplicate-member',file=package('duplicate-member',duplicate),exception=illegal,message='插件文件清单无效')
    add('validate-invalid-signature',file=package('invalid-signature',signature=bytes(key.key_size//8)),exception=illegal,message='插件签名无效')
    add('validate-extra-entry',file=package('extra',extra=[('other',b'x')]),exception=illegal,message='插件包结构无效')
    add('validate-missing-entry',file=package('missing',omit=['payload.kpg']),exception=illegal,message='插件包结构无效')
    add('validate-duplicate-zip-entry',file=package('duplicate-zip',extra=[('plugin.json',b'{}')]),exception=illegal,message='插件包含有重复文件')
    add('validate-empty-manifest',file=package('empty-manifest',raw=b''),exception=illegal,message='插件清单过大')
    add('validate-over-manifest-limit',file=package('over-manifest',raw=b' '*(8388608+1)),exception=illegal,message='插件清单过大')
    add('validate-empty-signature',file=package('empty-signature',signature=b''),exception=illegal,message='插件签名大小无效')
    add('validate-over-signature',file=package('over-signature',signature=bytes(65537)),exception=illegal,message='插件签名大小无效')
    add('validate-empty-payload',file=package('empty-payload',content=b''),exception=illegal,message='插件载荷大小无效')
    add('validate-native-key-rejected',keyEnabled=False,exception=illegal,message='插件不是官方发行版本')
    add('validate-32bit-rejects-64bit',bit64=False,exception=illegal,message='请选择与设备匹配的插件版本')
    add('validate-token-miss-still-verifies',token='miss',result=valid_result)
    add('validate-token-hit-original-branch',token='hit',file='invalid-signature.koreplugin',result=valid_result)
    add('validate-token-mismatch-rejects',token='mismatch',file='invalid-signature.koreplugin',exception=illegal,message='插件签名无效')
    altered=bytes([payload[0]^1])+payload[1:]
    package('bad-payload-hash',content=altered)
    add('validate-defers-payload-hash-to-install',file='bad-payload-hash.koreplugin',result=valid_result)
    for name,expected_size,digest,data,message in [
        ('valid',3,hashlib.sha256(b'abc').hexdigest(),'abc',None),
        ('zero',0,hashlib.sha256(b'').hexdigest(),'',None),
        ('short',4,hashlib.sha256(b'abc').hexdigest(),'abc','插件文件校验失败，请重新下载后再安装'),
        ('long',2,hashlib.sha256(b'abc').hexdigest(),'abc','插件载荷长度异常，请重新下载'),
        ('hash',3,'0'*64,'abc','插件文件校验失败，请重新下载后再安装'),
    ]:
        add('payload-'+name,op='payload',size=expected_size,digest=digest,data=data,
            result=dict(streamClosed=False) if message is None else None,exception=illegal if message else None,message=message)
    add('payload-stream-failure',op='payload',size=3,digest='0'*64,data='abc',stream='throw',exception='java.io.IOException',message='fixture read failure')
    installed_result=dict(id='alpha',abi='arm64-v8a',version='1.0.0',extension=False,
                          title='Fixture',description='Synthetic only',file='alpha-arm64-v8a.koreplugin')
    add('install-new',op='install',scenario='new',result=installed_result)
    add('install-replacement',op='install',scenario='replace',result=installed_result)
    add('install-other-package-validation',op='install',scenario='peer',result=installed_result)
    add('install-invalid-peer-isolated',op='install',scenario='invalid-peer',result=installed_result)
    add('install-pair-rejection-preserves-target',op='install',scenario='pair-reject',file='pair-reject.koreplugin',exception=illegal,
        message='alpha 与 beta 插件接口不兼容，请更新受影响的插件')
    add('install-rejects-payload-digest',op='install',scenario='replace',file='bad-payload-hash.koreplugin',exception=illegal,
        message='插件文件校验失败，请重新下载后再安装')
    add('install-native-host-rejected',op='install',scenario='new',verified=False,exception='java.lang.IllegalStateException',message='本体发行签名校验失败')
    add('install-resolver-null',op='install',scenario='replace',stream='null',exception='java.lang.IllegalStateException',message='无法读取插件文件')
    add('install-read-failure',op='install',scenario='replace',stream='throw',exception='java.io.IOException',message='fixture read failure')
    add('install-open-failure',op='install',scenario='replace',stream='open-error',exception='java.io.IOException',message='fixture open failure')
    add('install-close-failure',op='install',scenario='replace',stream='close-error',exception='java.io.IOException',message='fixture close failure')
    add('install-post-move-failure-no-rollback',op='install',scenario='post-move',exception='java.lang.IllegalStateException',message='fixture post-move failure')
    add('install-move-failure-preserves-directory',op='install',scenario='move-failure',
        exception='java.nio.file.DirectoryNotEmptyException')
    add('install-exact-package-limit',op='install',scenario='new',stream='limit-exact',result=installed_result)
    add('install-over-package-limit',op='install',scenario='replace',stream='limit-plus-one',exception=illegal,message='插件文件过大')
    add('installed-filter-sort-and-identity',op='installed',result=[installed_result,
        dict(installed_result,id='beta',title='Beta',file='beta-arm64-v8a.koreplugin')])
    add('uninstall-filter-and-token-retained',op='uninstall',result=dict(empty=True,removed=True,
        remaining=['.alpha-arm64-v8a.token','alpha-directory.koreplugin','alphabeta-arm64-v8a.koreplugin'],invalidId='插件编号无效'))
    add('host-catalog-cache',op='cache',result=dict(sameIdentity=True,mutationVisible=True,
        sameStampStale=True,mtimeReload=True,pathReload=True))
    add('actual-model-contracts',op='models',result=dict(equalsAndHash=True,privateFile=True,getters=True,
        toString=True,validatedIdentity=True,shaAndHex=True,maxPackageSize=268435456))
    beta=copy.deepcopy(base);beta.update(pluginId='beta',title='Beta');package('beta',beta)
    consumer=copy.deepcopy(base);consumer['compatibility']['imports']={'beta':packed('provider.Missing\n')};package('pair-reject',consumer)
    for case in cases:
        if case['op']!='install':continue
        moved=case['expected']['accepted'] or case['scenario']=='post-move'
        old=case['scenario'] in ('replace','pair-reject') and not moved
        stream=case.get('stream','')
        host_ok=case.get('verified',True)
        case['expected']['fileState']=dict(incomingCount=0,targetPresent=moved or old,
            targetMatchesSource=moved and stream!='limit-exact',oldTargetPreserved=old,
            targetDirectory=case['scenario']=='move-failure',markerPreserved=case['scenario']=='move-failure',
            resolverCalls=int(host_ok),streamClosed=host_ok and stream not in ('null','open-error'))
        if stream.startswith('limit-'):
            case['expected']['fileState'].update(targetSize=268435456 if moved else len(b'old target fixture'),
                streamBytes=268435456+int(stream=='limit-plus-one'))
        calls=['verify']
        if moved or case['name'] in ('install-pair-rejection-preserves-target','install-rejects-payload-digest','install-move-failure-preserves-directory'):
            calls+=['token:alpha:arm64-v8a','key:alpha:arm64-v8a']
        if case['scenario'] in ('peer','pair-reject'):
            calls+=['token:beta:arm64-v8a','key:beta:arm64-v8a']
        case['expected']['nativeCalls']=calls
    public={'signerSha256':signer,'fixturesSignedWithArchivedOwnerIdentity':True,'privateKeyExported':False,
            'syntheticPayloadBytes':len(payload),'fixtureCount':len(list(directory.glob('*.koreplugin')))}
    return cases,public


def common_dependencies(runner,settings,work):
    destination=work/'common';destination.mkdir();tree=destination/'smali';tree.mkdir()
    found=set()
    with zipfile.ZipFile(settings['inputs']['host']) as apk:
        for member in ('classes.dex','classes2.dex'):
            dex=destination/member;dex.write_bytes(apk.read(member));selected=destination/(member+'-selected')
            runner.disassemble(dex,COMMON,selected,'deps-'+member.replace('.','-'))
            for source in selected.rglob('*.smali'):
                relative=source.relative_to(selected);name=relative.as_posix();require(name not in found,'Duplicate dependency class')
                found.add(name);text=source.read_text()
                if source.stem=='OpenPluginLoader':text=slice_methods(text,{'checkApi'})
                if source.stem=='OpenPlayers':text=slice_methods(text,{'validatePair','validateRegistration','access$000','access$100','access$200'})
                target=tree/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(text)
            dex.unlink()
    require(found=={x+'.smali' for x in COMMON},'Missing issued dependency class')
    require(not any((tree/(x+'.smali')).exists() for x in TARGETS),'Dependency set shadows Installer')
    return runner.convert(tree,destination,'deps'),len(found)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dex','candidate-dex','work','report'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--config',type=Path);args=parser.parse_args(argv)
    spec=importlib.util.spec_from_file_location('installer_settings',ROOT/'tools/build.py')
    build=importlib.util.module_from_spec(spec);spec.loader.exec_module(build);settings=build.load_settings(args.config)
    reference,candidate,work,report_path=(getattr(args,name).resolve() for name in ('reference_dex','candidate_dex','work','report'))
    require(reference.is_file() and candidate.is_file(),'Both DEX inputs must exist')
    require(sha(reference)==REFERENCE_SHA,'Reference is not issued Hotfix2 primary DEX')
    require(not work.exists() and not report_path.exists(),'Work/report must be new')
    require(report_path not in (reference,candidate),'Report overlaps input')
    require(ROOT not in work.parents or ROOT/'build' in work.parents,'In-tree intermediates belong in build/')
    checked=dependencies(settings)
    work.mkdir(parents=True);(work/'logs').mkdir();(work/'tmp').mkdir()
    runner=Runner(settings,work)
    report=dict(status='FAIL',referenceDexSha256=sha(reference),candidateDexSha256=sha(candidate),referenceApkSha256=HOST_SHA,
        inputsAndTools=checked,deviceTestsExecuted=False,boundaries=[
            'Three Installer targets execute each input primary DEX; no production Java is compiled. Their CodeSource is checked and dependency/harness shadowing is rejected.',
            'Common Compat/Loader/Players methods and synthetic helpers are fixed real issued bytecode, not candidate host2 dependencies.',
            'Manifest fixtures are signed in Python using the expressly authorized archived owner key. Key/password are never exported, printed, copied or included in reports/fixtures.',
            'Original certificate SHA pin, X.509 parsing, JCA RSA verification, ZIP enumeration, payload stream digest and filesystem operations execute unchanged target bytecode.',
            'Android Context/ContentResolver/Build/Process/Log and NativeIdentity JNI are controlled boundaries; host verification, token and payload-key results are programmable.',
            'Synthetic payload is not AES-GCM encrypted and member bytes are not decrypted or validated here; Bootstrap/native startup and member verification are outside this suite.',
            'Token hit/miss cases explicitly exercise the original cached-token branch; ordinary validation cases use real JCA verification.',
            'Install validates incoming then other installed packages, moves with REPLACE_EXISTING and cleans incoming on failures; this test does not assume atomic replacement or backup rollback.',
            'Package-size exact/+1 cases stream real 256 MiB input through original copy/count logic with a zero preamble and a signed ZIP tail; only the small tail is held in memory. Harness finally removes these case-local large files after observing state.',
            'Manifest +1 streams 8 MiB + 1 expanded bytes; a nonempty target directory exercises real Files.move failure and marker preservation, independently of the post-move Log boundary failure.',
            'org.json is the existing JSR-353 boundary adapter; JVM file/provider messages have temporary paths normalized. No Android/device/concurrency execution is claimed.',
        ])
    try:
        asm=settings['dex2jarLibraries']/'asm-9.5.jar';frames=work/'frame-classes';frames.mkdir()
        runner.run([runner.tools['javac'],'--release','8','-cp',asm,'-d',frames,HERE/'jvm/FrameFix.java'],'javac-frame-fix')
        runner.frame_cp=os.pathsep.join(map(str,(frames,asm)))
        kotlin=work/'kotlin-public.jar'
        runner.run([runner.tools['java'],'-cp',runner.frame_cp,'FrameFix',settings['libraries']['kotlin'],kotlin,'public'],'kotlin-visibility')
        common,count=common_dependencies(runner,settings,work)
        actual,method_counts={},{}
        for label,dex in (('reference',reference),('candidate',candidate)):
            destination=work/label;destination.mkdir();tree=destination/'smali'
            runner.disassemble(dex,TARGETS,tree,label+'-select')
            files=sorted(tree.rglob('*.smali'))
            require({p.relative_to(tree).as_posix() for p in files}=={x+'.smali' for x in TARGETS},label+' lacks three target classes')
            method_counts[label]={p.relative_to(tree).as_posix():len(METHODS.findall(p.read_text())) for p in files}
            actual[label]=runner.convert(tree,destination,label)
        source_root=work/'boundary-src'
        for name,text in STUBS.items():
            path=source_root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text+'\n')
        classes=work/'harness-classes';classes.mkdir()
        cp=os.pathsep.join(map(str,(settings['libraries']['json'],kotlin,common)))
        runner.run([runner.tools['javac'],'--release','8','-encoding','UTF-8','-cp',str(actual['reference'])+os.pathsep+cp,
            '-d',classes,*sorted(source_root.rglob('*.java')),*sorted((HERE/'jvm/org/json').glob('*.java')),HERE/'jvm/InstallerHarness.java'],'javac-harness')
        require(not any((classes/(x+'.class')).exists() for x in TARGETS),'Harness shadows Installer')
        fixture_dir=work/'fixtures';fixture_dir.mkdir();cases,signing=fixtures(settings,fixture_dir)
        path=fixture_dir/'cases.json';path.write_text(json.dumps([{k:v for k,v in c.items() if k!='expected'} for c in cases],ensure_ascii=False)+'\n')
        observations,origins={},{}
        for label in ('reference','candidate'):
            run_root=work/(label+'-files');run_root.mkdir();output=work/(label+'-results.json')
            runner.run([runner.tools['java'],'-ea','-Xmx384m','-cp',os.pathsep.join(map(str,(classes,actual[label])))+os.pathsep+cp,
                'InstallerHarness',fixture_dir,run_root,output,actual[label]],label+'-jvm')
            result=json.loads(output.read_text());require(result['targetOriginsVerified'],'Target origin check failed')
            observations[label]=result['cases'];origins[label]=result['origins']
        failures,assertions=compat.compare(cases,observations['reference'],observations['candidate'])
        report.update(status='FAIL' if failures else 'PASS',caseCount=len(cases),assertionCount=assertions,
            differentialMatch=observations['reference']==observations['candidate'],
            referenceExpectationsMatch=not any(x['kind']=='reference-expectation' for x in failures),
            targetOriginsVerified=True,targetClassOrigins=origins,targetMethodCounts=method_counts,
            dependencyClassCount=count,fixtureSigning=signing,failures=failures,
            cases=[dict(row,candidate=observations['candidate'][i]) for i,row in enumerate(observations['reference'])])
        require(not failures,'Installer regression: '+str(len(failures))+' failed comparisons')
    except Exception as error:
        report['error']=str(error);raise
    finally:
        report['commands']=runner.commands;report_path.parent.mkdir(parents=True,exist_ok=True)
        report_path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],caseCount=report['caseCount'],assertionCount=report['assertionCount'],report=str(report_path))))
    return 0

if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,RuntimeError,OSError) as error:
        print('INSTALLER_CHECK_FAILED: '+str(error),file=sys.stderr);raise SystemExit(1)
