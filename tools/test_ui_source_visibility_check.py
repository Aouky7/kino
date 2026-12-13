#!/usr/bin/env python3
"""Guards for the UI source-visibility replay runner: mutation splicing and assemble checks."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'host/tests'))

import ui_source_visibility_check as runner  # noqa: E402

CLASS_TEXT = (
    '.class public abstract Lcom/github/tvbox/osc/mobile/data/SourceVisibilityKt;\n'
    '.super Ljava/lang/Object;\n'
    '\n'
    '.method public static final visibleSources(Ljava/util/List;)Ljava/util/List;\n'
    '    .registers 5\n'
    '    new-instance v0, Ljava/util/ArrayList;\n'
    '    invoke-interface {p0}, Ljava/lang/Iterable;->iterator()Ljava/util/Iterator;\n'
    '    move-result-object p0\n'
    '    :goto_f\n'
    '    invoke-interface {p0}, Ljava/util/Iterator;->next()Ljava/lang/Object;\n'
    '    move-result-object v1\n'
    '    move-object v2, v1\n'
    '    check-cast v2, Lcom/github/tvbox/osc/bean/SourceBean;\n'
    '    invoke-virtual {v2}, Lcom/github/tvbox/osc/bean/SourceBean;->getHide()I\n'
    '    move-result v2\n'
    '    const/4 v3, 0x1\n'
    '    if-eq v2, v3, :goto_f\n'
    '    invoke-interface {v0, v1}, Ljava/util/Collection;->add(Ljava/lang/Object;)Z\n'
    '    goto :goto_f\n'
    '.end method\n'
)


class VisibilityRunnerTests(unittest.TestCase):
    def test_mutation_keeps_class_header_and_inverts_only_the_hide_branch(self):
        mutated, diff = runner.invert_hide_branch(CLASS_TEXT)
        self.assertTrue(mutated.startswith('.class public abstract L'))
        self.assertIn('.end method', mutated)
        self.assertEqual(diff, {'before': 'if-eq v2, v3, :goto_f',
                                'after': 'if-ne v2, v3, :goto_f'})
        self.assertIn('if-ne v2, v3, :goto_f', mutated)
        # Only the target branch changes; the rest of the class stays byte-identical.
        self.assertEqual(mutated.replace('if-ne', 'if-eq', 1).rstrip('\n'), CLASS_TEXT.rstrip('\n'))

    def test_mutation_requires_a_single_getHide_anchor(self):
        with self.assertRaisesRegex(ValueError, 'getter mutation anchor'):
            runner.invert_hide_branch(CLASS_TEXT.replace('->getHide()I', '->getHideId()I'))
        duplicated = CLASS_TEXT.replace(
            '    move-result v2\n',
            '    invoke-virtual {v2}, Lcom/github/tvbox/osc/bean/SourceBean;->getHide()I\n    move-result v2\n')
        with self.assertRaisesRegex(ValueError, 'getter mutation anchor'):
            runner.invert_hide_branch(duplicated)

    def test_mutation_requires_the_constant_guard_before_the_branch(self):
        without_const = CLASS_TEXT.replace('    const/4 v3, 0x1\n', '')
        self.assertNotEqual(without_const, CLASS_TEXT)
        with self.assertRaisesRegex(ValueError, 'branch inversion anchor is not unique'):
            runner.invert_hide_branch(without_const)

    def test_assemble_must_produce_a_dex(self):
        """smali exits 0 on parse errors, so build_jar verifies the artifact itself."""
        source = Path(runner.__file__).read_text(encoding='utf-8')
        self.assertIn("require(dex.is_file() and dex.stat().st_size > 0", source)
        self.assertEqual(runner.CASE_NAMES,
                         ['null', 'empty', 'hide-1-0-other-order-object-identity'])


if __name__ == '__main__':
    unittest.main()
