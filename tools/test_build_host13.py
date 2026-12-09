#!/usr/bin/env python3
"""Focused tests for the host13 Smali canonical round-trip gate."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('build_host13_under_test', ROOT / 'tools/build_host13.py')
host13 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(host13)


class CanonicalSmaliTests(unittest.TestCase):
    def test_annotated_field_terminator_and_binding_are_preserved(self):
        source = '''.class public Lfixture/FieldAnnotation;
.super Ljava/lang/Object;
.field public first:I
    .annotation runtime Lfixture/Marker;
        value = 1
    .end annotation
.end field
.field public second:I
.method public run()V
    .registers 1
    return-void
.end method
'''
        self.assertTrue(host13.smali_semantics_equal(source, source))
        moved = source.replace('.field public first:I', '.field public second:I', 1)
        moved = moved.replace('.end field\n.field public second:I', '.end field\n.field public first:I')
        self.assertFalse(host13.smali_semantics_equal(source, moved))
        changed = source.replace('value = 1', 'value = 2')
        self.assertFalse(host13.smali_semantics_equal(source, changed))

    def test_string_literal_whitespace_is_semantic(self):
        source = '''.class public Lfixture/Literal;
.super Ljava/lang/Object;
.field public static final label:Ljava/lang/String; = "two  spaces"
.method public run()Ljava/lang/String;
    .registers 1
    const-string v0, "two  spaces"
    return-object v0
.end method
'''
        self.assertFalse(host13.smali_semantics_equal(source, source.replace('two  spaces', 'two spaces')))
        self.assertTrue(host13.smali_semantics_equal(source, source.replace('    const-string', '  const-string')))

    def test_debug_and_whitespace_only_changes_are_accepted(self):
        source = '''.class public final Lfixture/Canonical;\n.super Ljava/lang/Object;\n.source "Canonical.java"\n\n# annotations\n.annotation system Ldalvik/annotation/InnerClass;\n    accessFlags = 0x19\n    name = null\n.end annotation\n\n.method public constructor <init>()V\n    .registers 1\n    .line 1\n    invoke-direct {p0}, Ljava/lang/Object;-><init>()V\n    .line 2\n    return-void\n.end method\n'''
        variant = source.replace('.source "Canonical.java"', '.source "OtherDebugName.java"')
        variant = variant.replace('    .line 1\n', '    .line 900\n    .local p0, ignored:Ljava/lang/Object;\n')
        variant = variant.replace('    .registers 1', '    .registers 1   ')
        self.assertTrue(host13.smali_semantics_equal(source, variant))

    def test_catch_and_catchall_are_strict(self):
        source = '''.class public final Lfixture/Catch;\n.super Ljava/lang/Object;\n\n.method public run()V\n    .registers 1\n    :try_start\n    nop\n    :try_end\n    return-void\n    :catch_handler\n    move-exception v0\n    return-void\n    .catch Ljava/lang/Exception; {:try_start .. :try_end} :catch_handler\n    .catchall {:try_start .. :try_end} :catch_handler\n.end method\n'''
        self.assertTrue(host13.smali_semantics_equal(source, source))
        self.assertFalse(host13.smali_semantics_equal(source, source.replace('.catchall ', '.catch ')))
        self.assertFalse(host13.smali_semantics_equal(source, source.replace('.catch Ljava/lang/Exception; ', '')))
        self.assertFalse(host13.smali_semantics_equal(source, source.replace('.catchall ', '')))
        self.assertFalse(host13.smali_semantics_equal(source, source.replace(':catch_handler', ':other_handler')))

    def test_register_and_annotation_changes_are_strict(self):
        source = '''.class public final Lfixture/Metadata;\n.super Ljava/lang/Object;\n\n.annotation system Ldalvik/annotation/InnerClass;\n    accessFlags = 0x19\n    name = null\n.end annotation\n\n.method public run()V\n    .annotation system Ldalvik/annotation/Throws;\n        value = {\n            Ljava/lang/Exception;\n        }\n    .end annotation\n    .registers 1\n    return-void\n.end method\n'''
        self.assertFalse(host13.smali_semantics_equal(source, source.replace('.registers 1', '.registers 2')))
        self.assertFalse(host13.smali_semantics_equal(source, source.replace('accessFlags = 0x19', 'accessFlags = 0x18')))
        self.assertFalse(host13.smali_semantics_equal(source, source.replace('Ljava/lang/Exception;', 'Ljava/lang/RuntimeException;')))

    def test_register_and_locals_changes_are_strict(self):
        source = '''.class public final Lfixture/Registers;
.super Ljava/lang/Object;

.method public registers()V
    .registers 1
    return-void
.end method

.method public locals()V
    .locals 1
    return-void
.end method
'''
        self.assertFalse(host13.smali_semantics_equal(source, source.replace('.registers 1', '.registers 2')))
        self.assertFalse(host13.smali_semantics_equal(source, source.replace('.locals 1', '.locals 2')))

    def test_parameter_annotation_binding_is_strict_but_debug_name_is_not(self):
        source = '''.class public final Lfixture/ParameterAnnotation;
.super Ljava/lang/Object;

.method public run(Ljava/lang/Object;Ljava/lang/Object;)V
    .param p1, "first"
        .annotation runtime Lfixture/Marker;
        .end annotation
    .end param
    .param p2, "second"
    .end param
    .registers 3
    return-void
.end method
'''
        renamed = source.replace('"first"', '"renamed"')
        moved = source.replace('.param p1, "first"', '.param p2, "first"')
        self.assertTrue(host13.smali_semantics_equal(source, renamed))
        self.assertFalse(host13.smali_semantics_equal(source, moved))


if __name__ == '__main__':
    unittest.main()
