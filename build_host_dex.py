#!/usr/bin/env python3
"""Replace the identity class and reassemble both DEXes with valid sorted indexes."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from loguru import logger
from binary_patch import valid_dex
from verify_dex_order import violations
from rewrite_dex import patch_smali

ROOT = Path('/tmp/rev-kore-stage1')
BUILD = ROOT / 'host-code-build'
NAME = 'com/github/tvbox/osc/mobile/security/NativeIdentity.smali'


def main():
    metadata = json.loads(Path('/root/archive/kore-own-stage1/signer-public.json').read_text())
    compiled = ROOT / 'identity-build/smali' / NAME
    assert compiled.is_file(), 'Run build_identity.py first'
    BUILD.mkdir(exist_ok=True)
    environment = dict(os.environ, JAVA_TOOL_OPTIONS='-Xmx512m')
    report = {}
    for name, folder in [('classes.dex', 'smali'), ('classes2.dex', 'smali_classes2')]:
        tree = BUILD / folder
        if not tree.exists():
            shutil.copytree(ROOT / 'host-smali' / folder, tree, copy_function=os.link)
        if name == 'classes2.dex':
            target = tree / NAME
            target.unlink(missing_ok=True)
            shutil.copy2(compiled, target)
        counts = {}
        for path in tree.rglob('*.smali'):
            text = path.read_text()
            patched, changes = patch_smali(text, metadata['certificate_sha256'])
            if patched != text:
                temporary = path.with_suffix('.own-tmp')
                temporary.write_text(patched)
                os.replace(temporary, path)  # Detach a work hardlink without touching the pristine source.
            for key, count in changes.items():
                counts[key] = counts.get(key, 0) + count
        output = BUILD / name
        subprocess.run(['smali', 'assemble', '--api', '26', '--jobs', '2', '-o', str(output), str(tree)],
                       env=environment, check=True)
        data = output.read_bytes()
        assert valid_dex(data) and violations(data)['violations'] == 0
        report[name] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
                        'smali_edits': counts, 'string_order_violations': 0}
    logger.remove()
    from androguard.core.dex import DEX
    identity = 'Lcom/github/tvbox/osc/mobile/security/NativeIdentity;'
    for name in ['classes.dex', 'classes2.dex']:
        before = DEX((ROOT / 'host-selected' / name).read_bytes())
        after = DEX((BUILD / name).read_bytes())
        assert set(before.get_classes_names()) == set(after.get_classes_names()), 'Host class set changed'
        for original in before.get_classes():
            current = after.get_class(original.get_name())
            methods = lambda c: {(m.get_name(), m.get_descriptor(), m.get_access_flags()) for m in c.get_methods()}
            fields = lambda c: {(f.get_name(), f.get_descriptor(), f.get_access_flags()) for f in c.get_fields()}
            if original.get_name() == identity:
                assert not any('native' in m.get_access_flags_string().split() for m in current.get_methods())
                public = lambda c: {(m.get_name(), m.get_descriptor()) for m in c.get_methods()
                                    if 'public' in m.get_access_flags_string().split()}
                assert public(original) == public(current)
            else:
                assert methods(original) == methods(current), original.get_name() + ': methods changed'
                assert fields(original) == fields(current), original.get_name() + ': fields changed'
        report[name]['classes'] = len(after.get_classes())
    report['checks'] = {'class_sets_unchanged': True, 'other_class_member_sets_unchanged': True,
                        'identity_public_abi_unchanged': True, 'identity_native_dependency_removed': True,
                        'strict_string_order_valid': True, 'direct_dex_binary_editing': False}
    (BUILD / 'host-code-check.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
