#!/usr/bin/env python3
"""Checks for detached distribution, authentic containers, and no startup seeding."""
from pathlib import Path
import copy
import importlib.util
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import package_split as pack
from patch_no_seed import CLASS, patch_empty_startup, patch_text


class DetachedChecks(unittest.TestCase):
    def test_distribution_removes_both_embedded_layouts(self):
        source = {'classes.dex': b'host', 'assets/core.kpg': b'core',
                  'assets/kore-own/plugins/new-arm64-v8a.koreplugin': b'plugin',
                  'assets/koreplay/plugins/old.kpg': b'legacy',
                  'assets/elsewhere.koreplugin': b'plugin', 'META-INF/CERT.SF': b'sig',
                  'META-INF/LICENSE': b'notice'}
        self.assertEqual(pack.separate_blobs(source), {'classes.dex': b'host',
                         'assets/core.kpg': b'core', 'META-INF/LICENSE': b'notice'})

    def test_baseline_plugins_receive_categories_and_independent_versions(self):
        for label, (category, _, _, _) in pack.INFO.items():
            meta = {'pluginId': label, 'pluginVersion': '1.2.3'}
            changed = pack.decorate(meta)
            pack.validate_metadata(changed)
            self.assertEqual(changed['category'], category)
            self.assertEqual(changed['pluginVersion'], '1.2.4')
            self.assertNotIn('hostVersion', changed)
        self.assertEqual(pack.decorate({'pluginId': 'nodeprojects', 'pluginVersion': '1.0.0',
                                         'requires': ['ui', 'node']})['requires'], ['ui', 'node'])
        self.assertEqual(pack.decorate({'pluginId': 'zhuiju', 'pluginVersion': '1.0.0'})['requires'], ['ui'])

    def test_new_ids_need_only_category_and_interface_metadata(self):
        meta = {'pluginId': 'newengine', 'pluginVersion': '1.0.0', 'category': 'player',
                'displayOrder': 50, 'title': 'New engine', 'description': '', 'requires': [],
                'player': {'engineId': 101, 'factoryClass': 'example.NewFactory'}}
        pack.validate_metadata(meta)
        for invalid in [dict(meta, category='bogus'), dict(meta, displayOrder=True),
                        dict(meta, title='a' * 41), dict(meta, player={'engineId': 3, 'factoryClass': 'x'}),
                        dict(meta, player={'engineId': 101, 'factoryClass': ''})]:
            with self.assertRaises(ValueError):
                pack.validate_metadata(invalid)

    def test_only_two_private_catalog_caches_may_drop_final(self):
        fields = set(pack.CATALOG_FIELDS)
        before = {f + '|26' for f in fields} | {'M|Lhost/Core;->run()V|1'}
        after = {f + '|10' for f in fields} | {'M|Lhost/Core;->run()V|1'}
        self.assertEqual(pack.preserved_declarations('host2', before, after), {f + '|10' for f in fields})
        with self.assertRaises(ValueError):
            pack.preserved_declarations('host', before, after)
        with self.assertRaises(ValueError):
            pack.preserved_declarations('host2', before, after - {'M|Lhost/Core;->run()V|1'})
        field = sorted(fields)[0]
        with self.assertRaises(ValueError):
            pack.preserved_declarations('host2', before, after - {field + '|10'} | {field + '|9'})

    def test_empty_install_opens_manager_without_changing_other_browser_entries(self):
        browser = '    invoke-direct {p0}, Lcom/github/tvbox/osc/mobile/MainActivity;->showFileBrowser()V\n'
        source = browser + '    :cond_34\n' + browser + '    return-void\n'
        changed = patch_empty_startup(source)
        self.assertTrue(changed.startswith(browser))
        self.assertEqual(changed.count('->showPluginManager()V'), 1)
        with self.assertRaises(ValueError):
            patch_empty_startup(changed)

    def test_no_seed_patch_preserves_every_other_method_and_rejects_replay(self):
        source = ('.class public Lcom/github/tvbox/osc/mobile/security/NativeIdentity;\n'
                  '.super Ljava/lang/Object;\n'
                  '.method private static declared-synchronized seedBundled(Landroid/content/Context;)V\n'
                  '    .registers 1\n    const-string v0, "kore-own/plugins"\n'
                  '    const-string v0, "kore-own-v11-mpv-audio"\n    return-void\n.end method\n'
                  '.method public final keyId(Landroid/content/Context;)[B\n    .registers 2\n'
                  '    invoke-static {p1}, Lcom/github/tvbox/osc/mobile/security/NativeIdentity;->seedBundled(Landroid/content/Context;)V\n'
                  '    const/4 v0, 0x0\n    return-object v0\n.end method\n'
                  '.method public final verify(Landroid/content/Context;)Z\n    .registers 2\n'
                  '    const/4 v0, 0x1\n    return v0\n.end method\n')
        changed = patch_text(source)
        self.assertNotIn('invoke-static {p1}', changed)
        self.assertIn('.registers 1\n    return-void\n.end method', changed)
        self.assertEqual(source.split('.method public final verify', 1)[1],
                         changed.split('.method public final verify', 1)[1])
        with self.assertRaises(ValueError):
            patch_text(changed)
        with self.assertRaises(ValueError):
            patch_text(source.replace('kore-own-v11-mpv-audio', 'unexpected'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
