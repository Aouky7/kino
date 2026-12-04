#!/usr/bin/env python3
"""Add MPV audio/video track routing and event-driven Compose invalidation.

Input: default baksmali tree of routed UI DEX 3f1912e8...758aa.
All anchors are validated before writing; repeated application fails closed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

BASELINE_UI_SHA256 = '3f1912e8669268f4e0b407a3c27eb4bdc5c897aae9e3cc48a788111f224758aa'
SESSION = 'Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;'
MPV = 'Lcom/koreplay/player/mpv/MpvPlayer;'
KIND = 'Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;'
STATE = 'Landroidx/compose/runtime/MutableIntState;'
PLAYER = 'Lxyz/doikki/videoplayer/player/AbstractPlayer;'
VIEW = 'Lcom/github/tvbox/osc/player/MyVideoView;'
HELPER = 'Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$MpvTracksChanged;'
REVISION = 'mpvTracksRevision$delegate:' + STATE
CAPABILITY = ('    const-string {reg}, "mpv"\n\n'
              '    invoke-static {{{reg}}}, Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z\n\n'
              '    move-result {reg}\n\n')

HELPER_SMALI = f'''.class public final synthetic {HELPER}
.super Ljava/lang/Object;
.source "MpvTracksChanged"

# The adapter delivers this Runnable on MAIN; the getter reads revision in Compose.
.implements Ljava/lang/Runnable;

.field private final session:{SESSION}
.field private final player:{PLAYER}
.field private final revision:{STATE}

.method public constructor <init>({SESSION}{PLAYER}{STATE})V
    .registers 4
    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, {HELPER}->session:{SESSION}
    iput-object p2, p0, {HELPER}->player:{PLAYER}
    iput-object p3, p0, {HELPER}->revision:{STATE}
    return-void
.end method

.method public final run()V
    .registers 4
    iget-object v0, p0, {HELPER}->session:{SESSION}
    invoke-virtual {{v0}}, {SESSION}->getVideoView(){VIEW}
    move-result-object v0
    invoke-virtual {{v0}}, {VIEW}->getMediaPlayer(){PLAYER}
    move-result-object v0
    iget-object v1, p0, {HELPER}->player:{PLAYER}
    if-ne v0, v1, :done
    iget-object v0, p0, {HELPER}->revision:{STATE}
    invoke-interface {{v0}}, Landroidx/compose/runtime/IntState;->getIntValue()I
    move-result v1
    add-int/lit8 v1, v1, 0x1
    invoke-interface {{v0, v1}}, {STATE}->setIntValue(I)V
    :done
    return-void
.end method
'''

BIND_METHODS = f'''
.method private bindMpvTracks()V
    .registers 5
{CAPABILITY.format(reg='v0')}    if-eqz v0, :done
    iget-object v0, p0, {SESSION}->videoView:{VIEW}
    invoke-virtual {{v0}}, {VIEW}->getMediaPlayer(){PLAYER}
    move-result-object v0
    instance-of v1, v0, {MPV}
    if-eqz v1, :done
    check-cast v0, {MPV}
    iget-object v1, p0, {SESSION}->{REVISION}
    new-instance v2, {HELPER}
    invoke-direct {{v2, p0, v0, v1}}, {HELPER}-><init>({SESSION}{PLAYER}{STATE})V
    invoke-virtual {{v0, v2}}, {MPV}->setOnTracksChangedListener(Ljava/lang/Runnable;)V
    # FILE_LOADED may publish its first snapshot before the PREPARED binding.
    invoke-interface {{v1}}, Landroidx/compose/runtime/IntState;->getIntValue()I
    move-result v2
    add-int/lit8 v2, v2, 0x1
    invoke-interface {{v1, v2}}, {STATE}->setIntValue(I)V
    :done
    return-void
.end method

.method private clearMpvTracks()V
    .registers 4
{CAPABILITY.format(reg='v0')}    if-eqz v0, :invalidate
    iget-object v0, p0, {SESSION}->videoView:{VIEW}
    invoke-virtual {{v0}}, {VIEW}->getMediaPlayer(){PLAYER}
    move-result-object v0
    instance-of v1, v0, {MPV}
    if-eqz v1, :invalidate
    check-cast v0, {MPV}
    const/4 v1, 0x0
    invoke-virtual {{v0, v1}}, {MPV}->setOnTracksChangedListener(Ljava/lang/Runnable;)V
    :invalidate
    iget-object v0, p0, {SESSION}->{REVISION}
    invoke-interface {{v0}}, Landroidx/compose/runtime/IntState;->getIntValue()I
    move-result v1
    add-int/lit8 v1, v1, 0x1
    invoke-interface {{v0, v1}}, {STATE}->setIntValue(I)V
    return-void
.end method
'''


def patch_tree(ui_tree: Path, dry_run: bool = False) -> dict:
    """Patch one routed UI tree; return anchors, hashes and declaration additions."""
    ui_tree = Path(ui_tree)
    path = ui_tree / (SESSION[1:-1] + '.smali')
    helper_path = ui_tree / (HELPER[1:-1] + '.smali')
    if helper_path.exists():
        raise ValueError('MPV track callback already exists: ' + str(helper_path))
    original = path.read_text(encoding='utf-8')
    if REVISION in original or 'bindMpvTracks()V' in original:
        raise ValueError('MPV track patch already applied')
    updated = original
    edits = []

    def replace(old, new, label, method=None):
        nonlocal updated
        start, end = 0, len(updated)
        if method:
            lines = [line for line in updated.splitlines() if line.startswith('.method ') and line.split()[-1] == method]
            if len(lines) != 1:
                raise ValueError(f'{label}: expected one method {method}, got {len(lines)}')
            start = updated.index(lines[0] + '\n')
            end = updated.index('.end method', start) + len('.end method')
        body = updated[start:end]
        if body.count(old) != 1:
            raise ValueError(f'{label}: expected one anchor, got {body.count(old)}')
        updated = updated[:start] + body.replace(old, new, 1) + updated[end:]
        edits.append(label)

    anchor = '.field private final playState$delegate:' + STATE + '\n'
    replace(anchor, '.field private final ' + REVISION + '\n\n' + anchor, 'revision_field')
    anchor = f'    iput-object v11, v0, {SESSION}->playState$delegate:{STATE}\n'
    replace(anchor, anchor + f'''
    invoke-static {{v3}}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I){STATE}

    move-result-object v11

    iput-object v11, v0, {SESSION}->{REVISION}
''', 'revision_initialized_before_listener', '<init>(Landroid/content/Context;)V')
    anchor = '    .line 778\n'
    replace(anchor, f'''    iget-object v0, p0, {SESSION}->{REVISION}

    invoke-interface {{v0}}, Landroidx/compose/runtime/IntState;->getIntValue()I

    move-result v0

''' + anchor, 'compose_reads_revision', 'tracks(' + KIND + ')Ljava/util/List;')
    anchor = f'    :cond_10\n    invoke-virtual {{p0}}, {SESSION}->getIjkAvailable()Z\n'
    replace(anchor, f'''    :cond_10
    const/4 v2, 0x0

{CAPABILITY.format(reg='v1')}    if-eqz v1, :mpv_tracks_legacy

    instance-of v1, v0, {MPV}

    if-eqz v1, :mpv_tracks_legacy

    sget-object v1, {KIND}->Subtitle:{KIND}

    if-eq p1, v1, :mpv_tracks_subtitle

    check-cast v0, {MPV}

    invoke-virtual {{v0}}, {MPV}->getTrackInfo()Lcom/github/tvbox/osc/player/TrackInfo;

    move-result-object p0

    goto :goto_34

    :mpv_tracks_subtitle
    invoke-static {{}}, Lkotlin/collections/CollectionsKt__CollectionsKt;->emptyList()Ljava/util/List;

    move-result-object p0

    return-object p0

    :mpv_tracks_legacy
    invoke-virtual {{p0}}, {SESSION}->getIjkAvailable()Z
''', 'mpv_audio_video_snapshot', 'tracks(' + KIND + ')Ljava/util/List;')
    select = 'selectTrack(' + KIND + 'Lcom/github/tvbox/osc/player/TrackInfoBean;)V'
    anchor = '    :cond_f\n'
    replace(anchor, f'''    :cond_f
{CAPABILITY.format(reg='v3')}    if-eqz v3, :mpv_select_start

    instance-of v3, v0, {MPV}

    if-eqz v3, :mpv_select_start

    sget-object v3, {KIND}->Subtitle:{KIND}

    if-ne p1, v3, :mpv_select_start

    return-void

    :mpv_select_start
''', 'mpv_subtitle_ignored_before_pause', select)
    anchor = f'    .line 799\n    invoke-virtual {{p0}}, {SESSION}->getIjkAvailable()Z\n'
    replace(anchor, f'''    .line 799
{CAPABILITY.format(reg='v4')}    if-eqz v4, :mpv_select_legacy

    instance-of v4, v0, {MPV}

    if-eqz v4, :mpv_select_legacy

    move-object v4, v0

    check-cast v4, {MPV}

    sget-object v5, {KIND}->Audio:{KIND}

    if-ne p1, v5, :mpv_select_video

    const/4 v5, 0x1

    goto :mpv_select_send

    :mpv_select_video
    sget-object v5, {KIND}->Video:{KIND}

    if-ne p1, v5, :goto_53

    const/4 v5, 0x2

    :mpv_select_send
    iget v6, p2, Lcom/github/tvbox/osc/player/TrackInfoBean;->trackId:I

    invoke-virtual {{v4, v5, v6}}, {MPV}->selectTrack(II)V

    goto :goto_53

    :mpv_select_legacy
    invoke-virtual {{p0}}, {SESSION}->getIjkAvailable()Z
''', 'mpv_select_kind_and_real_id', select)
    replace('    .registers 9\n', f'    .registers 9\n\n    invoke-direct {{p0}}, {SESSION}->bindMpvTracks()V\n',
            'bind_at_existing_prepared_entry', 'bindSubtitle()V')
    replace('    .registers 3\n', f'    .registers 3\n\n    invoke-direct {{p0}}, {SESSION}->clearMpvTracks()V\n',
            'unbind_before_player_release', 'releasePlayer()V')
    updated += BIND_METHODS
    edits.append('bind_and_clear_methods')
    sha = lambda value: hashlib.sha256(value.encode('utf-8')).hexdigest()
    result = {'baselineUiDexSha256': BASELINE_UI_SHA256, 'dryRun': dry_run,
              'files': [{'path': str(path.relative_to(ui_tree)), 'beforeSha256': sha(original),
                         'afterSha256': sha(updated), 'edits': edits},
                        {'path': str(helper_path.relative_to(ui_tree)), 'beforeSha256': None,
                         'afterSha256': sha(HELPER_SMALI), 'edits': ['main_identity_checked_callback']}],
              'newSessionDeclarations': [f'F|{SESSION}->{REVISION}|18',
                                         f'M|{SESSION}->bindMpvTracks()V|2',
                                         f'M|{SESSION}->clearMpvTracks()V|2'],
              'requiredMpvMethods': [f'{MPV}->getTrackInfo()Lcom/github/tvbox/osc/player/TrackInfo;',
                                     f'{MPV}->selectTrack(II)V',
                                     f'{MPV}->setOnTracksChangedListener(Ljava/lang/Runnable;)V'],
              'nativeSubtitlesEnabled': False, 'playbackStateRepurposed': False}
    if not dry_run:
        for target, text in [(path, updated), (helper_path, HELPER_SMALI)]:
            temporary = target.with_suffix('.tracks-tmp')
            temporary.write_text(text, encoding='utf-8')
            os.replace(temporary, target)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ui-smali', required=True, type=Path)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--baseline-dex', type=Path, help='Optionally assert the exact routed UI input digest')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    if args.baseline_dex and hashlib.sha256(args.baseline_dex.read_bytes()).hexdigest() != BASELINE_UI_SHA256:
        raise ValueError('Expected the fixed routed UI DEX ' + BASELINE_UI_SHA256)
    result = patch_tree(args.ui_smali, args.check)
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text, encoding='utf-8')
    print(text, end='')


if __name__ == '__main__':
    main()
