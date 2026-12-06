#!/usr/bin/env python3
"""Restore authenticated accepted inputs and only the reproducible subtitle build trees."""
import importlib.util
import json
from pathlib import Path
import subprocess
HERE=Path(__file__).resolve().parent
WORK=Path('/tmp/rev-kore-portrait-subtitles')
spec=importlib.util.spec_from_file_location('accepted_inputs',HERE.parent/'local-resume/prepare.py')
accepted=importlib.util.module_from_spec(spec);spec.loader.exec_module(accepted)


def main():
    result=accepted.prepare(WORK)
    groups={
      'ui':['com/github/tvbox/osc/mobile/ui/player/'+n for n in ('PlayerSession','MobileSubtitleView','PlayerSession$progress$1')],
      'host2':['xyz/doikki/videoplayer/'+n for n in ('player/VideoView','player/ProgressManager','render/TextureRenderView','render/MeasureHelper')],
    }
    for label,classes in groups.items():
        subprocess.run(['baksmali','d','--jobs','2','--classes',','.join('L'+n+';' for n in classes),
                        str(WORK/'input'/(label+'.dex')),'-o',str(WORK/'baseline'/label)],check=True)
    subprocess.run(['baksmali','d','--jobs','2',str(WORK/'input/ui.dex'),'-o',str(WORK/'build/ui-smali')],check=True)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
