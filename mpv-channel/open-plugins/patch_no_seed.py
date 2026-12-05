#!/usr/bin/env python3
"""Disable bundled-plugin seeding without touching identity or cryptographic checks."""
import argparse
import hashlib
import json
from pathlib import Path
import re

CLASS = 'com/github/tvbox/osc/mobile/security/NativeIdentity.smali'
OWNER = 'Lcom/github/tvbox/osc/mobile/security/NativeIdentity;'


def patch_text(text):
    signature = '.method private static declared-synchronized seedBundled(Landroid/content/Context;)V\n'
    matches = list(re.finditer(re.escape(signature) + r'.*?^\.end method', text, re.M | re.S))
    if len(matches) != 1:
        raise ValueError('Expected one seedBundled implementation')
    body = matches[0].group()
    if 'kore-own/plugins' not in body or 'kore-own-v11-mpv-audio' not in body:
        raise ValueError('Expected authenticated v11 seed implementation')
    disabled = signature + '    .registers 1\n    return-void\n.end method'
    updated = text[:matches[0].start()] + disabled + text[matches[0].end():]
    call = '    invoke-static {p1}, ' + OWNER + '->seedBundled(Landroid/content/Context;)V\n'
    if updated.count(call) != 1:
        raise ValueError('Expected one keyId seed call')
    updated = updated.replace(call, '', 1)
    before = re.findall(r'^\.method[^\n]+', text, re.M)
    after = re.findall(r'^\.method[^\n]+', updated, re.M)
    if before != after:
        raise ValueError('Identity method ABI changed')
    return updated


def patch_empty_startup(text):
    anchor = ('    :cond_34\n'
              '    invoke-direct {p0}, Lcom/github/tvbox/osc/mobile/MainActivity;->showFileBrowser()V\n')
    replacement = anchor.replace('showFileBrowser', 'showPluginManager')
    if text.count(anchor) != 1:
        raise ValueError('Expected v11 no-UI startup fallback')
    return text.replace(anchor, replacement, 1)


def patch_startup_tree(tree, check=False):
    path = Path(tree) / 'com/github/tvbox/osc/mobile/MainActivity.smali'
    original = path.read_text()
    updated = patch_empty_startup(original)
    if not check:
        temporary = path.with_suffix('.open-startup-tmp')
        temporary.write_text(updated)
        temporary.replace(path)
    return {'path': str(path), 'beforeSha256': hashlib.sha256(original.encode()).hexdigest(),
            'afterSha256': hashlib.sha256(updated.encode()).hexdigest(), 'emptyStartupPluginManager': True}


def patch_tree(tree, check=False):
    path = Path(tree) / CLASS
    original = path.read_text()
    updated = patch_text(original)
    result = {'path': CLASS, 'beforeSha256': hashlib.sha256(original.encode()).hexdigest(),
              'afterSha256': hashlib.sha256(updated.encode()).hexdigest(), 'seedCallRemoved': True,
              'seedMethodNoOp': True, 'identityChecksPreserved': True, 'checkOnly': check}
    if not check:
        temporary = path.with_suffix('.no-seed-tmp')
        temporary.write_text(updated)
        temporary.replace(path)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host2-smali', required=True, type=Path)
    parser.add_argument('--host-smali', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if args.host_smali:
        identity = patch_tree(args.host2_smali, True)
        startup = patch_startup_tree(args.host_smali, True)
        if not args.check:
            identity = patch_tree(args.host2_smali)
            startup = patch_startup_tree(args.host_smali)
        print(json.dumps({'identity': identity, 'startup': startup}, indent=2))
    else:
        print(json.dumps(patch_tree(args.host2_smali, args.check), indent=2))
