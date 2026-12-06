#!/usr/bin/env python3
"""Seal only the MPV DEX after targeted resolved-bytecode and compatibility checks."""
import argparse
import copy
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
sys.path[:0]=[str(PROJECT/'open-plugins'),str(PROJECT)]
from package_split import ARCHIVE,verify_plugin,validate_metadata,sha
from package_channel import member_table,packed_symbols,raw_json,unpacked_symbols,zip_members
from package_subtitles import bump_version,dex_facts,preserved_declarations,seal
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import Encoding,pkcs12

BASE=Path('/sdcard/Download/DSH-Go/kore插件/mpv-arm64-v8a-own-1.0.7.koreplugin')
BASE_SHA='ad1e67503efae711e07e0be5c0bb8241de93d69312932bb6b53ce74dca7b302f'
DEX_SHA='ce3b4c280d7bb5660a08fa685ad19b318fd3f9056b0726b9df7a014df7e449af'


def verify_methods(before,after):
    spec=importlib.util.spec_from_file_location('resolved_dex_methods',PROJECT/'native-panel/verify.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    old,new=mod.methods(before),mod.methods(after)
    if not old.keys()<=new.keys():raise ValueError('Existing method removed by resume fix')
    added=sorted(new.keys()-old.keys())
    if added!=['Lcom/koreplay/player/mpv/MpvPlayer$Session;->enqueue([Ljava/lang/String;)Z']:
        raise ValueError('Unexpected added method: '+repr(added))
    changes=[]
    for sig,body in old.items():
        if body==new[sig]:continue
        owner,name=sig.split('->',1);name=name.split('(',1)[0]
        permitted=(owner=='Lcom/koreplay/player/mpv/MpvPlayer;' and name.startswith('lambda$seekTo$')
                   or owner=='Lcom/koreplay/player/mpv/MpvPlayer$Session;' and
                   (name in ('<init>','applySeek','command','property','sampleMetadata') or name.startswith('lambda$onEvent$')))
        if not permitted:raise ValueError('Unrelated resolved method changed: '+sig)
        changes.append(sig)
    if len(changes)!=7:raise ValueError('Expected seven targeted resume methods, got '+repr(changes))
    return {'baselineMethods':len(old),'unchangedMethods':len(old)-len(changes),'changedMethods':changes,'addedMethods':added}


def build(dex,out,version):
    raw=BASE.read_bytes()
    if sha(raw)!=BASE_SHA:raise ValueError('MPV1.0.7 container changed')
    root=(ARCHIVE/'payload-root.key').read_bytes()
    signer=json.loads((ARCHIVE/'signer-public.json').read_text())['certificate_sha256']
    meta,members=verify_plugin(raw,root,signer)
    original=members['classes.dex']
    if sha(original)!=DEX_SHA:raise ValueError('MPV baseline DEX changed')
    candidate=dex.read_bytes()
    tested=json.loads((dex.parents[1]/'adapter-check.json').read_text())
    for name,digest in tested['sources'].items():
        if sha((PROJECT/name).read_bytes())!=digest:raise ValueError('Tested source drift: '+name)
    isolation=verify_methods(original,candidate)
    before,after=dex_facts(original,'mpv/resume-baseline'),dex_facts(candidate,'mpv/resume-candidate')
    added=preserved_declarations('mpv',before['symbols'],after['symbols'])
    # The change only adds internal session state; it imports no new API.
    if after['references']-before['references']-after['symbols']:
        from package_subtitles import symbol_id
        own={symbol_id(row) for row in after['symbols']}
        unexpected=after['references']-before['references']-own
        if unexpected:raise ValueError('Unexpected external reference: '+repr(unexpected))
    changed=copy.deepcopy(meta)
    changed['pluginVersion']=bump_version(meta['pluginVersion'],version)
    changed['compatibility']['exports']=packed_symbols(unpacked_symbols(meta['compatibility']['exports'])|added)
    output_members=dict(members,**{'classes.dex':candidate})
    plain=zip_members(output_members)
    changed.update(contentSha256=sha(plain),files=member_table(output_members))
    cipher,payload=seal(root,plain,'mpv','arm64-v8a',meta['guardSha256'])
    changed['payload'].update(payload)
    validate_metadata(changed)
    key,cert,_=pkcs12.load_key_and_certificates((ARCHIVE/'kore-own.keystore').read_bytes(),(ARCHIVE/'keystore-password.txt').read_bytes().strip())
    if sha(cert.public_bytes(Encoding.DER))!=signer:raise ValueError('Signing identity drift')
    raw_meta=raw_json(changed)
    signed=key.sign(raw_meta,padding.PKCS1v15(),hashes.SHA256())
    plugin=zip_members({'plugin.json':raw_meta,'plugin.sig':signed,'payload.kpg':cipher})
    checked,decoded=verify_plugin(plugin,root,signer)
    assert checked==changed and decoded==output_members
    assert {n for n in members if members[n]!=decoded[n]}=={'classes.dex'}
    assert changed['compatibility']['imports']==meta['compatibility']['imports']
    assert changed['compatibility']['resources']==meta['compatibility']['resources']
    out.mkdir(parents=True,exist_ok=True)
    dest=out/('mpv-arm64-v8a-own-'+changed['pluginVersion']+'.koreplugin')
    if dest.exists():raise FileExistsError(dest)
    dest.write_bytes(plugin)
    report={'baseline':str(BASE),'baselineVersion':'1.0.7','baselineSha256':BASE_SHA,
            'plugin':str(dest),'pluginVersion':changed['pluginVersion'],'sha256':sha(plugin),'bytes':len(plugin),
            'dexSha256':sha(candidate),'signerSha256':signer,'changedMembers':['classes.dex'],
            'nativeLibrariesUnchanged':True,'importsUnchanged':True,'resourcesUnchanged':True,
            'existingDeclarationsPreserved':True,'newDeclarations':sorted(added),**isolation,
            'hostApkChanged':False,'uiPluginChanged':False,'deviceTestExecuted':False,
            'status':'candidate-awaiting-user-playback-test',
            'verification':'RSA, GCM, every member digest, resolved instruction isolation and DEX declaration contract'}
    (out/'build-record.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--dex',type=Path,default=Path('/tmp/rev-kore-mpv-channel/adapter-worker/dex/classes.dex'))
    p.add_argument('--out',type=Path,default=PROJECT/'out/local-resume')
    p.add_argument('--version',default='1.0.8')
    args=p.parse_args()
    print(json.dumps(build(args.dex,args.out,args.version),ensure_ascii=False,indent=2))
