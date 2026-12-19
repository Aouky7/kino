#!/usr/bin/env python3
"""Phase-one Own UI migration onto the authenticated build.20 UI.

These patches keep the upstream method body and insert only Own MPV hooks.
No S1 source compilation, packaging, or device execution happens here.
"""
from __future__ import annotations

import re
import json
from pathlib import Path
import struct
import zipfile

import patch_ui13 as prior

from patch_ui13 import S, clean, replace_once, require

PLAYER = 'Lxyz/doikki/videoplayer/player/AbstractPlayer;'
MPV = 'Lcom/koreplay/player/mpv/MpvPlayer;'
TRACK = 'Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;'
BEAN = 'Lcom/github/tvbox/osc/player/TrackInfoBean;'
CAPABILITY = 'Lcom/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap;'
HOST = 'Lcom/github/tvbox/osc/mobile/ui/player/'


def prefix(body, instructions):
    """Insert after .registers without moving parameter aliases or debug metadata."""
    require(':own_' not in body, 'Own hooks already present')
    headers = list(re.finditer(r'(?m)^    \.registers \d+\n', body))
    require(len(headers) == 1, 'Expected one register declaration')
    at = headers[0].end()
    return body[:at] + '\n' + instructions + '\n' + body[at:]


def host_call(host, method, result='V', registers='p0', parameters=None):
    parameters = S if parameters is None else parameters
    return f'    invoke-static {{{registers}}}, {HOST}{host};->{method}({parameters}){result}\n'


def patch_constructor(body):
    body = clean(body) + '\n'
    anchor = f'    iput-object v15, v0, {S}->playState$delegate:Landroidx/compose/runtime/MutableIntState;\n'
    require('mpvTracksRevision$delegate' not in body, 'Own tracks state already exists')
    fragment = ('    invoke-static {v3}, Landroidx/compose/runtime/SnapshotIntStateKt;'
                '->mutableIntStateOf(I)Landroidx/compose/runtime/MutableIntState;\n'
                '    move-result-object v15\n'
                f'    iput-object v15, v0, {S}->mpvTracksRevision$delegate:Landroidx/compose/runtime/MutableIntState;\n')
    return replace_once(body, anchor, anchor + fragment)


def patch_subtitle_lifecycle(identity, body):
    """Keep build.20 external subtitle, audio-only geometry and position saving."""
    body = clean(body) + '\n'
    if identity == 'bindSubtitle()V':
        fragment = (f'    invoke-direct {{p0}}, {S}->bindMpvTracks()V\n'
                    + f'    iget-object v0, p0, {S}->subtitleView:Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;\n'
                    + f'    iget-object v1, p0, {S}->exoSubtitleView:{HOST}MobileSubtitleView;\n'
                    + f'    iget-object v2, p0, {S}->request:Lcom/github/tvbox/osc/mobile/data/PlayRequest;\n'
                    + host_call('MpvSubtitleHost', 'bind', 'Z', 'p0, v0, v1, v2',
                                S + 'Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;'
                                + HOST + 'MobileSubtitleView;Lcom/github/tvbox/osc/mobile/data/PlayRequest;')
                    + '    move-result v0\n'
                    '    if-eqz v0, :own_bind_upstream\n'
                    '    return-void\n    :own_bind_upstream\n')
    elif identity == 'updateSubtitleVisibility()V':
        fragment = (host_call('MpvSubtitleHost', 'visibility', 'Z')
                    + '    move-result v0\n'
                    '    if-eqz v0, :own_visibility_upstream\n'
                    '    return-void\n    :own_visibility_upstream\n')
    elif identity == 'clearSubtitleOutput()V':
        fragment = host_call('MpvSubtitleHost', 'clear')
    elif identity == 'syncVideoSize()V':
        fragment = host_call('CaptionViewport', 'update')
    elif identity == 'releasePlayer()V':
        fragment = (host_call('MpvAudioHost', 'clear')
                    + host_call('MpvSubtitleHost', 'clear')
                    + f'    invoke-direct {{p0}}, {S}->clearMpvTracks()V\n')
    else:
        raise ValueError('Unreviewed lifecycle seam: ' + identity)
    require(fragment not in body, 'Own lifecycle hook already exists')
    patched = prefix(body, fragment)
    require(patched.replace('\n' + fragment + '\n', '', 1) == body,
            'Lifecycle patch changed upstream instructions')
    return patched


def patch_select_track(body):
    """Use only dead v1/v7/v8 scratch slots; preserve position and isPlaying v4..v6."""
    body = clean(body) + '\n'
    require(':own_' not in body, 'Own track hooks already present')
    require('    .registers 12\n' in body, 'selectTrack register layout changed')
    pause = f'    invoke-virtual {{v3}}, {PLAYER}->pause()V\n'
    require(body.count(pause) == 1 and '    :cond_5a\n    :goto_5a\n' in body,
            'selectTrack pause/join anchors changed')
    require('move-result-wide v4\n' in body and 'move-result v6\n' in body,
            'selectTrack saved position/play state layout changed')
    require(f'{PLAYER}JZ)V' in body, 'build.20 resume callback no longer retains play state')
    select = (host_call('MpvSubtitleHost', 'select', 'Z', 'p0, p1, p2', S + TRACK + BEAN)
              + '    move-result v0\n'
              '    if-eqz v0, :own_select_upstream\n'
              '    return-void\n    :own_select_upstream\n')
    # No live upstream register is overwritten before its next assignment.
    branch = ('    const-string v1, "mpv"\n'
              f'    invoke-static {{v1}}, {CAPABILITY}->hasCapability(Ljava/lang/String;)Z\n'
              '    move-result v1\n'
              '    if-eqz v1, :own_select_standard\n'
              f'    instance-of v1, v3, {MPV}\n'
              '    if-eqz v1, :own_select_standard\n'
              '    move-object v1, v3\n'
              f'    check-cast v1, {MPV}\n'
              f'    sget-object v7, {TRACK}->Audio:{TRACK}\n'
              '    if-ne p1, v7, :own_select_video\n'
              '    const/4 v7, 0x1\n'
              '    goto :own_select_ready\n'
              '    :own_select_video\n'
              f'    sget-object v7, {TRACK}->Video:{TRACK}\n'
              '    if-ne p1, v7, :cond_5a\n'
              '    const/4 v7, 0x2\n'
              '    :own_select_ready\n'
              f'    iget v8, p2, {BEAN}->trackId:I\n'
              f'    invoke-virtual {{v1, v7, v8}}, {MPV}->selectTrack(II)V\n'
              '    goto :goto_5a\n'
              '    :own_select_standard\n')
    null_join = '    :cond_f\n'
    patched = replace_once(body, null_join, null_join + select)
    patched = replace_once(patched, pause, pause + branch)
    require(patched.replace(select, '', 1).replace(branch, '', 1) == body,
            'selectTrack patch changed upstream instructions')
    return patched


OPEN = 'Lcom/koreplay/plugins/open/OpenPlayers;'


def engine_name(body, register, constant, alternative):
    pattern = (r'    if-ne ' + register + ', ' + constant + r', (:\w+)\n'
               r'    const-string ' + register + r', "IJK"\n'
               r'    goto (:\w+)\n    \1\n'
               r'    const-string ' + register + ', "' + alternative + r'"\n    \2\n')
    matches = list(re.finditer(pattern, body))
    require(len(matches) == 1, 'Expected one reviewed engine-name branch')
    match = matches[0]
    replacement = (f'    invoke-static {{{register}}}, {OPEN}->name(I)Ljava/lang/String;\n'
                   f'    move-result-object {register}\n')
    return body[:match.start()] + replacement + body[match.end():]


def patch_play(body):
    body = clean(body) + '\n'
    body = prefix(body, host_call('MpvAudioHost', 'clear'))
    pattern = (r'    if-ne v4, v5, (:\w+)\n'
               r'    const-string v4, "ijk"\n    goto (:\w+)\n    \1\n'
               r'    const-string v4, "media3"\n    \2\n'
               r'    invoke-static \{v4\}, ' + re.escape(CAPABILITY)
               + r'->hasCapability\(Ljava/lang/String;\)Z\n')
    matches = list(re.finditer(pattern, body))
    require(len(matches) == 1, 'Expected one reviewed capability branch')
    match = matches[0]
    body = body[:match.start()] + f'    invoke-static {{v4}}, {OPEN}->isAvailable(I)Z\n' + body[match.end():]
    body = engine_name(body, 'p1', 'v5', 'Exo')
    anchor = '    invoke-static {v4}, Lcom/github/tvbox/osc/util/PlayerHelper;->updateCfg(Lxyz/doikki/videoplayer/player/VideoView;)V\n'
    fragment = ('    :own_cfg_start\n' + anchor + '    :own_cfg_end\n'
                '    .catch Ljava/lang/IllegalStateException; {:own_cfg_start .. :own_cfg_end} :own_cfg_error\n'
                '    goto :own_cfg_done\n    :own_cfg_error\n'
                '    move-exception v4\n'
                f'    invoke-virtual {{p0}}, {S}->getEngine()I\n'
                '    move-result v8\n    const/16 v9, 0x64\n'
                '    if-ge v8, v9, :own_cfg_message\n    throw v4\n'
                '    :own_cfg_message\n'
                '    invoke-virtual {v4}, Ljava/lang/Throwable;->getMessage()Ljava/lang/String;\n'
                '    move-result-object v4\n'
                f'    invoke-virtual {{p0, v4}}, {S}->setMessage(Ljava/lang/String;)V\n'
                '    const/4 v2, 0x0\n'
                f'    invoke-virtual {{p0, v2}}, {S}->setPlaying(Z)V\n'
                '    return-void\n    :own_cfg_done\n')
    return replace_once(body, anchor, fragment)


def patch_info(identity, body):
    body = clean(body) + '\n'
    require(':own_' not in body, 'Own information hooks already present')
    if identity == 'diagnosticReport()Ljava/lang/String;':
        body = engine_name(body, 'v4', 'v5', 'EXO')
        anchor = r'    const-string v4, "\n\u3010\u5f71\u7247\u3011"' + '\n'
        fragment = (f'    invoke-direct {{p0}}, {S}->mpvDecoderInfo()Ljava/lang/String;\n'
                    '    move-result-object v4\n    if-eqz v4, :own_report_audio\n'
                    + r'    const-string v7, "\n\u3010MPV \u89c6\u9891\u89e3\u7801\u3011"' + '\n'
                    '    invoke-virtual {v2, v7}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n'
                    '    invoke-virtual {v2, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;\n'
                    '    :own_report_audio\n'
                    + host_call('MpvAudioHost', 'appendReport', registers='p0, v2',
                                parameters=S + 'Ljava/lang/StringBuilder;'))
    elif identity == 'playerInfo()Ljava/util/List;':
        body = engine_name(body, 'v6', 'v7', 'EXO')
        anchor = f'    invoke-virtual {{v0, v1}}, {S}->installedExo({PLAYER})Lcom/github/tvbox/osc/player/ExoPlayer;\n'
        fragment = (f'    invoke-direct {{v0}}, {S}->mpvDecoderInfo()Ljava/lang/String;\n'
                    '    move-result-object v3\n    if-eqz v3, :own_info_audio\n'
                    '    new-instance v4, Ljava/util/ArrayList;\n'
                    '    invoke-direct {v4, v2}, Ljava/util/ArrayList;-><init>(Ljava/util/Collection;)V\n'
                    + r'    const-string v5, "MPV \u89c6\u9891\u89e3\u7801"' + '\n'
                    '    invoke-static {v5, v3}, Lkotlin/TuplesKt;->to(Ljava/lang/Object;Ljava/lang/Object;)Lkotlin/Pair;\n'
                    '    move-result-object v3\n'
                    '    invoke-interface {v4, v3}, Ljava/util/Collection;->add(Ljava/lang/Object;)Z\n'
                    '    move-object v2, v4\n    const/4 v5, 0x0\n'
                    '    :own_info_audio\n'
                    + host_call('MpvAudioHost', 'appendInfo', 'Ljava/util/List;', 'v0, v2',
                                S + 'Ljava/util/List;')
                    + '    move-result-object v2\n')
    else:
        raise ValueError('Unreviewed information seam: ' + identity)
    return replace_once(body, anchor, fragment + anchor)


SESSION = prior.P + 'PlayerSession.smali'
SETTINGS = prior.P + 'PlayerSettingsSheetKt.smali'
SHEETS = prior.P + 'PlayerSheetsKt.smali'
PLAYBACK = 'com/github/tvbox/osc/mobile/ui/settings/PlaybackSettingScreenKt.smali'
TRACK_METHOD = 'selectTrack(' + TRACK + BEAN + ')V'
SESSION_CONFLICTS = {
    '<init>(Landroid/content/Context;)V', 'bindSubtitle()V', 'clearSubtitleOutput()V',
    'releasePlayer()V', 'syncVideoSize()V', 'updateSubtitleVisibility()V', TRACK_METHOD,
    'play(Lcom/github/tvbox/osc/mobile/data/PlayRequest;)V',
    'diagnosticReport()Ljava/lang/String;', 'playerInfo()Ljava/util/List;',
}
CLASSIC = prior.P + 'PlayerHostKt.smali'
CINEMA = prior.P + 'PlayerChromeCinemaKt.smali'
CINEMA_RENDER = '$r8$lambda$k-qk977HjuXKF-xsS1Ocv-kmC0M('


def patch_session(identity, body):
    require(identity in SESSION_CONFLICTS, 'Unreviewed session conflict: ' + identity)
    if identity.startswith('<init>'):
        return patch_constructor(body)
    if identity == TRACK_METHOD:
        return patch_select_track(body)
    if identity.startswith('play('):
        return patch_play(body)
    if identity.startswith(('playerInfo(', 'diagnosticReport(')):
        return patch_info(identity, body)
    return patch_subtitle_lifecycle(identity, body)


def patch_subtitle_sheet(body):
    body = clean(body) + '\n'
    require(body.count('->getExternalTextTracks$app_mobile()') == 1,
            'build.20 external subtitle track list missing')
    require('MpvSubtitleRow;->render' not in body, 'MPV subtitle row already exists')
    anchor = '    :cond_5a\n'
    require(anchor + f'    invoke-virtual {{v0}}, {S}->getSubtitleOn()Z\n' in body,
            'Subtitle sheet execution/composer anchor changed')
    fragment = f'    invoke-static {{v0, v11}}, {HOST}MpvSubtitleRow;->render({S}{prior.C})V\n'
    return replace_once(body, anchor, anchor + fragment)


def patch_decoder_panel(body):
    """The old $44$1 became $50$1; keep the official callbacks and EXO settings."""
    body = clean(body) + '\n'
    require('MpvDecoderSettings;' not in body and ':own_decoder_' not in body,
            'Decoder panel already patched')
    require('    .registers 28\n' in body and '    move-object/from16 v6, p10\n' in body,
            'Decoder panel register layout changed')
    anchor = '    :cond_a5\n'
    require(anchor + '    const v1, -0x80738\n' in body and '    :goto_167\n' in body,
            'Decoder branch/join changed')
    fragment = ('    const/4 v2, 0x3\n    if-ne v1, v2, :own_decoder_exo\n'
                '    const-string v2, "mpv"\n'
                f'    invoke-static {{v2}}, {CAPABILITY}->hasCapability(Ljava/lang/String;)Z\n'
                '    move-result v2\n    if-eqz v2, :own_decoder_done\n'
                '    invoke-static {v6}, Lcom/github/tvbox/osc/mobile/ui/settings/MpvDecoderSettings;'
                '->render(Landroidx/compose/runtime/Composer;)V\n'
                '    :own_decoder_done\n    goto/16 :goto_167\n'
                '    :own_decoder_exo\n    const/4 v2, 0x2\n'
                '    if-eq v1, v2, :own_decoder_standard\n    goto/16 :goto_167\n'
                '    :own_decoder_standard\n')
    return replace_once(body, anchor, anchor + fragment)


def patch_decoder_choices(body):
    body = clean(body) + '\n'
    require('OpenPlayers;->choices()' not in body, 'Open player choices already present')
    pattern = (r'    const/4 p1, 0x2\n.*?'
               r'    invoke-static \{p1\}, Lkotlin/collections/CollectionsKt__CollectionsKt;'
               r'->listOf\(\[Ljava/lang/Object;\)Ljava/util/List;\n')
    matches = list(re.finditer(pattern, body, re.S))
    require(len(matches) == 1, 'Expected one built-in engine choices list')
    match = matches[0]
    require(match.group().count('->to(') == 2 and '"EXO"' in match.group() and '"IJK"' in match.group(),
            'Built-in choices content changed')
    return body[:match.start()] + f'    invoke-static {{}}, {OPEN}->choices()Ljava/util/List;\n' + body[match.end():]


def classic_progress(body):
    body = clean(body) + '\n'
    slider = '->ProSlider-tKpqrxE('
    require(body.count(slider) == 1, 'Expected one build.20 fullscreen classic slider')
    require(body.startswith('.method public static final FullscreenChrome-U_3PxOE('),
            'Classic fullscreen entry signature changed')
    call = body.index(slider)
    anchor = '    invoke-static/range {v100 .. v100}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F\n'
    start = body.rindex(anchor, 0, call)
    end_node = f'    invoke-interface {{v7}}, {prior.C}->endNode()V\n'
    end = body.index(end_node, call) + len(end_node)
    region = body[start:end]
    require(region.count('->TimeLabel(') == 2 and region.count('->rowMeasurePolicy(') == 1,
            'Classic progress subtree must be one row with both time labels')
    require('    invoke-virtual/range {p1 .. p1}, ' + S + '->getDuration()J' in region,
            'Classic session register changed')
    # v0 was null at the row entry; v2/v6 are read by the following spacer/row.
    restore = '    const/4 v2, 0x6\n    const/16 v6, 0x30\n'
    result = prior.guarded_region(body, start, end, 'p1', 'v7', 'classic20', restore)
    branch = '    if-eqz v0, :own_progress_classic20\n'
    return replace_once(result, branch, branch + '    const/4 v0, 0x0\n')


def cinema_progress(body):
    body = clean(body) + '\n'
    require(body.splitlines()[0].split()[-1].startswith(CINEMA_RENDER),
            'Cinema fullscreen render callback changed')
    slider = '->Scrubber-xI7PXdU('
    require(body.count(slider) == 1, 'Expected one build.20 cinema scrubber')
    call = body.index(slider)
    end_node = f'    invoke-interface {{v7}}, {prior.C}->endNode()V\n'
    start = body.rindex(end_node, 0, call) + len(end_node)
    end = body.index(end_node, call) + len(end_node)
    region = body[start:end]
    require(region.count('->TimeText-UHDvu9o(') == 2 and region.count('->rowMeasurePolicy(') == 1,
            'Cinema progress subtree must include both time labels')
    require('    invoke-virtual {v10}, ' + S + '->getDuration()J' in region,
            'Cinema session register changed')
    return prior.guarded_region(body, start, end, 'v10', 'v7', 'cinema20')


def merge_trees(original, own, upstream):
    """Merge the 37 measured Own deltas, without invoking any S1 source stage."""
    require(not original.keys() - own.keys(), 'Own deleted a baseline UI class')
    require(own.keys() - original.keys() == prior.OWN_HELPERS, 'Own-only helper class set changed')
    result, rows, seen = dict(upstream), [], {}
    for name in sorted(original.keys() & own.keys()):
        if original[name] == own[name]:
            continue
        # Compiler callbacks remain official; actual carried references are checked separately.
        require('$$ExternalSynthetic$kp$' not in name, 'Unreviewed Own callback modification: ' + name)
        require(name in upstream, 'Upstream removed an Own-modified class: ' + name)
        old, ours, theirs = (prior.methods(t[name]) for t in (original, own, upstream))
        require(not old.keys() - ours.keys(), 'Own removed a baseline method: ' + name)
        replacements, additions = {}, []
        for identity, match in sorted(ours.items()):
            before = old[identity].group() if identity in old else None
            body = match.group()
            if before == body:
                continue
            seen[name] = seen.get(name, 0) + 1
            target, mode = identity, 'own-method'
            if name == CLASSIC and identity.startswith('FullscreenChrome-4y9YqzQ('):
                continue
            if name == CINEMA and identity.startswith('CinemaFullscreenChrome-JLIJb5c('):
                continue
            if name == PLAYBACK and identity.startswith('PlaybackSettingScreen$lambda$44$1('):
                target = identity.replace('$lambda$44$1(', '$lambda$50$1(', 1)
                patch = patch_decoder_panel
            elif name == PLAYBACK and identity.startswith('PlaybackSettingScreen$lambda$44$1$1('):
                target = identity.replace('$lambda$44$1$1(', '$lambda$50$1$1(', 1)
                patch = patch_decoder_choices
            else:
                patch = None
            current = theirs[target].group() if target in theirs else None
            if before is None:
                require(name == SESSION and identity in {'bindMpvTracks()V', 'clearMpvTracks()V',
                                                        'mpvDecoderInfo()Ljava/lang/String;'},
                        'Unreviewed Own method addition: ' + identity)
                require(current is None, 'Own added method collides upstream: ' + identity)
                merged, mode = body, 'own-added-method'
                additions.append(body)
            else:
                require(current is not None, 'Own target missing upstream: ' + target)
                require(before.splitlines()[0] == body.splitlines()[0], 'Own declaration changed: ' + identity)
                if patch:
                    merged, mode = patch(current), 'upstream-renamed-settings-with-own-hook'
                else:
                    require(current.splitlines()[0] == body.splitlines()[0], 'Upstream declaration changed: ' + identity)
                    if name == SESSION and identity in SESSION_CONFLICTS:
                        merged, mode = patch_session(identity, current), 'upstream-body-with-own-session-hooks'
                    elif name == SETTINGS and identity.startswith('PlayerSettingsPanel_fPzlwME$lambda$5$1('):
                        merged, mode = prior.merge_settings(before, body, current), 'own-method-plus-upstream-label'
                    elif name == SHEETS and identity.startswith('SubtitleSheetContent('):
                        merged, mode = patch_subtitle_sheet(current), 'upstream-external-subtitles-with-own-row'
                    else:
                        require(clean(before) == clean(current), 'Unreviewed three-way UI conflict: ' + name + '->' + identity)
                        merged = body
                replacements[target] = merged
            rows.append({'class': name, 'method': target, 'ownMethod': identity, 'resolution': mode,
                         'originalSha256': prior.text_sha(before) if before is not None else None,
                         'ownSha256': prior.text_sha(body),
                         'upstreamSha256': prior.text_sha(current) if current is not None else None,
                         'mergedCanonicalSha256': prior.text_sha(prior.canonical_method(merged))})
        text = prior.METHOD.sub(lambda m: replacements.get(m.group().splitlines()[0].split()[-1], m.group()), upstream[name])
        shell_old, shell_own = prior.METHOD.sub('', original[name]), prior.METHOD.sub('', own[name])
        field = prior.ADDED_FIELDS.get(name)
        if field:
            require(field not in text, 'Own field already exists upstream')
            shell_own = replace_once(shell_own, field, '')
            if name == prior.P + 'PlayerSheet.smali':
                anchor = '.field public static final enum None:'
                at = text.index(anchor)
            else:
                at = prior.METHOD.search(text).start()
            text = text[:at] + field + '\n\n' + text[at:]
        require(clean(shell_old) == clean(shell_own), 'Unreviewed Own class metadata change: ' + name)
        if additions:
            text += '\n\n' + '\n\n'.join(additions) + '\n'
        result[name] = text
    require(seen == prior.OWN_METHOD_COUNTS, 'Own method migration inventory changed: ' + repr(seen))
    for name in sorted(prior.OWN_HELPERS):
        require(name not in upstream, 'Own helper collides upstream: ' + name)
        result[name] = own[name]
    require('mediaHistoryApi' not in result[SESSION], 'Retired mediaHistoryApi was reintroduced')
    for name, prefix, patch in ((CLASSIC, 'FullscreenChrome-U_3PxOE(', classic_progress),
                                (CINEMA, CINEMA_RENDER, cinema_progress)):
        selected = [(i, m) for i, m in prior.methods(result[name]).items() if i.startswith(prefix)]
        require(len(selected) == 1, 'Fullscreen progress target changed: ' + name)
        identity, match = selected[0]
        before, after = match.group(), patch(match.group())
        result[name] = replace_once(result[name], before, after)
        rows.append({'class': name, 'method': identity, 'resolution': 'upstream-fullscreen-subtree-with-mode2-gate',
                     'upstreamSha256': prior.text_sha(before),
                     'mergedCanonicalSha256': prior.text_sha(prior.canonical_method(after))})
    result[prior.WINDOW_LAYOUT], legacy = prior.add_legacy_layout(result[prior.WINDOW_LAYOUT])
    rows.extend(legacy)
    return result, rows


CALLBACK = re.compile(r'L[^;\s]*\$\$ExternalSynthetic\$kp\$[^;\s]+;')


def check_callbacks(own, upstream, merged, migrations):
    """A carried callback must mean the same thing, not merely have the same ABI."""
    references = set()
    for row in migrations:
        if row['resolution'] in {'own-method', 'own-added-method', 'own-method-plus-upstream-label'}:
            references.update(CALLBACK.findall(prior.methods(merged[row['class']])[row['method']].group()))
    for name in prior.OWN_HELPERS:
        references.update(CALLBACK.findall(merged[name]))
    rows = []
    targets = {(row['class'], row['method']) for row in migrations}
    for owner in sorted(references):
        name = owner[1:-1] + '.smali'
        require(name in own and name in upstream, 'Carried callback missing upstream: ' + owner)
        require(prior.class_shape(own[name]) == prior.class_shape(upstream[name]),
                'Carried callback changed semantics: ' + owner)
        require(merged[name] == upstream[name], 'Official callback was overwritten: ' + owner)
        delegated = []
        for target in re.findall(r'(?m)^\s+invoke-static(?:/range)? \{[^}\n]*\}, (L[^;]+;)->([^\n]+)', upstream[name]):
            target_name, identity = target[0][1:-1] + '.smali', target[1]
            require(target_name in merged and identity in prior.methods(merged[target_name]),
                    'Callback target missing: ' + '->'.join(target))
            actual = prior.methods(upstream[target_name])[identity].group()
            before = prior.methods(own[target_name]).get(identity) if target_name in own else None
            adapted = (target_name, identity) in targets
            require(before is not None and (adapted or prior.canonical_method(before.group()) == prior.canonical_method(actual)),
                    'Carried callback target needs adaptation: ' + '->'.join(target))
            delegated.append({'owner': target[0], 'method': identity, 'migratedTarget': adapted,
                              'upstreamCanonicalSha256': prior.text_sha(prior.canonical_method(actual))})
        rows.append({'owner': owner, 'canonicalSha256': prior.text_sha(json.dumps(prior.class_shape(upstream[name]), sort_keys=True)),
                     'officialBodyPreserved': True, 'targets': delegated})
    return {'carriedCallbackClasses': len(rows), 'classes': rows, 'changedCallbacksUsed': []}


def unresolved_internal(facts):
    """Resolve members through actual UI inheritance; external parents are reported."""
    classes, members = {}, set()
    for row in facts['symbols']:
        parts = row.split('|')
        if parts[0] == 'C':
            classes[parts[1]] = [parts[3], *filter(None, parts[4].split(','))]
        else:
            members.add('|'.join(parts[:2]))
    missing, boundaries = set(), set()
    object_methods = {'getClass()Ljava/lang/Class;', 'hashCode()I', 'equals(Ljava/lang/Object;)Z',
                      'toString()Ljava/lang/String;', 'notify()V', 'notifyAll()V', 'wait()V',
                      'wait(J)V', 'wait(JI)V', 'clone()Ljava/lang/Object;', 'finalize()V'}
    for reference in facts['references']:
        if not reference.startswith(('M|', 'F|')):
            continue
        kind, target = reference.split('|', 1)
        owner, member = target.split('->', 1)
        if owner not in classes:
            if owner.startswith('Lcom/github/tvbox/osc/mobile/ui/'):
                missing.add(reference)
            continue
        pending, seen, boundary, resolved = [owner], set(), False, False
        while pending:
            current = pending.pop()
            if current in seen:
                continue
            seen.add(current)
            if kind + '|' + current + '->' + member in members:
                resolved = True
                break
            if member.startswith('<init>('):
                continue
            if current == 'Ljava/lang/Object;' and kind == 'M' and member in object_methods:
                resolved = True
                break
            if current in classes:
                pending.extend(classes[current])
            elif current != 'Ljava/lang/Object;':
                boundary = True
        if not resolved:
            (boundaries if boundary else missing).add(reference)
    return missing, boundaries


def check_references(before, after):
    old_missing, old_boundaries = unresolved_internal(before)
    missing, boundaries = unresolved_internal(after)
    introduced = missing - old_missing
    require(not introduced, 'New unresolved UI reference: ' + ', '.join(sorted(introduced)[:8]))
    retired = {row for row in after['references'] | after['symbols'] if 'mediaHistoryApi' in row or 'access$getMediaHistoryApi$p' in row}
    require(not retired, 'Retired mediaHistoryApi reference returned')
    return {'newUnresolvedInternalReferences': [], 'inheritedUnresolvedReferences': sorted(missing),
            'externalParentBoundaries': sorted(boundaries),
            'newExternalParentBoundaries': sorted(boundaries - old_boundaries),
            'introducedReferences': sorted(after['references'] - before['references']),
            'scope': 'Actual UI member IDs including Own helpers; final cross-provider closure is a packaging gate.'}


INPUT_SHA = dict(prior.INPUT_SHA, upstream='5181715db5b282909472b2a327e84effa6e8c6a89e797741a4a8e1a8f0e922d2')


def checked_inputs(preparation, work):
    from prepare_build13 import official_payload
    record_path = preparation / 'input-record.json'
    record = json.loads(record_path.read_text())
    require(record.get('status') == 'PASS', 'Preparation did not pass')
    original_meta, _, original, auth = official_payload(preparation / 'original/ui.koreplugin', 'ui')
    require(auth.get('rsa_signature') is True and auth.get('aesGcmVerified') is True,
            'Original UI authentication differs')
    require(prior.digest(original['classes.dex']) == INPUT_SHA['original'], 'Original UI identity differs')
    original_path = work / 'original.dex'
    require(not original_path.exists(), 'Original UI output must be fresh')
    original_path.write_bytes(original['classes.dex'])
    sources = {'original': original_path}
    for branch, group in (('own', 'own-ui'), ('upstream', 'new-ui')):
        path = preparation / group / 'classes.dex'
        row = record['payloads'][group]
        require(prior.digest(path.read_bytes()) == row['dexSha256'] == INPUT_SHA[branch],
                'Pinned UI identity differs: ' + branch)
        require(row.get('aesGcmVerified') is True and row.get('rsa_signature', row.get('rsaSignatureVerified')) is True,
                'Prepared UI authentication differs: ' + branch)
        sources[branch] = path
    return sources, {'path': str(record_path), 'sha256': prior.digest(record_path.read_bytes()),
                     'originalAuthentication': auth}


def split_retired(missing, retired_owners):
    """Split lost declarations into the retired owners a batch reports and the rest.

    A phase B UI batch may swap an R8 synthetic class for a named one: the synthetic rows leave
    the DEX by construction and are reported, while every other lost declaration still has to
    fail closed in the caller.
    """
    retired = {row for row in missing
               if row.split('|', 2)[1].split('->', 1)[0] in retired_owners}
    return missing - retired, retired


def build_dex(ctx, preparation, *, s1_batches=()):
    """Return (DEX bytes, report).

    `s1_batches` selects build.20 S1 UI replay batches (see tools/s1_ui20.py).
    The default stays the phase-one build with no S1 source path.
    """
    work, preparation, out = Path(ctx.work).resolve(), Path(preparation).resolve(), Path(ctx.out).resolve()
    require(not (work == preparation or work.is_relative_to(preparation) or preparation.is_relative_to(work)),
            'UI work overlaps preparation')
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    require(not any((work / name).exists() for name in
                    ('classes.dex', 'original.dex', 'original-smali', 'own-smali', 'upstream-smali', 'merged-smali', 'readback-smali')),
            'UI work paths must be fresh')
    report_path = out / 'ui20-build.json'
    require(not report_path.exists(), 'UI report must be fresh')
    report = {'schemaVersion': 1, 'status': 'FAIL', 'phase1Only': not s1_batches,
              's1SourcesUsed': bool(s1_batches), 's1Batches': list(s1_batches), 's1': None,
              'deviceTestsExecuted': False, 'privateSigningKeysRead': False}
    start = len(ctx.commands)
    try:
        sources, preparation_record = checked_inputs(preparation, work)
        signer = json.loads((Path(ctx.archive) / 'signer-public.json').read_text())['certificate_sha256']
        source_files = [Path(__file__), Path(prior.__file__), prior.ROOT / 'tools/patch_core13.py',
                        prior.ROOT / 'rewrite_dex.py', prior.ROOT / 'binary_patch.py',
                        prior.ROOT / 'mpv-channel/package_subtitles.py', prior.ROOT / 'verify_dex_order.py']
        source_hashes = {str(path): prior.digest(path.read_bytes()) for path in source_files}
        tool_hashes = {}
        for name in ('smali', 'baksmali'):
            actual = prior.digest(Path(ctx.tools[name]).read_bytes())
            require(actual == ctx.manifest['tools'][name]['sha256'], 'Pinned UI tool changed: ' + name)
            tool_hashes[name] = actual
        trees, normalization = {}, {}
        for branch, dex in sources.items():
            folder = work / (branch + '-smali')
            # Only upstream is emitted whole: the authenticated old DEXes supply the fixed delta owners.
            selected = set(prior.OWN_METHOD_COUNTS) | {prior.WINDOW_LAYOUT}
            if branch == 'own':
                selected |= prior.OWN_HELPERS
            selection = ['--classes', ','.join('L' + name[:-6] + ';' for name in sorted(selected))] if branch != 'upstream' else []
            ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', *selection, '-o', folder, dex],
                    'ui20-disassemble-' + branch, expected=0)
            trees[branch], normalization[branch] = prior.normalize_tree(prior.read_tree(folder), signer)
        merged, migrations = merge_trees(trees['original'], trees['own'], trees['upstream'])
        if s1_batches:
            import s1_ui20
            merged, report['s1'] = s1_ui20.apply(ctx, work, merged, s1_batches)
            migrations = list(migrations) + report['s1']['methodMigrations']
        retired = s1_ui20.retired_owners(s1_batches) if s1_batches else ()
        report['preservation'] = prior.check_preservation(trees['upstream'], merged, migrations,
                                                         retired)
        carried = set()
        for row in migrations:
            if row['resolution'] in {'own-method', 'own-added-method', 'own-method-plus-upstream-label'}:
                carried.update(CALLBACK.findall(prior.methods(merged[row['class']])[row['method']].group()))
        for name in prior.OWN_HELPERS:
            carried.update(CALLBACK.findall(merged[name]))
        callback_folder = work / 'own-callback-smali'
        require(not callback_folder.exists(), 'Own callback audit path must be fresh')
        if carried:
            ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '--classes', ','.join(sorted(carried)),
                     '-o', callback_folder, sources['own']], 'ui20-disassemble-own-callbacks', expected=0)
            callbacks, _ = prior.normalize_tree(prior.read_tree(callback_folder), signer)
            trees['own'].update(callbacks)
        report['callbackClosure'] = check_callbacks(trees['own'], trees['upstream'], merged, migrations)
        stage = work / 'merged-smali'
        for name, text in merged.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8')
        output = work / 'classes.dex'
        ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', output, stage],
                'ui20-assemble', expected=0)
        require(output.is_file() and output.read_bytes().startswith(b'dex\n'), 'Assembler emitted no UI DEX')
        blob = output.read_bytes()
        before = prior.dex_facts(sources['upstream'].read_bytes(), 'upstream-ui20')
        after = prior.dex_facts(blob, 'candidate-ui20')
        added_owners, retired_owners = set(), set()
        if s1_batches:
            import s1_ui20
            added_owners = {'L' + name + ';' for name in s1_ui20.added_owners(s1_batches)}
            retired_owners = {'L' + name + ';' for name in s1_ui20.retired_owners(s1_batches)}
        missing = before['symbols'] - after['symbols']
        # A phase B UI batch may retire the R8 synthetic class a body used to call: those rows
        # leave the DEX by construction, so they are accounted for instead of failing the
        # preservation check.  Every other lost declaration still fails closed.
        missing, retired_rows = split_retired(missing, retired_owners)
        report['missingDeclarations'] = sorted(missing)
        report['retiredDeclarations'] = sorted(retired_rows)
        require(not missing, 'UI20 lost upstream declarations: ' + ', '.join(sorted(missing)[:8]))
        added = after['symbols'] - before['symbols']
        allowed = {'L' + name[:-6] + ';' for name in prior.OWN_HELPERS | set(prior.ADDED_FIELDS) | {prior.WINDOW_LAYOUT}}
        allowed |= added_owners
        if 'S1-3' in s1_batches:
            allowed |= {'L' + name[:-6] + ';' for name in prior.LINE_STORE_OWNERS}
        require(all(row.split('|', 2)[1].split('->', 1)[0] in allowed for row in added),
                'Unexpected added UI declaration owner')
        report['referenceClosure'] = check_references(before, after)
        readback = work / 'readback-smali'
        ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', readback, output],
                'ui20-readback', expected=0)
        actual = prior.read_tree(readback)
        prior.verify_readback(merged, actual)
        budget = {name: struct.unpack_from('<I', blob, offset)[0] for name, offset in
                  (('types', 64), ('protos', 72), ('fields', 80), ('methods', 88), ('classes', 96))}
        require(all(value <= 65536 for value in budget.values()), 'UI20 exceeds DEX identifier budget')
        plain = preparation / 'new-ui/plain.zip'
        with zipfile.ZipFile(plain) as archive:
            names = archive.namelist()
            require(len(names) == len(set(names)) == 28, 'Upstream UI member inventory changed')
            members = {name: archive.read(name) for name in names}
        require(prior.digest(members['classes.dex']) == INPUT_SHA['upstream'], 'Resource ZIP DEX identity differs')
        resource_hashes = {name: prior.digest(data) for name, data in members.items() if name != 'classes.dex'}
        from package_channel import zip_members
        payload = out / 'ui20-payload.zip'
        require(not payload.exists(), 'UI payload output must be fresh')
        payload.write_bytes(zip_members(dict(members, **{'classes.dex': blob})))
        with zipfile.ZipFile(payload) as archive:
            require(set(archive.namelist()) == set(names) and all(archive.read(name) == data for name, data in members.items()
                                                              if name != 'classes.dex'),
                    'UI non-DEX resources changed')
        require(all(prior.digest(path.read_bytes()) == source_hashes[str(path)] for path in source_files),
                'UI patch source changed during build')
        require(all(prior.digest(path.read_bytes()) == INPUT_SHA[branch] for branch, path in sources.items()),
                'UI input changed during build')
        report.update(status='PASS', artifact=str(output), dexSha256=prior.digest(blob), bytes=len(blob),
                      inputDexSha256=INPUT_SHA, preparation=preparation_record, sourceSha256=source_hashes,
                      toolSha256=tool_hashes, identityLiteralChanges=normalization, methodMigrations=migrations,
                      ownHelperClasses=sorted(prior.OWN_HELPERS), ownAddedFields=prior.ADDED_FIELDS,
                      classCounts={**{b: len(t) for b, t in trees.items()}, 'candidate': len(actual)},
                      addedDeclarations=sorted(added), allUpstreamDeclarationsPreserved=True,
                      fullSmaliReadbackMatches=True, budget=budget, upstreamResourceSha256=resource_hashes,
                      payloadArtifact=str(payload), payloadSha256=prior.digest(payload.read_bytes()),
                      upstreamNonDexMembersPreserved=True,
                      limitations=['Static assembly/readback, UI internal references and explicit carried callback audit; no Android/ART/media execution.',
                                   'Final host/Core/Media3/MPV cross-provider closure and signing belong to packaging.',
                                   'Original-size subtitle alignment and S1 source replay remain paused.'])
        return blob, report
    except Exception as error:
        report['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        report['commands'] = [dict(row) for row in ctx.commands[start:]]
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main(argv=None):
    import argparse
    import build as driver
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepared', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, default=prior.ROOT / 'tools/build-inputs20.json')
    args = parser.parse_args(argv)
    require(args.work.resolve().is_relative_to(Path('/tmp').resolve()), 'UI smali belongs under /tmp')
    require(not args.work.exists(), 'UI work must be fresh')
    ctx = driver.Context(driver.load_settings(manifest=args.manifest.resolve()), args.work.resolve(), args.out.resolve())
    _, report = build_dex(ctx, args.prepared)
    print(json.dumps({key: report[key] for key in ('status', 'dexSha256', 'bytes', 'classCounts', 'budget')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
