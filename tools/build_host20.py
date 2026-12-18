#!/usr/bin/env python3
"""Build two Own host20 DEX files from official build.20 plus current source overlays.

build_dex(ctx, inputs_dir) is the integration seam. APK resources, authenticated
core/plugin resealing and final APK signing belong to the caller.
"""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
import gc
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import build as driver
import build_host as host
import migrate_host20 as probe
import build20_config as cfg
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'mpv-channel'))
sys.path.insert(0, str(ROOT / 'mpv-channel/open-plugins'))
from rewrite_dex import patch_smali
from package_subtitles import public_abi, symbol_id
from patch_ui13 import canonical_method

OWN_SIGNER = 'dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d'
OWN_PACKAGE = 'com.koreplay.ownapp'
UPSTREAM_PACKAGE = 'com.koreplay.mobile'
UPSTREAM_SIGNER = 'ce52c0dd685aca367dfaff9d372de688760a72a38f13e895e9bcbde431326bf9'
NATIVE = 'Lcom/github/tvbox/osc/mobile/security/NativeIdentity;'
GUARD = 'Lcom/github/tvbox/osc/security/ExecutionGuard;'
POLICY = GUARD[:-1] + '$Policy;'
RELEASE_INTEGRITY = 'Lcom/github/tvbox/osc/mobile/security/ReleaseIntegrity;'
MAIN = 'Lcom/github/tvbox/osc/mobile/MainActivity;'
API_CONFIG_OWNER = 'Lcom/github/tvbox/osc/api/ApiConfig;'
MOBILE_APP = 'Lcom/github/tvbox/osc/mobile/MobileApp;'
VIDEO_VIEW = 'Lxyz/doikki/videoplayer/player/VideoView;'
RESTORED = {NATIVE, GUARD, POLICY}
SCREEN_BRIDGE = host.MANAGER_PREFIX + 'PluginManagerScreenKt;'
SCREEN_CONTENT = host.MANAGER_PREFIX + 'PluginManagerScreenContentKt;'
RETIRED_SCREEN = host.SCREEN_PRIMARY_OWNERS | (host.SCREEN_SECONDARY_OWNERS - {SCREEN_BRIDGE})
OFFICIAL_MANAGER = host.MANAGER_OWNERS | {SCREEN_BRIDGE, SCREEN_CONTENT}
OVERLAYS = (probe.OVERLAYS - RETIRED_SCREEN) | RESTORED | {SCREEN_CONTENT}
METHOD = re.compile(r'^\.method [^\n]* ([^ \n]+)\n.*?^\.end method[ \t]*$', re.M | re.S)
require = host._require


def method_block(text, identity):
    matches = [match for match in METHOD.finditer(text) if match.group(1) == identity]
    require(len(matches) == 1, 'Expected one method: ' + identity)
    return matches[0]


def patch_empty_startup20(text):
    """Redirect both build.20 no-UI startup fallbacks in onCreate to showPluginManager(false).

    build.20 changed MainActivity.onCreate: it checks the ui capability first and
    then checks uiPlugin, each falling back to showFileBrowser(). The old build.13
    anchor (:cond_34) no longer exists, and showPluginManager now takes a boolean
    market flag (false = open the manager screen).
    """
    method = method_block(text, 'onCreate(Landroid/os/Bundle;)V')
    body = method.group()
    call = '    invoke-direct {p0}, Lcom/github/tvbox/osc/mobile/MainActivity;->showFileBrowser()V\n'
    require(body.count(call) == 2, 'Expected two build.20 no-UI fallback calls in onCreate')
    replacement = ('    const/4 v0, 0x0\n'
                   '    invoke-direct {p0, v0}, Lcom/github/tvbox/osc/mobile/MainActivity;->showPluginManager(Z)V\n')
    updated = body.replace(call, replacement)
    return text[:method.start()] + updated + text[method.end():]


def patch_version_method(text, method_name, wide_count, narrow_count):
    method = method_block(text, method_name)
    body = method.group()
    old = re.escape(cfg.UPSTREAM_VERSION_HEX)
    new = cfg.OWN_VERSION_HEX
    body, wide = re.subn(
        r'(?m)^([ \t]*const-wide(?:/16|/32)?\s+[vp]\d+,\s*)' + old + r'([ \t]*)$',
        r'\g<1>' + new + r'\g<2>', body)
    body, narrow = re.subn(
        r'(?m)^([ \t]*const\s+[vp]\d+,\s*)' + old + r'([ \t]*)$',
        r'\g<1>' + new + r'\g<2>', body)
    require(wide == wide_count and narrow == narrow_count,
            'Expected version constants in %s (%s/%s): got %s/%s' % (
                method_name, wide_count, narrow_count, wide, narrow))
    return text[:method.start()] + body + text[method.end():], {
        'wideVersionChecks': wide, 'hostStampNumeric': narrow}


def patch_bootstrap_version(text):
    method = method_block(text, 'install(Landroid/content/Context;)V')
    body = method.group()
    # The new release code exceeds the signed 16-bit operand of the old opcode.
    pattern = r'(?m)^([ \t]*)const-wide(?:/16|/32)?(\s+[vp]\d+,\s*)(?:0x2719|10009)([ \t]*)$'
    body, wide = re.subn(pattern, r'\g<1>const-wide/32\g<2>' + cfg.OWN_VERSION_HEX + r'\g<3>', body)
    stamp = body.count('":10009"')
    require(wide == 1 and stamp == 1,
            'Expected exactly the old version check and hostStamp suffix')
    body = body.replace('":10009"', '":' + str(cfg.OWN_VERSION_CODE) + '"', 1)
    require('10009' not in body and '0x2719' not in body,
            'Old version remains in Bootstrap install')
    return text[:method.start()] + body + text[method.end():], {
        'versionCheck': wide, 'hostStamp': stamp}


def patch_integrity_version(text):
    result, changes = patch_version_method(text, 'initialize(Landroid/content/Context;)Z', 1, 0)
    require(cfg.UPSTREAM_VERSION_HEX not in result and str(cfg.UPSTREAM_VERSION_CODE) not in result,
            'Old version remains in ReleaseIntegrity initialize')
    return result, changes


def stage_host20_sources(destination, sources):
    """Keep Hotfix2 sources intact; compile the reviewed build.20 adaptations."""
    destination = Path(destination)
    require(not destination.exists(), 'Host20 source staging must be fresh')
    for name, expected in sources.items():
        source, target = ROOT / name, destination / name
        require(host._file_sha(source) == expected, 'Source changed before staging: ' + name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    installer = destination / host.INSTALLER_SOURCE
    text = installer.read_text()
    for signature in ('InstalledPlugin install(Context context, Uri uri)',
                      'boolean uninstall(Context context, String id)'):
        before = 'public final ' + signature
        require(text.count(before) == 1, 'Installer source signature changed: ' + signature)
        text = text.replace(before, 'public final synchronized ' + signature, 1)
    installer.write_text(text)
    compatibility = destination / host.COMPAT_SOURCE
    text = compatibility.read_text()
    anchor = '    public final void checkSymbols(String required, String available, String message) {'
    canonical = '''    public final String canonicalSymbol(String symbol) {
        if (!symbol.startsWith("M|")) return symbol;
        int separator = symbol.lastIndexOf('|');
        if (separator <= 1) return symbol;
        int flags;
        try {
            flags = Integer.parseInt(symbol.substring(separator + 1));
        } catch (NumberFormatException ignored) {
            return symbol;
        }
        if ((flags & 8) == 0 || (flags & 16) == 0) return symbol;
        return symbol.substring(0, separator + 1) + (flags & ~16);
    }

'''
    before = 'if (((CharSequence) line).length() > 0) result.add(line);'
    require('canonicalSymbol(' not in text and text.count(anchor) == text.count(before) == 1,
            'Compatibility source anchors changed')
    text = text.replace(anchor, canonical + anchor, 1).replace(
        before, 'if (((CharSequence) line).length() > 0) result.add(canonicalSymbol(line));', 1)
    compatibility.write_text(text)
    catalog_name = host.SOURCE_MODULES['pluginCatalog']
    catalog = destination / catalog_name
    text = catalog.read_text()
    anchor = '    public static synchronized String title(String id) {'
    methods = '''    public static java.util.List<String> groupTitles() {
        return java.util.Arrays.asList(TITLES.clone());
    }

    public static synchronized String group(String id) {
        Entry entry = known.get(id);
        return TITLES[entry == null ? CATEGORIES.length - 1 : rank(entry.category)];
    }

    public static synchronized String orderKey(String id) {
        Entry entry = known.get(id);
        int order = entry == null ? 1000 : entry.order;
        String digits = Long.toString((long) order - Integer.MIN_VALUE);
        return "0000000000".substring(digits.length()) + digits + ":" + id;
    }

'''
    require(text.count(anchor) == 1 and 'orderKey(' not in text, 'Catalog source anchor changed')
    catalog.write_text(text.replace(anchor, methods + anchor, 1))
    return {name: {'inputSha256': sources[name], 'stagedSha256': host._file_sha(destination / name)}
            for name in (host.INSTALLER_SOURCE, host.COMPAT_SOURCE, catalog_name)}


def canonical_smali(text):
    """Canonicalize Smali while preserving executable and metadata semantics.

    Debug line/local directives and comment/whitespace placement are omitted.
    Offset-derived labels are renamed by definition order, preserving every target.
    Catch directives, register/local-count declarations and literal strings remain.
    Annotation payloads remain attached to class/field/method declarations; parameter
    annotations also retain their parameter register so binding changes are detected.
    """
    lines = text.splitlines()

    def clean(line):
        stripped = line.strip()
        if not stripped or stripped.startswith('#'):
            return None
        if (stripped.startswith(('.line ', '.local ', '.end local ', '.restart local ', '.source '))
                or stripped in {'.prologue', '.epilogue'}):
            return None
        parts = re.split(r'("(?:[^"\\]|\\.)*")', stripped)
        return ''.join(part if index % 2 else re.sub(r'\s+', ' ', part)
                       for index, part in enumerate(parts))

    def take_annotation(rows, index):
        require(rows[index].strip().startswith('.annotation '), 'Malformed Smali annotation')
        block = []
        while index < len(rows):
            row = clean(rows[index])
            require(row is not None, 'Blank/debug line inside annotation')
            block.append(row)
            index += 1
            if row == '.end annotation':
                return tuple(block), index
        raise ValueError('Unterminated Smali annotation')

    def annotations_and_body(rows):
        annotations, body, index = [], [], 0
        while index < len(rows):
            raw = rows[index]
            stripped = raw.strip()
            if stripped.startswith('.param '):
                parameter = re.match(r'^\.param\s+([vp]\d+)(?=,|\s|$)', stripped)
                register = parameter.group(1) if parameter else clean(raw)
                probe = index + 1
                while probe < len(rows) and (not rows[probe].strip() or rows[probe].lstrip().startswith('#')):
                    probe += 1
                if probe >= len(rows) or rows[probe].strip() != '.end param' and not rows[probe].strip().startswith('.annotation '):
                    index += 1
                    continue
                parameter_annotations, parameter_rows = [], []
                index = probe
                closed = False
                while index < len(rows):
                    parameter_row = rows[index]
                    if parameter_row.strip() == '.end param':
                        index += 1
                        closed = True
                        break
                    if parameter_row.strip().startswith('.annotation '):
                        annotation, index = take_annotation(rows, index)
                        parameter_annotations.append(annotation)
                    else:
                        value = clean(parameter_row)
                        if value is not None:
                            parameter_rows.append(value)
                        index += 1
                if parameter_annotations:
                    require(closed, 'Unterminated annotated Smali parameter')
                    body.append(('parameter', register, tuple(parameter_annotations), tuple(parameter_rows)))
                elif parameter_rows:
                    body.append(('parameter', register, (), tuple(parameter_rows)))
                continue
            if stripped.startswith('.annotation '):
                annotation, index = take_annotation(rows, index)
                annotations.append(annotation)
                continue
            row = clean(raw)
            if row is not None:
                body.append(row)
            index += 1
        return tuple(annotations), tuple(body)

    class_rows, fields, methods = [], [], []
    class_annotations = []
    index = 0
    while index < len(lines):
        raw = lines[index]
        stripped = raw.strip()
        if stripped.startswith('.field '):
            header = clean(raw)
            index += 1
            rows = []
            while index < len(lines) and not lines[index].strip().startswith(('.field ', '.method ')):
                if lines[index].strip() == '.end field':
                    index += 1
                    break
                rows.append(lines[index]); index += 1
            annotations, body = annotations_and_body(rows)
            require(not body, 'Unexpected executable content in field declaration')
            fields.append((header, annotations))
            continue
        if stripped.startswith('.method '):
            header = clean(raw)
            index += 1
            rows = []
            while index < len(lines):
                rows.append(lines[index])
                if lines[index].strip() == '.end method':
                    index += 1
                    break
                index += 1
            annotations, body = annotations_and_body(canonical_method('\n'.join(rows)).splitlines())
            methods.append((header, annotations, body))
            continue
        if stripped.startswith('.annotation '):
            annotation, index = take_annotation(lines, index)
            class_annotations.append(annotation)
            continue
        row = clean(raw)
        if row is not None and (row.startswith(('.class ', '.super ', '.implements '))):
            class_rows.append(row)
        index += 1
    return {'class': tuple(class_rows), 'annotations': tuple(class_annotations),
            'fields': tuple(fields), 'methods': tuple(methods)}


def smali_semantics_equal(left, right):
    return canonical_smali(left) == canonical_smali(right)


def declarations(text, owner):
    return host._screen_contract(text, owner)


def text_inventory(trees):
    result = {}
    for member, tree in trees.items():
        for path in sorted(tree.rglob('*.smali')):
            owner = 'L' + path.relative_to(tree).with_suffix('').as_posix() + ';'
            require(owner not in result, 'Duplicate owner in staged DEX files: ' + owner)
            result[owner] = (member, path, host._file_sha(path))
    return result


def disassemble(ctx, work, data, label, owners=None):
    dex = work / (label + '.dex')
    tree = work / (label + '-smali')
    dex.write_bytes(data)
    args = [ctx.tools['baksmali'], 'disassemble', dex, '-o', tree, '-j', '2']
    if owners:
        args += ['--classes', ','.join(sorted(owners))]
    host._run(ctx, args, 'host20-disassemble-' + label)
    return tree


def union_symbols(facts):
    return set().union(*(value['symbols'] for value in facts.values()))


def public_abi_delta(before, after):
    previous, current = public_abi(before), public_abi(after)
    return {'missing': sorted(previous - current), 'added': sorted(current - previous),
            'officialPublicSymbolCount': len(previous)}


def validate_public_abi(before, after, retired=()):
    """Official public ABI must survive, except for classes a phase B batch retires on
    purpose (the shipped anonymous callbacks it replaces with named stand-ins)."""
    delta = public_abi_delta(before, after)
    retired = set(retired)
    exempt = {row for row in delta['missing'] if host._owner(row) in retired}
    missing = set(delta['missing']) - exempt
    require(not missing, 'Official public ABI was removed or changed: ' + ', '.join(sorted(missing)[:8]))
    return {'officialPublicAbiPreserved': True,
            'officialPublicSymbolCount': delta['officialPublicSymbolCount'],
            'ownPublicSymbolAdditions': len(delta['added']),
            'retiredOwnerSymbols': sorted(exempt)}


def preserve_official_downloaders(overlay, symbols, official, official_symbols):
    """The recovered downloader has no Own hooks; retain the build.20 implementation."""
    owners = host.DOWNLOADER_OWNERS
    require(owners <= overlay.keys() and owners <= official.keys(), 'Downloader owner missing')
    preserved = {}
    for owner in sorted(owners):
        require(declarations(overlay[owner], owner)['class'] == declarations(official[owner], owner)['class'],
                'Downloader hierarchy changed: ' + owner)
        overlay[owner] = official[owner]
        preserved[owner] = probe.digest(official[owner].encode())
    expected = {row for row in symbols if host._owner(row) not in owners}
    expected.update(row for row in official_symbols if host._owner(row) in owners)
    return expected, preserved


def patch_manager_refresh(text):
    identity = 'refreshInstalled(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;'
    match = method_block(text, identity)
    body = match.group()
    mask, null = '    const/16 v15, 0x1fc\n', '    const/4 v11, 0x0\n'
    require(body.count(mask) == 1, 'Manager refresh default mask changed')
    start = body.index(mask)
    call = '    invoke-static/range {v2 .. v16}, ' + host.MANAGER_PREFIX + 'PluginManagerState;->copy$default('
    end = body.index(call, start)
    region = body[start:end]
    require(region.count(null) == 1, 'Manager refresh failure argument changed')
    hook = ('    invoke-virtual {v2}, ' + host.MANAGER_PREFIX + 'PluginManagerState;->getFailures()Ljava/util/Map;\n'
            '    move-result-object v11\n'
            '    invoke-static {v11}, Lcom/koreplay/plugins/open/OpenPluginCatalog;->failures(Ljava/util/Map;)Ljava/util/Map;\n'
            '    move-result-object v11\n')
    region = region.replace(mask, '    const/16 v15, 0xfc\n', 1).replace(null, hook, 1)
    patched = body[:start] + region + body[end:]
    return text[:match.start()] + patched + text[match.end():]


def patch_manager_titles(text):
    for identity, target, result in (
            ('pluginTitle(Ljava/lang/String;)Ljava/lang/String;', 'title', 'Ljava/lang/String;'),
            ('rememberTitles(Ljava/util/List;)V', 'remember', 'V')):
        match = method_block(text, identity)
        parameters = identity[identity.index('('):identity.index(')') + 1]
        body = (match.group().splitlines()[0] + '\n    .registers 1\n\n'
                '    invoke-static {p0}, Lcom/koreplay/plugins/open/OpenPluginCatalog;->' + target + parameters + result + '\n')
        body += '    return-void\n' if result == 'V' else '    move-result-object p0\n    return-object p0\n'
        text = text[:match.start()] + body + '.end method' + text[match.end():]
    return text


def patch_manager_content(text):
    replacements = {}
    identity = 'pluginGroupOf(Ljava/lang/String;)Ljava/lang/String;'
    original = method_block(text, identity).group()
    replacements[identity] = (original.splitlines()[0] + '\n    .registers 1\n\n'
        '    invoke-static {p0}, Lcom/koreplay/plugins/open/OpenPluginCatalog;->group(Ljava/lang/String;)Ljava/lang/String;\n'
        '    move-result-object p0\n    return-object p0\n.end method')
    identity = 'PluginManagerScreen$lambda$20$2(' + host.MANAGER_PREFIX + 'ManagedPluginItem;)Ljava/lang/Comparable;'
    original = method_block(text, identity).group()
    before = '    invoke-virtual {p0}, ' + host.MANAGER_PREFIX + 'ManagedPluginItem;->getTitle()Ljava/lang/String;'
    require(original.count(before) == 1, 'Manager sorting key changed')
    after = before.replace('getTitle()', 'getId()')
    body = original.replace(before, after, 1)
    anchor = '    return-object p0\n'
    require(body.count(anchor) == 1, 'Manager sorting return changed')
    replacements[identity] = body.replace(anchor,
        '    invoke-static {p0}, Lcom/koreplay/plugins/open/OpenPluginCatalog;->orderKey(Ljava/lang/String;)Ljava/lang/String;\n'
        '    move-result-object p0\n' + anchor, 1)
    original = method_block(text, '<clinit>()V').group()
    before = ('    filled-new-array {v2, v3, v0, v1}, [Ljava/lang/String;\n\n'
              '    move-result-object v0\n\n'
              '    invoke-static {v0}, Lkotlin/collections/CollectionsKt__CollectionsKt;->listOf([Ljava/lang/Object;)Ljava/util/List;')
    require(original.count(before) == 1, 'Manager group list changed')
    replacements['<clinit>()V'] = original.replace(before,
        '    invoke-static {}, Lcom/koreplay/plugins/open/OpenPluginCatalog;->groupTitles()Ljava/util/List;', 1)
    return METHOD.sub(lambda match: replacements.get(match.group(1), match.group()), text)


def migrate_manager20(overlay, symbols, official, official_symbols):
    require(OFFICIAL_MANAGER <= official.keys(), 'Official manager class missing')
    patches = {
        host.MANAGER_PREFIX + 'PluginManagerViewModel;': patch_manager_refresh,
        host.MANAGER_TITLES_OWNER: patch_manager_titles,
        SCREEN_CONTENT: patch_manager_content,
    }
    staged, report = {}, {}
    for owner in sorted(OFFICIAL_MANAGER):
        original = official[owner]
        updated = patches[owner](original) if owner in patches else original
        require(declarations(original, owner) == declarations(updated, owner),
                'Manager patch changed declarations: ' + owner)
        staged[owner] = updated
        report[owner] = {'officialSha256': probe.digest(original.encode()),
                         'stagedSha256': probe.digest(updated.encode()),
                         'ownHooksApplied': owner in patches}
    for owner in RETIRED_SCREEN:
        overlay.pop(owner, None)
    overlay.update(staged)
    replaced = OFFICIAL_MANAGER | RETIRED_SCREEN
    expected = {row for row in symbols if host._owner(row) not in replaced}
    expected.update(row for row in official_symbols if host._owner(row) in OFFICIAL_MANAGER)
    return expected, report


def check_migrated_references(before, after):
    owners = OFFICIAL_MANAGER | host.DOWNLOADER_OWNERS | RETIRED_SCREEN | {host.CATALOG_OWNER}

    def unresolved(facts):
        defined = {symbol_id(row) for value in facts.values() for row in value['symbols']}
        referenced = {row for value in facts.values() for row in value['references']
                      if host._owner(row) in owners}
        return referenced - defined

    existing, current = unresolved(before), unresolved(after)
    missing = current - existing
    require(not missing, 'New unresolved migrated-manager references: ' + ', '.join(sorted(missing)[:8]))
    return {'noNewUnresolvedManagerReferences': True,
            'inheritedOrPreexistingReferences': sorted(current)}


def verify_own_identity(data):
    from loguru import logger
    logger.remove()
    from androguard.core.dex import DEX
    dex = DEX(data)
    cls = dex.get_class(NATIVE)
    require(cls is not None, 'Own NativeIdentity is absent')
    require(not any(method.get_access_flags() & 0x100 for method in cls.get_methods()),
            'NativeIdentity still declares a native method')
    seeds = [method for method in cls.get_methods() if method.get_name() == 'seedBundled']
    require(len(seeds) == 1 and seeds[0].get_code().get_bc().get_raw() == b'\x0e\x00',
            'NativeIdentity bundled seeding is active')
    require(not any('->seedBundled(' in instruction.get_output()
                    for method in cls.get_methods() for instruction in method.get_instructions()
                    if instruction.get_name().startswith('invoke-')), 'NativeIdentity still invokes bundled seeding')
    return {'nativeIdentityHasNoNativeMethods': True, 'bundledSeedingDisabled': True}


def inspect_versions(data, owner, method_name, expected_constants, expected_strings=0):
    from loguru import logger
    logger.remove()
    from androguard.core.dex import DEX
    dex = DEX(data)
    cls = dex.get_class(owner)
    require(cls is not None, 'Version owner is missing: ' + owner)
    methods = [method for method in cls.get_methods() if method.get_name() == method_name]
    require(len(methods) == 1, 'Version method is missing or ambiguous')
    rows = [(instruction.get_name(), instruction.get_output()) for instruction in methods[0].get_instructions()]
    numeric = [output.rsplit(', ', 1)[-1] for op, output in rows if op.startswith('const') and not op.startswith('const-string')]
    expected = {str(cfg.OWN_VERSION_CODE), cfg.OWN_VERSION_HEX}
    old = {str(cfg.UPSTREAM_VERSION_CODE), cfg.UPSTREAM_VERSION_HEX}
    constants = sum(value in expected for value in numeric)
    stale = any(value in old or value in {'10009', '0x2719'} for value in numeric)
    stamps = sum(':' + str(cfg.OWN_VERSION_CODE) in output
                 for op, output in rows if op.startswith('const-string'))
    require(constants == expected_constants and stamps == expected_strings and not stale,
            'Actual DEX version check/stamp differs from %s: %s' % (cfg.OWN_VERSION_CODE, owner))
    return {'numericVersionChecks': constants, 'hostStampSuffixes': stamps}


def prepared_inputs(inputs_dir, upstream, reference_path):
    directory = Path(inputs_dir).resolve()
    record_path = directory / 'input-record.json'
    record = json.loads(record_path.read_text())
    require(record['status'] == 'PASS', 'Prepared input record is not PASS')
    for member, data in upstream.items():
        require((directory / 'new-host' / member).read_bytes() == data,
                'Prepared host input differs from pinned official APK: ' + member)
    expected = {'new-core': '1b89aece56d97684e435fd4eb9d8c44ef31f19483b17e67055e7a01ee3132190',
                'own-core': 'c33ce020779b18c1e95860dc74c84bf5c8c2f72cb208663247365086f0083fef'}
    checked = {}
    for name, sha in expected.items():
        row = record['payloads'][name]
        path = directory / name / 'classes.dex'
        require(row['dexSha256'] == sha == host._file_sha(path), 'Prepared core digest changed: ' + name)
        require(row.get('aesGcmVerified') is True, 'Prepared core lacks authenticated decryption evidence')
        source = probe.UPSTREAM_SHA if name == 'new-core' else host.REFERENCE_SHA
        require(host._file_sha(Path(row['source'])) == source, 'Prepared payload source changed: ' + name)
        checked[name] = {'path': str(path), 'sha256': sha}
    return {'directory': str(directory), 'recordSha256': host._file_sha(record_path),
            'cores': checked, 'referenceApk': str(reference_path)}


def build_dex(ctx, inputs_dir, *, b_batches=()):
    """Return a JSON-compatible record and leave classes.dex/classes2.dex in ctx.out.

    `b_batches` selects phase B host source-takeover batches (see tools/b_host20.py);
    the default stays the phase-one build.
    """
    out = Path(ctx.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    targets = [out / name for name in (*probe.MEMBERS, 'host20-build.json')]
    require(not any(path.exists() for path in targets), 'Host20 DEX/report outputs must be new')
    settings = {name: getattr(ctx, name) for name in
                ('root', 'inputs', 'tools', 'libraries', 'archive', 'dex2jarLibraries', 'manifest')}
    reference_path = host._input(ctx, 'host')
    upstream_path = Path(ctx.inputs.get('host_upstream', ROOT / probe.UPSTREAM))
    report = {'schemaVersion': 1, 'status': 'building', 'versionCode': cfg.OWN_VERSION_CODE,
              'applicationId': OWN_PACKAGE, 'signerSha256': OWN_SIGNER,
              'privateSigningKeysRead': False, 'apkProduced': False, 'deviceTestsExecuted': False,
              'phaseBSourcesUsed': bool(b_batches), 'bBatches': list(b_batches), 'phaseB': None,
              'limitations': ['DEX migration only; caller must rewrite resources and reseal the matching core/plugins.',
                              'Static DEX/ABI/readback gates are not Android or behavioral regression.']}
    command_start = len(ctx.commands)
    try:
        report['tools'] = probe.check_tools(settings)
        reference, ref_facts, ref_summary = probe.apk_input(reference_path, host.REFERENCE_SHA)
        upstream, up_facts, up_summary = probe.apk_input(upstream_path, probe.UPSTREAM_SHA)
        require(ref_summary['applicationId'] == OWN_PACKAGE
                and up_summary['versionCode'] == cfg.UPSTREAM_VERSION_CODE,
                'Unexpected host identities')
        report['inputs'] = {'reference': ref_summary, 'official': up_summary,
                            'prepared': prepared_inputs(inputs_dir, upstream, reference_path)}
        sources = probe.source_inventory()
        report['sourceSha256'] = dict(sources, **{
            'tools/build_host20.py': host._file_sha(ROOT / 'tools/build_host20.py'),
            'rewrite_dex.py': host._file_sha(ROOT / 'rewrite_dex.py'),
            'mpv-channel/open-plugins/patch_no_seed.py': host._file_sha(ROOT / 'mpv-channel/open-plugins/patch_no_seed.py')})
        with tempfile.TemporaryDirectory(prefix='rev-kore-host20-sources-') as temporary:
            source_root = Path(temporary) / 'source'
            report['phase1SourceAdaptations'] = stage_host20_sources(source_root, sources)
            overlay, overlay_symbols = probe.compile_overlays(
                dict(settings, root=source_root), reference, sources, report,
                log_dir=Path(ctx.work) / 'logs', synchronize_installer=True)
        overlay[host.BOOTSTRAP_OWNER], bootstrap_changes = patch_bootstrap_version(overlay[host.BOOTSTRAP_OWNER])
        with tempfile.TemporaryDirectory(prefix='rev-kore-host20-final-') as temporary:
            work = Path(temporary).resolve()
            require(work.parent == Path(tempfile.gettempdir()).resolve(), 'Unexpected temporary root')
            with redirect_stdout(sys.stderr):
                own_tree = disassemble(ctx, work, reference['classes2.dex'], 'own-identity', RESTORED)
                trees = {member: disassemble(ctx, work, data, 'official-' + member.replace('.', '-'))
                         for member, data in upstream.items()}
            for owner in RESTORED:
                overlay[owner] = (own_tree / (owner[1:-1] + '.smali')).read_text()
            baseline = text_inventory(trees)
            overlay_symbols, report['officialDownloaderSmaliPreserved'] = preserve_official_downloaders(
                overlay, overlay_symbols,
                {owner: baseline[owner][1].read_text() for owner in host.DOWNLOADER_OWNERS},
                union_symbols(up_facts))
            overlay_symbols, report['managerMigration'] = migrate_manager20(
                overlay, overlay_symbols,
                {owner: baseline[owner][1].read_text() for owner in OFFICIAL_MANAGER},
                union_symbols(up_facts))
            report['retiredLegacyScreenOwners'] = sorted(RETIRED_SCREEN)
            integrity_member, integrity_path, _ = baseline[RELEASE_INTEGRITY]
            integrity_before = integrity_path.read_text()
            integrity_after, integrity_changes = patch_integrity_version(integrity_before)
            require(declarations(integrity_before, RELEASE_INTEGRITY) ==
                    declarations(integrity_after, RELEASE_INTEGRITY),
                    'ReleaseIntegrity declarations changed')
            integrity_path.write_text(integrity_after)
            report['versionChanges'] = {'bootstrap': bootstrap_changes, 'integrity': integrity_changes}
            mapping = probe.placement({owner: row[0] for owner, row in baseline.items()}, OVERLAYS, 'official')
            report['placement'] = mapping
            report['overlays'] = {owner: {'kind': ('officialBuild20WithOwnHooks' if owner in OFFICIAL_MANAGER else
                                                 'officialBuild20' if owner in host.DOWNLOADER_OWNERS else
                                                 'currentSource' if owner in probe.OVERLAYS else 'fixedOwnIdentity'),
                                         'sha256': probe.digest(text.encode()), 'member': mapping[owner]}
                                  for owner, text in sorted(overlay.items())}
            expected_symbols = overlay_symbols | {row for value in ref_facts.values() for row in value['symbols']
                                                   if host._owner(row) in RESTORED}
            official_overlay_symbols = {row for row in union_symbols(up_facts)
                                        if host._owner(row) in OVERLAYS}
            report['overlayPublicAbi'] = public_abi_delta(official_overlay_symbols, expected_symbols)
            validate_public_abi(official_overlay_symbols, expected_symbols)
            changed = {}
            changed[RELEASE_INTEGRITY] = 'versionCheck'
            for owner, text in sorted(overlay.items()):
                if owner in baseline:
                    original = baseline[owner][1].read_text()
                    require(owner == NATIVE or declarations(original, owner)['class'] == declarations(text, owner)['class'],
                            'Overlay class hierarchy/access changed: ' + owner)
                path = trees[mapping[owner]] / (owner[1:-1] + '.smali')
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
                changed[owner] = 'overlay'
            main = baseline[MAIN][1]
            before = main.read_text()
            after = patch_empty_startup20(before)
            require(declarations(before, MAIN) == declarations(after, MAIN), 'MainActivity declarations changed')
            main.write_text(after)
            changed[MAIN] = 'noUiPluginManager'
            literals = {}
            for owner, (_, path, _) in text_inventory(trees).items():
                before = path.read_text()
                after, counts = patch_smali(before, OWN_SIGNER)
                if counts:
                    require(declarations(before, owner) == declarations(after, owner),
                            'Identity literal rewrite changed a declaration: ' + owner)
                    path.write_text(after)
                    literals[owner] = counts
                    if owner not in changed:
                        changed[owner] = 'identityLiteralsOnly'
            phase_b = None
            if b_batches:
                import b_host20
                inventory = text_inventory(trees)
                # b_host20 works on the Smali tree keyed by relative .smali path.
                texts = {owner[1:-1] + '.smali': path.read_text(encoding='utf-8')
                         for owner, (_, path, _) in inventory.items()}
                merged, phase_b = b_host20.apply(ctx, work, texts, tuple(b_batches))

                def container_of(owner):
                    """Find the Smali directory a class of this build belongs to."""
                    for candidate, (member, path, _) in inventory.items():
                        if owner.startswith(candidate[:-1]) or candidate.startswith(owner[:-1]):
                            return member, path.parent
                    return None, None

                for name in sorted(merged):
                    if merged[name] == texts.get(name):
                        continue
                    owner = 'L' + name[:-6] + ';'
                    if owner in inventory:
                        inventory[owner][1].write_text(merged[name], encoding='utf-8')
                        changed[owner] = 'phaseBSource'
                        continue
                    # A batch may add a class it declares as the named replacement for a
                    # retired anonymous one; it lands beside the class that declares it.
                    member, folder = container_of(owner)
                    require(folder is not None, 'Phase B added class has no container: ' + owner)
                    target = folder / name.rsplit('/', 1)[-1]
                    require(not target.exists(), 'Phase B added class would overwrite a file: ' + owner)
                    target.write_text(merged[name], encoding='utf-8')
                    changed[owner] = 'phaseBSourceAdded'
                # A batch may retire a class it replaces (the named stand-ins for shipped
                # anonymous callbacks).  The Smali file has to leave the tree, or the
                # assembler would keep shipping the class the batch retired.
                retired = [name for name in texts if name not in merged]
                for name in retired:
                    owner = 'L' + name[:-6] + ';'
                    require(owner in inventory, 'Retired phase B class is not in the inventory: ' + owner)
                    inventory[owner][1].unlink()
                    del inventory[owner]
                    changed[owner] = 'phaseBRetired'
                    baseline.pop(owner, None)
                report['phaseBRetiredClasses'] = sorted('L' + name[:-6] + ';' for name in retired)
                report['phaseBSourcesUsed'] = True
                report['bBatches'] = list(b_batches)
                report['phaseB'] = phase_b
            final_tree = text_inventory(trees)
            untouched = set(baseline) - changed.keys()
            require(all(baseline[owner][2] == final_tree[owner][2] for owner in untouched),
                    'Non-target Smali changed')
            require(final_tree[MOBILE_APP][2] == baseline[MOBILE_APP][2]
                    and final_tree[VIDEO_VIEW][2] == baseline[VIDEO_VIEW][2], 'Official MobileApp/VideoView changed')
            report.update(identityLiteralChanges=literals, changedOwners=changed,
                          unchangedOfficialSmaliCount=len(untouched),
                          officialMobileAppPreserved=True, officialVideoViewPreserved=True)
            candidate = {}
            with redirect_stdout(sys.stderr):
                for member, tree in trees.items():
                    output = work / ('final-' + member)
                    label = 'host20-final-' + member.replace('.', '-')
                    host._run(ctx, [ctx.tools['smali'], 'assemble', tree, '-o', output, '-j', '1'],
                               label)
                    if not output.is_file():
                        log = Path(ctx.work) / 'logs' / (label + '.log')
                        text = log.read_text() if log.is_file() else 'missing smali log'
                        (out / (label + '-failure.log')).write_text(text)
                        raise RuntimeError('smali returned no DEX (' + member + '); errors: ' + text[-2000:])
                    candidate[member] = output.read_bytes()
            actual = {member: probe.facts(data, 'final/' + member) for member, data in candidate.items()}
            phase_b_added, phase_b_retired = {}, set()
            if phase_b:
                placements = probe.locations(actual)
                for stage in phase_b['stages'].values():
                    for owner in stage['stage']['addedClasses']:
                        container = placements.get(API_CONFIG_OWNER)
                        require(container is not None,
                                'Phase B added class has no host DEX: ' + owner)
                        phase_b_added[owner] = container
                    phase_b_retired.update(stage['stage']['retiredClasses'])
            report['gates'] = probe.verify_candidate(up_facts, actual, OVERLAYS, expected_symbols,
                                                    mapping, phase_b_added, phase_b_retired)
            report['gates'].update(validate_public_abi(union_symbols(up_facts), union_symbols(actual),
                                                     phase_b_retired))
            report['gates'].update(check_migrated_references(up_facts, actual))
            report['gates']['phaseBAddedClasses'] = sorted(phase_b_added)
            report['gates']['phaseBRetiredClasses'] = sorted(phase_b_retired)
            report['gates'].update(verify_own_identity(candidate[mapping[NATIVE]]))
            report['versionReadback'] = {
                'bootstrap': inspect_versions(candidate[mapping[host.BOOTSTRAP_OWNER]], host.BOOTSTRAP_OWNER, 'install', 1, 1),
                'integrity': inspect_versions(candidate[integrity_member], RELEASE_INTEGRITY, 'initialize', 1, 0)}
            for member, data in candidate.items():
                require(UPSTREAM_PACKAGE.encode() not in data and UPSTREAM_SIGNER.encode() not in data,
                        'Official identity literal remains in final ' + member)
            for member, data in candidate.items():
                with redirect_stdout(sys.stderr):
                    readback = disassemble(ctx, work, data, 'readback-' + member.replace('.', '-'))
                for owner, (container, path, _) in final_tree.items():
                    if container != member:
                        continue
                    emitted = readback / (owner[1:-1] + '.smali')
                    require(emitted.is_file(), 'Final DEX Smali readback missing: ' + owner)
                    require(declarations(path.read_text(), owner) == declarations(emitted.read_text(), owner),
                            'Final DEX declaration readback differs: ' + owner)
                    require(smali_semantics_equal(path.read_text(), emitted.read_text()),
                            'Final DEX semantic readback differs: ' + owner)
            report['gates']['allFinalSmaliSemanticRoundtripVerified'] = True
            require(probe.source_inventory() == sources, 'Production sources changed during host20 migration')
            report['dex'] = {member: info['budget'] for member, info in actual.items()}
            for member, data in candidate.items():
                target = out / member
                target.write_bytes(data)
                require(host._file_sha(target) == report['dex'][member]['sha256'], 'Published DEX changed')
                report['dex'][member]['path'] = str(target)
            del actual
            gc.collect()
            require(work.parent == Path(tempfile.gettempdir()).resolve(), 'Unexpected cleanup root')
        report.update(status='PASS', temporarySmaliRemoved=True)
    except Exception as error:
        report.update(status='FAIL', error=type(error).__name__ + ': ' + str(error))
        raise
    finally:
        report.setdefault('commands', []).extend(ctx.commands[command_start:])
        (out / 'host20-build.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, default=Path('/tmp/rev-kore-build20-prep2'))
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--b-batches', default='')
    args = parser.parse_args(argv)
    out = args.out.resolve()
    require(out.is_relative_to(ROOT / 'out/upstream-build20-20261215/host20'), 'CLI outputs belong in the dedicated host20 directory')
    settings = driver.load_settings(manifest=ROOT / 'tools/build-inputs20.json')
    with tempfile.TemporaryDirectory(prefix='rev-kore-host20-driver-') as temporary:
        ctx = probe.ProbeContext(settings, Path(temporary) / 'commands', out)
        with redirect_stdout(sys.stderr):
            result = build_dex(ctx, args.inputs,
                               b_batches=tuple(name for name in args.b_batches.split(',') if name))
        print(json.dumps({'status': result['status'], 'dex': result['dex'], 'report': str(out / 'host20-build.json')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
