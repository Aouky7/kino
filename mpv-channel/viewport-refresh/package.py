#!/usr/bin/env python3
"""Seal only UI 1.0.25 against the delivered UI/MPV baselines."""
import argparse
import copy
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
sys.path[:0]=[str(HERE),str(PROJECT/'open-plugins'),str(PROJECT)]
from prepare import ARCHIVE,BASE,INPUTS,WORK,sha,verify_plugin
from verify import verify,resolved
from package_channel import member_table,packed_symbols,raw_json,unpacked_symbols,zip_members
from package_subtitles import dex_facts,preserved_declarations,seal
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.serialization import Encoding,pkcs12


def build(out):
    reports={name:json.loads((HERE/'reports'/name).read_text()) for name in ('inputs.json','patch.json','isolation.json','path-red.json','path-green.json','regression.json')}
    root=(ARCHIVE/'payload-root.key').read_bytes()
    signer=reports['inputs.json']['signerSha256']
    containers={};metadata={};members={}
    for label,(version,digest,dex_digest) in INPUTS.items():
        raw=(BASE/f'kore插件/{label}-arm64-v8a-own-{version}.koreplugin').read_bytes()
        assert sha(raw)==digest
        metadata[label],members[label]=verify_plugin(raw,root,signer)
        assert sha(members[label]['classes.dex'])==dex_digest
        containers[label]=raw
    candidate=(WORK/'build/ui/classes.dex').read_bytes()
    before=members['ui']['classes.dex']
    isolation=verify(before,candidate)
    assert isolation==reports['isolation.json'],'Isolation report drift'
    patch=reports['patch.json']
    source=HERE/'src/com/github/tvbox/osc/mobile/ui/player/CaptionViewport.java'
    assert patch['bridgeSourceSha256']==sha(source.read_bytes())
    assert patch['candidateDexSha256']==sha(candidate)
    red,green=reports['path-red.json'],reports['path-green.json']
    assert red['exitCode']!=0 and 'MPV_RAW_SWITCH_VIEWPORT_STALE' in red['output']
    assert red['uiDexSha256']==INPUTS['ui'][2]
    assert green['exitCode']==0 and 'VIEWPORT_PATH_PASS ' in green['output']
    assert green['uiDexSha256']==sha(candidate)
    for report in (red,green):
        assert report['harnessSha256']==sha((HERE/'path_check.py').read_bytes())
        assert report['viewFixtureSha256']==sha((HERE/'View.java.fixture').read_bytes())
    regression=reports['regression.json']
    assert all(row['exitCode']==0 for row in regression['commands'])
    assert {row['name'] for row in regression['commands']}=={'adapter','subtitles','audio','resume-timing','progress','viewport','measure'}
    mpv_source=PROJECT/'src/com/koreplay/player/mpv/MpvPlayer.java'
    assert sha(mpv_source.read_bytes())==regression['sourceSha256']==green['mpvSourceSha256']
    # Prove the Java adapter exercised by the JNI doubles is the issued MPV implementation.
    compiled=Path('/tmp/rev-kore-mpv-channel/adapter-worker/dex/classes.dex').read_bytes()
    assert resolved.methods(compiled)==resolved.methods(members['mpv']['classes.dex']),'Tested MPV differs from issued 1.0.9'
    meta=copy.deepcopy(metadata['ui']);meta['pluginVersion']='1.0.25'
    bf,af=dex_facts(before,'refresh/baseline'),dex_facts(candidate,'refresh/final')
    added=preserved_declarations('ui',bf['symbols'],af['symbols'])
    meta['compatibility']['exports']=packed_symbols(unpacked_symbols(metadata['ui']['compatibility']['exports'])|added)
    assert meta['compatibility']['imports']==metadata['ui']['compatibility']['imports'],'Plugin imports changed'
    actual_mpv=dex_facts(members['mpv']['classes.dex'],'refresh/mpv-issued')
    imported=unpacked_symbols(meta['compatibility']['imports']['mpv'])
    exported=unpacked_symbols(metadata['mpv']['compatibility']['exports'])
    assert imported<=actual_mpv['symbols'] and imported<=exported,'Unresolved MPV contract'
    updated=dict(members['ui'],**{'classes.dex':candidate})
    assert set(updated)==set(members['ui'])
    assert {name for name,data in updated.items() if data!=members['ui'][name]}=={'classes.dex'}
    plain=zip_members(updated);meta.update(contentSha256=sha(plain),files=member_table(updated))
    cipher,payload=seal(root,plain,'ui','arm64-v8a',meta['guardSha256']);meta['payload'].update(payload)
    from package_split import validate_metadata
    validate_metadata(meta)
    key,cert,_=pkcs12.load_key_and_certificates((ARCHIVE/'kore-own.keystore').read_bytes(),(ARCHIVE/'keystore-password.txt').read_bytes().strip())
    assert sha(cert.public_bytes(Encoding.DER))==signer
    raw_meta=raw_json(meta)
    sealed=zip_members({'plugin.json':raw_meta,'plugin.sig':key.sign(raw_meta,padding.PKCS1v15(),hashes.SHA256()),'payload.kpg':cipher})
    decoded,files=verify_plugin(sealed,root,signer)
    assert decoded==meta and files==updated
    out.mkdir(parents=True,exist_ok=True)
    target=out/'ui-arm64-v8a-own-1.0.25.koreplugin'
    assert not target.exists(),'Existing final output: '+str(target)
    target.write_bytes(sealed)
    assert sha(target.read_bytes())==sha(sealed)
    report={'plugin':'ui','version':'1.0.25','path':str(target.resolve()),'sha256':sha(sealed),'bytes':len(sealed),
            'dexSha256':sha(candidate),'baselineVersion':'1.0.24','baselineContainerSha256':INPUTS['ui'][1],
            'keepMpvVersion':'1.0.9','keepMpvContainerSha256':INPUTS['mpv'][1],
            'signerSha256':signer,'changedMembers':['classes.dex'],'nativeAndResourcesUnchanged':True,
            'hostApkChanged':False,'mpvPluginChanged':False,'packageNameChanged':False,'userDataChanged':False,
            'crossPluginContractVerified':True,'newPluginImports':False,'isolation':isolation,
            'testReportSha256':{name:sha((HERE/'reports'/name).read_bytes()) for name in reports},
            'deviceTestsExecuted':False,'status':'candidate-awaiting-user-original-mode-pixel-retest',
            'verification':'RSA/GCM/every payload member; resolved DEX isolation; actual UI-to-MPV path replay; issued MPV implementation matched to tested DEX'}
    text=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    (out/'build-record.json').write_text(text);(HERE/'reports/build-record.json').write_text(text)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=PROJECT.parent/'out/viewport-refresh')
    args=parser.parse_args();print(json.dumps(build(args.out),ensure_ascii=False,indent=2))
