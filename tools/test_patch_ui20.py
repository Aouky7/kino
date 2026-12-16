#!/usr/bin/env python3
"""Small checks for the reviewed build.20 lifecycle and track-selection seams."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import patch_ui20 as ui


class SessionPatchTests(unittest.TestCase):
    def test_play_keeps_preload_reset_and_rethrows_builtin_engine_error(self):
        source = ('.method public final play()V\n    .registers 16\n'
                  '    const/4 v5, 0x1\n    if-ne v4, v5, :cond_16\n'
                  '    const-string v4, "ijk"\n    goto :goto_18\n'
                  '    :cond_16\n    const-string v4, "media3"\n    :goto_18\n'
                  f'    invoke-static {{v4}}, {ui.CAPABILITY}->hasCapability(Ljava/lang/String;)Z\n'
                  '    move-result v4\n    if-ne p1, v5, :cond_27\n'
                  '    const-string p1, "IJK"\n    goto :goto_29\n'
                  '    :cond_27\n    const-string p1, "Exo"\n    :goto_29\n'
                  f'    iput-boolean v2, p0, {ui.S}->preloadPreparedOnce:Z\n'
                  '    invoke-static {v4}, Lcom/github/tvbox/osc/util/PlayerHelper;->updateCfg(Lxyz/doikki/videoplayer/player/VideoView;)V\n'
                  '    return-void\n.end method\n')
        result = ui.patch_play(source)
        self.assertIn('->isAvailable(I)Z', result)
        self.assertIn('->preloadPreparedOnce:Z', result)
        self.assertIn('if-ge v8, v9, :own_cfg_message\n    throw v4', result)
        self.assertIn('const/16 v9, 0x64', result)
        self.assertIn('.catch Ljava/lang/IllegalStateException;', result)
        with self.assertRaises(ValueError):
            ui.patch_play(result)
        with self.assertRaises(ValueError):
            ui.patch_play(source.replace('->updateCfg(', '->other('))

    def test_subtitle_bind_keeps_released_four_argument_contract(self):
        source = ('.method public final bindSubtitle()V\n    .registers 9\n'
                  '    return-void\n.end method\n')
        result = ui.patch_subtitle_lifecycle('bindSubtitle()V', source)
        self.assertIn('invoke-static {p0, v0, v1, v2}', result)
        self.assertIn('->bind(' + ui.S + 'Lcom/github/tvbox/osc/subtitle/widget/SimpleSubtitleView;'
                      + ui.HOST + 'MobileSubtitleView;Lcom/github/tvbox/osc/mobile/data/PlayRequest;)Z', result)

    def test_lifecycle_retains_upstream_position_save(self):
        source = ('.method public final releasePlayer()V\n    .registers 3\n'
                  f'    invoke-virtual {{p0, v0, v1}}, {ui.S}->setPosition(J)V\n'
                  '    return-void\n.end method\n')
        result = ui.patch_subtitle_lifecycle('releasePlayer()V', source)
        self.assertIn('->setPosition(J)V', result)
        self.assertLess(result.index('MpvAudioHost'), result.index('->setPosition'))
        self.assertEqual(result.count('->clearMpvTracks()V'), 1)
        with self.assertRaises(ValueError):
            ui.patch_subtitle_lifecycle('releasePlayer()V', result)

    def test_unreviewed_or_missing_anchor_fails_closed(self):
        with self.assertRaises(ValueError):
            ui.patch_subtitle_lifecycle('play()V', '.method play()V\n.end method')
        with self.assertRaises(ValueError):
            ui.patch_constructor('.method constructor <init>()V\n.end method')
        with self.assertRaises(ValueError):
            ui.patch_select_track('.method selectTrack()V\n    .registers 11\n.end method')

    def test_track_patch_preserves_resume_state_and_subtitle_reset(self):
        source = ('.method public final selectTrack()V\n    .registers 12\n'
                  '    :cond_f\n    move-result-wide v4\n    move-result v6\n'
                  f'    invoke-virtual {{v3}}, {ui.PLAYER}->pause()V\n'
                  '    :cond_5a\n    :goto_5a\n'
                  f'    invoke-virtual {{p0, v2}}, {ui.S}->setExternalSubtitleUrl(Ljava/lang/String;)V\n'
                  f'    invoke-direct/range {{v1 .. v6}}, Lfixture/Resume;-><init>({ui.S}{ui.PLAYER}JZ)V\n'
                  '    return-void\n.end method\n')
        result = ui.patch_select_track(source)
        self.assertIn('->selectTrack(II)V', result)
        self.assertIn('->setExternalSubtitleUrl', result)
        own_branch = result[result.index('    const-string v1, "mpv"'):result.index('    :own_select_standard')]
        self.assertNotRegex(own_branch, r'(?m)^    (?:move|const|sget|iget)[^\n]* v[456][,\n]')
        self.assertIn('move-result-wide v4\n    move-result v6', result)
        with self.assertRaises(ValueError):
            ui.patch_select_track(result)


class FullMergeTests(unittest.TestCase):
    def test_carried_callback_body_and_target_must_both_match(self):
        callback = 'com/github/tvbox/osc/mobile/ui/player/$$ExternalSynthetic$kp$fixture.smali'
        owner = 'L' + callback[:-6] + ';'
        caller = '.class public LCaller;\n.super Ljava/lang/Object;\n' + (
            '.method public run()V\n    .registers 1\n'
            f'    new-instance v0, {owner}\n    return-void\n.end method\n')
        target = ('.class public LTarget;\n.super Ljava/lang/Object;\n'
                  '.method public static choose()I\n    .registers 1\n'
                  '    const/4 v0, 0x1\n    return v0\n.end method\n')
        cb = (f'.class public {owner}\n.super Ljava/lang/Object;\n'
              '.method public invoke()I\n    .registers 1\n'
              '    invoke-static {}, LTarget;->choose()I\n'
              '    move-result v0\n    return v0\n.end method\n')
        own = {name: '' for name in ui.prior.OWN_HELPERS}
        own.update({'Caller.smali': caller, 'Target.smali': target, callback: cb})
        upstream, merged = dict(own), dict(own)
        migrations = [{'class': 'Caller.smali', 'method': 'run()V', 'resolution': 'own-method'}]
        self.assertEqual(ui.check_callbacks(own, upstream, merged, migrations)['carriedCallbackClasses'], 1)
        changed = dict(upstream, **{callback: cb.replace('choose()', 'other()')})
        with self.assertRaisesRegex(ValueError, 'changed semantics'):
            ui.check_callbacks(own, changed, changed, migrations)
        changed = dict(upstream, **{'Target.smali': target.replace('0x1', '0x2')})
        with self.assertRaisesRegex(ValueError, 'needs adaptation'):
            ui.check_callbacks(own, changed, changed, migrations)
        changed = dict(merged)
        changed.pop(callback)
        with self.assertRaisesRegex(ValueError, 'missing upstream'):
            ui.check_callbacks(own, changed, changed, migrations)

    def test_reference_gate_resolves_inheritance_and_rejects_stale_accessors(self):
        owner = 'Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;'
        symbols = {f'C|{owner}|1|LBase;|', 'C|LBase;|1|Ljava/lang/Object;|',
                   'M|LBase;->valid()V|1'}
        source = {'symbols': symbols, 'references': {f'M|{owner}->valid()V'}}
        ui.check_references(source, source)
        changed = dict(source, references=source['references'] | {f'M|{owner}->removed()V'})
        with self.assertRaisesRegex(ValueError, 'unresolved UI reference'):
            ui.check_references(source, changed)
        retired = f'M|{owner}->access$getMediaHistoryApi$p({owner})Ljava/lang/String;'
        with self.assertRaisesRegex(ValueError, 'Retired mediaHistoryApi'):
            ui.check_references(dict(source, references={retired}), dict(source, references={retired}))

    def test_subtitle_row_uses_the_new_composer_and_keeps_external_tracks(self):
        body = ('.method public static final SubtitleSheetContent()V\n    .registers 42\n'
                '    :cond_5a\n'
                f'    invoke-virtual {{v0}}, {ui.S}->getSubtitleOn()Z\n'
                f'    invoke-virtual {{v0}}, {ui.S}->getExternalTextTracks$app_mobile()Ljava/util/List;\n'
                '    return-void\n.end method\n')
        patched = ui.patch_subtitle_sheet(body)
        self.assertIn('invoke-static {v0, v11}', patched)
        fragment = (f'    invoke-static {{v0, v11}}, {ui.HOST}MpvSubtitleRow;'
                    f'->render({ui.S}{ui.prior.C})V\n')
        self.assertEqual(patched.replace(fragment, ''), ui.clean(body) + '\n')
        for bad in (patched, body.replace(':cond_5a', ':cond_5b'),
                    body.replace('getExternalTextTracks$app_mobile', 'oldTracks')):
            with self.assertRaises(ValueError):
                ui.patch_subtitle_sheet(bad)

    def test_decoder_panel_keeps_upstream_callbacks_and_exo_branch(self):
        source = ('.method public static final panel()V\n    .registers 28\n'
                  '    move-object/from16 v6, p10\n    :cond_a5\n'
                  '    const v1, -0x80738\n'
                  '    invoke-static {}, LOfficial;->exoAndDolby()V\n'
                  '    :goto_167\n    return-void\n.end method\n')
        result = ui.patch_decoder_panel(source)
        self.assertIn('->exoAndDolby()', result)
        self.assertIn('MpvDecoderSettings;->render', result)
        self.assertIn('if-eq v1, v2, :own_decoder_standard', result)
        for bad in (result, source.replace('.registers 28', '.registers 29'),
                    source.replace(':goto_167', ':goto_168')):
            with self.assertRaises(ValueError):
                ui.patch_decoder_panel(bad)

    def test_progress_gate_modes_and_classic_join_constants(self):
        region = ('    invoke-static/range {v100 .. v100}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F\n'
                  '    invoke-static {}, LFixture;->rowMeasurePolicy()V\n'
                  f'    invoke-virtual/range {{p1 .. p1}}, {ui.S}->getDuration()J\n'
                  '    invoke-static {}, LFixture;->TimeLabel()V\n'
                  '    invoke-static {}, LFixture;->ProSlider-tKpqrxE()V\n'
                  '    invoke-static {}, LFixture;->TimeLabel()V\n'
                  f'    invoke-interface {{v7}}, {ui.prior.C}->endNode()V\n')
        source = ('.method public static final FullscreenChrome-U_3PxOE()V\n    .registers 130\n'
                  + region + '    invoke-static {}, LFixture;->nextRow()V\n    return-void\n.end method\n')
        patched = ui.classic_progress(source)
        lines = [line.strip() for line in patched.splitlines() if line.strip()]
        labels = {line: i for i, line in enumerate(lines) if line.startswith(':')}
        for mode in (0, 1, 2):
            regs, groups, draws, pos = {}, 0, 0, 0
            while pos < len(lines):
                line = lines[pos]
                if '->startReplaceGroup' in line:
                    groups += 1
                elif '->endReplaceGroup' in line:
                    groups -= 1
                elif line == 'move-result v0':
                    regs['v0'] = mode
                elif line == 'add-int/lit8 v0, v0, -0x2':
                    regs['v0'] -= 2
                elif line == 'if-eqz v0, :own_progress_classic20' and regs['v0'] == 0:
                    pos = labels[':own_progress_classic20']
                    continue
                elif line.startswith(('const/4 ', 'const/16 ')):
                    reg, value = line.split(' ', 1)[1].split(', ')
                    regs[reg] = int(value, 16)
                elif '->ProSlider-' in line:
                    draws += 1
                self.assertGreaterEqual(groups, 0)
                pos += 1
            self.assertEqual((groups, draws, regs['v2'], regs['v6']), (0, int(mode != 2), 6, 48))
        for bad in (patched, source.replace('ProSlider-tKpqrxE', 'ProSlider-old'),
                    source.replace('->TimeLabel()', '->OtherLabel()', 1)):
            with self.assertRaises(ValueError):
                ui.classic_progress(bad)

    def test_cinema_gate_covers_scrubber_and_both_labels(self):
        end = f'    invoke-interface {{v7}}, {ui.prior.C}->endNode()V\n'
        source = ('.method public static ' + ui.CINEMA_RENDER + ')V\n    .registers 80\n' + end
                  + f'    invoke-virtual {{v10}}, {ui.S}->getDuration()J\n'
                  '    invoke-static {}, LFixture;->rowMeasurePolicy()V\n'
                  '    invoke-static {}, LFixture;->Scrubber-xI7PXdU()V\n'
                  '    invoke-static {}, LFixture;->TimeText-UHDvu9o()V\n'
                  '    invoke-static {}, LFixture;->TimeText-UHDvu9o()V\n' + end
                  + '    return-void\n.end method\n')
        patched = ui.cinema_progress(source)
        self.assertLess(patched.index('if-eqz v0, :own_progress_cinema20'), patched.index('->Scrubber-'))
        self.assertGreater(patched.index('    :own_progress_cinema20'), patched.rindex('->TimeText-'))
        for bad in (patched, source.replace('->TimeText-UHDvu9o()', '->Other()', 1),
                    source.replace('->Scrubber-xI7PXdU()', '->Scrubber-old()')):
            with self.assertRaises(ValueError):
                ui.cinema_progress(bad)


if __name__ == '__main__':
    unittest.main()
