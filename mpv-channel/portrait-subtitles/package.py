#!/usr/bin/env python3
"""Seal just the two changed subtitle plugins; keep host, native and resources byte-identical."""
import argparse
import copy
import json
import re
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
sys.path[:0]=[str(HERE),str(PROJECT/'open-plugins'),str(PROJECT)]
from package_split import ARCHIVE,verify_plugin,validate_metadata,sha
from package_channel import member_table,packed_symbols,raw_json,unpacked_symbols,zip_members
from package_subtitles import bump_version,dex_facts,preserved_declarations,seal,symbol_id
from verify import verify_ui,resolved
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import Encoding,pkcs12
BASE=Path('/sdcard/Download/DSH-Go/kore插件')
WORK=Path('/tmp/rev-kore-portrait-subtitles')
BASES={
 'ui':('1.0.23','f3f6e132f598a4d2fb1b2f1244ab31e6342adc246760d4f1b52658b0b85308d0','eeb6b80dabbdd5248f05e5fc7e8e36d93ea8a32e8fbf41ec3f4a9aaf974ce3d7'),
 'mpv':('1.0.8','67b614c4962fd93d02a5a00cfa003780a60fd3894a294ad5c24bf669f49a7164','c91c8535b3fe7a0060bf4e64cdf7195f5112de397c1185d2fafe214223369660'),
}


def check_mpv_methods(old,raw_new):
    # javac private access bridges and one D8 lambda get new numbers, not new behavior.
    aliases={}
    for sig,body in old.items():
        owner,name=sig.split('->',1)
        if not name.startswith('access$'):continue
        descriptor=name[name.index('('):]
        matches=[key for key,value in raw_new.items() if key.startswith(owner+'->access$')
                 and key.endswith(descriptor) and value==body]
        assert len(matches)==1,'Compiler access bridge changed or ambiguous: '+sig
        if matches[0]!=sig:aliases[matches[0]]=sig
    p='Lcom/koreplay/player/mpv/MpvPlayer'
    # Fixed compiler output: the previous track-selection Runnable moved 24 -> 25.
    class_aliases={p+'$25;':p+'$24;',p+'$24;':p+'$ViewportLambda;'}
    replacements={key.split('(',1)[0]+'(':value.split('(',1)[0]+'(' for key,value in aliases.items()}
    replacements.update(class_aliases)
    pattern=re.compile('|'.join(re.escape(s) for s in sorted(replacements,key=len,reverse=True)))
    normalize=lambda value:pattern.sub(lambda match:replacements[match.group()],value)
    new={}
    for sig,body in raw_new.items():
        key=normalize(sig)
        assert key not in new,'Compiler normalization collision: '+key
        new[key]=None if body is None else (*body[:3],[(op,normalize(args)) for op,args in body[3]])
    assert old.keys()<=new.keys(),'Existing MPV method removed or changed beyond compiler aliases'
    changed=sorted(s for s in old if old[s]!=new[s])
    allowed={
      p+';':{'<init>','resetSubtitles'},
      p+'$Session;':{'<init>','applySubtitleStyle'},
    }
    for sig in changed:
        owner,name=sig.split('->',1)
        short=name.split('(',1)[0]
        optional_reply=(owner==p+'$Session;' and short.startswith('lambda$subtitleSet$'))
        assert short in allowed.get(owner,set()) or optional_reply,'Unrelated MPV implementation changed: '+sig
    added=sorted(new.keys()-old.keys())
    assert p+';->setSubtitleViewport(FFFF)V' in added,'Viewport API absent'
    assert all(s.startswith((p+';->',p+'$Session;->',p+'$ViewportLambda;->')) for s in added),'Unexpected MPV helper class'
    return {'baselineMethods':len(old),'unchangedMethods':len(old)-len(changed),'changedMethods':changed,
            'addedMethods':sorted(raw_new.keys()-old.keys()),'compilerAccessAliases':aliases,
            'compilerClassAliases':class_aliases,'existingMethodsPreservedAfterCompilerNormalization':True,
            'nativeJniAndPlaybackMethodsUnchangedAfterCompilerNormalization':True}


def verify_mpv(before,after):
    classes={c.get_name():c for c in resolved.DEX(after).get_classes()}
    for suffix in ('$24;','$25;'):
        assert classes['Lcom/koreplay/player/mpv/MpvPlayer'+suffix].get_access_flags()&0x1000,'Not a synthetic compiler class'
    return check_mpv_methods(resolved.methods(before),resolved.methods(after))


def build(dexes,out):
    root=(ARCHIVE/'payload-root.key').read_bytes()
    signer=json.loads((ARCHIVE/'signer-public.json').read_text())['certificate_sha256']
    original,meta,before,after,added,isolation={},{},{},{},{},{}
    for label,(version,digest,dex_digest) in BASES.items():
        path=BASE/f'{label}-arm64-v8a-own-{version}.koreplugin'
        raw=path.read_bytes();assert sha(raw)==digest,'Accepted container changed: '+label
        meta[label],original[label]=verify_plugin(raw,root,signer)
        assert meta[label]['pluginId']==label and meta[label]['pluginVersion']==version
        if dex_digest:assert sha(original[label]['classes.dex'])==dex_digest
        before[label]=dex_facts(original[label]['classes.dex'],label+'/viewport-baseline')
        after[label]=dex_facts(dexes[label],label+'/viewport-candidate')
        added[label]=preserved_declarations(label,before[label]['symbols'],after[label]['symbols'])
        isolation[label]=(verify_ui if label=='ui' else verify_mpv)(original[label]['classes.dex'],dexes[label])
    test=json.loads((HERE/'reports/measure-green.json').read_text())
    assert test['exitCode']==0 and 'MEASURE_LOOP_PASS' in test['output']
    bridge=HERE/'src/com/github/tvbox/osc/mobile/ui/player/CaptionViewport.java'
    assert test['bridgeSourceSha256']==sha(bridge.read_bytes()),'Tested bridge source drift'
    assert test['harnessSha256']==sha((HERE/'measure_check.py').read_bytes()),'Test harness drift'
    build_record=json.loads((HERE/'reports/ui-patch.json').read_text())
    assert build_record['dexSha256']==sha(dexes['ui']),'Assembled UI DEX drift'
    assert build_record['bridgeSourceSha256']==test['bridgeSourceSha256'],'Compiled bridge drift'
    measured=WORK/'build/ui-smali/com/github/tvbox/osc/mobile/ui/player/MobileSubtitleView.smali'
    assert test['methodSourceSha256']==sha(measured.read_bytes()),'Measured method source drift'
    tested=json.loads(Path('/tmp/rev-kore-mpv-channel/adapter-worker/adapter-check.json').read_text())
    for name,digest in tested['sources'].items():assert sha((PROJECT/name).read_bytes())==digest,'Tested MPV source drift: '+name
    assert sha(Path(tested['dex']).read_bytes())==sha(dexes['mpv']),'Compiled MPV DEX drift'
    source_digest=tested['sources']['src/com/koreplay/player/mpv/MpvPlayer.java']
    viewport=json.loads((HERE/'reports/mpv-viewport-check.json').read_text())
    assert viewport['sourceSha256']==source_digest and viewport['realSourceCompiled']
    assert viewport['result'].startswith('MPV_VIEWPORT_CHECK_PASS ') and all(c['exitCode']==0 for c in viewport['commands'])
    regression=json.loads((HERE/'reports/regression.json').read_text())
    assert regression['sourceSha256']==source_digest
    assert {c['name'] for c in regression['commands']}=={'adapter','subtitles','audio','resume-timing','progress'}
    assert all(c['exitCode']==0 for c in regression['commands']),'MPV regression failed'
    isolation_test=json.loads((HERE/'reports/mpv-isolation.json').read_text())
    assert isolation_test['candidateDexSha256']==sha(dexes['mpv'])
    assert isolation_test['harnessSha256']==sha((HERE/'package_check.py').read_bytes())
    assert len(isolation_test['mutationChecksRejected'])==3
    test_reports={name:sha((HERE/'reports'/name).read_bytes()) for name in ('measure-green.json','mpv-viewport-check.json','regression.json','mpv-isolation.json')}
    metadata=copy.deepcopy(meta)
    for label in ('ui','mpv'):
        metadata[label]['pluginVersion']=bump_version(meta[label]['pluginVersion'])
        current_exports=unpacked_symbols(meta[label]['compatibility']['exports'])
        if label=='mpv':current_exports &= after[label]['symbols']
        metadata[label]['compatibility']['exports']=packed_symbols(current_exports|added[label])
        if label=='mpv':assert unpacked_symbols(metadata[label]['compatibility']['exports'])<=after[label]['symbols'],'Stale MPV export declaration'
    api='M|Lcom/koreplay/player/mpv/MpvPlayer;->setSubtitleViewport(FFFF)V'
    declaration={s for s in after['mpv']['symbols'] if symbol_id(s)==api}
    assert len(declaration)==1
    old_imports=unpacked_symbols(meta['ui']['compatibility']['imports']['mpv'])
    metadata['ui']['compatibility']['imports']['mpv']=packed_symbols(old_imports|declaration)
    assert unpacked_symbols(metadata['ui']['compatibility']['imports']['mpv'])<=unpacked_symbols(metadata['mpv']['compatibility']['exports'])
    key,cert,_=pkcs12.load_key_and_certificates((ARCHIVE/'kore-own.keystore').read_bytes(),(ARCHIVE/'keystore-password.txt').read_bytes().strip())
    assert sha(cert.public_bytes(Encoding.DER))==signer
    out.mkdir(parents=True,exist_ok=True);records={};sealed={}
    for label in ('mpv','ui'):
        info=metadata[label];members=dict(original[label],**{'classes.dex':dexes[label]})
        plain=zip_members(members);info.update(contentSha256=sha(plain),files=member_table(members))
        cipher,payload=seal(root,plain,label,'arm64-v8a',info['guardSha256']);info['payload'].update(payload)
        validate_metadata(info);raw_meta=raw_json(info)
        plugin=zip_members({'plugin.json':raw_meta,'plugin.sig':key.sign(raw_meta,padding.PKCS1v15(),hashes.SHA256()),'payload.kpg':cipher})
        verified,decoded=verify_plugin(plugin,root,signer)
        assert verified==info and decoded==members
        assert {n for n in members if members[n]!=original[label][n]}=={'classes.dex'}
        assert info['compatibility']['resources']==meta[label]['compatibility']['resources']
        if label=='mpv':assert info['compatibility']['imports']==meta[label]['compatibility']['imports']
        target=out/f'{label}-arm64-v8a-own-{info["pluginVersion"]}.koreplugin'
        if target.exists():raise FileExistsError(target)
        sealed[target]=plugin
        records[label]={'path':str(target),'version':info['pluginVersion'],'sha256':sha(plugin),'bytes':len(plugin),
                        'dexSha256':sha(dexes[label]),'baselineVersion':meta[label]['pluginVersion'],
                        'baselineContainerSha256':BASES[label][1],'nativeAndResourcesUnchanged':True,
                        'changedMembers':['classes.dex'],'declarationsPreserved':True,**isolation[label]}
    for target,data in sealed.items():target.write_bytes(data)
    report={'plugins':records,'signerSha256':signer,'hostApkChanged':False,'userDataChanged':False,
            'installOrder':['mpv','ui'],'newCrossPluginReference':api,'crossPluginContractVerified':True,
            'deviceTestsExecuted':False,'status':'candidate-awaiting-user-original-size-subtitle-test',
            'testReportSha256':test_reports,
            'verification':'RSA, GCM, every member digest, resolved DEX isolation and ABI contracts'}
    (out/'build-record.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    (HERE/'reports/build-record.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ui-dex',type=Path,default=WORK/'build/ui/classes.dex')
    p.add_argument('--mpv-dex',type=Path,default=Path('/tmp/rev-kore-mpv-channel/adapter-worker/dex/classes.dex'))
    p.add_argument('--out',type=Path,default=PROJECT.parent/'out/portrait-subtitles')
    args=p.parse_args();print(json.dumps(build({'ui':args.ui_dex.read_bytes(),'mpv':args.mpv_dex.read_bytes()},args.out),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
