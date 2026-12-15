#!/usr/bin/env python3
"""Focused migration checks for UI13 conflict handling and progress control flow."""
import unittest

import patch_ui13 as ui


class UiMigrationTests(unittest.TestCase):
    def test_offset_labels_and_debug_lines_do_not_change_code_comparison(self):
        a = '.method public run()V\n .registers 1\n .line 4\n :cond_4\n if-eqz v0, :cond_4\n return-void\n.end method'
        b = a.replace('.line 4', '.line 70').replace(':cond_4', ':cond_9')
        self.assertEqual(ui.canonical_method(a), ui.canonical_method(b))
        self.assertNotEqual(ui.canonical_method(a), ui.canonical_method(b.replace('if-eqz', 'if-nez')))

    def test_canonical_labels_do_not_rewrite_quoted_values(self):
        a = '.method public run()V\n .registers 1\n :cond_4\n const-string v0, ":cond_4"\n return-void\n.end method'
        b = a.replace(':cond_4', ':cond_9')
        self.assertNotEqual(ui.canonical_method(a), ui.canonical_method(b))

    def test_duplicate_labels_fail(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate method label'):
            ui.canonical_method(':label\n:label\n')

    def test_switch_payload_references_are_not_duplicate_definitions(self):
        a = ('.method public run()V\n .registers 1\n :case_a\n return-void\n'
             ' :table\n .packed-switch 0x0\n  :case_a\n  :case_a\n .end packed-switch\n.end method')
        b = a.replace(':case_a', ':case_b').replace(':table', ':table_new')
        self.assertEqual(ui.canonical_method(a), ui.canonical_method(b))

    def test_upstream_mini_progress_label_survives_own_method(self):
        a = '.method public row()V\n .registers 1\n const-string v0, ' + ui.OLD_PROGRESS_LABEL + '\n return-void\n.end method'
        b = a.replace('return-void', 'invoke-static {}, LBridge;->show()V\n return-void')
        c = a.replace(ui.OLD_PROGRESS_LABEL, ui.NEW_PROGRESS_LABEL)
        result = ui.merge_settings(a, b, c)
        self.assertIn(ui.NEW_PROGRESS_LABEL, result)
        self.assertIn('LBridge;->show()', result)
        self.assertNotIn(ui.OLD_PROGRESS_LABEL, result)
        with self.assertRaisesRegex(ValueError, 'exceeds'):
            ui.merge_settings(a, b, c.replace('return-void', 'throw v0'))

    def test_progress_gate_modes_balance_groups_and_preserve_join_registers(self):
        prefix = '.method public render()V\n .registers 8\n'
        region = '    invoke-static {}, LFixture;->progress()V\n'
        original = prefix + region + '    return-void\n.end method'
        restore = '    const/4 v3, 0x6\n    const/16 v4, 0x30\n    const/4 v6, 0x1\n'
        patched = ui.guarded_region(original, len(prefix), len(prefix) + len(region), 'p0', 'v5', 'test', restore)
        lines = [line.strip() for line in patched.splitlines() if line.strip()]
        labels = {line: i for i, line in enumerate(lines) if line.startswith(':')}
        for mode in (0, 1, 2, 3):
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
                elif line == 'if-eqz v0, :own_progress_test' and regs['v0'] == 0:
                    pos = labels[':own_progress_test']
                    continue
                elif line.startswith(('const/4 ', 'const/16 ')):
                    reg, value = line.split(' ', 1)[1].split(', ')
                    regs[reg] = int(value, 16)
                elif 'LFixture;->progress()V' in line:
                    draws += 1
                self.assertGreaterEqual(groups, 0)
                pos += 1
            self.assertEqual(groups, 0)
            self.assertEqual(draws, int(mode != 2))
            self.assertEqual((regs['v3'], regs['v4'], regs['v6']), (6, 48, 1))
        self.assertEqual(patched.count('.registers 8'), 1)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            ui.guarded_region(patched, len(prefix), len(prefix) + 1, 'p0', 'v5', 'test')

    def test_readback_detects_changed_instruction_and_field_annotation(self):
        text = '.class public LFixture;\n.super Ljava/lang/Object;\n.field public x:I\n' + '.method public run()I\n .registers 1\n const/4 v0, 1\n return v0\n.end method\n'
        expected = {'Fixture.smali': text}
        ui.verify_readback(expected, dict(expected))
        for candidate in (text.replace('const/4 v0, 1', 'const/4 v0, 2'), text.replace('x:I', 'x:J')):
            with self.assertRaisesRegex(ValueError, 'body changed'):
                ui.verify_readback(expected, {'Fixture.smali': candidate})
        with self.assertRaisesRegex(ValueError, 'class set'):
            ui.verify_readback(expected, {})

    def test_non_target_new_method_and_field_must_survive(self):
        text = '.class public LFixture;\n.super Ljava/lang/Object;\n.field public mute:Z\n.method public toggleMute()V\n .registers 1\n return-void\n.end method'
        original = {'Fixture.smali': text}
        result = ui.check_preservation(original, original, [])
        self.assertEqual(result['upstreamMethodsOutsideMigrationPreserved'], 1)
        for candidate in (text.replace('mute:Z', 'mute:I'), text.replace('return-void', 'throw p0')):
            with self.assertRaises(ValueError):
                ui.check_preservation(original, {'Fixture.smali': candidate}, [])

    def test_pure_helper_allowlist_is_exact(self):
        self.assertEqual(len(ui.OWN_HELPERS), 30)
        self.assertIn(ui.P + 'CaptionViewport$Watcher.smali', ui.OWN_HELPERS)
        self.assertIn(ui.P + 'MpvNativeAudioPanel.smali', ui.OWN_HELPERS)
        with self.assertRaisesRegex(ValueError, 'helper class set'):
            ui.merge_trees({}, {'LExtra.smali': ''}, {})

    def test_legacy_layout_methods_forward_false_with_existing_parameter_flags(self):
        targets = ''.join('.method public static final ' + target + '\n .registers 5\n return p0\n.end method\n'
                          for target, *_ in ui.LEGACY_LAYOUT.values())
        result, rows = ui.add_legacy_layout(targets)
        self.assertEqual(len(rows), 2)
        self.assertTrue(result.startswith(targets))
        for old, (target, move, value, ret) in ui.LEGACY_LAYOUT.items():
            body = ui.methods(result)[old].group()
            self.assertIn('const/4 v1, 0x0', body)
            self.assertIn('and-int/lit8 v3, p2, 0xe', body)
            self.assertIn('or-int/lit8 v3, v3, 0x30', body)
            self.assertIn(ui.WINDOW_OWNER + '->' + target, body)
            self.assertIn(ret + ' v0', body)
        with self.assertRaisesRegex(ValueError, 'target set changed'):
            ui.add_legacy_layout(result)
        with self.assertRaisesRegex(ValueError, 'target set changed'):
            ui.add_legacy_layout('')

    def test_conflict_anchor_missing_fails_without_partial_patch(self):
        for patch in (ui.classic_progress, ui.cinema_progress):
            with self.assertRaises(ValueError):
                patch('.method public missing()V\n.registers 0\nreturn-void\n.end method')

    PUBLISHED_RESULT = ('publishResult(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;'
                        'Ljava/util/List;)V')
    SEARCH_CLASS = (
        '.class public final Lcom/github/tvbox/osc/mobile/data/SearchViewModel;\n'
        '.super Landroidx/lifecycle/ViewModel;\n\n'
        + ''.join('.method public final ' + identity + '\n    .registers 2\n    return-void\n\n.end method\n\n'
                  for identity in sorted(ui.SEARCH_VIEW_METHODS))
        + '.method public final refreshUi()V\n    .registers 2\n    return-void\n\n.end method\n'
    )

    def search_view_with(self, body):
        record = {ui.SEARCH_VIEW_OWNER: self.SEARCH_CLASS}
        if body is None:
            return record
        return {ui.SEARCH_VIEW_OWNER: ui.METHOD.sub(
            lambda match: body if match.group().splitlines()[0].split()[-1] == self.PUBLISHED_RESULT
            else match.group(), self.SEARCH_CLASS)}

    def test_search_view_seam_lists_publish_result_and_compile_only_stubs(self):
        self.assertEqual(len(ui.SEARCH_VIEW_METHODS), 15)
        self.assertIn(self.PUBLISHED_RESULT, ui.SEARCH_VIEW_METHODS)
        self.assertEqual(ui.SEARCH_VIEW_METHODS[-1], self.PUBLISHED_RESULT)
        # One compiled owner per stub source; the seam stages SearchViewModel.class alone.
        self.assertEqual(len(ui.SEARCH_VIEW_STUBS), len(ui.SEARCH_VIEW_STUB_OWNERS))
        self.assertEqual(len(set(ui.SEARCH_VIEW_STUB_OWNERS)), len(ui.SEARCH_VIEW_STUB_OWNERS))
        comparator = ('com/github/tvbox/osc/mobile/data/'
                      'SearchViewModel$publishResult$lambda$1$$inlined$sortedBy$1')
        self.assertIn(comparator + '.class', ui.SEARCH_VIEW_STUB_OWNERS)
        self.assertIn('ui-src/compile-stubs/' + comparator + '.java', ui.SEARCH_VIEW_STUBS)
        for owner in ('com/github/tvbox/osc/mobile/data/SourceSearchEntry.class',
                      'kotlin/collections/CollectionsKt___CollectionsKt.class',
                      'kotlin/collections/CollectionsKt__MutableCollectionsKt.class'):
            self.assertIn(owner, ui.SEARCH_VIEW_STUB_OWNERS)
        # The rebuilt method must call the shipped comparator class, not re-implement sorting.
        source = (ui.ROOT / ui.SEARCH_VIEW_JAVA).read_text()
        self.assertIn('sortedWith', source)
        self.assertIn('$$inlined$sortedBy$1(this)', source)
        self.assertIn('0x7ff97', source)

    def test_search_view_staging_replaces_only_the_publish_result_body(self):
        compiled_body = ('.method public final ' + self.PUBLISHED_RESULT + '\n    .registers 1\n'
                         '    invoke-static {}, LFixture;->publish()V\n    return-void\n.end method')
        staged, seam = ui.stage_search_view(self.search_view_with(None),
                                            self.search_view_with(compiled_body))
        body = ui.methods(staged[ui.SEARCH_VIEW_OWNER])
        self.assertIn('LFixture;->publish()V', body[self.PUBLISHED_RESULT].group())
        # Only refreshUi() stays outside the seam: nine targets get replaced, nothing else moves.
        self.assertEqual(seam['preservedMethodCount'], 1)
        self.assertIn('refreshUi()V', body)
        self.assertEqual(len(seam['methodMigrations']), len(ui.SEARCH_VIEW_METHODS))
        self.assertTrue(all(row['resolution'] == 'editable-java-method-rebuild'
                            for row in seam['methodMigrations']))
        self.assertEqual({row['method'] for row in seam['methodMigrations']},
                         set(ui.SEARCH_VIEW_METHODS))
        for identity, body_text in ui.methods(self.SEARCH_CLASS).items():
            if identity != self.PUBLISHED_RESULT:
                self.assertEqual(body[identity].group(), body_text.group())
        self.assertEqual(len(body), len(ui.methods(self.SEARCH_CLASS)))

    def test_search_view_staging_rejects_drift_and_extra_owners(self):
        dropped = ui.METHOD.sub(
            lambda match: '' if match.group().splitlines()[0].split()[-1] == self.PUBLISHED_RESULT
            else match.group(), self.SEARCH_CLASS)
        with self.assertRaisesRegex(ValueError, 'target method missing'):
            ui.stage_search_view({ui.SEARCH_VIEW_OWNER: dropped}, self.search_view_with(None))
        with self.assertRaisesRegex(ValueError, 'owner missing'):
            ui.stage_search_view({}, self.search_view_with(None))
        drifted = ui.METHOD.sub(
            lambda match: match.group().replace('public final', 'public', 1)
            if match.group().splitlines()[0].split()[-1] == self.PUBLISHED_RESULT
            else match.group(), self.SEARCH_CLASS)
        with self.assertRaisesRegex(ValueError, 'declaration differs'):
            ui.stage_search_view(self.search_view_with(None),
                                 {ui.SEARCH_VIEW_OWNER: drifted})
        extra = dict(self.search_view_with(None), **{'LExtra.smali': ''})
        with self.assertRaisesRegex(ValueError, 'owner set differs'):
            ui.stage_search_view(self.search_view_with(None), extra)

    VIEWMODEL_TEXT = (
        '.class public final Lcom/github/tvbox/osc/mobile/data/ApiConfigViewModel;\n'
        '.super Landroidx/lifecycle/ViewModel;\n\n'
        '.method public final readLines()Ljava/util/List;\n    .registers 4\n'
        '    const-string v0, "api_line_list"\n    return-object p0\n.end method\n\n'
        '.method public final writeLines(Lkotlin/jvm/functions/Function1;)V\n    .registers 3\n'
        '    return-void\n.end method\n\n'
        '.method public final refresh()V\n    .registers 2\n    return-void\n.end method'
    )
    STORE_TEXT = {
        name: '.class public final L' + name[:-6] + ';\n.super Ljava/lang/Object;\n'
                    '.method public static readLines()Ljava/util/List;\n    .registers 1\n'
                    '    invoke-static {}, LFixture;->x()V\n    return-void\n.end method\n'
        for name in ui.LINE_STORE_OWNERS
    }

    def test_line_store_staging_routes_only_the_two_methods(self):
        merged = {ui.VIEWMODEL: self.VIEWMODEL_TEXT}
        rows = ui.stage_line_store(merged, dict(self.STORE_TEXT))
        self.assertEqual([row['method'] for row in rows], sorted(ui.LINE_STORE_METHODS))
        self.assertTrue(all(row['resolution'] == 'source-owner-delegation' for row in rows))
        body = ui.methods(merged[ui.VIEWMODEL])
        self.assertIn('ApiLineStore;->readLines()Ljava/util/List;', body['readLines()Ljava/util/List;'].group())
        self.assertIn('ApiLineStore;->apply(Lkotlin/jvm/functions/Function1;)V',
                      body['writeLines(Lkotlin/jvm/functions/Function1;)V'].group())
        self.assertIn('ApiConfigViewModel;->refresh()V', body['writeLines(Lkotlin/jvm/functions/Function1;)V'].group())
        # Refresh stays in the ViewModel; unrelated methods must not be touched.
        self.assertIn('invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/data/ApiConfigViewModel;->refresh()V',
                      body['writeLines(Lkotlin/jvm/functions/Function1;)V'].group())
        self.assertEqual(body['refresh()V'].group(), ui.methods(self.VIEWMODEL_TEXT)['refresh()V'].group())
        self.assertNotIn('api_line_list', merged[ui.VIEWMODEL])
        for name in ui.LINE_STORE_OWNERS:
            self.assertEqual(merged[name], self.STORE_TEXT[name])

    def test_line_store_staging_rejects_drift_and_collisions(self):
        with self.assertRaisesRegex(ValueError, 'target method missing'):
            ui.stage_line_store({ui.VIEWMODEL: self.VIEWMODEL_TEXT.replace('readLines()', 'readAll()')},
                                dict(self.STORE_TEXT))
        with self.assertRaisesRegex(ValueError, 'declaration changed'):
            ui.stage_line_store({ui.VIEWMODEL: self.VIEWMODEL_TEXT.replace(
                '.method public final readLines()Ljava/util/List;',
                '.method public readLines()Ljava/util/List;')}, dict(self.STORE_TEXT))
        merged = {ui.VIEWMODEL: self.VIEWMODEL_TEXT, ui.LINE_STORE_OWNERS[0]: '.class LCollision;\n'}
        with self.assertRaisesRegex(ValueError, 'collides'):
            ui.stage_line_store(merged, dict(self.STORE_TEXT))
        with self.assertRaisesRegex(ValueError, 'ViewModel missing'):
            ui.stage_line_store({}, dict(self.STORE_TEXT))


class StateOwnerTests(unittest.TestCase):
    """SearchUiState is rebuilt from Java; header, fields and three synthetics stay released."""

    PROPERTIES = (('input', 'Ljava/lang/String;'), ('keyword', 'Ljava/lang/String;'),
                  ('searching', 'Z'), ('tabs', 'Ljava/util/List;'), ('selectedTab', 'I'),
                  ('results', 'Ljava/util/Map;'), ('aggregated', 'Ljava/util/List;'),
                  ('history', 'Ljava/util/List;'), ('resultViewMode', 'I'),
                  ('trendingViewMode', 'I'), ('trendingCat', 'I'),
                  ('trendingGroupKey', 'Ljava/lang/String;'), ('trendingSwitching', 'Z'),
                  ('trending', 'Lcom/github/tvbox/osc/mobile/data/TrendingState;'),
                  ('suggestions', 'Ljava/util/List;'), ('suggestionsLoading', 'Z'),
                  ('showSuggestions', 'Z'), ('blockedSources', 'Ljava/util/Set;'),
                  ('onlyDefaultSource', 'Z'))
    HEADER = ('.class public final Lcom/github/tvbox/osc/mobile/data/SearchUiState;\n'
              '.super Ljava/lang/Object;\n\n.field public static final $stable:I\n\n')

    def class_text(self, released=True, fields=None, declarations=None, extra_methods=()):
        body = self.HEADER + ''.join('.field private final %s:%s\n\n' % pair
                                     for pair in (fields if fields is not None else self.PROPERTIES))
        rows = ([(identity, 'old()') for identity in sorted(ui.UI_STATE_METHODS)]
                + [(identity, 'frozen()') for identity in sorted(ui.UI_STATE_FROZEN)])
        if not released:
            rows = [(identity, 'new()') for identity in sorted(ui.UI_STATE_METHODS)]
            rows += [(identity, 'spare()') for identity in extra_methods]
        for identity, marker in rows:
            declaration = (declarations or {}).get(identity, 'public final ' + identity)
            body += ('\n.method ' + declaration + '\n    .registers 2\n'
                     '    invoke-static {}, LFixture;->' + marker + '\n    return-void\n.end method\n')
        return body

    def test_source_stubs_and_inventory_are_pinned(self):
        self.assertEqual(len(ui.UI_STATE_METHODS), 26)
        self.assertEqual(len(ui.UI_STATE_FROZEN), 3)
        self.assertEqual(len(set(ui.UI_STATE_METHODS) | set(ui.UI_STATE_FROZEN)), 29)
        self.assertEqual(ui.UI_STATE_FIELDS, 20)
        self.assertEqual(len(self.PROPERTIES) + 1, ui.UI_STATE_FIELDS)
        self.assertEqual(ui.UI_STATE_RESOLUTION, 'editable-java-owner-body-rebuild')
        self.assertEqual(len(ui.UI_STATE_STUBS), 3)
        for name in ui.UI_STATE_STUBS:
            self.assertTrue((ui.ROOT / name).is_file(), name)
        self.assertIn('ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/VodItem.java',
                      ui.UI_STATE_STUBS)

    def test_dex_symbol_summary_keeps_json_safe_counts(self):
        original = ui.dex_facts
        ui.dex_facts = lambda data, label: {'symbols': {'C|a;', 'M|b'}, 'references': {'C|c;'},
                                            'strings': 7}
        try:
            self.assertEqual(ui.dex_symbol_summary(b'dex', 'label'),
                             {'label': 'label', 'symbolCount': 2, 'referenceCount': 1,
                              'stringCount': 7})
        finally:
            ui.dex_facts = original

    def test_java_source_keeps_the_released_layout(self):
        source = (ui.ROOT / ui.UI_STATE_JAVA).read_text()
        self.assertIn('public static final int $stable = 0;', source)
        self.assertEqual(source.count('Intrinsics.areEqual('), 10)
        self.assertEqual(source.count('result = result * 31 + '), 17)
        self.assertIn('return result * 31 + Boolean.hashCode(onlyDefaultSource);', source)
        self.assertEqual(source.count('public final '), 23)  # class, 19 getters, getHasKeyword, entryOf, copy
        self.assertIn('return keyword.length() > 0;', source)
        self.assertIn('new StringBuilder("SearchUiState(input=")', source)
        for separator in (', keyword=', ', searching=', ', tabs=', ', selectedTab=', ', results=',
                          ', aggregated=', ', history=', ', resultViewMode=', ', trendingViewMode=',
                          ', trendingCat=', ', trendingGroupKey=', ', trendingSwitching=',
                          ', trending=', ', suggestions=', ', suggestionsLoading=',
                          ', showSuggestions=', ', blockedSources=', ', onlyDefaultSource='):
            self.assertIn(separator, source)
        for name, _ in self.PROPERTIES:
            self.assertIn('this.' + name + ' = ' + name + ';', source)

    def test_staging_rebuilds_every_java_body_and_keeps_the_synthetics(self):
        staged, facts = ui.stage_search_ui_state(
            {ui.UI_STATE_OWNER: self.class_text()},
            {ui.UI_STATE_OWNER: self.class_text(released=False)})
        body = staged[ui.UI_STATE_OWNER]
        self.assertNotIn('LFixture;->old()', body)
        self.assertEqual(body.count('LFixture;->new()'), 26)
        self.assertEqual(body.count('LFixture;->frozen()'), 3)
        self.assertEqual(facts['migratedMethods'], sorted(ui.UI_STATE_METHODS))
        self.assertEqual(len(facts['methodMigrations']), 26)
        self.assertEqual(facts['fieldCount'], ui.UI_STATE_FIELDS)
        self.assertEqual(set(facts['frozenMethodSha256']), set(ui.UI_STATE_FROZEN))
        self.assertTrue(all(row['resolution'] == ui.UI_STATE_RESOLUTION
                            for row in facts['methodMigrations']))
        self.assertTrue(facts['fieldOrderPreserved'] and facts['classShellAndMetadataPreserved'])

    def test_staging_rejects_drift(self):
        released = {ui.UI_STATE_OWNER: self.class_text()}
        with self.assertRaisesRegex(ValueError, 'method inventory differs'):
            ui.stage_search_ui_state(released, {ui.UI_STATE_OWNER: self.class_text(
                released=False, extra_methods=['spare()V'])})
        with self.assertRaisesRegex(ValueError, 'method declarations differ'):
            ui.stage_search_ui_state(released, {ui.UI_STATE_OWNER: self.class_text(
                released=False, declarations={'equals(Ljava/lang/Object;)Z': 'public equals(Ljava/lang/Object;)Z'})})
        fields = list(self.PROPERTIES)
        fields[6] = ('aggregatedItems', 'Ljava/util/List;')
        with self.assertRaisesRegex(ValueError, 'field order/ABI/metadata differs'):
            ui.stage_search_ui_state(released, {ui.UI_STATE_OWNER: self.class_text(
                released=False, fields=fields)})
        with self.assertRaisesRegex(ValueError, 'owner set differs'):
            ui.stage_search_ui_state(released, {ui.UI_STATE_OWNER: self.class_text(released=False),
                                                'LExtra.smali': '.class LExtra;'})
        with self.assertRaisesRegex(ValueError, 'owner missing'):
            ui.stage_search_ui_state({}, {ui.UI_STATE_OWNER: self.class_text(released=False)})

    def test_staging_preserves_a_non_target_owner_byte_for_byte(self):
        extra = '.class LUntouched;\n\n.method public static final x()V\n    .registers 1\n    return-void\n.end method\n'
        staged, _ = ui.stage_search_ui_state(
            {ui.UI_STATE_OWNER: self.class_text(), 'LUntouched.smali': extra},
            {ui.UI_STATE_OWNER: self.class_text(released=False)})
        self.assertEqual(staged['LUntouched.smali'], extra)


if __name__ == '__main__':
    unittest.main()
