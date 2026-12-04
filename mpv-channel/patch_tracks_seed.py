#!/usr/bin/env python3
"""Upgrade only the known basic MPV/UI containers; preserve other installed plugins."""
import argparse
import hashlib
import json
import os
from pathlib import Path

CLASS = 'com/github/tvbox/osc/mobile/security/NativeIdentity.smali'
KNOWN_UI = 'd040b5ccb9b66fc54604e8b89132c72b9fa221916934548d2cf449c8ab5a72f4'
KNOWN_MPV = '9112e38da511c1b78d4616c0bf8ad1058134ea22ae5164b242fdaa89a78a5a8a'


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
        end = updated.index('.end method', start)+len('.end method')
        body = updated[start:end]
        assert body.count(old) == 1, label
        updated = updated[:start]+body.replace(old, new, 1)+updated[end:]
        edits.append(label)
    change('private static declared-synchronized seedBundled(Landroid/content/Context;)V',
           '    const-string v4, ".own-mpv-channel-v1"\n',
           '    const-string v4, ".own-mpv-tracks-v1"\n', 'new_track_migration_marker')
    method = 'private static brokenTrial(Ljava/io/File;)Z'
    old = '    if-eqz v1, :cond_7\n\n    .line 96\n    :cond_1c\n'
    new = ('    if-nez v1, :cond_1c\n\n'
           '    invoke-virtual {p0}, Ljava/io/File;->getName()Ljava/lang/String;\n\n'
           '    move-result-object v1\n\n'
           '    const-string v2, "mpv-arm64-v8a.koreplugin"\n\n'
           '    invoke-virtual {v1, v2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
           '    move-result v1\n\n'
           '    if-eqz v1, :cond_7\n\n    .line 96\n    :cond_1c\n')
    change(method, old, new, 'allow_only_mpv_filename_to_hash_check')
    old = ('    invoke-static {v1}, Lcom/github/tvbox/osc/mobile/security/NativeIdentity;->hex([B)Ljava/lang/String;\n\n'
           '    move-result-object v1\n')
    new = old+('\n    invoke-virtual {p0}, Ljava/io/File;->getName()Ljava/lang/String;\n\n'
           '    move-result-object v2\n\n'
           '    const-string v3, "mpv-arm64-v8a.koreplugin"\n\n'
           '    invoke-virtual {v3, v2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
           '    move-result v2\n\n'
           '    if-eqz v2, :mpv_tracks_check_ui\n\n'
           f'    const-string v2, "{KNOWN_MPV}"\n\n'
           '    invoke-virtual {v1, v2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
           '    move-result v2\n\n'
           '    if-nez v2, :cond_5f\n\n'
           '    goto :cond_7\n\n'
           '    :mpv_tracks_check_ui\n'
           '    invoke-virtual {p0}, Ljava/io/File;->getName()Ljava/lang/String;\n\n'
           '    move-result-object v2\n\n'
           '    const-string v3, "ui-arm64-v8a.koreplugin"\n\n'
           '    invoke-virtual {v3, v2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
           '    move-result v2\n\n'
           '    if-eqz v2, :mpv_tracks_original_trials\n\n'
           f'    const-string v2, "{KNOWN_UI}"\n\n'
           '    invoke-virtual {v1, v2}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
           '    move-result v2\n\n'
           '    if-nez v2, :cond_5f\n\n'
           '    :mpv_tracks_original_trials\n')
    change(method, old, new, 'upgrade_exact_basic_ui_and_mpv_only')
    result = {'path': CLASS, 'beforeSha256': hashlib.sha256(original.encode()).hexdigest(),
              'afterSha256': hashlib.sha256(updated.encode()).hexdigest(), 'edits': edits,
              'knownUiContainerSha256': KNOWN_UI, 'knownMpvContainerSha256': KNOWN_MPV,
              'unknownInstalledPluginsOverwritten': False, 'dryRun': dry_run,
              'deviceMigrationTested': False}
    if not dry_run:
        temporary = path.with_suffix('.tracks-tmp')
        temporary.write_text(updated)
        os.replace(temporary, path)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host2-smali', required=True, type=Path)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = patch_seed(args.host2_smali, args.check)
    text = json.dumps(result, indent=2)+'\n'
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text)
    print(text)


if __name__ == '__main__':
    main()
