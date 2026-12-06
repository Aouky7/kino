#!/usr/bin/env python3
"""Replace only CaptionViewport helper code in authenticated UI 1.0.24."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parent
sys.path.insert(0,str(HERE))
from prepare import WORK,P,INPUTS,sha
spec=importlib.util.spec_from_file_location('caption_patch',PROJECT/'portrait-subtitles/patch.py')
bridge=importlib.util.module_from_spec(spec);spec.loader.exec_module(bridge)


def main():
    assert sha((WORK/'ui.dex').read_bytes())==INPUTS['ui'][2]
    tree=WORK/'build/ui-smali'
    old=(WORK/'baseline/ui'/P/'CaptionViewport.smali').read_text()
    assert (tree/P/'PlayerSession.smali').read_bytes()==(WORK/'baseline/ui'/P/'PlayerSession.smali').read_bytes(),'PlayerSession unexpectedly edited'
    build=WORK/'build/bridge';stubsrc=build/'stub-src';stub=build/'stub-classes';classes=build/'classes'
    import shutil,zipfile
    for folder in (stubsrc,stub,classes):
        if folder.exists():shutil.rmtree(folder)
        folder.mkdir(parents=True,exist_ok=True)
    for name,text in bridge.STUBS.items():bridge.put(stubsrc,name,text)
    bridge.run(['javac','--release','8','-cp',bridge.ANDROID,'-d',stub,*sorted(stubsrc.rglob('*.java'))])
    bridge.jar_tree(stub,build/'stubs.jar')
    bridge.run(['javac','--release','8','-encoding','UTF-8','-cp',str(bridge.ANDROID)+':'+str(build/'stubs.jar'),'-d',classes,*sorted((HERE/'src').rglob('*.java'))])
    bridge.jar_tree(classes,build/'bridge.jar')
    with zipfile.ZipFile(build/'bridge.jar') as archive:assert set(archive.namelist())=={P+'CaptionViewport.class',P+'CaptionViewport$Watcher.class'}
    bridge.run([bridge.D8,'--min-api','24','--lib',bridge.ANDROID,'--classpath',build/'stubs.jar','--output',build,build/'bridge.jar'])
    generated=build/'smali'
    if generated.exists():shutil.rmtree(generated)
    bridge.run(['baksmali','d','--jobs','2',build/'classes.dex','-o',generated])
    helpers={p.relative_to(generated):p.read_text() for p in generated.rglob('*.smali')}
    assert set(helpers)=={Path(P+'CaptionViewport.smali'),Path(P+'CaptionViewport$Watcher.smali')}
    for relative,text in helpers.items():
        path=tree/relative
        if path.exists() and relative.name=='CaptionViewport.smali':
            assert path.read_text() in (old,text),'CaptionViewport drift'
        path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
    target=WORK/'build/ui/classes.dex';target.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run(['smali','a','--jobs','2',str(tree),'-o',str(target)],check=True)
    source=HERE/'src'/P/'CaptionViewport.java'
    report={'baselineVersion':'1.0.24','baselineDexSha256':INPUTS['ui'][2],
            'candidateDexSha256':sha(target.read_bytes()),'bridgeSourceSha256':sha(source.read_bytes()),
            'changedExistingClass':'CaptionViewport','newClasses':[str(n) for n in helpers if n.name!='CaptionViewport.smali'],
            'playerSessionChanged':False,'hostApkChanged':False,'mpvPluginChanged':False,
            'videoMeasurementOrPreferencesChanged':False}
    (HERE/'reports/patch.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
