#!/usr/bin/env python3
"""Focused core13 three-way merge tests; real DEX checks use the separate CLI."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import patch_core13 as core


HEADER = '.class LExample;\n.super Ljava/lang/Object;\n.field public value:I\n'


def method(name, value):
    return '.method public static ' + name + '()I\n    .registers 1\n    const/4 v0, ' + str(value) + '\n    return v0\n.end method\n'


class CoreMigrationTests(unittest.TestCase):
    def setUp(self):
        self.original = HEADER + method('route', 1) + method('upstream', 2)
        self.own = HEADER + method('route', 3) + method('upstream', 2)

    def test_merge_preserves_upstream_new_member_and_edited_other_body(self):
        upstream = HEADER + method('route', 1) + method('upstream', 4) + method('added', 5)
        actual, changed = core.merge_class(self.original, self.own, upstream)
        self.assertEqual(actual, HEADER + method('route', 3) + method('upstream', 4) + method('added', 5))
        self.assertEqual(set(changed), {'route()I'})

    def test_merge_preserves_upstream_class_annotations(self):
        annotation = '.annotation system Ldalvik/annotation/Signature;\n    value = {"LNew;"}\n.end annotation\n'
        upstream = self.original.replace('.field', annotation + '.field')
        result, _ = core.merge_class(self.original, self.own, upstream)
        self.assertEqual(result, self.own.replace('.field', annotation + '.field'))

    def test_previously_applied_body_is_accepted(self):
        result, _ = core.merge_class(self.original, self.own, self.own)
        self.assertEqual(result, self.own)

    def test_conflict_and_removed_target_fail_closed(self):
        for upstream in (HEADER + method('route', 4) + method('upstream', 2), HEADER + method('upstream', 2)):
            with self.subTest(upstream=upstream), self.assertRaises(ValueError):
                core.merge_class(self.original, self.own, upstream)

    def test_own_field_class_and_declaration_drift_fail(self):
        for own in (self.own.replace('value:I', 'value:J'), self.own.replace('LExample;', 'LWrong;'),
                    self.own.replace('.method public static route', '.method private static route'),
                    self.own + method('surprise', 6), HEADER + method('route', 3)):
            with self.subTest(own=own), self.assertRaises(ValueError):
                core.merge_class(self.original, own, self.original)

    def test_duplicate_and_unterminated_method_fail(self):
        for body in (self.own + method('route', 4), self.own.replace('.end method', '', 1)):
            with self.subTest(body=body), self.assertRaises(ValueError):
                core.methods(body)

    def test_read_tree_checks_declared_owner_and_accepts_no_access_flags(self):
        with tempfile.TemporaryDirectory(prefix='rev-kore-core13-test-') as directory:
            root = Path(directory)
            path = root / 'Example.smali'
            path.write_text(self.original)
            self.assertEqual(core.read_tree(root), {'Example.smali': self.original})
            path.write_text(self.original.replace('LExample;', 'LWrong;'))
            with self.assertRaisesRegex(ValueError, 'class/path mismatch'):
                core.read_tree(root)

    def test_full_readback_detects_body_mutation_and_extra_or_missing_class(self):
        expected = {'Example.smali': self.own}
        core.verify_readback(expected, dict(expected))
        for actual in ({}, {'Example.smali': self.original}, {**expected, 'Other.smali': self.own}):
            with self.subTest(actual=actual), self.assertRaises(ValueError):
                core.verify_readback(expected, actual)

    def test_pinned_change_set_rejects_an_unreviewed_method(self):
        with self.assertRaisesRegex(ValueError, 'six reviewed methods'):
            core.merge_trees({'Example.smali': self.original}, {'Example.smali': self.own},
                             {'Example.smali': self.original})

    def test_identity_patch_changes_literals_without_renaming_descriptors(self):
        source = '.class public Lcom/koreplay/mobile/Example;\n.super Ljava/lang/Object;\n' + method('route', 1)
        source += '# "com.koreplay.mobile"\n'
        patched, counts = core.normalize_tree({'Example.smali': source}, 'd' * 64)
        self.assertIn('.class public Lcom/koreplay/mobile/Example;', patched['Example.smali'])
        self.assertIn('"com.koreplay.ownapp"', patched['Example.smali'])
        self.assertEqual(counts['package'], 1)


class SourceBeanStagingTests(unittest.TestCase):
    FIELDS = (
        ('api', 'Ljava/lang/String;'), ('categories', 'Ljava/util/ArrayList;'),
        ('category', 'Ljava/lang/String;'), ('changeable', 'I'), ('clickSelector', 'Ljava/lang/String;'),
        ('ext', 'Ljava/lang/String;'), ('filterable', 'I'), ('genre', 'Ljava/lang/String;'),
        ('header', 'Ljava/lang/String;'), ('hide', 'I'), ('indexs', 'I'), ('jar', 'Ljava/lang/String;'),
        ('key', 'Ljava/lang/String;'), ('name', 'Ljava/lang/String;'), ('playerType', 'I'),
        ('playerUrl', 'Ljava/lang/String;'), ('push', 'I'), ('quickSearch', 'I'), ('searchable', 'I'),
        ('style', 'Ljava/lang/String;'), ('timeout', 'I'), ('type', 'I'),
    )

    @classmethod
    def sourcebean(cls, fields=None, methods=None, body='baseline', source='PinnedSourceBean.java'):
        owner = core.SOURCE_BEAN[:-6]
        fields = fields or cls.FIELDS
        methods = methods or [f'probe{index}()V' for index in range(42)]
        text = ('.source "' + source + '"\n.class public L' + owner + ';\n'
                '.super Ljava/lang/Object;\n')
        text += ''.join('.field public ' + name + ':' + descriptor + '\n' for name, descriptor in fields)
        for index, signature in enumerate(methods):
            text += ('.method public ' + signature + '\n    .registers 0\n'
                     '    # ' + body + '-' + str(index) + '\n    return-void\n.end method\n')
        return text

    def baseline(self, sourcebean):
        tree = {f'fixture/Owner{index}.smali': f'owner-{index}' for index in range(511)}
        tree[core.SOURCE_BEAN] = sourcebean
        return tree

    def test_staging_replaces_only_method_bodies_and_preserves_source_and_fields(self):
        original = self.sourcebean()
        compiled = self.sourcebean(body='compiled', source='RecompiledSourceBean.java')
        baseline = self.baseline(original)

        staged, report = core.stage_sourcebean(baseline, {core.SOURCE_BEAN: compiled})

        self.assertEqual(len(staged), 512)
        self.assertEqual(staged['fixture/Owner17.smali'], baseline['fixture/Owner17.smali'])
        self.assertIn('.source "PinnedSourceBean.java"', staged[core.SOURCE_BEAN])
        self.assertEqual(
            [line for line in original.splitlines() if line.startswith('.field ')],
            [line for line in staged[core.SOURCE_BEAN].splitlines() if line.startswith('.field ')])
        self.assertEqual({key: value.group() for key, value in core.methods(staged[core.SOURCE_BEAN]).items()},
                         {key: value.group() for key, value in core.methods(compiled).items()})
        self.assertEqual(report['fieldCount'], 22)
        self.assertEqual(report['methodCount'], 42)
        self.assertTrue(report['classAndFieldMetadataPreserved'])
        self.assertTrue(report['fieldOrderPreserved'])
        self.assertTrue(report['allFixedOwnersPreserved'])

    def test_staging_rejects_field_order_and_method_declaration_drift(self):
        original = self.sourcebean()
        baseline = self.baseline(original)
        changed_signature = [f'probe{index}()V' for index in range(42)]
        changed_signature[0] = 'renamed()V'
        changed_access = self.sourcebean().replace('.method public probe0()V',
                                                   '.method private probe0()V', 1)
        cases = (
            (self.sourcebean(fields=tuple(reversed(self.FIELDS))), 'field order/ABI'),
            (self.sourcebean(methods=changed_signature), 'method ABI'),
            (changed_access, 'method declarations'),
        )
        for compiled, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                core.stage_sourcebean(baseline, {core.SOURCE_BEAN: compiled})


class SourceReferenceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rev-kore-reference-test-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.android = self.root / 'android.jar'
        with zipfile.ZipFile(self.android, 'w'):
            pass
        self.host = {name: self.root / (name + '.dex') for name in ('primary', 'secondary')}
        for name, path in self.host.items():
            path.write_bytes(name.encode())
        self.symbols = {name: set() for name in ('core', 'primary', 'secondary')}

    def check(self, references):
        def facts(blob, label):
            return {'symbols': self.symbols[blob.decode()]}
        with patch.object(core, 'dex_facts', side_effect=facts):
            return core.verify_source_references(references, {'symbols': self.symbols['core']},
                                                 self.android, self.host)

    def test_unreached_duplicate_does_not_block_real_member(self):
        duplicate = 'C|LDuplicate;|1|Ljava/lang/Object;|'
        self.symbols['core'] = {duplicate, 'C|LUsed;|1|Ljava/lang/Object;|', 'M|LUsed;->run()V|9'}
        self.symbols['primary'] = {duplicate}
        report = self.check({'M|LUsed;->run()V', 'C|I'})
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['unreachedDuplicateProviders'], {'LDuplicate;': ['candidate-core', 'primary']})
        self.assertEqual(report['references'][-1]['provider'], 'candidate-core')

    def test_touched_duplicate_is_ambiguous_even_with_identical_shell(self):
        duplicate = 'C|LDuplicate;|1|Ljava/lang/Object;|'
        self.symbols['core'] = {duplicate, 'M|LDuplicate;->first()V|9'}
        self.symbols['secondary'] = {duplicate, 'M|LDuplicate;->second()V|9'}
        for reference in ('C|LDuplicate;', 'M|LDuplicate;->first()V', 'M|LDuplicate;->second()V'):
            with self.subTest(reference=reference), self.assertRaisesRegex(ValueError, 'Ambiguous touched'):
                self.check({reference})

    def test_inherited_member_resolves_to_its_exact_parent_provider(self):
        self.symbols['core'] = {'C|LChild;|1|LParent;|'}
        self.symbols['primary'] = {'C|LParent;|1|Ljava/lang/Object;|', 'M|LParent;->run()V|1'}
        report = self.check({'M|LChild;->run()V'})
        self.assertEqual(report['references'], [{'reference': 'M|LChild;->run()V',
                          'resolvedBy': 'LParent;', 'provider': 'primary'}])

    def test_constructor_is_not_inherited(self):
        self.symbols['core'] = {'C|LChild;|1|LParent;|'}
        self.symbols['primary'] = {'C|LParent;|1|Ljava/lang/Object;|', 'M|LParent;-><init>()V|65537'}
        with self.assertRaisesRegex(ValueError, 'Unresolved new core member'):
            self.check({'M|LChild;-><init>()V'})

    def test_missing_external_class_and_member_fail(self):
        self.symbols['core'] = {'C|LChild;|1||'}
        for reference in ('C|LMissing;', 'M|LChild;->missing()V'):
            with self.subTest(reference=reference), self.assertRaises(ValueError):
                self.check({reference})

    def test_duplicate_reached_only_through_parent_also_fails(self):
        self.symbols['core'] = {'C|LChild;|1|LParent;|'}
        self.symbols['primary'] = {'C|LParent;|1||', 'M|LParent;->run()V|1'}
        self.symbols['secondary'] = {'C|LParent;|1||'}
        with self.assertRaisesRegex(ValueError, 'Ambiguous touched'):
            self.check({'M|LChild;->run()V'})


if __name__ == '__main__':
    unittest.main()
