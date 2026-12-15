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


class VodInfoMigrationTests(unittest.TestCase):
    def setUp(self):
        self.owner = core.VODINFO_OWNER
        header = '.class public L' + self.owner[:-6] + ';\n.super Ljava/lang/Object;\n.field public id:Ljava/lang/String;\n'
        constructor = '.method public constructor <init>()V\n    .registers 1\n    return-void\n.end method\n'
        init = '.method static constructor <clinit>()V\n    .registers 0\n    return-void\n.end method\n'
        bodies = ''.join('.method public ' + key + '\n    .registers 2\n    return-void\n.end method\n'
                         for key in sorted(core.VODINFO_METHODS))
        self.original = header + init + constructor + bodies
        self.source = header + (constructor + bodies).replace('    return-void', '    nop\n    return-void')

    def test_only_reviewed_methods_are_spliced(self):
        tree, report = core.stage_vodinfo({self.owner: self.original, 'Other': 'same'}, {self.owner: self.source})
        self.assertEqual(tree['Other'], 'same')
        self.assertEqual(set(report['changedMethods']), core.VODINFO_METHODS)
        for name, block in core.methods(tree[self.owner]).items():
            expected = self.original if name in core.VODINFO_FROZEN else self.source
            self.assertEqual(block.group(), core.methods(expected)[name].group())

    def test_unreviewed_owner_field_method_and_reference_changes_are_rejected(self):
        for change in (self.source.replace('public id:', 'private id:'),
                       self.source.replace('public reverse', 'private reverse'),
                       self.source.replace('    nop', '    invoke-static {}, LOther;->foo()V'),
                       self.source + method('extra', 3)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                core.stage_vodinfo({self.owner: self.original}, {self.owner: change})
        with self.assertRaises(ValueError):
            core.stage_vodinfo({self.owner: self.original}, {self.owner: self.source, 'Other': ''})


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


class SearchStagingTests(unittest.TestCase):
    OWNER = core.SEARCH_OWNER
    TARGETS = sorted(core.SEARCH_METHODS)
    EXTRA = (
        'safe(Ljava/lang/String;)Ljava/lang/String;',
        'trace(Ljava/lang/String;Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;Ljava/lang/String;)V',
    )
    CALLBACKS = sorted(core.SEARCH_CALLBACK_METHODS)
    BRIDGE = 'convertResponse(Lokhttp3/Response;)Ljava/lang/Object;'
    FROZEN = {
        core.PREFIX + 'viewmodel/SourceViewModel$17.smali': (
            '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;ILcom/github/tvbox/osc/bean/SourceBean;'
            'Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;J)V', BRIDGE),
        core.PREFIX + 'viewmodel/SourceViewModel$18.smali': (
            '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;Lcom/github/tvbox/osc/bean/SourceBean;'
            'Ljava/lang/String;Ljava/lang/String;Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;J)V',),
        core.PREFIX + 'viewmodel/SourceViewModel$18$1.smali': (
            '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel$18;)V', BRIDGE),
    }
    SUPER = {
        core.PREFIX + 'viewmodel/SourceViewModel$17.smali': 'Lcom/lzy/okgo/callback/AbsCallback;',
        core.PREFIX + 'viewmodel/SourceViewModel$18.smali': 'Ljava/lang/Object;',
        core.PREFIX + 'viewmodel/SourceViewModel$18$1.smali': 'Lcom/lzy/okgo/callback/AbsCallback;',
    }

    @classmethod
    def owner(cls, bodies=None, source='SourceFile', superclass='Landroidx/lifecycle/ViewModel;',
              fields=None, extra=None):
        bodies = bodies or {}
        fields = fields if fields is not None else ('detailFallbackSearchResult', 'httpPrepareThreadPool')
        text = ('.source "' + source + '"\n.class public L' + cls.OWNER[:-6] + ';\n'
                '.super ' + superclass + '\n')
        for name in fields:
            descriptor = 'Ljava/util/concurrent/ExecutorService;' if name == 'httpPrepareThreadPool' else 'Landroidx/lifecycle/MutableLiveData;'
            text += '.field public ' + name + ':' + descriptor + '\n'
        for signature in list(cls.TARGETS) + list(extra if extra is not None else cls.EXTRA):
            body = bodies.get(signature, 'baseline')
            text += ('.method public final ' + signature + '\n    .registers 1\n'
                     '    # ' + body + '\n    return-void\n.end method\n')
        return text

    @classmethod
    def callback(cls, owner, bodies=None, source='SourceFile', superclass=None, methods=None):
        bodies = bodies or {}
        superclass = superclass or cls.SUPER[owner]
        names = list(cls.FROZEN[owner]) if methods is None else list(methods)
        text = ('.source "' + source + '"\n.class public L' + owner[:-6] + ';\n'
                '.super ' + superclass + '\n'
                '.field public final val$result:Landroidx/lifecycle/MutableLiveData;\n')
        for signature in names:
            body = bodies.get(signature, 'baseline')
            text += ('.method public ' + signature + '\n    .registers 1\n'
                     '    # ' + body + '\n    return-void\n.end method\n')
        return text

    @classmethod
    def callback_methods(cls, owner):
        # The reference class carries the frozen constructor/bridge plus the migrated bodies.
        return sorted(core.SEARCH_CALLBACK_METHODS[owner]) + list(cls.FROZEN[owner])

    @classmethod
    def tree(cls, sources=None, compiled=False):
        """Both sides of the search stage: every owner, reference or compiled."""
        tree = {f'fixture/Owner{index}.smali': f'owner-{index}' for index in range(507)}
        for owner in cls.CALLBACKS:
            tree[owner] = cls.callback(owner, methods=cls.callback_methods(owner))
        tree[cls.OWNER] = cls.owner()
        for name, text in (sources or {}).items():
            tree[name] = text
        return tree

    def staged(self, sources=None, reference=None, compiled_only=True):
        baseline = self.tree(reference)
        compiled = {owner: baseline[owner] for owner in [self.OWNER, *self.CALLBACKS]}
        if compiled_only:
            compiled.update(sources or {})
        return baseline, core.stage_search(baseline, compiled)

    def test_staging_splices_only_the_migrated_search_methods(self):
        baseline, (staged, report) = self.staged({
            self.OWNER: self.owner(bodies={self.TARGETS[0]: 'compiled', self.TARGETS[1]: 'compiled'},
                                   source='RecompiledSourceViewModel.java'),
        })

        self.assertEqual(len(staged), len(baseline))
        self.assertEqual(staged['fixture/Owner17.smali'], baseline['fixture/Owner17.smali'])
        self.assertIn('.source "SourceFile"', staged[self.OWNER])
        self.assertEqual(
            [line for line in baseline[self.OWNER].splitlines() if line.startswith('.field ')],
            [line for line in staged[self.OWNER].splitlines() if line.startswith('.field ')])
        staged_methods = {key: value.group() for key, value in core.methods(staged[self.OWNER]).items()}
        compiled_methods = {key: value.group() for key, value in core.methods(
            self.owner(bodies={self.TARGETS[0]: 'compiled', self.TARGETS[1]: 'compiled'},
                       source='RecompiledSourceViewModel.java')).items()}
        for signature in self.TARGETS:
            self.assertEqual(staged_methods[signature], compiled_methods[signature])
        for signature in self.EXTRA:
            self.assertEqual(staged_methods[signature],
                             core.methods(baseline[self.OWNER])[signature].group())
        self.assertTrue(report['partialSourceOwner'])
        self.assertEqual(sorted(report['migratedMethods']), sorted(core.SEARCH_MIGRATED))
        self.assertEqual(report['preservedMethodCount'],
                         len(self.EXTRA) + sum(len(self.FROZEN[owner]) for owner in self.CALLBACKS))
        self.assertEqual(sorted(report['completeSourceOwners']),
                         sorted('L' + owner[:-6] + ';' for owner in self.CALLBACKS))
        self.assertTrue(report['classShellAndMetadataPreserved'])
        self.assertTrue(report['nonTargetOwnerPreserved'])

    def test_callback_bodies_are_spliced_and_frozen_members_are_kept(self):
        targets = sorted(core.SEARCH_CALLBACK_METHODS[self.CALLBACKS[0]])
        baseline, (staged, report) = self.staged({
            self.CALLBACKS[0]: self.callback(self.CALLBACKS[0], bodies={targets[0]: 'compiled'},
                                            source='RecompiledCallback.java',
                                            methods=self.callback_methods(self.CALLBACKS[0])),
        })
        staged_methods = {key: value.group() for key, value in core.methods(staged[self.CALLBACKS[0]]).items()}
        self.assertIn('# compiled', staged_methods[targets[0]])
        self.assertIn('# baseline', staged_methods[self.FROZEN[self.CALLBACKS[0]][0]])
        self.assertEqual(staged_methods[self.FROZEN[self.CALLBACKS[0]][0]],
                         core.methods(baseline[self.CALLBACKS[0]])[self.FROZEN[self.CALLBACKS[0]][0]].group())
        self.assertEqual(report['migratedMethodsByOwner']['L' + self.CALLBACKS[0][:-6] + ';'], targets)

    def test_every_callback_method_is_a_hard_precondition(self):
        for owner, targets in sorted(core.SEARCH_CALLBACK_METHODS.items()):
            for signature in sorted(targets):
                methods = [name for name in self.callback_methods(owner) if name != signature]
                with self.subTest(owner=owner, signature=signature), self.assertRaisesRegex(
                        ValueError, 'Reference search method missing'):
                    self.staged(reference={owner: self.callback(owner, methods=methods)},
                                compiled_only=False)

    def test_compiled_body_identical_to_reference_is_still_spliced(self):
        baseline, (staged, _) = self.staged()
        for owner in [self.OWNER, *self.CALLBACKS]:
            self.assertEqual(staged[owner], baseline[owner])

    def test_staging_rejects_shell_field_and_declaration_drift(self):
        cases = (
            ({self.OWNER: self.owner(superclass='Ljava/lang/Object;')}, 'class shell'),
            ({self.OWNER: self.owner(fields=('httpPrepareThreadPool', 'detailFallbackSearchResult'))}, 'field order'),
            ({self.OWNER: self.owner(fields=('detailFallbackSearchResult', 'httpPrepareThreadPool', 'unknown'))},
             'field is absent'),
            ({self.OWNER: self.owner().replace('.method public final ' + self.TARGETS[0],
                                               '.method public ' + self.TARGETS[0], 1)},
             'declaration differs'),
        )
        for source, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                self.staged(source)

    def test_staging_rejects_unexpected_compiled_members(self):
        extra = self.callback_methods(self.CALLBACKS[0]) + ['helper()V']
        with self.assertRaisesRegex(ValueError, 'absent from the reference class'):
            self.staged({self.CALLBACKS[0]: self.callback(self.CALLBACKS[0], methods=extra)})

    def test_staging_rejects_missing_target_owner_or_extra_owner(self):
        baseline = self.tree()
        compiled = {owner: baseline[owner] for owner in [self.OWNER, *self.CALLBACKS]}
        extra = dict(compiled, **{'fixture/Other.smali': 'other'})
        with self.assertRaisesRegex(ValueError, 'owner set'):
            core.stage_search(baseline, extra)
        without = dict(baseline)
        del without[self.CALLBACKS[1]]
        with self.assertRaisesRegex(ValueError, 'owner set'):
            core.stage_search(without, compiled)

    def test_every_migrated_member_is_required_in_the_reference(self):
        # S1-6 widened the splice from the search entry to the callback result and
        # parse chain; each member must be a hard precondition, not a silent skip.
        for signature in self.TARGETS:
            text = self.owner()
            start = text.index('.method public final ' + signature)
            end = text.index('.end method', start) + len('.end method\n')
            with self.subTest(signature=signature), self.assertRaisesRegex(
                    ValueError, 'Reference search method missing'):
                self.staged(reference={self.OWNER: text[:start] + text[end:]}, compiled_only=False)

    def test_declared_member_contract_covers_every_compile_only_method(self):
        delayed = set(core.PLAYABLEDETAIL_METHODS)
        self.assertEqual(delayed, {'hasPlayableDetail(Lcom/github/tvbox/osc/bean/AbsXml;)Z'})
        self.assertIn(core.PLAYABLEDETAIL_METHOD, core.SEARCH_DECLARED)
        self.assertNotIn(core.PLAYABLEDETAIL_METHOD, core.SEARCH_METHODS)
        compile_only = set(core.SEARCH_DECLARED) - set(core.SEARCH_METHODS) - delayed
        expected = set(self.EXTRA) | {
            '<init>()V', '<clinit>()V',
            'checkPush(Lcom/github/tvbox/osc/bean/AbsXml;)Lcom/github/tvbox/osc/bean/AbsXml;',
            'checkThunder(Lcom/github/tvbox/osc/bean/AbsXml;I)V',
            'summarizeXml(Lcom/github/tvbox/osc/bean/AbsXml;)Ljava/lang/String;',
            'getFixUrlDirect(Ljava/lang/String;)Ljava/lang/String;',
        }
        self.assertEqual(compile_only, expected)
        self.assertEqual(core.SEARCH_COMPILE_ONLY, expected)
        self.assertNotIn(core.PLAYABLEDETAIL_METHOD, core.SEARCH_COMPILE_ONLY)
        self.assertEqual(len(core.SEARCH_METHODS), 10)

    def test_delayed_playabledetail_member_is_not_spliced_at_search_stage(self):
        owner = self.owner(extra=[*self.EXTRA, core.PLAYABLEDETAIL_METHOD])
        compiled = self.owner(bodies={core.PLAYABLEDETAIL_METHOD: 'compiled-playable'},
                              extra=[*self.EXTRA, core.PLAYABLEDETAIL_METHOD])
        baseline = self.tree({self.OWNER: owner})
        compiled_tree = {name: baseline[name] for name in [self.OWNER, *self.CALLBACKS]}
        compiled_tree[self.OWNER] = compiled
        staged, report = core.stage_search(baseline, compiled_tree)
        self.assertIn('# baseline',
                      core.methods(staged[self.OWNER])[core.PLAYABLEDETAIL_METHOD].group())
        self.assertEqual(core.methods(staged[self.OWNER])[core.PLAYABLEDETAIL_METHOD].group(),
                         core.methods(owner)[core.PLAYABLEDETAIL_METHOD].group())
        self.assertNotIn(core.PLAYABLEDETAIL_METHOD, report['migratedMethods'])
        self.assertNotIn('L' + self.OWNER[:-6] + ';->' + core.PLAYABLEDETAIL_METHOD,
                         report['migratedMethods'])

    def test_callback_member_contract_matches_the_frozen_classes(self):
        self.assertEqual(sorted(core.SEARCH_CALLBACK_METHODS), self.CALLBACKS)
        self.assertEqual(len(core.SEARCH_MIGRATED), 17)
        self.assertEqual(sorted(core.SEARCH_OWNERS), sorted([self.OWNER, *self.CALLBACKS]))
        for owner in self.CALLBACKS:
            self.assertIn('run()V' if owner.endswith('$18.smali') else 'onSuccess(Lcom/lzy/okgo/model/Response;)V',
                          core.SEARCH_CALLBACK_METHODS[owner])
        self.assertNotIn('run()V', core.SEARCH_CALLBACK_METHODS[self.CALLBACKS[0]])
        self.assertNotIn(self.BRIDGE, core.SEARCH_MIGRATED)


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

    def test_duplicate_reached_only_through_parent_is_attested(self):
        # The okio synthetic lives in both core13 and the host classes2.dex with the
        # identical shell; the frozen baseline already carried that duplicate.
        self.symbols['core'] = {'C|LChild;|1|LParent;|'}
        for provider in ('primary', 'secondary'):
            self.symbols[provider] = {'C|LParent;|1||', 'M|LParent;->run()V|1'}
        report = self.check({'M|LChild;->run()V'})
        self.assertEqual(report['references'], [{'reference': 'M|LChild;->run()V',
                          'resolvedBy': 'LParent;', 'provider': 'primary'}])
        self.assertEqual(report['preexistingDuplicateProviders'], {'LParent;': ['primary', 'secondary']})

    def test_duplicate_reached_only_through_parent_fails_when_copies_diverge(self):
        self.symbols['core'] = {'C|LChild;|1|LParent;|'}
        self.symbols['primary'] = {'C|LParent;|1||', 'M|LParent;->run()V|1'}
        self.symbols['secondary'] = {'C|LParent;|1||'}
        with self.assertRaisesRegex(ValueError, 'Duplicate class definitions differ'):
            self.check({'M|LChild;->run()V'})


class HistoryHelperStagingTests(unittest.TestCase):
    OWNER = core.PREFIX + 'util/HistoryHelper.smali'

    @classmethod
    def owner(cls, source='SourceFile', superclass='Ljava/lang/Object;',
              field=True, methods=None, extra_body='', with_constructor=False):
        methods = list(core.HISTORYHELPER_METHODS) if methods is None else list(methods)
        text = (('' if source is None else '.source "' + source + '"\n')
                + '.class public abstract Lcom/github/tvbox/osc/util/HistoryHelper;\n')
        text += '.super ' + superclass + '\n'
        if field:
            text += '.field public static final hisNumArray:[Ljava/lang/Integer;\n'
        if with_constructor:
            text += ('.method private constructor <init>()V\n    .registers 1\n'
                     '    invoke-direct {p0}, Ljava/lang/Object;-><init>()V\n    return-void\n.end method\n')
        for identity in methods:
            header = ('.method static constructor ' + identity
                      if identity == '<clinit>()V' else '.method public static ' + identity)
            text += (header + '\n    .registers 0\n' + extra_body +
                     '    return-void\n.end method\n')
        return text

    def baseline(self, owner):
        tree = {f'fixture/Owner{index}.smali': f'owner-{index}' for index in range(511)}
        tree[self.OWNER] = owner
        return tree

    def test_staging_replaces_every_reference_member_and_discards_compiled_constructor(self):
        original = self.owner(source='SourceFile')
        compiled = self.owner(source=None, with_constructor=True,
                              extra_body='    # compiled\n')
        baseline = self.baseline(original)
        staged, report = core.stage_historyhelper(baseline, {self.OWNER: compiled})
        self.assertEqual(len(staged), 512)
        self.assertEqual(staged['fixture/Owner17.smali'], baseline['fixture/Owner17.smali'])
        self.assertIn('.source "SourceFile"', staged[self.OWNER])
        self.assertEqual(
            [line for line in original.splitlines() if line.startswith('.field ')],
            [line for line in staged[self.OWNER].splitlines() if line.startswith('.field ')])
        old = core.methods(original)
        new = core.methods(compiled)
        staged_methods = core.methods(staged[self.OWNER])
        self.assertEqual(set(staged_methods), set(core.HISTORYHELPER_METHODS))
        for identity in core.HISTORYHELPER_METHODS:
            self.assertEqual(staged_methods[identity].group(), new[identity].group(), identity)
        self.assertIn('<init>()V', new)
        self.assertNotIn('<init>()V', staged_methods)
        self.assertEqual(report['migratedMethodCount'], 10)
        self.assertEqual(report['frozenMethodCount'], 0)
        self.assertEqual(report['completeSourceOwners'],
                         ['Lcom/github/tvbox/osc/util/HistoryHelper;'])
        self.assertTrue(report['classShellAndFieldMetadataPreserved'])
        self.assertTrue(report['clinitMigratedFromSource'])
        self.assertEqual(old.keys(), set(core.HISTORYHELPER_METHODS))

    def test_staging_rejects_shell_field_and_method_abi_drift(self):
        original = self.owner()
        baseline = self.baseline(original)
        missing = sorted(core.HISTORYHELPER_METHODS)[1:]
        compiled = self.owner(with_constructor=True)
        cases = (
            (self.owner(superclass='Ljava/lang/String;'), 'class shell'),
            (self.owner(field=False), 'class shell'),
            (self.baseline(self.owner(field=False)), 'class shell'),
            (self.owner(with_constructor=True, extra_body='    # compiled\n').replace(
                '.method public static getApiLineUrl(Ljava/lang/String;)Ljava/lang/String;',
                '.method private static getApiLineUrl(Ljava/lang/String;)Ljava/lang/String;', 1),
             'method declaration differs'),
            (self.baseline(self.owner(methods=missing)), 'reference method set differs'),
        )
        for candidate, message in cases:
            with self.subTest(message=message):
                if isinstance(candidate, dict):
                    with self.assertRaisesRegex(ValueError, message):
                        core.stage_historyhelper(candidate, {self.OWNER: self.owner(with_constructor=True)})
                else:
                    with self.assertRaisesRegex(ValueError, message):
                        core.stage_historyhelper(baseline, {self.OWNER: candidate})

    def test_staging_rejects_extra_compiled_method_and_new_reference(self):
        baseline = self.baseline(self.owner())
        extra = self.owner(with_constructor=True).replace(
            '.end method\n', '.end method\n.method public static surprise()V\n    .registers 0\n'
            '    return-void\n.end method\n', 1)
        with self.assertRaisesRegex(ValueError, 'compiled method set differs'):
            core.stage_historyhelper(baseline, {self.OWNER: extra})
        changed = self.owner(with_constructor=True, extra_body=(
            '    invoke-static {}, Lcom/orhanobut/hawk/Hawk;->get(Ljava/lang/String;Ljava/lang/Object;)Ljava/lang/Object;\n'))
        with self.assertRaisesRegex(ValueError, 'resolved reference'):
            core.stage_historyhelper(baseline, {self.OWNER: changed})


class RoomDataMangerStagingTests(unittest.TestCase):
    OWNER = core.PREFIX + 'cache/RoomDataManger.smali'
    FROZEN = core.ROOMDATA_FROZEN_METHODS

    @classmethod
    def owner(cls, source='SourceFile', superclass='Ljava/lang/Object;', field=True,
              methods=None, with_constructor=False, extra_body='', with_frozen=True):
        methods = list(core.ROOMDATA_SOURCE_METHODS) if methods is None else list(methods)
        text = (('' if source is None else '.source "' + source + '"\n')
                + '.class public abstract Lcom/github/tvbox/osc/cache/RoomDataManger;\n')
        text += '.super ' + superclass + '\n'
        if field:
            text += '.field public static vodInfoStrategy:Lcom/google/gson/ExclusionStrategy;\n'
        if with_constructor:
            text += ('.method private constructor <init>()V\n    .registers 1\n'
                     '    invoke-direct {p0}, Ljava/lang/Object;-><init>()V\n    return-void\n.end method\n')
        for identity in methods:
            header = ('.method static constructor ' + identity
                      if identity == '<clinit>()V' else '.method public static ' + identity)
            text += (header + '\n    .registers 0\n' + extra_body +
                     '    return-void\n.end method\n')
        if with_frozen:
            for identity in cls.FROZEN:
                text += ('.method public static synthetic ' + identity + '\n    .registers 0\n'
                         '    return-void\n.end method\n')
        return text

    def baseline(self, owner):
        tree = {f'fixture/Owner{index}.smali': f'owner-{index}' for index in range(511)}
        tree[self.OWNER] = owner
        return tree

    def test_staging_replaces_business_methods_and_preserves_frozen_lambdas(self):
        original = self.owner()
        compiled = self.owner(source=None, with_constructor=True, extra_body='    # compiled\n',
                              with_frozen=False)
        baseline = self.baseline(original)
        staged, report = core.stage_roomdata(baseline, {self.OWNER: compiled})
        self.assertEqual(len(staged), 512)
        self.assertEqual(staged['fixture/Owner17.smali'], baseline['fixture/Owner17.smali'])
        self.assertIn('.source "SourceFile"', staged[self.OWNER])
        self.assertEqual(
            [line for line in original.splitlines() if line.startswith('.field ')],
            [line for line in staged[self.OWNER].splitlines() if line.startswith('.field ')])
        old = core.methods(original)
        new = core.methods(compiled)
        staged_methods = core.methods(staged[self.OWNER])
        self.assertEqual(set(staged_methods), set(core.ROOMDATA_SOURCE_METHODS) | self.FROZEN)
        for identity in core.ROOMDATA_SOURCE_METHODS:
            self.assertEqual(staged_methods[identity].group(), new[identity].group(), identity)
        for identity in self.FROZEN:
            self.assertEqual(staged_methods[identity].group(), old[identity].group(), identity)
        self.assertIn('<init>()V', new)
        self.assertNotIn('<init>()V', staged_methods)
        self.assertEqual(report['migratedMethodCount'], 13)
        self.assertEqual(report['frozenMethodCount'], 2)
        self.assertEqual(report['completeSourceOwners'],
                         ['Lcom/github/tvbox/osc/cache/RoomDataManger;'])
        self.assertTrue(report['wholeBusinessClassSourceRestored'])
        self.assertTrue(report['frozenMethodsAreSyntheticLambdas'])
        self.assertTrue(report['classShellAndFieldMetadataPreserved'])

    def test_staging_rejects_shell_field_and_method_abi_drift(self):
        original = self.owner()
        baseline = self.baseline(original)
        missing = sorted(core.ROOMDATA_SOURCE_METHODS)[1:]
        compiled = self.owner(with_constructor=True, with_frozen=False)
        cases = (
            (self.owner(superclass='Ljava/lang/String;'), 'class shell'),
            (self.owner(field=False), 'class shell'),
            (self.baseline(self.owner(field=False)), 'class shell'),
            (self.owner(with_constructor=True, with_frozen=False, extra_body='    # compiled\n').replace(
                '.method public static currentHistoryApi()Ljava/lang/String;',
                '.method private static currentHistoryApi()Ljava/lang/String;', 1),
             'method declaration differs'),
            (self.baseline(self.owner(methods=missing)), 'reference method set differs'),
        )
        for candidate, message in cases:
            with self.subTest(message=message):
                if isinstance(candidate, dict):
                    with self.assertRaisesRegex(ValueError, message):
                        core.stage_roomdata(candidate, {self.OWNER: self.owner(
                            with_constructor=True, with_frozen=False)})
                else:
                    with self.assertRaisesRegex(ValueError, message):
                        core.stage_roomdata(baseline, {self.OWNER: candidate})

    def test_staging_rejects_extra_compiled_method_new_reference_and_missing_constructor(self):
        baseline = self.baseline(self.owner())
        extra = self.owner(with_constructor=True, with_frozen=False).replace(
            '.end method\n', '.end method\n.method public static surprise()V\n    .registers 0\n'
            '    return-void\n.end method\n', 1)
        with self.assertRaisesRegex(ValueError, 'compiled method set differs'):
            core.stage_roomdata(baseline, {self.OWNER: extra})
        no_ctor = self.owner(with_frozen=False)
        with self.assertRaisesRegex(ValueError, 'compiled method set differs'):
            core.stage_roomdata(baseline, {self.OWNER: no_ctor})
        changed = self.owner(with_constructor=True, with_frozen=False, extra_body=(
            '    invoke-static {}, Lcom/example/New;->x()V\n'))
        with self.assertRaisesRegex(ValueError, 'resolved reference'):
            core.stage_roomdata(baseline, {self.OWNER: changed})


class PlayableDetailStagingTests(unittest.TestCase):
    OWNER = core.SEARCH_OWNER
    TARGET = core.PLAYABLEDETAIL_METHOD
    OTHER = 'safe(Ljava/lang/String;)Ljava/lang/String;'
    REFERENCE = 'Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z'

    @classmethod
    def owner(cls, body='reference', other_body='baseline', source='SourceFile',
              superclass='Landroidx/lifecycle/ViewModel;', target=True, extra=None,
              reference=REFERENCE, annotation=True):
        text = ('.source "' + source + '"\n.class public L' + cls.OWNER[:-6] + ';\n'
                '.super ' + superclass + '\n')
        if annotation:
            text += ('.annotation system Ldalvik/annotation/MemberClasses;\n'
                     '    value = {"L' + cls.OWNER[:-6] + '$PushUrl;"}\n.end annotation\n')
        text += ('.field public gson:Lcom/google/gson/Gson;\n'
                 '.field public static final httpPrepareThreadPool:Ljava/util/concurrent/ExecutorService;\n')
        if target:
            if body == 'reference':
                target_body = ('    .registers 2\n    invoke-static {v0}, ' + reference + '\n'
                               '    return v0\n')
            else:
                target_body = ('    .registers 2\n    nop\n    invoke-static {v1}, ' + reference + '\n'
                               '    const/4 v0, 0x0\n    return v0\n')
            text += ('.method public final ' + cls.TARGET + '\n' + target_body +
                     '.end method\n')
        for signature in ([cls.OTHER] if extra is None else extra):
            text += ('.method public final ' + signature + '\n    .registers 1\n'
                     '    # ' + other_body + '\n    return-void\n.end method\n')
        return text

    @classmethod
    def baseline(cls, owner):
        tree = {f'fixture/Owner{index}.smali': f'owner-{index}' for index in range(511)}
        tree[cls.OWNER] = owner
        return tree

    def test_staging_splices_only_playable_detail_and_preserves_metadata(self):
        original = self.owner(body='reference', other_body='baseline', source='SourceFile')
        compiled = self.owner(body='compiled', other_body='compiled-other',
                              source='RecompiledSourceViewModel.java')
        baseline = self.baseline(original)
        staged, report = core.stage_playabledetail(baseline, {self.OWNER: compiled})
        self.assertEqual(len(staged), 512)
        self.assertEqual(staged['fixture/Owner17.smali'], baseline['fixture/Owner17.smali'])
        self.assertIn('.source "SourceFile"', staged[self.OWNER])
        self.assertIn('.annotation system Ldalvik/annotation/MemberClasses;', staged[self.OWNER])
        self.assertEqual(
            [line for line in original.splitlines() if line.startswith('.field ')],
            [line for line in staged[self.OWNER].splitlines() if line.startswith('.field ')])
        staged_methods = {key: value.group() for key, value in core.methods(staged[self.OWNER]).items()}
        compiled_methods = {key: value.group() for key, value in core.methods(compiled).items()}
        self.assertEqual(staged_methods[self.TARGET], compiled_methods[self.TARGET])
        self.assertEqual(staged_methods[self.OTHER],
                         core.methods(original)[self.OTHER].group())
        self.assertNotIn('compiled-other', staged[self.OWNER])
        self.assertEqual(report['owner'], 'L' + self.OWNER[:-6] + ';')
        self.assertEqual(report['migratedMethods'], [self.TARGET])
        self.assertEqual(report['changedMethods'], [self.TARGET])
        self.assertEqual(report['preservedMethodCount'], 1)
        self.assertTrue(report['classShellAndFieldMetadataPreserved'])
        self.assertTrue(report['memberReferencesPreserved'])
        self.assertEqual(set(report['methodSha256']), set(staged_methods))
        self.assertEqual(report['methodSha256'][self.TARGET],
                         core.text_sha(compiled_methods[self.TARGET]))

    def test_staging_rejects_shell_declaration_reference_and_owner_drift(self):
        original = self.owner()
        baseline = self.baseline(original)
        cases = (
            ({self.OWNER: self.owner(superclass='Ljava/lang/Object;')}, 'type differs'),
            ({self.OWNER: self.owner().replace('.method public final ' + self.TARGET,
                                                '.method public ' + self.TARGET, 1)},
             'declaration differs'),
            ({self.OWNER: self.owner(body='compiled', reference='LOther;->bad()V')},
             'member references differ'),
            ({self.OWNER: self.owner(target=False)}, 'Compiled playableDetail method is missing'),
            ({self.OWNER: self.owner(extra=[self.OTHER, 'surprise()V'])},
             'absent from the reference class'),
            ({self.OWNER: self.owner(), 'fixture/Other.smali': 'other'}, 'owner set differs'),
            ({}, 'owner set differs'),
        )
        for compiled, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                core.stage_playabledetail(baseline, compiled)
        missing_target = self.baseline(self.owner(target=False))
        with self.assertRaisesRegex(ValueError, 'Reference playableDetail method missing'):
            core.stage_playabledetail(missing_target, {self.OWNER: self.owner()})
        with self.assertRaisesRegex(ValueError, 'owner set differs'):
            core.stage_playabledetail({'fixture/Other.smali': 'other'},
                                      {self.OWNER: self.owner()})
        annotated = self.owner(body='compiled').replace(
            '    return v0\n.end method\n',
            '    return v0\n.annotation runtime Ldalvik/annotation/Throws;\n.end annotation\n.end method\n', 1)
        with self.assertRaisesRegex(ValueError, 'declaration differs'):
            core.stage_playabledetail(baseline, {self.OWNER: annotated})

    def test_declaration_sets_keep_delayed_method_out_of_search_migration(self):
        self.assertEqual(self.TARGET, 'hasPlayableDetail(Lcom/github/tvbox/osc/bean/AbsXml;)Z')
        self.assertEqual(core.PLAYABLEDETAIL_METHODS, {self.TARGET})
        self.assertNotIn(self.TARGET, core.SEARCH_METHODS)
        self.assertIn(self.TARGET, core.SEARCH_DECLARED)
        self.assertNotIn(self.TARGET, core.SEARCH_COMPILE_ONLY)
        self.assertNotIn('L' + self.OWNER[:-6] + ';->' + self.TARGET, core.SEARCH_MIGRATED)
        self.assertEqual(core.S1_PLAYABLEDETAIL_BASELINE_PATH,
                         'tools/baselines/core-playabledetail-s1.dex')
        self.assertEqual(
            core.S1_PLAYABLEDETAIL_BASELINE_SHA,
            '43dadb8c514dcb970621c79e0ccf853729323a32d955de40979e7faa35515b75')


if __name__ == '__main__':
    unittest.main()
