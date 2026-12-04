#!/usr/bin/env python3
"""Migrate only the accepted bundled UI and missing MPV, leaving later user plugins intact."""
import argparse
import hashlib
import json
import os
from pathlib import Path

CLASS = 'com/github/tvbox/osc/mobile/security/NativeIdentity.smali'
BASE_UI_SHA = 'eb1c7b4969c6cf299e88034ab1be19e2fb1ae7c7326e4ede236bc199624a6a32'


def patch_seed(tree, dry_run=False):
    path = Path(tree)/CLASS
    original = path.read_text()
    updated = original
    edits = []
    def change(method, old, new, label):
        nonlocal updated
        marker = '.method '+method+'\n'
        assert updated.count(marker) == 1, method
        start = updated.index(marker)
        end = updated.index('.end method',start)+len('.end method')
        body = updated[start:end]
        assert body.count(old) == 1, label
        updated = updated[:start]+body.replace(old,new,1)+updated[end:]
        edits.append(label)
    seed = 'private static declared-synchronized seedBundled(Landroid/content/Context;)V'
    change(seed, '    const-string v4, ".own-baseline-v2"\n',
           '    const-string v4, ".own-mpv-channel-v1"\n', 'new_migration_marker')
    change(seed, '    const/16 v7, 0x9\n\n    if-eq v6, v7, :cond_4e\n',
           '    const/16 v7, 0xa\n\n    if-eq v6, v7, :cond_4e\n', 'ten_bundled_plugins')
    change(seed, '    const-string v2, "Expected nine bundled plugins"\n',
           '    const-string v2, "Expected ten bundled plugins"\n', 'bundled_count_diagnostic')
    anchor = '    .line 103\n    const-string v2, "8ae72952818b5aedeab081b8dc5efab82f8bbcb2ac3b094741d8d9f25df5b124"\n'
    replacement = ('    invoke-virtual {p0}, Ljava/io/File;->getName()Ljava/lang/String;\n\n'
                   '    move-result-object v2\n\n'
                   '    const-string v3, "ui-arm64-v8a.koreplugin"\n\n'
                   '    invoke-virtual {v3, v2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
                   '    move-result v2\n\n'
                   '    if-eqz v2, :mpv_original_trial_hashes\n\n'
                   f'    const-string v2, "{BASE_UI_SHA}"\n\n'
                   '    invoke-virtual {v1, v2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
                   '    move-result v2\n\n'
                   '    if-nez v2, :cond_5f\n\n'
                   '    :mpv_original_trial_hashes\n'+anchor)
    change('private static brokenTrial(Ljava/io/File;)Z', anchor, replacement, 'only_known_baseline_ui_upgrade')
    result = {'path':CLASS, 'beforeSha256':hashlib.sha256(original.encode()).hexdigest(),
              'afterSha256':hashlib.sha256(updated.encode()).hexdigest(), 'edits':edits,
              'acceptedUiContainerSha256':BASE_UI_SHA, 'unknownInstalledPluginsOverwritten':False,
              'existingSignatureAndKeyDerivationUnchanged':True, 'dryRun':dry_run}
    if not dry_run:
        temporary = path.with_suffix('.seed-tmp')
        temporary.write_text(updated)
        os.replace(temporary,path)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host2-smali',required=True,type=Path)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--report',type=Path)
    args = parser.parse_args()
    result = patch_seed(args.host2_smali,args.check)
    text = json.dumps(result,indent=2)+'\n'
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(text)
    print(text)


if __name__ == '__main__':
    main()
