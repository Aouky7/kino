#!/usr/bin/env python3
"""Open v11 player routing while preserving the accepted legacy factory bodies."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path('/tmp/rev-kore-open-players')
P = 'com/github/tvbox/osc/'
BRIDGE = 'Lcom/koreplay/plugins/open/OpenPlayers;'
FACTORY = 'Lxyz/doikki/videoplayer/player/PlayerFactory;'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Expected one anchor, found {text.count(old)}: {old[:100]}')
    return text.replace(old, new, 1)


def method(text, signature):
    matches = list(re.finditer(r'^\.method [^\n]* ' + re.escape(signature) + r'\n.*?^\.end method', text, re.M | re.S))
    if len(matches) != 1:
        raise ValueError('Expected unique method: ' + signature)
    return matches[0].group()


def replace_method(text, signature, transform):
    body = method(text, signature)
    return once(text, body, transform(body))


def splice(text, start, end, code):
    a = text.index(start)
    b = text.index(end, a)
    return once(text, text[a:b], code)


def declarations(text):
    return {line for line in text.splitlines() if line.startswith(('.class ', '.super ', '.implements ', '.field ', '.method '))}


def patch_helper(text):
    def names(body):
        header = body[:body.index('\n')]
        return header + f'''\n    .registers 1
    invoke-static {{}}, {BRIDGE}->playersInfo()Ljava/util/HashMap;
    move-result-object v0
    return-object v0
.end method'''
    text = replace_method(text, 'getPlayersInfo()Ljava/util/HashMap;', names)
    def default(body):
        anchor = '    const/4 v3, 0x3\n'
        return once(body, anchor, f'''    const/16 v3, 0x64
    if-lt v1, v3, :open_player_legacy
    invoke-static {{v1}}, {BRIDGE}->createFactory(I){FACTORY}
    move-result-object v0
    goto :goto_4c
    :open_player_legacy
''' + anchor)
    text = replace_method(text, 'updateCfg(Lxyz/doikki/videoplayer/player/VideoView;)V', default)
    def explicit(body):
        anchor = '    const/4 v6, 0x3\n'
        return once(body, anchor, f'''    const/16 v6, 0x64
    if-lt p2, v6, :open_player_legacy
    invoke-static {{p2}}, {BRIDGE}->createFactory(I){FACTORY}
    move-result-object p2
    goto :goto_9a
    :open_player_legacy
''' + anchor)
    return replace_method(text, 'updateCfg(Lxyz/doikki/videoplayer/player/VideoView;Lorg/json/JSONObject;I)V', explicit)


def patch_session(text):
    def play(body):
        start = '    const/4 v5, 0x1\n'
        end = '    move-result v4\n\n    if-nez v4, :cond_5e\n'
        body = splice(body, start, end, f'''    const/4 v5, 0x1
    invoke-static {{v4}}, {BRIDGE}->isAvailable(I)Z
''')
        start = '    if-ne p1, v5, :cond_31\n'
        end = '    :goto_3a\n'
        body = splice(body, start, end, f'''    invoke-static {{p1}}, {BRIDGE}->name(I)Ljava/lang/String;
    move-result-object p1

''')
        call = '    invoke-static {v4}, Lcom/github/tvbox/osc/util/PlayerHelper;->updateCfg(Lxyz/doikki/videoplayer/player/VideoView;)V\n'
        body = once(body, call, f'''    :try_start_open_factory
{call}    :try_end_open_factory
    .catch Ljava/lang/IllegalStateException; {{:try_start_open_factory .. :try_end_open_factory}} :catch_open_factory
    goto :open_factory_ready
    :catch_open_factory
    move-exception v4
    invoke-virtual {{p0}}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->getEngine()I
    move-result v8
    const/16 v9, 0x64
    if-ge v8, v9, :open_factory_message
    throw v4
    :open_factory_message
    invoke-virtual {{v4}}, Ljava/lang/Throwable;->getMessage()Ljava/lang/String;
    move-result-object v4
    invoke-virtual {{p0, v4}}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setMessage(Ljava/lang/String;)V
    const/4 v2, 0x0
    invoke-virtual {{p0, v2}}, Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;->setPlaying(Z)V
    return-void
    :open_factory_ready
''')
        return body
    text = replace_method(text, 'play(Lcom/github/tvbox/osc/mobile/data/PlayRequest;)V', play)
    for signature, reg, start, end in [
        ('diagnosticReport()Ljava/lang/String;', 'v4', '    if-ne v4, v5, :cond_89\n', '    :goto_92\n'),
        ('playerInfo()Ljava/util/List;', 'v6', '    if-ne v6, v7, :cond_45\n', '    :goto_4e\n')]:
        text = replace_method(text, signature, lambda body, r=reg, s=start, e=end:
            splice(body, s, e, f'    invoke-static {{{r}}}, {BRIDGE}->name(I)Ljava/lang/String;\n    move-result-object {r}\n\n'))
    return text


def patch_modern_sheet(text):
    signature = 'PlayerSheets_0pPyTCo$lambda$1$12(Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;Landroidx/compose/foundation/layout/ColumnScope;Landroidx/compose/runtime/Composer;I)Lkotlin/Unit;'
    def change(body):
        return splice(body, '    if-nez v4, :cond_67\n', '    .line 638\n', f'''    if-eqz v4, :cond_52
    invoke-virtual {{v4}}, Ljava/lang/Integer;->intValue()I
    move-result v4
    invoke-static {{v4}}, {BRIDGE}->isAvailable(I)Z
    move-result v4
    if-eqz v4, :cond_52

''')
    return replace_method(text, signature, change)


def patch_choices(text, classic):
    if classic:
        marker = '    const-string v2, "EXO \\u64ad\\u653e\\u5668"\n'
        bodies = [m.group() for m in re.finditer(r'^\.method .*?^\.end method', text, re.M | re.S) if marker in m.group()]
        if len(bodies) != 1:
            raise ValueError('Expected classic engine choice method')
        body = bodies[0]
        updated = splice(body, '    const/4 v1, 0x2\n', '    .line 2209\n', f'''    invoke-static {{}}, {BRIDGE}->choices()Ljava/util/List;
    move-result-object v11

''')
        return once(text, body, updated)
    signature = 'PlaybackSettingScreen$lambda$44$1$1(Lcom/github/tvbox/osc/mobile/ui/settings/Pref;Landroidx/compose/foundation/layout/ColumnScope;Landroidx/compose/runtime/Composer;I)Lkotlin/Unit;'
    return replace_method(text, signature, lambda body:
        splice(body, '    const/4 p1, 0x2\n', '    invoke-virtual {p0}, Lcom/github/tvbox/osc/mobile/ui/settings/Pref;->getValue()',
            f'    invoke-static {{}}, {BRIDGE}->choices()Ljava/util/List;\n    move-result-object v0\n\n'))


def patch_summary(text, kind):
    cases = {
        'classic': ('v4', '    if-ne v4, v12, :cond_aa\n', '    .line 105\n    :goto_b4\n', 'v5'),
        'modern': ('v1', '    if-ne v1, v11, :cond_195\n', '    :goto_19f\n', 'v7'),
        'settings': ('v2', '    if-ne v2, v3, :cond_26\n', '    :goto_2f\n', 'v2'),
    }
    reg, start, end, out = cases[kind]
    return splice(text, start, end, f'    invoke-static {{{reg}}}, {BRIDGE}->name(I)Ljava/lang/String;\n    move-result-object {out}\n\n')


def patch_trees(core_tree, ui_tree, check=False):
    files = {
        ('core', P + 'util/PlayerHelper.smali'): patch_helper,
        ('ui', P + 'mobile/ui/player/PlayerSession.smali'): patch_session,
        ('ui', P + 'mobile/ui/player/PlayerSheetsKt.smali'): patch_modern_sheet,
        ('ui', P + 'mobile/ui/player/PlayerSettingsSheetKt.smali'): lambda t: patch_summary(patch_choices(t, True), 'classic'),
        ('ui', P + 'mobile/ui/player/ModernPlayerSettingsKt.smali'): lambda t: patch_summary(t, 'modern'),
        ('ui', P + 'mobile/ui/settings/PlaybackSettingScreenKt.smali'): lambda t: patch_summary(patch_choices(t, False), 'settings'),
    }
    roots = {'core': Path(core_tree), 'ui': Path(ui_tree)}
    changes = []
    for (part, name), transform in files.items():
        path = roots[part] / name
        before = path.read_text()
        after = transform(before)
        assert before != after and declarations(before) == declarations(after)
        changes.append((path, before, after, part, name))
    if not check:
        for path, before, after, part, name in changes:
            temporary = path.with_suffix('.open-part')
            temporary.write_text(after)
            temporary.replace(path)
    return [{'component': part, 'path': name, 'beforeSha256': sha(before.encode()), 'afterSha256': sha(after.encode())}
            for path, before, after, part, name in changes]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core-smali', type=Path, required=True)
    parser.add_argument('--ui-smali', type=Path, required=True)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = patch_trees(args.core_smali, args.ui_smali, args.check)
    data = json.dumps(report, indent=2) + '\n'
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(data)
    print(data, end='')


if __name__ == '__main__':
    main()
