#!/usr/bin/env python3
"""Add MPV decoder settings and cached status to the tracks-patched UI DEX tree.

Input: default baksmali output of 71fa5c9a...959d4, with debug info retained.
All anchors and new declarations are checked before any file is written.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path

BASELINE_UI_SHA256 = '71fa5c9afdeb8861f773637cc9b4e7342e9b53fc7d90b6e430318596799959d4'
MPV = 'Lcom/koreplay/player/mpv/MpvPlayer;'
SESSION = 'Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;'
SETTINGS = 'Lcom/github/tvbox/osc/mobile/ui/settings/PlaybackSettingScreenKt;'
SETTINGS_SHEET = 'Lcom/github/tvbox/osc/mobile/ui/player/PlayerSettingsSheetKt;'
PLAYER_SHEETS = 'Lcom/github/tvbox/osc/mobile/ui/player/PlayerSheetsKt;'
HELPER = 'Lcom/github/tvbox/osc/mobile/ui/settings/MpvDecoderSettings;'
CALLBACK = 'Lcom/github/tvbox/osc/mobile/ui/settings/MpvDecoderSettings$OnSelected;'
CAP = 'Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z'
COMPOSER = 'Landroidx/compose/runtime/Composer;'
STATE = 'Landroidx/compose/runtime/MutableIntState;'
IMPORTS = [MPV + '->getVideoDecodeMode(Landroid/content/Context;)I',
           MPV + '->setVideoDecodeMode(Landroid/content/Context;I)V',
           MPV + '->getDecoderInfo()Ljava/lang/String;']
# This signature belongs to the existing engine branch, not the EXO choices body.
SETTINGS_METHOD = ('PlaybackSettingScreen$lambda$44$1('
    + 'Lcom/github/tvbox/osc/mobile/ui/settings/Pref;' * 4
    + 'Ljava/util/List;'
    + 'Lcom/github/tvbox/osc/mobile/ui/settings/Pref;' * 4
    + 'Landroidx/compose/foundation/layout/ColumnScope;'
    + COMPOSER + 'I)Lkotlin/Unit;')
SETTINGS_SHEET_METHOD = ('PlayerSettingsPanel_fPzlwME$lambda$5$1('
    + 'Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;'
    + 'Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;'
    + 'Landroidx/compose/runtime/MutableState;'
    + 'Landroidx/compose/foundation/layout/ColumnScope;'
    + COMPOSER + 'I)Lkotlin/Unit;')
PLAYER_SHEETS_METHOD = ('PlayerSheets_0pPyTCo$lambda$1$12('
    + 'Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;'
    + 'Landroidx/compose/foundation/layout/ColumnScope;'
    + COMPOSER + 'I)Lkotlin/Unit;')

HELPER_SMALI = f'''.class public final {HELPER}
.super Ljava/lang/Object;
.source "MpvDecoderSettings"

.implements Lkotlin/jvm/functions/Function3;

.field private final context:Landroid/content/Context;
.field private final mode:{STATE}

.method public constructor <init>(Landroid/content/Context;I)V
    .registers 4
    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, {HELPER}->context:Landroid/content/Context;
    invoke-static {{p2}}, Landroidx/compose/runtime/SnapshotIntStateKt;->mutableIntStateOf(I){STATE}
    move-result-object v0
    iput-object v0, p0, {HELPER}->mode:{STATE}
    return-void
.end method

# Called only from the engine=3 branch; recheck capability before plugin access.
.method public static render({COMPOSER})V
    .registers 10
    const v0, 0x4d505601
    invoke-interface {{p0, v0}}, {COMPOSER}->startReplaceGroup(I)V
    const-string v0, "mpv"
    invoke-static {{v0}}, {CAP}
    move-result v0
    if-eqz v0, :done
    invoke-static {{}}, Landroidx/compose/ui/platform/AndroidCompositionLocals_androidKt;->getLocalContext()Landroidx/compose/runtime/ProvidableCompositionLocal;
    move-result-object v0
    invoke-interface {{p0, v0}}, {COMPOSER}->consume(Landroidx/compose/runtime/CompositionLocal;)Ljava/lang/Object;
    move-result-object v0
    check-cast v0, Landroid/content/Context;
    invoke-static {{v0}}, {MPV}->getVideoDecodeMode(Landroid/content/Context;)I
    move-result v1
    invoke-interface {{p0, v0}}, {COMPOSER}->changedInstance(Ljava/lang/Object;)Z
    move-result v2
    invoke-interface {{p0, v1}}, {COMPOSER}->changed(I)Z
    move-result v3
    or-int/2addr v2, v3
    invoke-interface {{p0}}, {COMPOSER}->rememberedValue()Ljava/lang/Object;
    move-result-object v3
    if-nez v2, :create
    sget-object v2, {COMPOSER}->Companion:Landroidx/compose/runtime/Composer$Companion;
    invoke-virtual {{v2}}, Landroidx/compose/runtime/Composer$Companion;->getEmpty()Ljava/lang/Object;
    move-result-object v2
    if-ne v3, v2, :ready
    :create
    new-instance v3, {HELPER}
    invoke-direct {{v3, v0, v1}}, {HELPER}-><init>(Landroid/content/Context;I)V
    invoke-interface {{p0, v3}}, {COMPOSER}->updateRememberedValue(Ljava/lang/Object;)V
    :ready
    const v0, 0x4d505602
    const/4 v1, 0x1
    const/16 v2, 0x36
    invoke-static {{v0, v1, v3, p0, v2}}, Landroidx/compose/runtime/internal/ComposableLambdaKt;->rememberComposableLambda(IZLjava/lang/Object;{COMPOSER}I)Landroidx/compose/runtime/internal/ComposableLambda;
    move-result-object v4
    const/4 v0, 0x0
    const-string v1, "MPV 视频解码"
    const-string v2, "下次起播生效；当前实际状态见播放器信息"
    const/4 v3, 0x0
    move-object v5, p0
    const/16 v6, 0x61b0
    const/16 v7, 0x9
    invoke-static/range {{v0 .. v7}}, Lcom/github/tvbox/osc/mobile/ui/settings/SettingsKitKt;->SettingsBlock(Landroidx/compose/ui/Modifier;Ljava/lang/String;Ljava/lang/String;ZLkotlin/jvm/functions/Function3;{COMPOSER}II)V
    :done
    invoke-interface {{p0}}, {COMPOSER}->endReplaceGroup()V
    return-void
.end method

# The same SettingsChoices component, flags and defaults as the existing EXO row.
.method public invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .registers 13
    move-object v6, p2
    check-cast v6, {COMPOSER}
    const v0, 0x4d505603
    invoke-interface {{v6, v0}}, {COMPOSER}->startReplaceGroup(I)V
    const-string v0, "mpv"
    invoke-static {{v0}}, {CAP}
    move-result v0
    if-eqz v0, :done
    const/4 v0, 0x0
    invoke-static {{v0}}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
    move-result-object v0
    const-string v1, "自动"
    invoke-static {{v0, v1}}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;
    move-result-object v0
    const/4 v1, 0x1
    invoke-static {{v1}}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
    move-result-object v1
    const-string v2, "硬件"
    invoke-static {{v1, v2}}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;
    move-result-object v1
    const/4 v2, 0x2
    invoke-static {{v2}}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
    move-result-object v2
    const-string v3, "FFmpeg 软件"
    invoke-static {{v2, v3}}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;
    move-result-object v2
    filled-new-array {{v0, v1, v2}}, [Lkotlin/Pair;
    move-result-object v0
    invoke-static {{v0}}, Lkotlin/collections/CollectionsKt__CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;
    move-result-object v0
    iget-object v1, p0, {HELPER}->mode:{STATE}
    invoke-interface {{v1}}, Landroidx/compose/runtime/IntState;->getIntValue()I
    move-result v1
    invoke-static {{v1}}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
    move-result-object v1
    new-instance v2, {CALLBACK}
    invoke-direct {{v2, p0}}, {CALLBACK}-><init>({HELPER})V
    const/4 v3, 0x0
    const/4 v4, 0x0
    const/4 v5, 0x0
    const/4 v7, 0x6
    const/16 v8, 0x38
    invoke-static/range {{v0 .. v8}}, Lcom/github/tvbox/osc/mobile/ui/settings/SettingsKitKt;->SettingsChoices(Ljava/util/List;Ljava/lang/Object;Lkotlin/jvm/functions/Function1;Landroidx/compose/ui/Modifier;IZ{COMPOSER}II)V
    :done
    invoke-interface {{v6}}, {COMPOSER}->endReplaceGroup()V
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;
    return-object v0
.end method

# Preference writes affect the next start; update state from the accepted readback.
.method public invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .registers 5
    const-string v0, "mpv"
    invoke-static {{v0}}, {CAP}
    move-result v0
    if-eqz v0, :done
    check-cast p1, Ljava/lang/Number;
    invoke-virtual {{p1}}, Ljava/lang/Number;->intValue()I
    move-result v1
    if-ltz v1, :done
    const/4 v2, 0x2
    if-gt v1, v2, :done
    iget-object v0, p0, {HELPER}->context:Landroid/content/Context;
    invoke-static {{v0, v1}}, {MPV}->setVideoDecodeMode(Landroid/content/Context;I)V
    invoke-static {{v0}}, {MPV}->getVideoDecodeMode(Landroid/content/Context;)I
    move-result v1
    iget-object v0, p0, {HELPER}->mode:{STATE}
    invoke-interface {{v0, v1}}, {STATE}->setIntValue(I)V
    :done
    sget-object v0, Lkotlin/Unit;->INSTANCE:Lkotlin/Unit;
    return-object v0
.end method
'''

CALLBACK_SMALI = f'''.class public final {CALLBACK}
.super Ljava/lang/Object;
.source "MpvDecoderSettings"
.implements Lkotlin/jvm/functions/Function1;

.field private final owner:{HELPER}

.method public constructor <init>({HELPER})V
    .registers 2
    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V
    iput-object p1, p0, {CALLBACK}->owner:{HELPER}
    return-void
.end method

.method public invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .registers 3
    iget-object v0, p0, {CALLBACK}->owner:{HELPER}
    invoke-virtual {{v0, p1}}, {HELPER}->invoke(Ljava/lang/Object;)Ljava/lang/Object;
    move-result-object v0
    return-object v0
.end method
'''

STATUS_METHOD = f'''
# Instance cache only: no JNI, polling, options, or global native session access.
.method private mpvDecoderInfo()Ljava/lang/String;
    .registers 4
    invoke-virtual {{p0}}, {SESSION}->getEngine()I
    move-result v0
    const/4 v1, 0x3
    if-ne v0, v1, :empty
    const-string v0, "mpv"
    invoke-static {{v0}}, {CAP}
    move-result v0
    if-eqz v0, :empty
    iget-object v0, p0, {SESSION}->videoView:Lcom/github/tvbox/osc/player/MyVideoView;
    invoke-virtual {{v0}}, Lcom/github/tvbox/osc/player/MyVideoView;->getMediaPlayer()Lxyz/doikki/videoplayer/player/AbstractPlayer;
    move-result-object v0
    instance-of v1, v0, {MPV}
    if-eqz v1, :empty
    check-cast v0, {MPV}
    invoke-virtual {{v0}}, {MPV}->getDecoderInfo()Ljava/lang/String;
    move-result-object v0
    return-object v0
    :empty
    const/4 v0, 0x0
    return-object v0
.end method
'''


def declarations(text):
    return {row for row in text.splitlines()
            if row.startswith(('.class ', '.super ', '.implements ', '.field ', '.method '))}


def patch_tree(ui_tree: Path, dry_run: bool = False) -> dict:
    ui_tree = Path(ui_tree)
    files = {}
    changes = {}
    additions = {ui_tree / (owner[1:-1] + '.smali'): text
                 for owner, text in ((HELPER, HELPER_SMALI), (CALLBACK, CALLBACK_SMALI))}
    for path in additions:
        if path.exists():
            raise ValueError('MPV decoder helper already exists: ' + str(path))
    for owner in (SETTINGS, SESSION, SETTINGS_SHEET, PLAYER_SHEETS):
        path = ui_tree / (owner[1:-1] + '.smali')
        before = path.read_text(encoding='utf-8')
        if 'mpvDecoderInfo()Ljava/lang/String;' in before or HELPER in before:
            raise ValueError('MPV decoder patch already applied')
        files[owner] = [path, before, before]
        changes[owner] = []

    def replace(owner, signature, old, new, label):
        path, before, text = files[owner]
        methods = list(re.finditer(r'^\.method [^\n]+\n.*?^\.end method', text, re.M | re.S))
        matches = [m for m in methods if m.group().splitlines()[0].split()[-1] == signature]
        if len(matches) != 1:
            raise ValueError(f'{path}: expected one method {signature}, got {len(matches)}')
        match = matches[0]
        body = match.group()
        if body.count(old) != 1:
            raise ValueError(f'{label}: expected one anchor, got {body.count(old)}')
        files[owner][2] = text[:match.start()] + body.replace(old, new, 1) + text[match.end():]
        changes[owner].append(label)

    anchor = '    :cond_a5\n    const/4 v2, 0x2\n'
    replace(SETTINGS, SETTINGS_METHOD, anchor, f'''    :cond_a5
    const/4 v2, 0x3

    if-ne v1, v2, :mpv_decoder_exo

    const-string v2, "mpv"

    invoke-static {{v2}}, {CAP}

    move-result v2

    if-eqz v2, :mpv_decoder_settings_done

    invoke-static {{v6}}, {HELPER}->render({COMPOSER})V

    :mpv_decoder_settings_done
    goto/16 :goto_16c

    :mpv_decoder_exo
    const/4 v2, 0x2
''', 'mpv_settings_engine_3_and_capability')

    # Keep the function-bar row fixed; its Engine page chooses by current player.
    anchor = (f'    .line 211\n'
              f'    invoke-virtual {{v0}}, {SESSION}->getEngine()I\n\n'
              '    move-result v3\n\n'
              '    const/4 v12, 0x2\n\n'
              '    if-ne v3, v12, :cond_790\n')
    replace(SETTINGS_SHEET, SETTINGS_SHEET_METHOD, anchor,
            '    .line 211\n    :own_mpv_playback_decode_row\n',
            'always_visible_playback_decode_row')

    # The Engine sheet keeps EXO controls intact and reuses the MPV preference card.
    anchor = '    if-ne v1, v9, :cond_25e\n'
    replace(PLAYER_SHEETS, PLAYER_SHEETS_METHOD, anchor,
            '    if-ne v1, v9, :own_mpv_engine_check\n',
            'engine_sheet_exo_branch_preserved')
    anchor = '    :cond_25e\n    const v0, 0x3e18ad5f\n'
    replace(PLAYER_SHEETS, PLAYER_SHEETS_METHOD, anchor, f'''    :own_mpv_engine_check
    const/4 v2, 0x3

    if-ne v1, v2, :cond_25e

    invoke-static {{v6}}, {HELPER}->render({COMPOSER})V

    goto :goto_267

    :cond_25e
    const v0, 0x3e18ad5f
''', 'mpv_choices_in_shared_engine_sheet')

    # The original EXO branch has already built its ordinary eight info entries.
    anchor = ('    .line 1685\n'
              f'    invoke-virtual {{v0, v1}}, {SESSION}->installedExo(Lxyz/doikki/videoplayer/player/AbstractPlayer;)Lcom/github/tvbox/osc/player/ExoPlayer;\n')
    replace(SESSION, 'playerInfo()Ljava/util/List;', anchor, f'''    invoke-direct {{v0}}, {SESSION}->mpvDecoderInfo()Ljava/lang/String;

    move-result-object v3

    if-eqz v3, :mpv_decoder_info_legacy

    new-instance v4, Ljava/util/ArrayList;

    invoke-direct {{v4, v2}}, Ljava/util/ArrayList;-><init>(Ljava/util/Collection;)V

    const-string v5, "MPV 视频解码"

    invoke-static {{v5, v3}}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;

    move-result-object v3

    invoke-interface {{v4, v3}}, Ljava/util/Collection;->add(Ljava/lang/Object;)Z

    move-object v2, v4

    const/4 v5, 0x0

    :mpv_decoder_info_legacy
''' + anchor, 'player_info_cached_decoder')
    anchor = '    :goto_e1\n'
    replace(SESSION, 'diagnosticReport()Ljava/lang/String;', anchor, anchor + f'''    invoke-direct {{p0}}, {SESSION}->mpvDecoderInfo()Ljava/lang/String;

    move-result-object v4

    if-eqz v4, :mpv_decoder_report_legacy

    const-string v7, "\\n【MPV 视频解码】"

    invoke-virtual {{v2, v7}}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {{v2, v4}}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    :mpv_decoder_report_legacy
''', 'diagnostic_report_cached_decoder')
    files[SESSION][2] += STATUS_METHOD
    changes[SESSION].append('gated_instance_cache_getter')
    # Preserve the routed/track-patched class, fields, access and method signatures.
    report = []
    for owner, (path, before, after) in files.items():
        if not declarations(before).issubset(declarations(after)):
            raise ValueError(f'{path}: an existing declaration was removed or changed')
        report.append({'path': str(path.relative_to(ui_tree)),
                       'beforeSha256': hashlib.sha256(before.encode()).hexdigest(),
                       'afterSha256': hashlib.sha256(after.encode()).hexdigest(),
                       'edits': changes[owner]})
    for path, text in additions.items():
        report.append({'path': str(path.relative_to(ui_tree)),
                       'beforeSha256': None,
                       'afterSha256': hashlib.sha256(text.encode()).hexdigest(),
                       'edits': ['new_compose_decoder_helper']})
    staged = []
    if not dry_run:
        outputs = [(r[0], r[2]) for r in files.values()] + list(additions.items())
        for path, _ in outputs:
            if path.with_name(path.name + '.decoder-new').exists():
                raise ValueError('Staging path already exists: ' + str(path))
        try:
            for path, text in outputs:
                temporary = path.with_name(path.name + '.decoder-new')
                with temporary.open('x', encoding='utf-8') as stream:
                    staged.append(temporary)
                    stream.write(text)
                staged[-1] = temporary
            for (path, _), temporary in zip(outputs, staged):
                os.replace(temporary, path)
        finally:
            for temporary in staged:
                if temporary.exists():
                    temporary.unlink()
    return {'baselineUiDexSha256': BASELINE_UI_SHA256, 'dryRun': dry_run,
            'imports': IMPORTS, 'files': report,
            'preferences': {'file': 'kore_mpv_decoder', 'key': 'video_mode',
                            'default': 0, 'values': [0, 1, 2],
                            'access': 'MpvPlayer.get/setVideoDecodeMode'},
            'semantics': 'next-start; cached-instance-status; no-native-read-from-compose'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ui-smali', required=True, type=Path)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = patch_tree(args.ui_smali, args.check)
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text, encoding='utf-8')
    print(text, end='')


if __name__ == '__main__':
    main()
