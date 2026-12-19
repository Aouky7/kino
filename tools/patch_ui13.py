#!/usr/bin/env python3
"""Three-way migration of reviewed Own UI seams into authenticated UI 1.0.12.

Upstream remains the class/resource base. Shared classes merge individual methods;
only the 30 Own-only helpers are copied whole. No packaging or device operations.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import struct
import sys
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'mpv-channel')]
from patch_core13 import digest, text_sha, require, methods, METHOD, read_tree, normalize_tree
from package_subtitles import dex_facts
from rewrite_dex import patch_smali

INPUT_SHA = {
    'original': '3ac63f851ebd491db12711bbd04deae4f8dd58238eb7c542eb787a2a402071c0',
    'own': '119691e63b98e43875de11fbcbc11c69a3cadb8bcbe87b0b8b95dfe26cd30a9e',
    'upstream': '994c2825d9787cfb813ce33e8c2863c90c424d5c0730e204d2df97b03bc49e1a',
}
P = 'com/github/tvbox/osc/mobile/ui/player/'
S = 'L' + P + 'PlayerSession;'
C = 'Landroidx/compose/runtime/Composer;'
OWN_METHOD_COUNTS = {
    'com/github/tvbox/osc/mobile/ui/live/LivePlayerKt.smali': 1,
    P + 'MobileSubtitleView.smali': 1,
    P + 'ModernPlayerSettingsKt.smali': 2,
    P + 'PlayerChromeCinemaKt.smali': 1,
    P + 'PlayerHostKt.smali': 1,
    P + 'PlayerSession.smali': 21,
    P + 'PlayerSettingsSheetKt.smali': 2,
    P + 'PlayerSheet.smali': 2,
    P + 'PlayerSheetsKt.smali': 3,
    'com/github/tvbox/osc/mobile/ui/settings/PlaybackSettingScreenKt.smali': 3,
}
ADDED_FIELDS = {
    P + 'PlayerSession.smali': '.field private final mpvTracksRevision$delegate:Landroidx/compose/runtime/MutableIntState;',
    P + 'PlayerSheet.smali': '.field public static final enum MpvAudioSync:L' + P + 'PlayerSheet;',
}
OWN_HELPERS = {'com/android/tools/r8/annotations/LambdaMethod.smali'} | {
    P + name + '.smali' for name in (
        'CaptionViewport', 'CaptionViewport$Watcher', 'MpvAudioHost', 'MpvAudioHost$0',
        'MpvAudioHost$1', 'MpvAudioHost$2', 'MpvAudioHost$3', 'MpvAudioHost$4', 'MpvAudioHost$5',
        'MpvAudioHost$State', 'MpvAudioRow', 'MpvNativeAudioAction', 'MpvNativeAudioPanel',
        'MpvNativeAudioRow', 'MpvNativeAudioState', 'MpvNativeAudioState$0', 'MpvNativeAudioState$1',
        'MpvNativeAudioState$2', 'MpvSubtitleHost', 'MpvSubtitleHost$0', 'MpvSubtitleHost$1',
        'MpvSubtitleHost$2', 'MpvSubtitleHost$3', 'MpvSubtitleHost$Binding',
        'MpvSubtitleHost$DocumentPicker', 'MpvSubtitleRow', 'PlayerSession$MpvTracksChanged')
} | {'com/github/tvbox/osc/mobile/ui/settings/' + name + '.smali'
     for name in ('MpvDecoderSettings', 'MpvDecoderSettings$OnSelected')}
OLD_PROGRESS_LABEL = r'"\u5e95\u90e8\u8fdb\u5ea6\u6761\u5c55\u793a"'
NEW_PROGRESS_LABEL = r'"\u8ff7\u4f60\u8fdb\u5ea6\u6761\u5c55\u793a"'
CINEMA_RENDER = '$r8$lambda$v_uSHy2ln9Z6l9wCuOGQvf-2czc('
LITERAL = re.compile(r'"(?:[^"\\\n]|\\.)*"')
LABEL = re.compile(r':[A-Za-z_][A-Za-z0-9_]*')


def clean(text):
    return '\n'.join(line.rstrip() for line in text.splitlines()
                     if line.strip() and not line.lstrip().startswith(('#', '.line ')))


def canonical_method(text):
    """Ignore only offset-derived labels, debug lines and assembler jumbo spelling."""
    definitions, in_switch = [], False
    for line in text.splitlines():
        item = line.strip()
        if item.startswith(('.packed-switch ', '.sparse-switch ')):
            in_switch = True
        elif item.startswith(('.end packed-switch', '.end sparse-switch')):
            in_switch = False
        elif not in_switch and LABEL.fullmatch(item):
            definitions.append(item)
    require(len(set(definitions)) == len(definitions), 'Duplicate method label')
    mapping = {label: ':label_' + str(i) for i, label in enumerate(definitions)}
    parts, start = [], 0
    for literal in LITERAL.finditer(text):
        parts.append(LABEL.sub(lambda m: mapping.get(m.group(), m.group()), text[start:literal.start()]))
        parts.append(literal.group())
        start = literal.end()
    parts.append(LABEL.sub(lambda m: mapping.get(m.group(), m.group()), text[start:]))
    return clean(''.join(parts).replace('const-string/jumbo ', 'const-string '))


def class_shape(text):
    parts = re.split(r'(?=^\.(?:field|method) )', text, flags=re.M)
    result = {'header': clean(parts[0]), 'fields': {}, 'methods': {}}
    for part in parts[1:]:
        line = part.splitlines()[0]
        identity = line.split(' = ', 1)[0].split()[-1]
        kind = 'methods' if line.startswith('.method ') else 'fields'
        require(identity not in result[kind], 'Duplicate class member: ' + identity)
        if kind == 'methods':
            match = METHOD.match(part)
            require(match is not None, 'Truncated method: ' + identity)
            result[kind][identity] = canonical_method(match.group())
        else:
            result[kind][identity] = clean(part)
    return result


def replace_once(text, before, after):
    require(text.count(before) == 1, 'Expected one migration anchor: ' + before[:100])
    return text.replace(before, after, 1)


def merge_settings(original, own, upstream):
    require(clean(replace_once(upstream, NEW_PROGRESS_LABEL, OLD_PROGRESS_LABEL)) == clean(original),
            'Settings upstream change exceeds the reviewed mini-progress label')
    return replace_once(own, OLD_PROGRESS_LABEL, NEW_PROGRESS_LABEL)


def guarded_region(body, start, end, session, composer, suffix, restore=''):
    """Wrap the current upstream progress subtree; both paths balance one group."""
    require(0 <= start < end <= len(body), 'Invalid progress subtree')
    region = body[start:end]
    require('getBottomProgress()I' not in body and ':own_progress_' not in body, 'Progress gate already exists')
    begin = (f'    const v0, 0x4f574e50\n'
             f'    invoke-interface {{{composer}, v0}}, {C}->startReplaceGroup(I)V\n'
             f'    invoke-virtual/range {{{session} .. {session}}}, {S}->getBottomProgress()I\n'
             f'    move-result v0\n    add-int/lit8 v0, v0, -0x2\n'
             f'    if-eqz v0, :own_progress_{suffix}\n\n')
    finish = (f'\n    :own_progress_{suffix}\n'
              f'    invoke-interface {{{composer}}}, {C}->endReplaceGroup()V\n' + restore + '\n')
    result = body[:start] + begin + region + finish + body[end:]
    require(result.replace(begin, '', 1).replace(finish, '', 1) == body, 'Progress patch alters upstream instructions')
    return result


def classic_progress(upstream):
    slider = '->ProSlider-L0HNiyM('
    require(upstream.count(slider) == 1, 'Expected one fullscreen classic slider')
    call = upstream.index(slider)
    begin = '    invoke-static/range {v101 .. v101}, Landroidx/compose/ui/unit/Dp;->constructor-impl(F)F\n'
    require(upstream[:call].count(begin) == 2, 'Classic fullscreen spacing call inventory changed')
    start = upstream.rindex(begin, 0, call)
    end_line = f'    invoke-interface {{v5}}, {C}->endNode()V\n'
    end = upstream.index(end_line, call) + len(end_line)
    region = upstream[start:end]
    require(region.count('->TimeLabel(') == 2 and region.count('->rowMeasurePolicy(') == 1,
            'Classic progress subtree is not one row with two time labels')
    # The next subtree reads these constants and the shared Compose change flags.
    restore = ('    const/4 v3, 0x6\n    const/16 v4, 0x30\n    const/4 v6, 0x1\n'
               '    shr-int/lit8 v0, v56, 0xf\n')
    return guarded_region(upstream, start, end, 'p0', 'v5', 'classic', restore)


def cinema_progress(upstream):
    slider = '->Scrubber-TxD2sAc('
    require(upstream.count(slider) == 1, 'Expected one fullscreen cinema scrubber')
    call = upstream.index(slider)
    end_node = f'    invoke-interface {{v7}}, {C}->endNode()V\n'
    start = upstream.rindex(end_node, 0, call) + len(end_node)
    end = upstream.index(end_node, call) + len(end_node)
    region = upstream[start:end]
    require(region.count('->TimeText-UHDvu9o(') == 2 and region.count('->rowMeasurePolicy(') == 1,
            'Cinema progress subtree must include both time labels')
    require('    invoke-virtual {v10}, ' + S + '->getDuration()J' in region,
            'Cinema session register changed')
    return guarded_region(upstream, start, end, 'v10', 'v7', 'cinema')


def merge_trees(original, own, upstream):
    require(not original.keys() - own.keys(), 'Own deleted a baseline UI class')
    require(own.keys() - original.keys() == OWN_HELPERS, 'Own-only helper class set changed')
    result, rows, seen_counts = dict(upstream), [], {}
    for name in sorted(original.keys() & own.keys()):
        if original[name] == own[name]:
            continue
        require(name in upstream, 'Upstream removed an Own-modified class: ' + name)
        old, ours, theirs = (methods(tree[name]) for tree in (original, own, upstream))
        require(not old.keys() - ours.keys(), 'Own removed a baseline method: ' + name)
        replacement, additions = {}, []
        for identity in sorted(ours):
            before = old[identity].group() if identity in old else None
            body = ours[identity].group()
            if before == body:
                continue
            seen_counts[name] = seen_counts.get(name, 0) + 1
            current = theirs[identity].group() if identity in theirs else None
            mode = 'own-method'
            if before is None:
                require(current is None, 'Own added method collides with upstream: ' + identity)
                additions.append(body)
                merged = body
                mode = 'own-added-method'
            else:
                require(current is not None, 'Own target missing upstream: ' + identity)
                require(before.splitlines()[0] == body.splitlines()[0] == current.splitlines()[0],
                        'Method declaration changed: ' + identity)
                if clean(before) == clean(current):
                    merged = body
                elif name == P + 'PlayerSettingsSheetKt.smali' and identity.startswith('PlayerSettingsPanel_fPzlwME$lambda$5$1('):
                    merged = merge_settings(before, body, current)
                    mode = 'own-method-plus-upstream-label'
                elif name == P + 'PlayerHostKt.smali' and identity.startswith('FullscreenChrome-4y9YqzQ('):
                    merged = classic_progress(current)
                    mode = 'upstream-body-with-relocated-mode-gate'
                elif name == P + 'PlayerChromeCinemaKt.smali' and identity.startswith('CinemaFullscreenChrome-JLIJb5c('):
                    merged = current
                    mode = 'upstream-body-progress-gate-moved-to-new-render-lambda'
                else:
                    raise ValueError('Unreviewed three-way UI method conflict: ' + name + '->' + identity)
                replacement[identity] = merged
            rows.append({'class': name, 'method': identity, 'resolution': mode,
                         'originalSha256': text_sha(before) if before is not None else None,
                         'ownSha256': text_sha(body), 'upstreamSha256': text_sha(current) if current is not None else None,
                         'mergedCanonicalSha256': text_sha(canonical_method(merged))})
        text = METHOD.sub(lambda m: replacement.get(m.group().splitlines()[0].split()[-1], m.group()), upstream[name])
        shell_old, shell_own = METHOD.sub('', original[name]), METHOD.sub('', own[name])
        field = ADDED_FIELDS.get(name)
        if field is not None:
            require(field not in upstream[name], 'Own field already exists upstream')
            shell_own = replace_once(shell_own, field, '')
            first = METHOD.search(text)
            require(first is not None, 'Expected method section')
            text = text[:first.start()] + field + '\n\n' + text[first.start():]
        require(clean(shell_old) == clean(shell_own), 'Unreviewed Own class/field metadata change: ' + name)
        if additions:
            text += '\n\n' + '\n\n'.join(additions) + '\n'
        result[name] = text
    require(seen_counts == OWN_METHOD_COUNTS, 'Own method migration inventory changed: ' + str(seen_counts))
    name = P + 'PlayerChromeCinemaKt.smali'
    selected = [(identity, match) for identity, match in methods(result[name]).items() if identity.startswith(CINEMA_RENDER)]
    require(len(selected) == 1, 'New cinema render callback changed')
    identity, match = selected[0]
    before, after = match.group(), cinema_progress(match.group())
    result[name] = replace_once(result[name], before, after)
    rows.append({'class': name, 'method': identity, 'resolution': 'upstream-new-render-lambda-with-mode-gate',
                 'upstreamSha256': text_sha(before), 'mergedCanonicalSha256': text_sha(canonical_method(after))})
    for name in sorted(OWN_HELPERS):
        require(name not in upstream or class_shape(upstream[name]) == class_shape(own[name]),
                'Own helper collides with upstream class: ' + name)
        result[name] = own[name]
    return result, rows


def verify_readback(expected, actual):
    require(expected.keys() == actual.keys(), 'UI readback class set changed')
    changed = [name for name in expected if expected[name] != actual[name] and class_shape(expected[name]) != class_shape(actual[name])]
    require(not changed, 'UI readback method/field body changed: ' + ', '.join(changed[:8]))


def check_preservation(upstream, merged, migrations, retired=()):
    """Check that no upstream declaration was lost or changed outside the migration set.

    `retired` lists classes a phase B batch removes on purpose (an R8 synthetic replaced by a
    named class); their bodies are accounted separately instead of failing the check.
    """
    allowed = {(row['class'], row['method']) for row in migrations}
    retired = {name + '.smali' if not name.endswith('.smali') else name for name in retired}
    preserved, changed, retired_methods = 0, 0, 0
    for name, text in upstream.items():
        if name in retired:
            retired_methods += len(methods(text))
            continue
        current = merged[name]
        if current == text:
            preserved += len(methods(text))
            continue
        before, after = class_shape(text), class_shape(current)
        require(before['header'] == after['header'], 'Upstream class metadata changed: ' + name)
        require(all(after['fields'].get(k) == v for k, v in before['fields'].items()), 'Upstream field changed: ' + name)
        for identity, body in before['methods'].items():
            require(identity in after['methods'], 'Upstream method removed: ' + identity)
            if (name, identity) not in allowed:
                require(after['methods'][identity] == body, 'Non-target upstream body changed: ' + identity)
                preserved += 1
            else:
                changed += 1
    return {'upstreamMethodsOutsideMigrationPreserved': preserved, 'upstreamTargetMethods': changed,
            'upstreamClassAndFieldMetadataPreserved': True,
            'retiredClassMethods': retired_methods}


WINDOW_LAYOUT = 'com/github/tvbox/osc/mobile/ui/adaptive/WindowLayoutKt.smali'
WINDOW_OWNER = 'L' + WINDOW_LAYOUT[:-6] + ';'

# Source-config seam: the preference adapter and codec are compiled from editable Java and
# staged as new owners; the ViewModel keeps its call structure and refresh() side effect.
VIEWMODEL = 'com/github/tvbox/osc/mobile/data/ApiConfigViewModel.smali'
LINE_STORE_OWNERS = (
    'com/github/tvbox/osc/mobile/data/ApiLineStore.smali',
    'com/koreplay/sourceconfig/ApiLine.smali',
    'com/koreplay/sourceconfig/ApiLineCodec.smali',
)
LINE_STORE_JAVA = (
    'source-config/java/com/koreplay/sourceconfig/ApiLine.java',
    'source-config/java/com/koreplay/sourceconfig/ApiLineCodec.java',
    'ui-src/java/com/github/tvbox/osc/mobile/data/ApiLineStore.java',
)
HAWK_STUB = 'ui-src/compile-stubs/com/orhanobut/hawk/Hawk.java'
SOURCE_VISIBILITY = 'com/github/tvbox/osc/mobile/data/SourceVisibilityKt'
SOURCE_VISIBILITY_OWNER = SOURCE_VISIBILITY + '.smali'
SOURCE_VISIBILITY_METHOD = 'visibleSources(Ljava/util/List;)Ljava/util/List;'
SOURCE_VISIBILITY_JAVA = 'ui-src/java/com/github/tvbox/osc/mobile/data/SourceVisibilityKt.java'
SOURCE_VISIBILITY_STUB = 'ui-src/compile-stubs/com/github/tvbox/osc/bean/SourceBean.java'
SOURCE_VISIBILITY_RESOLUTION = 'editable-java-owner-method-rebuild'
LINE_STORE_METHODS = {
    'readLines()Ljava/util/List;':
        '.method public final readLines()Ljava/util/List;\n'
        '    .registers 2\n'
        '    invoke-static {}, Lcom/github/tvbox/osc/mobile/data/ApiLineStore;->readLines()Ljava/util/List;\n'
        '    move-result-object v0\n'
        '    return-object v0\n.end method',
    'writeLines(Lkotlin/jvm/functions/Function1;)V':
        '.method public final writeLines(Lkotlin/jvm/functions/Function1;)V\n'
        '    .registers 3\n'
        '    invoke-static {p1}, Lcom/github/tvbox/osc/mobile/data/ApiLineStore;->apply(Lkotlin/jvm/functions/Function1;)V\n'
        '    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/data/ApiConfigViewModel;->refresh()V\n'
        '    return-void\n.end method',
}


def allowed_added_owners():
    """Owners whose declarations may legitimately appear on top of upstream."""
    return ({'L' + name[:-6] + ';' for name in OWN_HELPERS | set(ADDED_FIELDS) | set(LINE_STORE_OWNERS)}
            | {WINDOW_OWNER})


def compile_line_store(ctx, work):
    """Compile the source-config owners from Java; never hand-written smali."""
    java = work / 'java-linestore'
    classes, stubs, dex_dir = java / 'classes', java / 'stubs', java / 'dex'
    for path in (classes, stubs, dex_dir):
        path.mkdir(parents=True, exist_ok=False)
    kotlin, android = str(ctx.libraries['kotlin']), ctx.tools['android']
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    ctx.run([*common, '-bootclasspath', android, '-d', stubs, ROOT / HAWK_STUB], 'ui13-javac-linestore-stubs')
    ctx.run([*common, '-bootclasspath', android, '-classpath', kotlin + ':' + str(stubs), '-d', classes,
             *[ROOT / name for name in LINE_STORE_JAVA]], 'ui13-javac-linestore')
    emitted = sorted(p.relative_to(classes).with_suffix('.smali').as_posix() for p in classes.rglob('*.class'))
    require(emitted == sorted(LINE_STORE_OWNERS), 'Line-store javac owner set differs: ' + repr(emitted))
    jar = java / 'linestore.jar'
    with zipfile.ZipFile(jar, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(classes.rglob('*.class')):
            info = zipfile.ZipInfo(path.relative_to(classes).as_posix(), (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android, '--classpath', kotlin,
             '--classpath', str(stubs), '--output', dex_dir, jar], 'ui13-d8-linestore')
    tree = java / 'smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree, dex_dir / 'classes.dex'],
            'ui13-disassemble-linestore')
    compiled = read_tree(tree)
    require(sorted(compiled) == sorted(LINE_STORE_OWNERS), 'Line-store D8 owner set differs: ' + repr(sorted(compiled)))
    return compiled, {'owners': sorted(LINE_STORE_OWNERS), 'javaSources': list(LINE_STORE_JAVA),
                      'hawkStub': HAWK_STUB, 'dexSha256': digest((dex_dir / 'classes.dex').read_bytes())}


def stage_line_store(merged, compiled):
    """Insert the compiled owners and route the two ViewModel methods through them."""
    require(VIEWMODEL in merged, 'UI ViewModel missing before line-store staging')
    current, replacement, rows = methods(merged[VIEWMODEL]), {}, []
    for identity, body in LINE_STORE_METHODS.items():
        require(identity in current, 'Line-store target method missing: ' + identity)
        require(current[identity].group().splitlines()[0] == body.splitlines()[0],
                'Line-store target declaration changed: ' + identity)
        replacement[identity] = body
        rows.append({'class': VIEWMODEL, 'method': identity, 'target': 'ApiLineStore',
                     'resolution': 'source-owner-delegation',
                     'mergedCanonicalSha256': text_sha(canonical_method(body))})
    require(len(rows) == len(LINE_STORE_METHODS), 'Line-store migration set is incomplete')
    merged[VIEWMODEL] = METHOD.sub(
        lambda m: replacement.get(m.group().splitlines()[0].split()[-1], m.group()), merged[VIEWMODEL])
    for name in LINE_STORE_OWNERS:
        require(name not in merged, 'Line-store owner collides with an existing class: ' + name)
        merged[name] = compiled[name]
    return rows

def compile_source_visibility(ctx, work):
    """Compile visibleSources from editable Java; the SourceBean stub is compile-only."""
    java = work / 'java-source-visibility'
    classes, stubs, dex_dir = java / 'classes', java / 'stubs', java / 'dex'
    for path in (classes, stubs, dex_dir):
        path.mkdir(parents=True, exist_ok=False)
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    android = ctx.tools['android']
    ctx.run([*common, '-bootclasspath', android, '-d', stubs, ROOT / SOURCE_VISIBILITY_STUB],
            'ui13-javac-source-visibility-stubs')
    ctx.run([*common, '-bootclasspath', android, '-classpath', str(stubs), '-d', classes,
             ROOT / SOURCE_VISIBILITY_JAVA], 'ui13-javac-source-visibility')
    emitted = sorted(p.relative_to(classes).with_suffix('.smali').as_posix()
                     for p in classes.rglob('*.class'))
    require(emitted == [SOURCE_VISIBILITY_OWNER],
            'SourceVisibility javac owner set differs: ' + repr(emitted))
    jar = java / 'source-visibility.jar'
    with zipfile.ZipFile(jar, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(classes.rglob('*.class')):
            info = zipfile.ZipInfo(path.relative_to(classes).as_posix(), (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android, '--classpath', stubs,
             '--output', dex_dir, jar], 'ui13-d8-source-visibility')
    tree = java / 'smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree,
             dex_dir / 'classes.dex'], 'ui13-disassemble-source-visibility')
    compiled = read_tree(tree)
    require(sorted(compiled) == [SOURCE_VISIBILITY_OWNER],
            'SourceVisibility D8 owner set differs: ' + repr(sorted(compiled)))
    compiled_methods = methods(compiled[SOURCE_VISIBILITY_OWNER])
    require(SOURCE_VISIBILITY_METHOD in compiled_methods,
            'SourceVisibility Java method missing: ' + SOURCE_VISIBILITY_METHOD)
    require(compiled_methods[SOURCE_VISIBILITY_METHOD].group().splitlines()[0] ==
            '.method public static final ' + SOURCE_VISIBILITY_METHOD,
            'SourceVisibility Java method declaration differs')
    return compiled, {'owner': SOURCE_VISIBILITY_OWNER, 'javaSource': SOURCE_VISIBILITY_JAVA,
                      'compileStub': SOURCE_VISIBILITY_STUB,
                      'compiledMethodSha256': text_sha(compiled_methods[SOURCE_VISIBILITY_METHOD].group()),
                      'compileStubExcludedFromDex': True,
                      'compilerDexSha256': digest((dex_dir / 'classes.dex').read_bytes())}


def stage_source_visibility(merged, compiled):
    """Replace only the existing visibleSources body with its compiled Java method."""
    require(SOURCE_VISIBILITY_OWNER in merged, 'SourceVisibility owner missing before staging')
    require(SOURCE_VISIBILITY_OWNER in compiled, 'Compiled SourceVisibility owner missing')
    existing_methods = methods(merged[SOURCE_VISIBILITY_OWNER])
    compiled_methods = methods(compiled[SOURCE_VISIBILITY_OWNER])
    require(SOURCE_VISIBILITY_METHOD in existing_methods,
            'SourceVisibility target method missing: ' + SOURCE_VISIBILITY_METHOD)
    require(SOURCE_VISIBILITY_METHOD in compiled_methods,
            'Compiled SourceVisibility target method missing: ' + SOURCE_VISIBILITY_METHOD)
    original_method = existing_methods[SOURCE_VISIBILITY_METHOD].group()
    compiled_method = compiled_methods[SOURCE_VISIBILITY_METHOD].group()
    require(original_method.splitlines()[0] == compiled_method.splitlines()[0],
            'SourceVisibility method declaration changed')
    before = class_shape(merged[SOURCE_VISIBILITY_OWNER])
    merged[SOURCE_VISIBILITY_OWNER] = replace_once(merged[SOURCE_VISIBILITY_OWNER], original_method, compiled_method)
    after = class_shape(merged[SOURCE_VISIBILITY_OWNER])
    require(before['header'] == after['header'] and before['fields'] == after['fields']
            and before['methods'].keys() == after['methods'].keys(),
            'SourceVisibility owner metadata or ABI changed')
    require(all(after['methods'][name] == body for name, body in before['methods'].items()
                if name != SOURCE_VISIBILITY_METHOD),
            'Non-target SourceVisibility method changed')
    return [{'class': SOURCE_VISIBILITY_OWNER, 'method': SOURCE_VISIBILITY_METHOD,
             'resolution': SOURCE_VISIBILITY_RESOLUTION,
             'originalCanonicalSha256': text_sha(canonical_method(original_method)),
             'compiledMethodSha256': text_sha(compiled_method),
             'mergedCanonicalSha256': text_sha(canonical_method(compiled_method))}]


SEARCH_VIEW = 'com/github/tvbox/osc/mobile/data/SearchViewModel'
SEARCH_VIEW_OWNER = SEARCH_VIEW + '.smali'
SEARCH_VIEW_JAVA = 'ui-src/java/com/github/tvbox/osc/mobile/data/SearchViewModel.java'
SEARCH_VIEW_STUBS = (
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchUiState.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$submitTask$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$publishResult$lambda$1$$inlined$sortedBy$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SourceSearchEntry.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/TrendingState.java',
    'ui-src/compile-stubs/androidx/lifecycle/ViewModel.java',
    'ui-src/compile-stubs/androidx/lifecycle/ViewModelKt.java',
    'ui-src/compile-stubs/kotlinx/coroutines/BuildersKt.java',
    'ui-src/compile-stubs/kotlin/coroutines/CoroutineContext.java',
    'ui-src/compile-stubs/kotlinx/coroutines/CoroutineScope.java',
    'ui-src/compile-stubs/kotlinx/coroutines/CoroutineStart.java',
    'ui-src/compile-stubs/kotlinx/coroutines/Job.java',
    'ui-src/compile-stubs/kotlinx/coroutines/flow/MutableStateFlow.java',
    'ui-src/compile-stubs/kotlinx/coroutines/Job$DefaultImpls.java',
    'ui-src/compile-stubs/kotlin/Pair.java',
    'ui-src/compile-stubs/kotlin/TuplesKt.java',
    'ui-src/compile-stubs/kotlin/text/StringsKt__StringsKt.java',
    'ui-src/compile-stubs/kotlin/collections/CollectionsKt__CollectionsKt.java',
    'ui-src/compile-stubs/kotlin/collections/CollectionsKt__CollectionsJVMKt.java',
    'ui-src/compile-stubs/kotlin/collections/CollectionsKt___CollectionsKt.java',
    'ui-src/compile-stubs/kotlin/collections/CollectionsKt__MutableCollectionsKt.java',
    'ui-src/compile-stubs/kotlin/collections/MapsKt__MapsKt.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/util/HistoryHelper.java',
    'ui-src/compile-stubs/com/orhanobut/hawk/Hawk.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/api/ApiConfig.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/api/ApiConfig$LoadConfigCallback.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/bean/SourceBean.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SourceVisibilityKt.java',
    'ui-src/compile-stubs/kotlin/collections/SetsKt__SetsKt.java',
)
SEARCH_VIEW_STUB_OWNERS = (
    'androidx/lifecycle/ViewModel.class',
    'androidx/lifecycle/ViewModelKt.class',
    'com/github/tvbox/osc/mobile/data/SearchUiState.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$submitTask$1.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$publishResult$lambda$1$$inlined$sortedBy$1.class',
    'com/github/tvbox/osc/mobile/data/SourceSearchEntry.class',
    'com/github/tvbox/osc/mobile/data/TrendingState.class',
    'kotlinx/coroutines/BuildersKt.class',
    'kotlin/coroutines/CoroutineContext.class',
    'kotlinx/coroutines/CoroutineScope.class',
    'kotlinx/coroutines/CoroutineStart.class',
    'kotlinx/coroutines/Job.class',
    'kotlinx/coroutines/flow/MutableStateFlow.class',
    'kotlinx/coroutines/Job$DefaultImpls.class',
    'kotlin/Pair.class',
    'kotlin/TuplesKt.class',
    'kotlin/text/StringsKt__StringsKt.class',
    'kotlin/collections/CollectionsKt__CollectionsKt.class',
    'kotlin/collections/CollectionsKt__CollectionsJVMKt.class',
    'kotlin/collections/CollectionsKt___CollectionsKt.class',
    'kotlin/collections/CollectionsKt__MutableCollectionsKt.class',
    'kotlin/collections/MapsKt__MapsKt.class',
    'com/github/tvbox/osc/util/HistoryHelper.class',
    'com/orhanobut/hawk/Hawk.class',
    'com/github/tvbox/osc/api/ApiConfig.class',
    'com/github/tvbox/osc/api/ApiConfig$LoadConfigCallback.class',
    'com/github/tvbox/osc/bean/SourceBean.class',
    'com/github/tvbox/osc/mobile/data/SourceVisibilityKt.class',
    'kotlin/collections/SetsKt__SetsKt.class',
)
SEARCH_VIEW_METHODS = (
    'submitTask(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)Z',
    'takeNextTask(Ljava/lang/String;)Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;',
    'startNextTask(Ljava/lang/String;)Z',
    'markFinished(Ljava/lang/String;Ljava/lang/String;)Z',
    'finishIfDone(Ljava/lang/String;)V',
    'searchHistory()Ljava/util/List;',
    'deleteHistoryItem(Ljava/lang/String;)V',
    'clearHistory()V',
    'blockedSources()Ljava/util/Set;',
    'toggleSourceBlocked(Ljava/lang/String;)V',
    'setAllSourcesBlocked(Z)V',
    'setOnlyDefaultSource(Z)V',
    'setTrendingViewMode(I)V',
    'toggleResultViewMode()V',
    'publishResult(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;Ljava/util/List;)V',
)
SEARCH_VIEW_RESOLUTION = 'editable-java-method-rebuild'
UI_STATE = 'com/github/tvbox/osc/mobile/data/SearchUiState'
UI_STATE_OWNER = UI_STATE + '.smali'
UI_STATE_JAVA = 'ui-src/java/com/github/tvbox/osc/mobile/data/SearchUiState.java'
UI_STATE_STUBS = (
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/TrendingState.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SourceSearchEntry.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/VodItem.java',
)
# javac cannot emit these two Kotlin synthetics (nor the empty Kotlin <clinit>), so the
# released bytecode keeps them and the editable source supplies the other 26 methods.
UI_STATE_FROZEN = (
    '<clinit>()V',
    '<init>(Ljava/lang/String;Ljava/lang/String;ZLjava/util/List;ILjava/util/Map;Ljava/util/List;'
    'Ljava/util/List;IIILjava/lang/String;ZLcom/github/tvbox/osc/mobile/data/TrendingState;'
    'Ljava/util/List;ZZLjava/util/Set;ZILkotlin/jvm/internal/DefaultConstructorMarker;)V',
    'copy$default(Lcom/github/tvbox/osc/mobile/data/SearchUiState;Ljava/lang/String;Ljava/lang/String;Z'
    'Ljava/util/List;ILjava/util/Map;Ljava/util/List;Ljava/util/List;IIILjava/lang/String;Z'
    'Lcom/github/tvbox/osc/mobile/data/TrendingState;Ljava/util/List;ZZLjava/util/Set;ZILjava/lang/Object;)'
    'Lcom/github/tvbox/osc/mobile/data/SearchUiState;',
)
UI_STATE_RESOLUTION = 'editable-java-owner-body-rebuild'
UI_STATE_PARAMS = ('Ljava/lang/String;Ljava/lang/String;ZLjava/util/List;ILjava/util/Map;'
                   'Ljava/util/List;Ljava/util/List;IIILjava/lang/String;Z'
                   'Lcom/github/tvbox/osc/mobile/data/TrendingState;Ljava/util/List;ZZ'
                   'Ljava/util/Set;Z')
# The twenty-six members rebuilt from Java; the three Kotlin synthetics stay released.
UI_STATE_METHODS = (
    '<init>(' + UI_STATE_PARAMS + ')V',
    'copy(' + UI_STATE_PARAMS + ')Lcom/github/tvbox/osc/mobile/data/SearchUiState;',
    'entryOf(Ljava/lang/String;)Lcom/github/tvbox/osc/mobile/data/SourceSearchEntry;',
    'equals(Ljava/lang/Object;)Z',
    'getAggregated()Ljava/util/List;', 'getBlockedSources()Ljava/util/Set;',
    'getHasKeyword()Z', 'getHistory()Ljava/util/List;', 'getInput()Ljava/lang/String;',
    'getKeyword()Ljava/lang/String;', 'getOnlyDefaultSource()Z', 'getResultViewMode()I',
    'getResults()Ljava/util/Map;', 'getSearching()Z', 'getSelectedTab()I',
    'getShowSuggestions()Z', 'getSuggestions()Ljava/util/List;', 'getSuggestionsLoading()Z',
    'getTabs()Ljava/util/List;',
    'getTrending()Lcom/github/tvbox/osc/mobile/data/TrendingState;', 'getTrendingCat()I',
    'getTrendingGroupKey()Ljava/lang/String;', 'getTrendingSwitching()Z',
    'getTrendingViewMode()I', 'hashCode()I', 'toString()Ljava/lang/String;',
)
# 19 released properties plus the Kotlin `$stable` marker.
UI_STATE_FIELDS = 20


def compile_search_view(ctx, work):
    """Compile the scheduler, search-history, source-blocking and publish-result methods
    from editable Java."""
    java = work / 'java-search-view'
    sources, stubs, seam = java / 'classes', java / 'stub-classes', java / 'seam'
    for path in (sources, stubs, seam):
        path.mkdir(parents=True, exist_ok=False)
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    android, kotlin = ctx.tools['android'], str(ctx.libraries['kotlin'])
    # One invocation: the seam and its nested-continuation stub reference each other.
    ctx.run([*common, '-bootclasspath', android, '-classpath', kotlin, '-d', sources,
             ROOT / SEARCH_VIEW_JAVA, *[ROOT / name for name in SEARCH_VIEW_STUBS]],
            'ui13-javac-search-view')
    emitted = sorted(p.relative_to(sources).as_posix() for p in sources.rglob('*.class'))
    expected = sorted([SEARCH_VIEW + '.class', *SEARCH_VIEW_STUB_OWNERS])
    require(emitted == expected, 'SearchViewModel javac owner set differs: ' + repr(emitted))
    seam_class = sources / (SEARCH_VIEW + '.class')
    staged_class = seam / (SEARCH_VIEW + '.class')
    staged_class.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(seam_class, staged_class)
    stub_jar, seam_jar = java / 'search-view-stubs.jar', java / 'search-view-seam.jar'

    def pack(folder, items, path):
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for item in sorted(items):
                info = zipfile.ZipInfo(item.relative_to(folder).as_posix(), (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, item.read_bytes())
        return path

    pack(sources, [path for path in sources.rglob('*.class')
                   if path.relative_to(sources).as_posix() != SEARCH_VIEW + '.class'], stub_jar)
    pack(seam, [staged_class], seam_jar)
    dex_dir = java / 'search-view-dex'
    dex_dir.mkdir()
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android, '--classpath', str(stub_jar),
             '--classpath', kotlin, '--output', dex_dir, seam_jar], 'ui13-d8-search-view')
    require({p.name for p in dex_dir.iterdir()} == {'classes.dex'}, 'SearchViewModel D8 emitted unexpected files')
    tree = java / 'search-view-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree, dex_dir / 'classes.dex'],
            'ui13-disassemble-search-view')
    compiled = read_tree(tree)
    require(sorted(compiled) == [SEARCH_VIEW_OWNER],
            'SearchViewModel D8 owner set differs: ' + repr(sorted(compiled)))
    compiled_methods = methods(compiled[SEARCH_VIEW_OWNER])
    for identity in SEARCH_VIEW_METHODS:
        require(identity in compiled_methods, 'SearchViewModel Java method missing: ' + identity)
    return compiled, {'owner': SEARCH_VIEW_OWNER, 'javaSource': SEARCH_VIEW_JAVA,
                      'compileOnlyStubs': list(SEARCH_VIEW_STUBS),
                      'migratedMethods': sorted(SEARCH_VIEW_METHODS),
                      'compiledMethodSha256': {identity: text_sha(compiled_methods[identity].group())
                                               for identity in SEARCH_VIEW_METHODS},
                      'compileStubExcludedFromDex': True,
                      'compilerDexSha256': digest((dex_dir / 'classes.dex').read_bytes()),
                      'sourceJarSha256': digest(seam_jar.read_bytes()),
                      'compileStubJarSha256': digest(stub_jar.read_bytes())}


def stage_search_view(merged, compiled):
    """Splice only the migrated SearchViewModel methods into the released owner."""
    require(SEARCH_VIEW_OWNER in merged, 'SearchViewModel owner missing before staging')
    require(set(compiled) == {SEARCH_VIEW_OWNER}, 'Compiled SearchViewModel owner set differs')
    original, source = merged[SEARCH_VIEW_OWNER], compiled[SEARCH_VIEW_OWNER]
    old, new = methods(original), methods(source)
    rows = []
    for identity in SEARCH_VIEW_METHODS:
        require(identity in old, 'SearchViewModel target method missing: ' + identity)
        require(old[identity].group().splitlines()[0] == new[identity].group().splitlines()[0],
                'SearchViewModel method declaration differs: ' + identity)
        rows.append({'class': SEARCH_VIEW_OWNER, 'method': identity, 'resolution': SEARCH_VIEW_RESOLUTION,
                     'originalCanonicalSha256': text_sha(canonical_method(old[identity].group())),
                     'compiledMethodSha256': text_sha(new[identity].group()),
                     'mergedCanonicalSha256': text_sha(canonical_method(new[identity].group()))})
    staged_owner = METHOD.sub(
        lambda match: new[match.group().splitlines()[0].split()[-1]].group()
        if match.group().splitlines()[0].split()[-1] in SEARCH_VIEW_METHODS else match.group(), original)
    require(METHOD.sub('', staged_owner) == METHOD.sub('', original),
            'SearchViewModel splice changed the class shell or metadata')
    require(all(methods(staged_owner)[name].group() == body.group() for name, body in old.items()
                if name not in SEARCH_VIEW_METHODS), 'SearchViewModel splice changed a non-target method')
    staged = dict(merged, **{SEARCH_VIEW_OWNER: staged_owner})
    require(all(text == staged[name] for name, text in merged.items() if name != SEARCH_VIEW_OWNER),
            'SearchViewModel staging changed a non-target owner')
    return staged, {'completeSourceOwners': ['L' + SEARCH_VIEW + ';'],
                    'partialSourceOwner': True, 'migratedMethods': sorted(SEARCH_VIEW_METHODS),
                    'methodMigrations': rows,
                    'preservedMethodCount': len(old) - len(SEARCH_VIEW_METHODS),
                    'preservedMethodSha256': {name: text_sha(body.group()) for name, body in old.items()
                                              if name not in SEARCH_VIEW_METHODS},
                    'classShellAndMetadataPreserved': True, 'nonTargetOwnerPreserved': True}


def dex_symbol_summary(data, label):
    """Run the pinned DEX checks and keep only JSON-safe counts for the report."""
    facts = dex_facts(data, label)
    return {'label': label, 'symbolCount': len(facts['symbols']),
            'referenceCount': len(facts['references']), 'stringCount': facts['strings']}


def compile_search_ui_state(ctx, work):
    """Compile the SearchUiState body from editable Java; the model stubs are compile-only."""
    java = work / 'java-search-ui-state'
    classes, stubs, dex_dir = java / 'classes', java / 'stubs', java / 'dex'
    for path in (classes, stubs, dex_dir):
        path.mkdir(parents=True, exist_ok=False)
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    android, kotlin = ctx.tools['android'], str(ctx.libraries['kotlin'])
    ctx.run([*common, '-bootclasspath', android, '-d', stubs,
             *[ROOT / name for name in UI_STATE_STUBS]], 'ui13-javac-search-ui-state-stubs')
    require(sorted(p.relative_to(stubs).as_posix() for p in stubs.rglob('*.class')) ==
            sorted(name.split('compile-stubs/')[1].replace('.java', '.class') for name in UI_STATE_STUBS),
            'SearchUiState compile-only stub set differs')
    ctx.run([*common, '-bootclasspath', android, '-classpath', kotlin + ':' + str(stubs),
             '-d', classes, ROOT / UI_STATE_JAVA], 'ui13-javac-search-ui-state')
    files = sorted(classes.rglob('*.class'))
    require([path.relative_to(classes).as_posix() for path in files] == [UI_STATE + '.class'],
            'SearchUiState javac emitted a nested, stub or unrelated owner')
    jar = java / 'search-ui-state-source.jar'
    with zipfile.ZipFile(jar, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        info = zipfile.ZipInfo(UI_STATE + '.class', (1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, files[0].read_bytes())
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android, '--classpath', str(stubs),
             '--classpath', kotlin, '--output', dex_dir, jar], 'ui13-d8-search-ui-state')
    require({path.name for path in dex_dir.iterdir()} == {'classes.dex'}, 'SearchUiState D8 output differs')
    dex = (dex_dir / 'classes.dex').read_bytes()
    tree = java / 'search-ui-state-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree, dex_dir / 'classes.dex'],
            'ui13-disassemble-search-ui-state')
    compiled = read_tree(tree)
    require(set(compiled) == {UI_STATE_OWNER}, 'SearchUiState D8 owner set differs: ' + repr(sorted(compiled)))
    return compiled, dex_symbol_summary(dex, 'ui-search-ui-state-source'), {
        'owner': 'L' + UI_STATE + ';', 'javaSource': UI_STATE_JAVA,
        'compileOnlyStubs': list(UI_STATE_STUBS), 'sourceDexSha256': digest(dex),
        'sourceJarSha256': digest(jar.read_bytes()),
        'classSha256': {UI_STATE + '.class': digest(files[0].read_bytes())},
        'compiledMethodSha256': {identity: text_sha(match.group())
                                 for identity, match in methods(compiled[UI_STATE_OWNER]).items()},
        'frozenSyntheticMethods': list(UI_STATE_FROZEN), 'compileStubExcludedFromDex': True,
    }


def stage_search_ui_state(merged, compiled):
    """Rebuild the SearchUiState bodies from Java; header, fields and synthetics stay released."""
    require(UI_STATE_OWNER in merged, 'SearchUiState owner missing before staging')
    require(set(compiled) == {UI_STATE_OWNER}, 'Compiled SearchUiState owner set differs')
    original, source = merged[UI_STATE_OWNER], compiled[UI_STATE_OWNER]
    old, new = methods(original), methods(source)
    frozen = set(UI_STATE_FROZEN)
    require(len(old) == 29 and len(new) == 26 and frozen <= set(old),
            'SearchUiState method inventory differs: ' + repr((len(old), len(new))))
    require(set(new) == set(old) - frozen == set(UI_STATE_METHODS),
            'SearchUiState javac method set differs from the released owner minus synthetics')
    require(all(old[name].group().splitlines()[0] == new[name].group().splitlines()[0] for name in new),
            'SearchUiState method declarations differ')
    before, after = class_shape(original), class_shape(source)
    require(before['fields'] == after['fields'], 'SearchUiState field order/ABI/metadata differs')

    def shell(text):
        body = re.sub(r'^\.source[^\n]*\n', '', METHOD.sub('', text), flags=re.M)
        return [line.strip() for line in body.splitlines()
                if line.strip() and not line.lstrip().startswith('#')]
    require(shell(original) == shell(source), 'SearchUiState class shell/metadata differs')
    rows = []
    for identity in sorted(new):
        rows.append({'class': UI_STATE_OWNER, 'method': identity, 'resolution': UI_STATE_RESOLUTION,
                     'originalCanonicalSha256': text_sha(canonical_method(old[identity].group())),
                     'compiledMethodSha256': text_sha(new[identity].group()),
                     'mergedCanonicalSha256': text_sha(canonical_method(new[identity].group()))})
    staged_owner = METHOD.sub(
        lambda match: new[match.group().splitlines()[0].split()[-1]].group()
        if match.group().splitlines()[0].split()[-1] in new else match.group(), original)
    staged_methods = methods(staged_owner)
    require(set(staged_methods) == set(old), 'SearchUiState splice changed the released method inventory')
    require(all(staged_methods[name].group() == body.group() for name, body in old.items() if name in frozen),
            'SearchUiState splice changed a frozen synthetic method')
    require(all(staged_methods[name].group() == body.group() for name, body in new.items()),
            'SearchUiState splice did not adopt a Java method body')
    staged = dict(merged, **{UI_STATE_OWNER: staged_owner})
    require(all(text == staged[name] for name, text in merged.items() if name != UI_STATE_OWNER),
            'SearchUiState staging changed a non-target owner')
    return staged, {'completeSourceOwners': ['L' + UI_STATE + ';'], 'partialSourceOwner': True,
                    'migratedMethods': sorted(new), 'methodMigrations': rows,
                    'frozenSyntheticMethods': sorted(frozen),
                    'frozenMethodSha256': {name: text_sha(old[name].group()) for name in frozen},
                    'fieldCount': len(before['fields']),
                    'classShellAndMetadataPreserved': True, 'fieldOrderPreserved': True,
                    'fieldMetadataPreserved': True, 'nonTargetOwnerPreserved': True}


LEGACY_LAYOUT = {
    'bottomNavClearance-8Feqmps(FLandroidx/compose/runtime/Composer;I)F':
        ('bottomNavClearance--orJrPs(FZLandroidx/compose/runtime/Composer;II)F', 'move', 'move-result', 'return'),
    'tabContentPadding(Landroidx/compose/ui/Modifier;Landroidx/compose/runtime/Composer;I)Landroidx/compose/ui/Modifier;':
        ('tabContentPadding(Landroidx/compose/ui/Modifier;ZLandroidx/compose/runtime/Composer;II)Landroidx/compose/ui/Modifier;',
         'move-object', 'move-result-object', 'return-object'),
}


def add_legacy_layout(text):
    present = methods(text)
    additions, rows = [], []
    for old, (target, move, result, ret) in LEGACY_LAYOUT.items():
        require(old not in present and target in present, 'Legacy layout target set changed: ' + old)
        # Old callers had no ignoring-visibility flag; false preserves visible-insets behavior.
        body = (f'.method public static final {old}\n    .registers 8\n'
                f'    {move} v0, p0\n    const/4 v1, 0x0\n    move-object v2, p1\n'
                f'    and-int/lit8 v3, p2, 0xe\n    or-int/lit8 v3, v3, 0x30\n    const/4 v4, 0x0\n'
                f'    invoke-static/range {{v0 .. v4}}, {WINDOW_OWNER}->{target}\n'
                f'    {result} v0\n    {ret} v0\n.end method')
        additions.append(body)
        rows.append({'class': WINDOW_LAYOUT, 'method': old, 'target': target,
                     'resolution': 'legacy-extension-abi-forwarder', 'ignoreVisibility': False,
                     'mergedCanonicalSha256': text_sha(canonical_method(body))})
    return text + '\n\n' + '\n\n'.join(additions) + '\n', rows


def checked_inputs(inputs_dir):
    record_path = inputs_dir / 'input-record.json'
    record = json.loads(record_path.read_text())
    require(record.get('status') == 'PASS', 'UI preparation did not pass')
    inputs = {}
    for branch, expected in INPUT_SHA.items():
        path = inputs_dir / (branch + '-ui/classes.dex')
        require(path.is_file() and digest(path.read_bytes()) == expected, 'Pinned UI input changed: ' + branch)
        row = record['payloads'][branch + '-ui']
        require(row.get('dexSha256') == expected and row.get('aesGcmVerified') is True and
                row.get('rsa_signature', row.get('rsaSignatureVerified')) is True, 'UI input authentication mismatch')
        inputs[branch] = path
    return inputs, {'path': str(record_path), 'sha256': digest(record_path.read_bytes())}


def build_dex(ctx, inputs_dir):
    """Return (DEX bytes, report); packaging must keep upstream non-DEX members."""
    work, inputs_dir = Path(ctx.work).resolve(), Path(inputs_dir).resolve()
    inputs, preparation = checked_inputs(inputs_dir)
    require(not (inputs_dir == work or inputs_dir.is_relative_to(work)), 'UI work overlaps inputs')
    output = work / 'classes.dex'
    destinations = [work / (b + '-smali') for b in (*INPUT_SHA, 'merged', 'readback')]
    destinations.extend((work / 'pre-linestore-smali', work / 'pre-source-visibility-smali',
                         work / 'pre-search-view-smali', work / 'java-linestore',
                         work / 'java-source-visibility', work / 'java-search-view',
                         work / 'pre-search-ui-state-smali', work / 'java-search-ui-state'))
    require(not output.exists() and not any(p.exists() for p in destinations), 'UI work paths must be fresh')
    signer = json.loads((Path(ctx.archive) / 'signer-public.json').read_text())['certificate_sha256']
    patch_smali('', signer)
    source_names = ('tools/patch_ui13.py', 'tools/patch_core13.py', 'rewrite_dex.py', 'binary_patch.py',
                    'mpv-channel/package_subtitles.py', 'verify_dex_order.py', *LINE_STORE_JAVA, HAWK_STUB,
                    SOURCE_VISIBILITY_JAVA, SOURCE_VISIBILITY_STUB, SEARCH_VIEW_JAVA, *SEARCH_VIEW_STUBS,
                    UI_STATE_JAVA, *UI_STATE_STUBS)
    source_sha = {n: digest((ROOT / n).read_bytes()) for n in source_names}
    tools = {n: {'path': str(ctx.tools[n]), 'sha256': digest(Path(ctx.tools[n]).read_bytes())} for n in ('smali', 'baksmali')}
    for name, row in tools.items():
        require(row['sha256'] == ctx.manifest['tools'][name]['sha256'], 'Pinned UI tool changed: ' + name)
    work.mkdir(parents=True, exist_ok=True)
    # main() passes a path under the fresh work directory; keep the retained pre-stage DEX copies
    # writable there instead of assuming the driver already created the output directory.
    Path(ctx.out).mkdir(parents=True, exist_ok=True)
    command_start = len(ctx.commands)
    trees, counts = {}, {}
    for branch, dex in inputs.items():
        tree = work / (branch + '-smali')
        ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree, dex], 'ui13-disassemble-' + branch, expected=0)
        trees[branch], counts[branch] = normalize_tree(read_tree(tree), signer)
    merged, migrations = merge_trees(trees['original'], trees['own'], trees['upstream'])
    merged[WINDOW_LAYOUT], legacy_layout = add_legacy_layout(merged[WINDOW_LAYOUT])
    migrations.extend(legacy_layout)
    # Freeze the pre-line-store tree so the replay has a reference produced by this build.
    pre_stage = work / 'pre-linestore-smali'
    for name, text in merged.items():
        path = pre_stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    pre_dex = work / 'pre-linestore.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', pre_dex, pre_stage],
            'ui13-assemble-pre-linestore', expected=0)
    retained_pre = ctx.out / 'pre-linestore.dex'
    shutil.copy2(pre_dex, retained_pre)
    compiled_store, line_store = compile_line_store(ctx, work)
    line_store_migrations = stage_line_store(merged, compiled_store)
    migrations.extend(line_store_migrations)
    pre_visibility_stage = work / 'pre-source-visibility-smali'
    for name, text in merged.items():
        path = pre_visibility_stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    pre_visibility_dex = work / 'pre-source-visibility.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', pre_visibility_dex,
             pre_visibility_stage], 'ui13-assemble-pre-source-visibility', expected=0)
    retained_pre_visibility = ctx.out / 'pre-source-visibility.dex'
    shutil.copy2(pre_visibility_dex, retained_pre_visibility)
    compiled_visibility, source_visibility = compile_source_visibility(ctx, work)
    source_visibility_migrations = stage_source_visibility(merged, compiled_visibility)
    migrations.extend(source_visibility_migrations)
    pre_search_stage = work / 'pre-search-view-smali'
    for name, text in merged.items():
        path = pre_search_stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    pre_search_dex = work / 'pre-search-view.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', pre_search_dex,
             pre_search_stage], 'ui13-assemble-pre-search-view', expected=0)
    retained_pre_search = ctx.out / 'pre-search-view.dex'
    shutil.copy2(pre_search_dex, retained_pre_search)
    compiled_search, source_search = compile_search_view(ctx, work)
    merged, search_view = stage_search_view(merged, compiled_search)
    source_search_migrations = search_view['methodMigrations']
    migrations.extend(source_search_migrations)
    pre_state_stage = work / 'pre-search-ui-state-smali'
    for name, text in merged.items():
        path = pre_state_stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    pre_state_dex = work / 'pre-search-ui-state.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', pre_state_dex,
             pre_state_stage], 'ui13-assemble-pre-search-ui-state', expected=0)
    retained_pre_state = ctx.out / 'pre-search-ui-state.dex'
    shutil.copy2(pre_state_dex, retained_pre_state)
    compiled_state, state_facts, source_state = compile_search_ui_state(ctx, work)
    merged, search_ui_state = stage_search_ui_state(merged, compiled_state)
    migrations.extend(search_ui_state['methodMigrations'])
    preservation = check_preservation(trees['upstream'], merged, migrations)
    staged = work / 'merged-smali'
    for name, text in merged.items():
        path = staged / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', output, staged], 'ui13-assemble', expected=0)
    blob = output.read_bytes()
    before, after = dex_facts(inputs['upstream'].read_bytes(), 'upstream-ui13'), dex_facts(blob, 'own-ui13')
    require(before['symbols'] <= after['symbols'], 'UI13 lost upstream declarations')
    added = after['symbols'] - before['symbols']
    require(all(row.split('|', 2)[1].split('->', 1)[0] in allowed_added_owners() for row in added),
            'Unexpected added UI declaration owner')
    budget = {name: struct.unpack_from('<I', blob, offset)[0] for name, offset in
              (('types', 64), ('protos', 72), ('fields', 80), ('methods', 88), ('classes', 96))}
    require(all(value <= 65536 for value in budget.values()), 'UI13 exceeds DEX identifier budget')
    readback = work / 'readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', readback, output], 'ui13-readback', expected=0)
    actual = read_tree(readback)
    verify_readback(merged, actual)
    original, upstream = trees['original'], trees['upstream']
    protected = {n: digest(t.encode()) for n, t in upstream.items() if 'Trailer' in n or '/VodCollect' in n or '/Favorite' in n}
    for name, sha in protected.items():
        require(text_sha(actual[name]) == sha, 'New trailer/favorites class changed: ' + name)
    session = P + 'PlayerSession.smali'
    for identity, match in methods(upstream[session]).items():
        if identity.startswith(('setMuted(', 'toggleMute(', 'resume(', 'getMuted(', 'access$getResumePosition', 'access$setResumePosition')):
            require(canonical_method(methods(actual[session])[identity].group()) == canonical_method(match.group()), 'Mute/resume method changed')
    plain = inputs_dir / 'upstream-ui/plain.zip'
    with zipfile.ZipFile(plain) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)) == 28, 'Upstream UI payload inventory changed')
        require(digest(archive.read('classes.dex')) == INPUT_SHA['upstream'], 'Upstream resource ZIP DEX mismatch')
        resources = {n: digest(archive.read(n)) for n in names if n != 'classes.dex'}
    for name, sha in source_sha.items():
        require(digest((ROOT / name).read_bytes()) == sha, 'UI migration source changed during build: ' + name)
    checked_inputs(inputs_dir)
    report = {
        'status': 'PASS', 'artifact': str(output), 'dexSha256': digest(blob), 'bytes': len(blob),
        'inputDexSha256': INPUT_SHA, 'preparation': preparation, 'sourceSha256': source_sha, 'tools': tools,
        'identityLiteralChanges': counts, 'methodMigrations': migrations, 'ownHelperClasses': sorted(OWN_HELPERS),
        'lineStore': dict(line_store, methodMigrations=line_store_migrations,
                          viewModelMethodsDelegating=len(line_store_migrations),
                          preferenceKey='api_line_list',
                          preLineStoreDex=str(retained_pre),
                          preLineStoreDexSha256=digest(retained_pre.read_bytes())),
        'sourceVisibility': dict(source_visibility,
                                 methodMigration=source_visibility_migrations[0],
                                 preSourceVisibilityDex=str(retained_pre_visibility),
                                 preSourceVisibilityDexSha256=digest(retained_pre_visibility.read_bytes())),
        'sourceSearchView': dict(source_search, **search_view,
                                 preSearchViewDex=str(retained_pre_search),
                                 preSearchViewDexSha256=digest(retained_pre_search.read_bytes())),
        'sourceSearchUiState': dict(source_state, dexFacts=state_facts, **search_ui_state,
                                    preSearchUiStateDex=str(retained_pre_state),
                                    preSearchUiStateDexSha256=digest(retained_pre_state.read_bytes())),
        'ownAddedFields': ADDED_FIELDS, 'classCounts': {**{b: len(t) for b, t in trees.items()}, 'candidate': len(actual)},
        'upstreamAddedClasses': sorted(upstream.keys() - original.keys()),
        'upstreamRemovedClasses': sorted(original.keys() - upstream.keys()),
        'preservation': preservation, 'allUpstreamDeclarationsPreserved': True,
        'fullSmaliReadbackMatches': True, 'addedDeclarations': sorted(added),
        'introducedReferences': sorted(after['references'] - before['references']),
        'budget': budget, 'protectedUpstreamClasses': protected,
        'upstreamResourceSha256': resources, 'resourcePolicy': 'Use every upstream plain.zip member unchanged except classes.dex.',
        'commands': [dict(row) for row in ctx.commands[command_start:]],
        'deviceTestsExecuted': False, 'privateSigningKeysRead': False,
        'limitations': ['Static assembly/readback and targeted migration gates; no Android/ART rendering or media test.',
            'Original-size subtitle alignment remains paused; only the prior CaptionViewport behavior is migrated.',
            'Own-only methods retain their Own debug line metadata; behavior equality ignores only .line/comments/blank lines.',
            'New fullscreen progress reads mode != 2 at the actual new rendering subtree; upstream mini-bar policy is unchanged.',
            'Packaging, authentication, external-provider contracts and resource copying are performed by the Lead.'],
    }
    return blob, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, default=Path('/tmp/rev-kore-build13-inputs'))
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args(argv)
    work, report_path = args.work.resolve(), args.report.resolve()
    require(work.parent == Path('/tmp').resolve() and work.name.startswith('rev-kore-ui13-'), 'CLI work must be /tmp/rev-kore-ui13-*')
    require(not work.exists() and not report_path.exists(), 'UI work/report must be fresh')
    require(report_path.parent == ROOT / 'out/upstream-build13-20261207/ui13', 'UI report path is outside task scope')
    import build as driver
    ctx = driver.Context(driver.load_settings(args.config), work, work / 'unused-output')
    _, report = build_dex(ctx, args.inputs)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: report[k] for k in ('status', 'artifact', 'dexSha256', 'classCounts', 'budget')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
