#!/usr/bin/env python3
"""Patch fixed 105344 core/UI and optional host smali trees for MPV engine 3.

Use default baksmali output (parameter registers enabled, debug info retained).
Every anchor is checked before any file is changed. Input DEXes are never edited.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

BASE = 'com/github/tvbox/osc/'
UI = BASE + 'mobile/ui/'
FACTORY = 'Lcom/koreplay/player/mpv/MpvPlayerFactory;'
GUARD = 'Lcom/github/tvbox/osc/security/ExecutionGuard;->require(Ljava/lang/String;)V'


def patch_trees(core_tree: Path, ui_tree: Path, dry_run: bool = False,
                host_tree: Path | None = None) -> list[dict]:
    """Preflight all anchors, then replace each changed smali file atomically.

    Returns per-file hashes and named anchor changes. A second application or a
    different baseline raises ValueError rather than duplicating an MPV route.
    """
    roots = {'core': Path(core_tree), 'ui': Path(ui_tree)}
    if host_tree is not None:
        roots['host'] = Path(host_tree)
    files = {}
    edits = {}

    def change(component, relative, method, old, new, label):
        key = (component, relative + '.smali')
        if key not in files:
            path = roots[component] / key[1]
            text = path.read_text(encoding='utf-8')
            files[key] = [path, text, text]
            edits[key] = []
        path, before, text = files[key]
        marker = ' ' + method + '\n'
        starts = [n for n in range(len(text)) if text.startswith(marker, n)
                  and text[text.rfind('\n', 0, n) + 1:n].startswith('.method ')]
        if len(starts) != 1:
            raise ValueError(f'{path}: expected one method {method}, got {len(starts)}')
        start = text.rfind('\n', 0, starts[0]) + 1
        end = text.index('.end method', start) + len('.end method')
        body = text[start:end]
        count = body.count(old)
        if count != 1:
            raise ValueError(f'{path}: {method}: {label}: expected one anchor, got {count}')
        if old == new:
            raise ValueError(f'{label}: empty edit')
        body = body.replace(old, new, 1)
        files[key][2] = text[:start] + body + text[end:]
        edits[key].append(label)

    helper = BASE + 'util/PlayerHelper'
    change('core', helper, 'getPlayersInfo()Ljava/util/HashMap;',
           '    const/16 v1, 0xa\n',
           '    const/4 v1, 0x3\n\n'
           '    invoke-static {v1}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;\n\n'
           '    move-result-object v1\n\n'
           '    const-string v2, "MPV\\u64ad\\u653e\\u5668"\n\n'
           '    invoke-virtual {v0, v1, v2}, Ljava/util/HashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;\n\n'
           '    const/16 v1, 0xa\n', 'engine_name_3')
    change('core', helper, 'updateCfg(Lxyz/doikki/videoplayer/player/VideoView;)V',
           '    if-ne v1, v2, :cond_2c\n',
           '    const/4 v3, 0x3\n\n'
           '    if-ne v1, v3, :mpv_legacy_factory\n\n'
           '    const-string v0, "mpv"\n\n'
           f'    invoke-static {{v0}}, {GUARD}\n\n'
           f'    invoke-static {{}}, {FACTORY}->create(){FACTORY}\n\n'
           '    move-result-object v0\n\n'
           '    goto :goto_3f\n\n'
           '    :mpv_legacy_factory\n'
           '    if-ne v1, v2, :cond_2c\n', 'default_factory_3')
    change('core', helper, 'updateCfg(Lxyz/doikki/videoplayer/player/VideoView;Lorg/json/JSONObject;I)V',
           '    if-ne p2, v2, :cond_7a\n',
           '    const/4 v6, 0x3\n\n'
           '    if-ne p2, v6, :mpv_legacy_factory\n\n'
           '    const-string p1, "mpv"\n\n'
           f'    invoke-static {{p1}}, {GUARD}\n\n'
           f'    invoke-static {{}}, {FACTORY}->create(){FACTORY}\n\n'
           '    move-result-object p2\n\n'
           '    goto :goto_8d\n\n'
           '    :mpv_legacy_factory\n'
           '    if-ne p2, v2, :cond_7a\n', 'explicit_factory_3')

    live = BASE + 'bean/LivePlayerManager'
    change('core', live, 'changeLivePlayerType(Lxyz/doikki/videoplayer/player/VideoView;I)V',
           '    const/4 v1, 0x2\n\n    if-eq p2, v1, :cond_11\n',
           '    const/4 v1, 0x3\n\n    if-eq p2, v1, :cond_11\n\n'
           '    const/4 v1, 0x2\n\n    if-eq p2, v1, :cond_11\n', 'live_index_3_to_engine_3')
    change('core', live, 'getLivePlayerType()I',
           '    move-result v1\n\n    .line 47\n',
           '    move-result v1\n\n'
           '    const/4 v2, 0x3\n\n'
           '    if-ne v1, v2, :mpv_legacy_live_index\n\n'
           '    return v1\n\n'
           '    :mpv_legacy_live_index\n    .line 47\n', 'live_engine_3_to_index_3')
    change('core', live, 'switchLivePlayer(Lxyz/doikki/videoplayer/player/VideoView;)Z',
           '    :cond_1a\n    if-ne v5, v6, :cond_1e\n\n'
           '    move v6, v7\n\n    goto :goto_1f\n\n'
           '    :cond_1e\n    move v6, v5\n',
           '    :cond_1a\n    if-ne v5, v6, :mpv_check_live_cycle\n\n'
           '    const/4 v6, 0x3\n\n    goto :goto_1f\n\n'
           '    :mpv_check_live_cycle\n    const/4 v6, 0x3\n\n'
           '    if-ne v5, v6, :cond_1e\n\n'
           '    move v6, v7\n\n    goto :goto_1f\n\n'
           '    :cond_1e\n    move v6, v5\n', 'live_cycle_1_2_3')

    session = UI + 'player/PlayerSession'
    play = 'play(Lcom/github/tvbox/osc/mobile/data/PlayRequest;)V'
    change('ui', session, play,
           '    :cond_16\n    const-string v4, "media3"\n',
           '    :cond_16\n    add-int/lit8 v4, v4, -0x3\n\n'
           '    if-nez v4, :mpv_capability_exo\n\n'
           '    const-string v4, "mpv"\n\n    goto :goto_18\n\n'
           '    :mpv_capability_exo\n    const-string v4, "media3"\n', 'play_capability_3')
    change('ui', session, play,
           '    :cond_27\n    const-string p1, "Exo"\n',
           '    :cond_27\n    add-int/lit8 p1, p1, -0x3\n\n'
           '    if-nez p1, :mpv_missing_exo\n\n'
           '    const-string p1, "MPV"\n\n    goto :goto_29\n\n'
           '    :mpv_missing_exo\n    const-string p1, "Exo"\n', 'missing_plugin_label_3')

    # Else branches already discard the numeric engine and replace it with a label.
    def engine_label(relative, method, label, register, join, tag):
        old = f'    :{label}\n    const-string {register}, "EXO"\n'
        new = (f'    :{label}\n    add-int/lit8 {register}, {register}, -0x3\n\n'
               f'    if-nez {register}, :mpv_label_exo_{tag}\n\n'
               f'    const-string {register}, "MPV"\n\n    goto :{join}\n\n'
               f'    :mpv_label_exo_{tag}\n    const-string {register}, "EXO"\n')
        change('ui', relative, method, old, new, 'engine_label_3_' + tag)

    # Method names are resolved from the unique label blocks so long Compose names
    # stay exactly those found in the fixed input, without guessing a mangled name.
    def method_containing(relative, anchor):
        path = roots['ui'] / (relative + '.smali')
        text = path.read_text(encoding='utf-8')
        if text.count(anchor) != 1:
            raise ValueError(f'{path}: expected one selector {anchor!r}')
        pos = text.index(anchor)
        start = text.rfind('.method ', 0, pos)
        return text[start:text.index('\n', start)].split()[-1]

    labels = [
        (session, 'cond_89', 'v4', 'goto_8b', 'report'),
        (session, 'cond_45', 'v6', 'goto_47', 'stats'),
        (UI + 'player/ModernPlayerSettingsKt', 'cond_195', 'v1', 'goto_193', 'modern'),
        (UI + 'player/PlayerSettingsSheetKt', 'cond_aa', 'v4', 'goto_a8', 'classic'),
        (UI + 'settings/PlaybackSettingScreenKt', 'cond_26', 'v2', 'goto_28', 'pref'),
    ]
    for relative, label, reg, join, tag in labels:
        method = method_containing(relative, f'    :{label}\n    const-string {reg}, "EXO"\n')
        engine_label(relative, method, label, reg, join, tag)

    choices = UI + 'settings/PlaybackSettingScreenKt'
    method = 'PlaybackSettingScreen$lambda$44$1$1(Lcom/github/tvbox/osc/mobile/ui/settings/Pref;Landroidx/compose/foundation/layout/ColumnScope;Landroidx/compose/runtime/Composer;I)Lkotlin/Unit;'
    change('ui', choices, method,
           '    filled-new-array {p1, p3}, [Lkotlin/Pair;\n',
           '    const/4 v0, 0x3\n\n'
           '    invoke-static {v0}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;\n\n'
           '    move-result-object v0\n\n    const-string v2, "MPV"\n\n'
           '    invoke-static {v0, v2}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;\n\n'
           '    move-result-object v0\n\n'
           '    filled-new-array {p1, p3, v0}, [Lkotlin/Pair;\n', 'default_choices_3')
    method = method_containing(choices, '    :cond_a5\n    const v1, -0x80738\n')
    change('ui', choices, method,
           '    :cond_a5\n    const v1, -0x80738\n',
           '    :cond_a5\n    const/4 v2, 0x2\n\n'
           '    if-eq v1, v2, :mpv_exo_settings\n\n'
           '    goto/16 :goto_167\n\n'
           '    :mpv_exo_settings\n    const v1, -0x80738\n', 'exo_settings_only_engine_2')
    classic = UI + 'player/PlayerSettingsSheetKt'
    selector = '    const-string v2, "EXO \\u64ad\\u653e\\u5668"\n'
    method = method_containing(classic, selector)
    change('ui', classic, method,
           '    filled-new-array {v1, v2}, [Lkotlin/Pair;\n',
           '    const/4 v3, 0x3\n\n'
           '    invoke-static {v3}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;\n\n'
           '    move-result-object v3\n\n'
           '    const-string v4, "MPV \\u64ad\\u653e\\u5668"\n\n'
           '    invoke-static {v3, v4}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;\n\n'
           '    move-result-object v3\n\n'
           '    filled-new-array {v1, v2, v3}, [Lkotlin/Pair;\n', 'classic_choices_3')
    sheets = UI + 'player/PlayerSheetsKt'
    method = 'PlayerSheets_0pPyTCo$lambda$1$12(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Landroidx/compose/foundation/layout/ColumnScope;Landroidx/compose/runtime/Composer;I)Lkotlin/Unit;'
    change('ui', sheets, method,
           '    if-ne v4, v9, :cond_52\n',
           '    if-eq v4, v9, :cond_76\n\n'
           '    const/4 v5, 0x3\n\n'
           '    if-ne v4, v5, :cond_52\n', 'modern_choices_filter_3')
    change('ui', UI + 'live/LivePlayerKt', '<clinit>()V',
           '    filled-new-array {v2, v0, v1}, [Ljava/lang/String;\n',
           '    const-string v3, "MPV"\n\n'
           '    filled-new-array {v2, v0, v1, v3}, [Ljava/lang/String;\n', 'live_choices_index_3')

    if host_tree is not None:
        bootstrap = BASE + 'mobile/bootstrap/CapabilityBootstrap'
        method = 'rejectOptionalPlayer(Ljava/lang/String;Ljava/lang/Throwable;)Z'
        change('host', bootstrap, method,
               '    if-eqz v0, :cond_4b\n\n'
               '    instance-of v0, p1, Ljava/io/IOException;\n',
               '    if-nez v0, :mpv_optional_exception\n\n'
               '    const-string v0, "mpv"\n\n'
               '    invoke-virtual {v0, p0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
               '    move-result v0\n\n    if-eqz v0, :cond_4b\n\n'
               '    :mpv_optional_exception\n'
               '    instance-of v0, p1, Ljava/io/IOException;\n', 'optional_player_mpv')
        change('host', bootstrap, method,
               '    const-string v3, "IJK \\u51c6\\u5907\\u5931\\u8d25\\uff1a"\n\n'
               '    invoke-direct {v2, v3}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V\n',
               '    const-string v3, " \\u51c6\\u5907\\u5931\\u8d25\\uff1a"\n\n'
               '    invoke-direct {v2, p0}, Ljava/lang/StringBuilder;-><init>(Ljava/lang/String;)V\n\n'
               '    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n',
               'optional_player_diagnostic_id')
        change('host', bootstrap, method,
               '    const-string v0, "Rejected IJK during startup"\n',
               '    const-string v0, "Rejected optional player during startup"\n',
               'optional_player_log')

    report = []
    for key, (path, before, after) in files.items():
        if before == after:
            raise ValueError(f'{path}: unchanged after declared edits')
        report.append({'component': key[0], 'path': key[1],
                       'beforeSha256': hashlib.sha256(before.encode('utf-8')).hexdigest(),
                       'afterSha256': hashlib.sha256(after.encode('utf-8')).hexdigest(),
                       'edits': edits[key]})
    if not dry_run:
        for path, before, after in files.values():
            temporary = path.with_suffix('.mpv-tmp')
            temporary.write_text(after, encoding='utf-8')
            os.replace(temporary, path)  # Detach any hardlink from the pristine tree.
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core-smali', required=True, type=Path)
    parser.add_argument('--ui-smali', required=True, type=Path)
    parser.add_argument('--host-smali', type=Path, help='Also patch optional-player startup failure handling')
    parser.add_argument('--check', action='store_true', help='Validate anchors without writing smali')
    parser.add_argument('--report', type=Path, help='Write the per-file change report')
    args = parser.parse_args()
    changes = patch_trees(args.core_smali, args.ui_smali, args.check, args.host_smali)
    result = {'engine': 3, 'factory': FACTORY, 'dryRun': args.check, 'files': changes,
              'reassemble': ['core/classes.dex', 'ui/classes.dex'] +
                            (['host/classes.dex'] if args.host_smali else [])}
    text = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text, encoding='utf-8')
    print(text, end='')


if __name__ == '__main__':
    main()
