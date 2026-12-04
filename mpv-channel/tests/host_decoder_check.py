#!/usr/bin/env python3
"""Execute decoder smali against small Compose/prefs/player boundary doubles.

Also verify all anchors fail before writes and unrelated declarations/methods stay.
This is offline code execution, not Android rendering or native decoder evidence.
"""
import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SOURCE = Path(__file__).resolve().parents[1] / 'host' / 'patch_decoder.py'
spec = importlib.util.spec_from_file_location('patch_decoder_under_test', SOURCE)
patch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch)
H, S, P, C = patch.HELPER, patch.SESSION, patch.MPV, patch.COMPOSER
CB = patch.CALLBACK
SH, PS = patch.SETTINGS_SHEET, patch.PLAYER_SHEETS
INVOKE1 = 'invoke(Ljava/lang/Object;)Ljava/lang/Object;'
INVOKE3 = 'invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;'
METHODS = re.compile(r'^\.method ([^\n]+)\n(.*?)^\.end method', re.M | re.S)


def methods(text):
    return {head.split()[-1]: (head, body) for head, body in METHODS.findall(text)}


def label_pc(body, wanted):
    pc = 0
    for line in body.splitlines():
        row = line.strip()
        if not row or row.startswith(('.', '#')): continue
        if row.startswith(':'):
            if row == wanted: return pc
        else:
            pc += 1
    raise AssertionError(('missing label', wanted))


class Obj:
    def __init__(self, cls, **fields):
        self.cls, self.fields = cls, fields


class VM:
    def __init__(self, tree):
        self.tree = Path(tree)
        self.capability = True
        self.calls = []
        self.preferences = {}
        self.empty = object()
        self.context = Obj('Context')
        self.unit = object()
        self.selected = None
        self.choices = None
        self.state_reads = self.state_writes = 0
        self.prefs_reads = self.prefs_writes = 0
        self.status_reads = 0
        self.accepted_override = None

    def composer(self):
        return Obj(C, remembered=self.empty, groups=[], changed={})

    def call(self, owner, signature, args):
        name = signature.split('(')[0]
        self.calls.append((owner, name))
        if owner in (H, CB) or (owner == S and name == 'mpvDecoderInfo'):
            return self.run(owner, signature, args, static=name == 'render')
        if owner.endswith('CapabilityBootstrap;'):
            assert args == ['mpv']
            return int(self.capability)
        if owner == P:
            assert self.capability, 'MPV imported without capability'
            if name == 'getVideoDecodeMode':
                self.prefs_reads += 1
                value = self.preferences.get('video_mode', 0)
                return value if isinstance(value, int) and 0 <= value <= 2 else 0
            if name == 'setVideoDecodeMode':
                self.prefs_writes += 1
                self.preferences['video_mode'] = args[1] if self.accepted_override is None else self.accepted_override
                return None
            if name == 'getDecoderInfo':
                self.status_reads += 1
                return args[0].fields['snapshot']
            raise AssertionError(('unexpected MPV call', signature))
        if owner == S and name == 'getEngine': return args[0].fields['engine']
        if name == 'getMediaPlayer': return args[0].fields['player']
        if owner == 'Ljava/lang/Object;' and name == '<init>': return None
        if name == 'mutableIntStateOf': return Obj(patch.STATE, value=args[0])
        if name == 'getIntValue':
            self.state_reads += 1
            return args[0].fields['value']
        if name == 'setIntValue':
            self.state_writes += 1
            args[0].fields['value'] = args[1]
            return None
        if name == 'intValue': return int(args[0])
        if name == 'valueOf': return args[0]
        if name == 'getEmpty': return self.empty
        if name == 'getLocalContext': return 'context-local'
        if owner == C:
            composer = args[0]
            if name == 'startReplaceGroup': composer.fields['groups'].append(args[1]); return None
            if name == 'endReplaceGroup': composer.fields['groups'].pop(); return None
            if name == 'consume': return self.context
            if name in ('changed', 'changedInstance'):
                previous = composer.fields['changed'].get(name, self.empty)
                composer.fields['changed'][name] = args[1]
                return int(previous != args[1])
            if name == 'rememberedValue': return composer.fields['remembered']
            if name == 'updateRememberedValue': composer.fields['remembered'] = args[1]; return None
        if name == 'rememberComposableLambda':
            text = (self.tree / (args[2].cls[1:-1] + '.smali')).read_text()
            interfaces = re.findall(r'^\.implements Lkotlin/jvm/functions/Function(\d+);', text, re.M)
            assert interfaces == ['3'], 'Compose content must have exactly arity 3'
            return args[2]
        if name == 'SettingsBlock':
            self.block = args
            return self.run(H, INVOKE3, [args[4], Obj('ColumnScope'), args[5], 0])
        if name == 'SettingsChoices':
            text = (self.tree / (args[2].cls[1:-1] + '.smali')).read_text()
            interfaces = re.findall(r'^\.implements Lkotlin/jvm/functions/Function(\d+);', text, re.M)
            assert interfaces == ['1'], 'choice callback must have exactly arity 1'
            self.choices, self.selected, self.callback = args[:3]
            return None
        if owner == 'Lkotlin/TuplesKt;' and name == 'to': return tuple(args)
        if name == 'listOf': return list(args[0])
        if owner == 'Ljava/util/ArrayList;' and name == '<init>':
            args[0].fields['items'] = list(args[1]); return None
        if name == 'add': args[0].fields['items'].append(args[1]); return True
        if owner == 'Ljava/lang/StringBuilder;' and name == 'append':
            args[0].fields['text'] += str(args[1]); return args[0]
        raise AssertionError(('unsupported call', owner, signature))

    def run(self, owner, signature, args, static=False, start=None, stops=(), initial=None, start_before=None):
        text = (self.tree / (owner[1:-1] + '.smali')).read_text()
        body = methods(text)[signature][1]
        rows, labels = [], {}
        stop_positions = set()
        for row in body.splitlines():
            row = row.strip()
            if not row or row.startswith(('.', '#')): continue
            if row.startswith(':'):
                labels[row] = len(rows)
                if row in stops: stop_positions.add(len(rows))
            else: rows.append(row)
        types = re.findall(r'\[*(?:L[^;]+;|[ZBCSIFJD])', signature.split('(', 1)[1].split(')', 1)[0])
        incoming = (0 if static else 1) + sum(2 if t in ('J', 'D') else 1 for t in types)
        count = int(re.search(r'\.registers\s+(\d+)', body).group(1))
        regs = {}
        def key(r): return 'v' + str(count - incoming + int(r[1:])) if r.startswith('p') else r
        def get(r):
            assert key(r) in regs, ('uninitialized register', owner, signature, r)
            return regs[key(r)]
        def put(r, v): regs[key(r)] = v
        for i, value in enumerate(args): put('p' + str(i), value)
        for r, value in (initial or {}).items(): put(r, value)
        pc = rows.index(start_before) if start_before else (labels[start] if start else 0)
        pending = None
        for _ in range(2000):
            if pc in stop_positions: return ('stopped', pc)
            row = rows[pc]; pc += 1
            op, _, tail = row.partition(' ')
            parts = [p.strip() for p in tail.split(',')]
            if op.startswith('invoke-') or op.startswith('filled-new-array'):
                group, target = tail.split('}, ', 1)
                names = group[1:].strip()
                if ' .. ' in names:
                    a, b = names.split(' .. ')
                    names = ', '.join(a[0] + str(i) for i in range(int(a[1:]), int(b[1:]) + 1))
                values = [get(n.strip()) for n in names.split(',') if n.strip()]
                if op.startswith('filled-new-array'): pending = values
                else:
                    target_owner, sig = target.split('->', 1)
                    pending = self.call(target_owner, sig, values)
            elif op.startswith('move-result'): put(parts[0], pending)
            elif op.startswith('move'): put(parts[0], get(parts[1]))
            elif op == 'const-string': put(parts[0], json.loads(tail.split(', ', 1)[1]))
            elif op.startswith('const'): put(parts[0], int(parts[1], 0))
            elif op == 'new-instance': put(parts[0], Obj(parts[1]))
            elif op == 'sget-object':
                put(parts[0], self.unit if 'Lkotlin/Unit;' in parts[1] else 'composer-companion')
            elif op == 'iget-object': put(parts[0], get(parts[1]).fields[parts[2].split('->')[1].split(':')[0]])
            elif op == 'iput-object': get(parts[1]).fields[parts[2].split('->')[1].split(':')[0]] = get(parts[0])
            elif op == 'check-cast':
                value = get(parts[0])
                if parts[1] == P: assert isinstance(value, Obj) and value.cls == P
            elif op == 'instance-of': put(parts[0], int(isinstance(get(parts[1]), Obj) and get(parts[1]).cls == parts[2]))
            elif op == 'or-int/2addr': put(parts[0], get(parts[0]) | get(parts[1]))
            elif op.startswith('goto'): pc = labels[parts[0]]
            elif op.startswith('if-'):
                a = get(parts[0]); a = 0 if a is None else a
                if op.endswith('z'): b, dest, test = 0, parts[1], op[3:-1]
                else: b, dest, test = get(parts[1]), parts[2], op[3:]
                b = 0 if b is None else b
                tests = {'eq': lambda: a == b, 'ne': lambda: a != b, 'lt': lambda: a < b,
                         'ge': lambda: a >= b, 'gt': lambda: a > b}
                assert test in tests, row
                if tests[test](): pc = labels[dest]
            elif op == 'return-void': return None
            elif op.startswith('return'): return get(parts[0])
            else: raise AssertionError(('unsupported instruction', row))
        raise AssertionError('instruction limit')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', required=True, type=Path)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--tmp', default='/tmp/rev-kore-mpv-decoder-ui/checks', type=Path)
    args = parser.parse_args()
    args.tmp.mkdir(parents=True, exist_ok=True)
    count = 0
    def ok(value, label):
        nonlocal count
        assert value, label
        count += 1
    def digest(tree):
        return {str(p.relative_to(tree)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in tree.rglob('*.smali')}
    def file(owner): return owner[1:-1] + '.smali'
    before, after = digest(args.baseline), digest(args.candidate)
    changed = {p for p in before if before[p] != after[p]}
    ok(changed == {file(patch.SETTINGS), file(S), file(SH), file(PS)}, 'only intended old files changed')
    ok(set(after) - set(before) == {file(H), file(CB)}, 'content and callback helpers added')
    allowed = {patch.SETTINGS: {patch.SETTINGS_METHOD},
               S: {'playerInfo()Ljava/util/List;', 'diagnosticReport()Ljava/lang/String;'},
               SH: {patch.SETTINGS_SHEET_METHOD},
               PS: {patch.PLAYER_SHEETS_METHOD}}
    for owner, changed_methods in allowed.items():
        a = (args.baseline / file(owner)).read_text(); b = (args.candidate / file(owner)).read_text()
        ok(patch.declarations(a) <= patch.declarations(b), 'existing declarations retained')
        ma, mb = methods(a), methods(b)
        for name in ma:
            if name not in changed_methods: ok(ma[name] == mb[name], 'untouched method ' + name)
    ok('getDecoderInfo()Ljava/lang/String;' not in (args.baseline / file(S)).read_text(), 'red baseline has no decoder status path')
    ok(patch.HELPER not in (args.baseline / file(patch.SETTINGS)).read_text(), 'red baseline has no MPV decoder controls')
    preflight = patch.patch_tree(args.baseline, True)
    ok(digest(args.baseline) == before, 'dry-run writes nothing')
    ok(set(preflight['imports']) == set(patch.IMPORTS), 'exact three MPV imports')
    try: patch.patch_tree(args.candidate)
    except ValueError: pass
    else: raise AssertionError('second application accepted')
    ok(digest(args.candidate) == after, 'second application makes no partial change')
    # Exercise each absent/ambiguous anchor, including failures after earlier edits.
    roots = args.tmp / 'anchor-cases'
    anchors = [(patch.SETTINGS, '    :cond_a5\n    const/4 v2, 0x2\n'),
               (S, '    .line 1685\n    invoke-virtual {v0, v1}, ' + S + '->installedExo(Lxyz/doikki/videoplayer/player/AbstractPlayer;)Lcom/github/tvbox/osc/player/ExoPlayer;\n'),
               (S, '    :goto_e1\n'),
               (SH, '    .line 211\n'
                    '    invoke-virtual {v0}, ' + S + '->getEngine()I\n\n'
                    '    move-result v3\n\n'
                    '    const/4 v12, 0x2\n\n'
                    '    if-ne v3, v12, :cond_790\n'),
               (PS, '    if-ne v1, v9, :cond_25e\n'),
               (PS, '    :cond_25e\n    const v0, 0x3e18ad5f\n')]
    for index, (owner, anchor) in enumerate(anchors):
        for duplicate in (False, True):
            tree = roots / (str(index) + ('-duplicate' if duplicate else '-missing'))
            tree.mkdir(parents=True, exist_ok=True)
            for target in (patch.SETTINGS, S, SH, PS):
                target_file = tree / file(target); target_file.parent.mkdir(parents=True, exist_ok=True)
                text = (args.baseline / file(target)).read_text()
                if target == owner:
                    assert text.count(anchor) == 1
                    text = text.replace(anchor, anchor * 2 if duplicate else '    # deliberately missing anchor\n')
                target_file.write_text(text)
            state = digest(tree)
            try: patch.patch_tree(tree)
            except ValueError: pass
            else: raise AssertionError('malformed anchor accepted')
            ok(digest(tree) == state, 'failed preflight is untouched')
    vm = VM(args.candidate)
    render = 'render(' + C + ')V'
    # Run the actual engine branch between its two existing continuation labels.
    for engine in (0, 1, 2, 3, 7):
        for capability in (False, True):
            vm.capability = capability; composer = vm.composer(); vm.choices = None
            previous = vm.prefs_reads
            vm.run(patch.SETTINGS, patch.SETTINGS_METHOD, [], static=True, start=':cond_a5',
                   stops=(':cond_aa', ':goto_16c'), initial={'v1': engine, 'v6': composer})
            ok((vm.choices is not None) == (engine == 3 and capability), 'engine/capability visibility')
            ok((vm.prefs_reads > previous) == (engine == 3 and capability), 'no plugin access outside MPV branch')
            ok(not composer.fields['groups'], 'balanced group')
    root_text = (args.candidate / file(SH)).read_text()
    root_body = methods(root_text)[patch.SETTINGS_SHEET_METHOD][1]
    row_label = ':own_mpv_playback_decode_row'
    row_title = 'const-string v3, "\\u64ad\\u653e\\u4e0e\\u89e3\\u7801"'
    ok(root_body.count(row_label) == 1 and row_title in root_body, 'fixed playback/decode function row exists once')
    ok('own_mpv_playback_decode_check' not in root_body and
       'CapabilityBootstrap;->hasCapability(Ljava/lang/String;)Z' not in root_body and
       root_body.count('->getEngine()I') == 1,
       'function row visibility independent of kernel and MPV capability')
    for engine in (1, 2, 3, 7):
        for capability in (False, True):
            vm.capability = capability
            ok(row_label in root_body and row_title in root_body,
               f'fixed function row visible for engine={engine} capability={capability}')
    sheets_before = (args.baseline / file(PS)).read_text()
    sheets_text = (args.candidate / file(PS)).read_text()
    sheets_before_body = methods(sheets_before)[patch.PLAYER_SHEETS_METHOD][1]
    sheets_body = methods(sheets_text)[patch.PLAYER_SHEETS_METHOD][1]
    original_exo = sheets_before_body.split('    if-ne v1, v9, :cond_25e\n', 1)[1].split('    :cond_25e', 1)[0]
    retained_exo = sheets_body.split('    if-ne v1, v9, :own_mpv_engine_check\n', 1)[1].split('    :own_mpv_engine_check', 1)[0]
    ok(retained_exo == original_exo, 'EXO decode panel body preserved byte-for-byte')
    for engine in (1, 2, 3, 7):
        for capability in (False, True):
            vm.capability = capability; vm.choices = None; composer = vm.composer()
            previous = vm.prefs_reads
            session = Obj(S, engine=engine)
            result = vm.run(PS, patch.PLAYER_SHEETS_METHOD,
                            [session, Obj('ColumnScope'), composer, 0], static=True,
                            start=':own_mpv_engine_check',
                            stops=(':cond_25e', ':goto_267'),
                            initial={'v1': engine, 'v6': composer, 'v9': 2})
            enabled = engine == 3 and capability
            destination = ':goto_267' if engine == 3 else ':cond_25e'
            ok(result == ('stopped', label_pc(sheets_body, destination)), 'MPV engine panel routing')
            ok((vm.choices is not None) == enabled, 'MPV panel reuses three-mode choices')
            ok((vm.prefs_reads > previous) == enabled, 'MPV panel capability-gated preference read')
    vm.capability = True
    for saved in (None, -1, 0, 1, 2, 99):
        vm.preferences = {} if saved is None else {'video_mode': saved}
        composer = vm.composer()
        vm.run(H, render, [composer], static=True)
        expected = saved if saved in (0, 1, 2) else 0
        ok(vm.selected == expected, 'reopen reads accepted preference')
        ok(vm.choices == [(0, '自动'), (1, '硬件'), (2, 'FFmpeg 软件')], 'exact labels and numeric modes')
        ok('下次起播生效' in vm.block[2], 'honest application time')
        callback = vm.callback
        helper = callback.fields['owner']
        for value in (2, 1, 0):
            vm.run(CB, INVOKE1, [callback, value])
            ok(vm.preferences['video_mode'] == value, 'preference saved')
            ok(helper.fields['mode'].fields['value'] == value, 'Compose invalidated from accepted readback')
            vm.run(H, INVOKE3, [helper, Obj('ColumnScope'), composer, 0])
            ok(vm.selected == value, 'selected button matches state')
        previous = vm.prefs_writes
        for value in (-1, 3, 100): vm.run(CB, INVOKE1, [callback, value])
        ok(vm.prefs_writes == previous, 'invalid selection ignored')
        vm.capability = False
        vm.run(CB, INVOKE1, [callback, 2])
        ok(vm.prefs_writes == previous, 'stale callback without capability ignored')
        vm.capability = True
    # A double may reject/coerce the setter: state must follow accepted readback.
    vm.accepted_override = 0
    vm.run(CB, INVOKE1, [callback, 2])
    ok(helper.fields['mode'].fields['value'] == 0, 'selection is readback, not optimistic')
    vm.accepted_override = None
    vm.preferences['video_mode'] = 2
    vm.run(H, render, [composer], static=True)
    ok(vm.selected == 2, 'same composition sees external preference change')
    ok(vm.state_reads > 0 and vm.state_writes > 0, 'real Compose state observed and updated')
    for engine in (1, 2, 3):
        for capability in (False, True):
            for cls in (P, 'IJK', 'EXO', None):
                vm.capability = capability
                player = None if cls is None else Obj(cls, snapshot='requested=auto; actual=mediacodec; decoder=h264')
                session = Obj(S, engine=engine, videoView=Obj('View', player=player))
                previous = vm.status_reads
                result = vm.run(S, 'mpvDecoderInfo()Ljava/lang/String;', [session])
                allowed_status = engine == 3 and capability and cls == P
                ok(bool(result) == allowed_status, 'actual-instance status gated')
                ok((vm.status_reads > previous) == allowed_status, 'no other player cache read')
    # Execute inserted info/report spans to catch register and integration errors.
    vm.capability = True
    player = Obj(P, snapshot='requested=software; actual=software; decoder=hevc')
    session = Obj(S, engine=3, videoView=Obj('View', player=player))
    session_text = (args.candidate / file(S)).read_text()
    info_body = methods(session_text)['playerInfo()Ljava/util/List;'][1]
    marker = '    invoke-direct {v0}, ' + S + '->mpvDecoderInfo()Ljava/lang/String;'
    # The block has no new externally visible method or collection mutation.
    start = info_body.index(marker)
    ok(info_body.count(marker) == 1, 'unique info integration call')
    ok('new-instance v4, Ljava/util/ArrayList;' in info_body[start:], 'copies immutable base info list')
    ok('move-object v2, v4' in info_body[start:], 'adds row to returned base list')
    report = methods(session_text)['diagnosticReport()Ljava/lang/String;'][1]
    ok(report.count('->mpvDecoderInfo()Ljava/lang/String;') == 1, 'diagnostic cache path connected')
    ok('【MPV 视频解码】' in report, 'diagnostic status label')
    for engine in (2, 3):
        session.fields['engine'] = engine
        base = [('内核', 'MPV' if engine == 3 else 'EXO')]
        baseline = list(base)
        result = vm.run(S, 'playerInfo()Ljava/util/List;', [session],
                        start_before=marker.strip(), stops=(':mpv_decoder_info_legacy',),
                        initial={'v0': session, 'v1': player, 'v2': base})
        ok(result[0] == 'stopped', 'info span executed without uninitialized registers')
        ok(base == baseline, 'base info list retained')
        if engine == 3:
            added = [args for args in vm.calls[-10:] if args == ('Ljava/util/Collection;', 'add')]
            ok(bool(added), 'MPV info row appended')
        builder = Obj('Ljava/lang/StringBuilder;', text='report-prefix')
        vm.run(S, 'diagnosticReport()Ljava/lang/String;', [session], start=':goto_e1',
               stops=(':mpv_decoder_report_legacy',), initial={'v2': builder})
        ok(('【MPV 视频解码】' in builder.fields['text']) == (engine == 3), 'report gated actual-instance row')
        ok((player.fields['snapshot'] in builder.fields['text']) == (engine == 3), 'report uses exact cached status')
    helper_text = (args.candidate / file(H)).read_text()
    ok('mobile_exo_' not in helper_text and 'Hawk;' not in helper_text, 'separate from EXO preferences')
    ok(not re.search(r'->(?:prepareAsync|start|release|setOption|command|setDecodeModes)\(', helper_text), 'no playback/native calls from settings')
    print('HOST_DECODER_CHECK_PASS checks=' + str(count) + '; actual-smali/Compose/prefs boundary execution; native and Android rendering not exercised')


if __name__ == '__main__':
    main()
