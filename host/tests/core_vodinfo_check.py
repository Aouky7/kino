#!/usr/bin/env python3
"""Independent actual-DEX replay of VodInfo episode ordering and history conversion.

Both inputs are complete core DEX files.  Each side is disassembled in full, then
only VodInfo, its nested classes, RegexUtils and Movie/its nested classes are
extracted, reassembled and converted.  The target/dependency classes run in a
separate JVM under a parentless URLClassLoader whose CodeSource is checked against
that side's own converted JAR.  Expected behaviour is computed independently in
Python from the pinned Smali; synthetic fixtures cover the four target methods,
including partial writes on exceptions.  Negative controls mutate only the frozen
reference Smali and never touch the candidate DEX.  No Android, device, network,
signing material, real app or real database is used.
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, sys, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_sourcebean_check as sourcebean

require, sha = sourcebean.require, sourcebean.sha
Runner = sourcebean.Runner
load = sourcebean.load
OWNER = 'com/github/tvbox/osc/bean/VodInfo'
VOD_SERIES = OWNER + '$VodSeries'
VOD_SERIES_FLAG = OWNER + '$VodSeriesFlag'
REGEX_UTILS = 'com/github/tvbox/osc/util/RegexUtils'
MOVIE = 'com/github/tvbox/osc/bean/Movie'
MOVIE_VIDEO = MOVIE + '$Video'
URL_BEAN = MOVIE_VIDEO + '$UrlBean'
URL_INFO = URL_BEAN + '$UrlInfo'
INFO_BEAN = URL_INFO + '$InfoBean'
SELECTED = (OWNER, VOD_SERIES, VOD_SERIES_FLAG, REGEX_UTILS, MOVIE,
            MOVIE_VIDEO, URL_BEAN, URL_INFO, INFO_BEAN)
DEPENDENCIES = tuple(owner for owner in SELECTED if owner != OWNER)
TARGET_CLASSES = tuple(owner.replace('/', '.') for owner in SELECTED)
REFERENCE_SHA = '9bcf0a3f21282525d833687dbad42d240e8a641cef92cf44825dd5b2acf4019f'
METHODS = ('extractNumber', 'isReverse', 'reverse', 'setVideo')
PROFILE_FIELDS = (
    ('last', 'str'), ('id', 'str'), ('tid', 'int'), ('name', 'str'),
    ('type', 'str'), ('pic', 'str'), ('lang', 'str'), ('area', 'str'),
    ('year', 'int'), ('state', 'str'), ('note', 'str'), ('actor', 'str'),
    ('director', 'str'), ('des', 'str'))
SCALAR_FIELDS = (
    ('actor', 'str'), ('area', 'str'), ('des', 'str'), ('director', 'str'),
    ('dt', 'str'), ('id', 'str'), ('lang', 'str'), ('last', 'str'), ('name', 'str'),
    ('note', 'str'), ('pic', 'str'), ('playFlag', 'str'), ('playIndex', 'int'),
    ('playNote', 'str'), ('playPosition', 'int'), ('playerCfg', 'str'),
    ('reverseSort', 'bool'), ('sourceKey', 'str'), ('state', 'str'), ('tid', 'int'),
    ('totalDuration', 'int'), ('type', 'str'), ('watchedEpisodeCount', 'int'),
    ('watchedEpisodeIndex', 'int'), ('watchedEpisodeName', 'str'), ('year', 'int'))
DEFAULTS = {name: (None if kind == 'str' else 0 if kind == 'int' else False)
            for name, kind in SCALAR_FIELDS}
# Reference <init>()V defaults: playNote/playerCfg/watchedEpisodeName are "" and watchedEpisodeIndex is -1.
DEFAULTS.update({'playNote': '', 'playerCfg': '', 'watchedEpisodeName': '',
                 'watchedEpisodeIndex': -1})
NONCOPIED_VIDEO_FIELDS = {
    'sourceKey': 'video-source', 'style': 'video-style', 'tag': 'video-tag',
    'action': 'video-action', 'contentJson': '{"c":1}', 'episodeMetaJson': '[]',
    'playDetailJson': '{}', 'yearText': '2024年'}
NEGATIVE_CASES = (
    ('vodinfo-extract-number-inverted',
     ('num-first-multidigit', 'num-first-alpha', 'num-resolution'),
     '    if-eqz p1, :cond_19', '    if-nez p1, :cond_19'),
    ('vodinfo-isreverse-limit-5', ('rev-cap6-size7-desc2',),
     '    const/4 v2, 0x6', '    const/4 v2, 0x5'),
    ('vodinfo-isreverse-threshold-3',
     ('rev-desc2', 'rev-equal-gap-desc2', 'rev-first-desc-wins'),
     '    const/4 v8, 0x2', '    const/4 v8, 0x3'),
    ('vodinfo-reverse-noop', ('reverse-multi-keys', 'reverse-null-value-partial'),
     '    invoke-static {v1}, Ljava/util/Collections;->reverse(Ljava/util/List;)V', '    nop'),
    ('vodinfo-setvideo-year-from-tid',
     ('setvideo-full-14-fields-and-old-preserved', 'setvideo-null-urlbean-preserves-old'),
     '    iget v0, p1, Lcom/github/tvbox/osc/bean/Movie$Video;->year:I',
     '    iget v0, p1, Lcom/github/tvbox/osc/bean/Movie$Video;->tid:I'),
    ('vodinfo-setvideo-six-flags-sort', ('setvideo-6-flags-no-autosort',),
     '    const/4 v6, 0x5', '    const/4 v6, 0x6'),
    ('vodinfo-setvideo-empty-info-clears-old', ('setvideo-empty-infolist-preserves-old',),
     '    if-lez v0, :cond_e0', '    if-ltz v0, :cond_e0'),
)
NEGATIVES = tuple(row[0] for row in NEGATIVE_CASES)
MUTATIONS = {name: (old, new, selected) for name, selected, old, new in NEGATIVE_CASES}
RUNNER_SOURCES = (
    'host/tests/core_vodinfo_check.py',
    'host/tests/core_vodinfo_jvm/VodInfoHarness.java',
    'host/tests/jvm/FrameFix.java',
    'host/tests/compatibility_check.py',
    'host/tests/core_sourcebean_check.py',
    'host/tests/core_collect_check.py',
    'host/tests/core_collect_adapters.py',
    'host/tests/core_collect_sqlite.py',
    'tools/build.py')
ASCII_DIGITS = re.compile(r'[0-9]+')


class JavaException(Exception):
    def __init__(self, name, state=None):
        super().__init__(name)
        self.name = name
        self.state = state


def tmp_scope(path, label):
    parts = Path(path).resolve().parts
    require(len(parts) >= 3 and parts[0] == '/' and parts[1] == 'tmp'
            and parts[2].startswith('rev-kore-vodinfo-'),
            label + ' must live under a fresh /tmp/rev-kore-vodinfo-* directory: ' + str(path))


method_declarations = sourcebean.decls


def field_declarations(text):
    return sorted(line.strip() for line in text.splitlines()
                  if line.strip().startswith('.field '))


def check_no_shadows(harness_classes, json_jar):
    for owner in SELECTED:
        require(not (harness_classes / (owner + '.class')).exists(),
                'Target shadow in harness classes: ' + owner)
    require(not (set(SELECTED) & sourcebean.jar_classes(json_jar)),
            'Target shadow in JSON dependency: ' + str(json_jar))


def record_tools(settings):
    rows = {}
    for name in ('java', 'javac', 'baksmali', 'smali', 'dex2jar'):
        path = Path(settings['tools'][name]).resolve()
        rows[name] = dict(path=str(path), sha256=sha(path))
    for label, path in (('asm-9.5.jar', Path(settings['dex2jarLibraries']) / 'asm-9.5.jar'),
                        ('json.jar', Path(settings['libraries']['json']))):
        path = path.resolve()
        rows[label] = dict(path=str(path), sha256=sha(path))
    return rows


def verify_tools(rows):
    for name, row in rows.items():
        path = Path(row['path'])
        require(path.is_file() and sha(path) == row['sha256'],
                'Runner tool identity changed: ' + name)


def line(flag, names, urls=None):
    return {'flag': flag, 'beanList': [
        {'name': name, 'url': urls[index] if urls else 'u' + str(index)}
        for index, name in enumerate(names)]}


def url_bean(*infos):
    return {'infoList': list(infos)}


def profile(prefix='V', tid=123, year=2024):
    return {'last': prefix + 'Last', 'id': prefix + 'Id', 'tid': tid,
            'name': prefix + 'Name', 'type': prefix + 'Type', 'pic': prefix + 'Pic',
            'lang': prefix + 'Lang', 'area': prefix + 'Area', 'year': year,
            'state': prefix + 'State', 'note': prefix + 'Note', 'actor': prefix + 'Actor',
            'director': prefix + 'Director', 'des': prefix + 'Des'}


def video(url_bean_spec, prefix='V', tid=123, year=2024):
    return {'fields': dict(profile(prefix, tid, year), **NONCOPIED_VIDEO_FIELDS),
            'urlBean': url_bean_spec}


def old_initial():
    return {
        'actor': 'oldActor', 'area': 'oldArea', 'des': 'oldDes', 'director': 'oldDirector',
        'dt': 'oldDt', 'id': 'oldId', 'lang': 'oldLang', 'last': 'oldLast', 'name': 'oldName',
        'note': 'oldNote', 'pic': 'oldPic', 'playFlag': 'oldPlayFlag', 'playIndex': 7,
        'playNote': 'oldPlayNote', 'playPosition': 12345678901, 'playerCfg': 'oldPlayerCfg',
        'reverseSort': True, 'sourceKey': 'oldSourceKey', 'state': 'oldState', 'tid': 1,
        'totalDuration': 9876543210, 'type': 'oldType', 'watchedEpisodeCount': 5,
        'watchedEpisodeIndex': 4, 'watchedEpisodeName': 'oldEp', 'year': 1999,
        'seriesFlags': [{'name': 'old-line', 'selected': True}],
        'seriesMap': [{'key': 'old-line', 'items': [{'name': 'old-1', 'url': 'old-u1'}]}]}


def fixtures():
    cases = []

    def add(name, method, input_spec, initial=None):
        case = {'name': name, 'method': method, 'input': input_spec}
        if initial is not None:
            case['initial'] = initial
        cases.append(case)

    # extractNumber: first number, ASCII digits, leading minus/zero, boundaries, overflow, null.
    for name, value in (
            ('num-first-multidigit', '第12集'), ('num-first-alpha', 'abc123def456'),
            ('num-resolution', '1080p'), ('num-leading-zero', '007'),
            ('num-leading-minus', '-5'), ('num-max-int', '2147483647'),
            ('num-overflow', '2147483648'), ('num-huge-overflow', '99999999999'),
            ('num-no-digit', 'abc'), ('num-empty', ''), ('num-fullwidth', '第１２集'),
            ('num-null', None)):
        add(name, 'extractNumber', {'value': value})

    def series(names):
        return [{'name': name} for name in names]

    for name, value in (
            ('rev-null-list', None), ('rev-empty', []), ('rev-single', series(['5'])),
            ('rev-two-desc', series(['2', '1'])), ('rev-asc2', series(['1', '2', '3'])),
            ('rev-desc2', series(['3', '2', '1'])), ('rev-mixed-once', series(['2', '1', '2'])),
            ('rev-equal-gap-desc2', series(['3', '3', '2', '1'])),
            ('rev-first-asc-wins', series(['1', '2', '3', '2', '1'])),
            ('rev-first-desc-wins', series(['3', '2', '1', '2', '3'])),
            ('rev-interleaved-desc-wins', series(['1', '2', '1', '0'])),
            ('rev-cap6-size7-desc2', series(['5', '4', '4', '4', '4', '4', '3'])),
            ('rev-cap6-size8-ignores7th', series(['5', '4', '4', '4', '4', '4', '4', '3'])),
            ('rev-nonnumeric-equal', series(['abc', 'def', 'ghi'])),
            ('rev-null-element', [None, {'name': '1'}]),
            ('rev-null-name', [{'name': None}, {'name': '1'}]),
            ('rev-overflow-name', [{'name': '1'}, {'name': '2147483648'}])):
        add(name, 'isReverse', {'series': value})

    add('reverse-multi-keys', 'reverse', {}, {'seriesMap': [
        {'key': 'a', 'items': [{'name': '1', 'url': 'a1'}, {'name': '2', 'url': 'a2'},
                               {'name': '3', 'url': 'a3'}]},
        {'key': 'b', 'items': [{'name': '4', 'url': 'b1'}, {'name': '5', 'url': 'b2'}]}]})
    add('reverse-empty-map', 'reverse', {}, {'seriesMap': []})
    add('reverse-single-item', 'reverse', {}, {'seriesMap': [
        {'key': 'a', 'items': [{'name': '1', 'url': 'a1'}]}]})
    add('reverse-shared-list', 'reverse', {}, {'seriesMap': [
        {'key': 'a', 'group': 'shared', 'items': [
            {'name': '1', 'url': 's1'}, {'name': '2', 'url': 's2'}, {'name': '3', 'url': 's3'}]},
        {'key': 'b', 'group': 'shared'}]})
    add('reverse-null-map', 'reverse', {}, {'playFlag': 'keep'})
    add('reverse-null-value-partial', 'reverse', {}, {'seriesMap': [
        {'key': 'first', 'items': [{'name': '1', 'url': 'f1'}, {'name': '2', 'url': 'f2'}]},
        {'key': 'bad', 'items': None},
        {'key': 'last', 'items': [{'name': '3', 'url': 'l1'}, {'name': '4', 'url': 'l2'}]}]})

    add('setvideo-full-14-fields-and-old-preserved', 'setVideo',
        {'video': video(url_bean(line('线路A', ['第1集', '第2集'], ['u1', 'u2'])))}, old_initial())
    add('setvideo-null-urlbean-preserves-old', 'setVideo',
        {'video': video(None, prefix='N', tid=456, year=2025)}, old_initial())
    add('setvideo-null-infolist-preserves-old', 'setVideo',
        {'video': video({'infoList': None}, prefix='L', tid=11, year=2001)}, old_initial())
    add('setvideo-empty-infolist-preserves-old', 'setVideo',
        {'video': video({'infoList': []}, prefix='E', tid=22, year=2002)}, old_initial())
    add('setvideo-all-empty-beanlists-clears-old', 'setVideo',
        {'video': video(url_bean({'flag': 'empty-null', 'beanList': None},
                                 {'flag': 'empty-zero', 'beanList': []}), prefix='C', tid=33, year=2003)},
        old_initial())
    add('setvideo-skip-empty-lines', 'setVideo',
        {'video': video(url_bean({'flag': 'empty-null', 'beanList': None},
                                 {'flag': 'empty-zero', 'beanList': []},
                                 line('valid', ['1', '2'], ['a', 'b'])), prefix='S', tid=44, year=2004)},
        old_initial())
    add('setvideo-duplicate-flags-reversed-once', 'setVideo',
        {'video': video(url_bean(
            {'flag': 'dup', 'beanList': [{'name': '1', 'url': 'first'}]},
            line('dup', ['3', '2', '1'], ['a', 'b', 'c'])), prefix='D', tid=55, year=2005)},
        old_initial())
    add('setvideo-5-flags-autosort', 'setVideo',
        {'video': video(url_bean(line('f1', ['3', '2', '1']), line('f2', ['1', '2', '3']),
                                 line('f3', ['2', '1']), line('f4', ['1', '1', '1']),
                                 line('f5', ['2', '1', '2'])), prefix='F', tid=66, year=2006)},
        old_initial())
    add('setvideo-6-flags-no-autosort', 'setVideo',
        {'video': video(url_bean(line('g1', ['3', '2', '1']), line('g2', ['1', '2', '3']),
                                 line('g3', ['1']), line('g4', ['2']), line('g5', ['3']),
                                 line('g6', ['4'])), prefix='G', tid=77, year=2007)},
        old_initial())
    add('setvideo-null-urlentry-partial', 'setVideo',
        {'video': video(url_bean(line('first', ['1']), None, line('after', ['2'])),
                        prefix='P', tid=88, year=2008)}, old_initial())
    add('setvideo-null-infobean-partial', 'setVideo',
        {'video': video(url_bean(line('first', ['1']),
                                 {'flag': 'second', 'beanList': [
                                     {'name': '1', 'url': 'a'}, None]}), prefix='Q', tid=99, year=2009)},
        old_initial())
    add('setvideo-null-name-in-reverse-partial', 'setVideo',
        {'video': video(url_bean(line('first', ['1', '2']),
                                 {'flag': 'second', 'beanList': [
                                     {'name': None, 'url': 'x'}, {'name': '1', 'url': 'y'}]}),
                        prefix='R', tid=100, year=2010)}, old_initial())
    add('setvideo-null-video-arg', 'setVideo', {'video': None}, old_initial())
    require(len({case['name'] for case in cases}) == len(cases), 'Duplicate VodInfo fixture')
    return cases


def build_items(items):
    if items is None:
        return None
    return [None if item is None else {
        'name': item.get('name'), 'url': item.get('url'),
        'selected': bool(item.get('selected', False))} for item in items]


def build_initial_state(spec):
    state = dict(DEFAULTS)
    state['seriesFlags'] = None
    state['seriesMap'] = None
    if not spec:
        return state
    for key, value in spec.items():
        if key in ('seriesFlags', 'seriesMap'):
            continue
        require(key in DEFAULTS, 'Unknown VodInfo initial field: ' + key)
        state[key] = value
    if 'seriesFlags' in spec:
        flags = spec['seriesFlags']
        state['seriesFlags'] = None if flags is None else [
            None if flag is None else {'name': flag.get('name'),
                                       'selected': bool(flag.get('selected', False))}
            for flag in flags]
    if 'seriesMap' in spec:
        rows = spec['seriesMap']
        if rows is None:
            state['seriesMap'] = None
        else:
            mapping, groups = {}, {}
            for row in rows:
                key, group = row.get('key'), row.get('group')
                if group is not None:
                    if group not in groups:
                        require('items' in row, 'Shared list group lacks items: ' + str(group))
                        groups[group] = build_items(row.get('items'))
                    episodes = groups[group]
                else:
                    episodes = build_items(row.get('items')) if 'items' in row else None
                mapping[key] = episodes
            state['seriesMap'] = mapping
    return state


def snapshot(state):
    flags = state['seriesFlags']
    flags_out = None if flags is None else [
        None if flag is None else {'name': flag.get('name'),
                                   'selected': bool(flag.get('selected', False))}
        for flag in flags]
    mapping = state['seriesMap']
    if mapping is None:
        map_out, shared = None, []
    else:
        map_out, groups, order = [], {}, []
        for key, episodes in mapping.items():
            if episodes is None:
                items_out = None
            else:
                items_out = [None if item is None else {
                    'name': item.get('name'), 'url': item.get('url'),
                    'selected': bool(item.get('selected', False))} for item in episodes]
                ident = id(episodes)
                if ident not in groups:
                    groups[ident] = []
                    order.append(ident)
                groups[ident].append(key)
            map_out.append({'key': key, 'items': items_out})
        shared = [groups[ident] for ident in order if len(groups[ident]) > 1]
    return {'fields': {name: state[name] for name, _ in SCALAR_FIELDS},
            'seriesFlags': flags_out, 'seriesMap': map_out, 'sharedGroups': shared}


def extract_number(value):
    if value is None:
        raise JavaException('java.lang.NullPointerException')
    match = ASCII_DIGITS.search(value)
    if not match:
        return 0
    number = int(match.group(0))
    if number > 2147483647:
        raise JavaException('java.lang.NumberFormatException')
    return number


def is_reverse_values(entries):
    if entries is None:
        raise JavaException('java.lang.NullPointerException')
    limit = min(len(entries) - 1, 6)
    increasing = decreasing = 0
    for index in range(limit):
        left = entries[index]
        if left is None:
            raise JavaException('java.lang.NullPointerException')
        current = extract_number(left.get('name'))
        right = entries[index + 1]
        if right is None:
            raise JavaException('java.lang.NullPointerException')
        following = extract_number(right.get('name'))
        if current < following:
            increasing += 1
            if increasing == 2:
                return False
        elif current > following:
            decreasing += 1
            if decreasing == 2:
                return True
    return False


def reverse_state(state):
    mapping = state['seriesMap']
    if mapping is None:
        raise JavaException('java.lang.NullPointerException', snapshot(state))
    try:
        for key in list(mapping.keys()):
            episodes = mapping[key]
            if episodes is None:
                raise JavaException('java.lang.NullPointerException')
            episodes.reverse()
    except JavaException as error:
        error.state = snapshot(state)
        raise


def set_video_state(state, video_spec):
    if video_spec is None:
        raise JavaException('java.lang.NullPointerException', snapshot(state))
    fields = video_spec.get('fields', {})
    for name, kind in PROFILE_FIELDS:
        state[name] = fields.get(name, 0 if kind == 'int' else None)
    url_bean_spec = video_spec.get('urlBean')
    if url_bean_spec is None:
        return state
    info_list = url_bean_spec.get('infoList')
    if info_list is None or len(info_list) == 0:
        return state
    grouped, new_flags = {}, []
    state['seriesFlags'] = new_flags
    try:
        for url_info in info_list:
            if url_info is None:
                raise JavaException('java.lang.NullPointerException')
            bean_list = url_info.get('beanList')
            if bean_list is None or len(bean_list) == 0:
                continue
            episodes = []
            for info_bean in bean_list:
                if info_bean is None:
                    raise JavaException('java.lang.NullPointerException')
                episodes.append({'name': info_bean.get('name'), 'url': info_bean.get('url'),
                                 'selected': False})
            flag = url_info.get('flag')
            grouped[flag] = episodes
            new_flags.append({'name': flag, 'selected': False})
        state['seriesMap'] = {}
        for flag_obj in new_flags:
            flag = flag_obj['name']
            episodes = grouped[flag]
            if len(new_flags) <= 5 and is_reverse_values(episodes):
                episodes.reverse()
            state['seriesMap'][flag] = episodes
    except JavaException as error:
        error.state = snapshot(state)
        raise
    return state


def expected_for(case):
    method = case['method']
    input_spec = case['input']
    expected = {'exception': None, 'result': None, 'state': None}
    state = None
    try:
        if method == 'extractNumber':
            expected['result'] = extract_number(input_spec.get('value'))
        elif method == 'isReverse':
            expected['result'] = is_reverse_values(input_spec.get('series'))
        elif method == 'reverse':
            state = build_initial_state(case.get('initial'))
            reverse_state(state)
            expected['state'] = snapshot(state)
        elif method == 'setVideo':
            state = build_initial_state(case.get('initial'))
            set_video_state(state, input_spec.get('video'))
            expected['state'] = snapshot(state)
        else:
            raise ValueError('Unknown VodInfo method: ' + method)
    except JavaException as error:
        expected['exception'] = error.name
        if method in ('reverse', 'setVideo'):
            expected['state'] = error.state if error.state is not None else snapshot(state)
    return expected


def count_leaves(value):
    if isinstance(value, dict):
        return sum(count_leaves(item) for item in value.values())
    if isinstance(value, list):
        return sum(count_leaves(item) for item in value)
    return 1


def diff_values(actual, expected, path=''):
    if type(actual) is not type(expected):
        return [dict(path=path or '$', error='type', actual=actual, expected=expected)]
    if isinstance(expected, dict):
        rows = []
        for key in sorted(set(expected) | set(actual)):
            child = (path + '.' if path else '') + str(key)
            if key not in actual:
                rows.append(dict(path=child, error='missing', expected=expected[key]))
            elif key not in expected:
                rows.append(dict(path=child, error='unexpected', actual=actual[key]))
            else:
                rows.extend(diff_values(actual[key], expected[key], child))
        return rows
    if isinstance(expected, list):
        rows = []
        if len(actual) != len(expected):
            rows.append(dict(path=path or '$', error='length',
                             actual=len(actual), expected=len(expected)))
        for index, (left, right) in enumerate(zip(actual, expected)):
            rows.extend(diff_values(left, right, (path or '$') + '[' + str(index) + ']'))
        return rows
    if actual != expected:
        return [dict(path=path or '$', error='value', actual=actual, expected=expected)]
    return []


def compare_observations(cases, observations, expected_list=None):
    require(isinstance(observations, list), 'Observations must be a list')
    require(len(cases) == len(observations), 'Observation count differs')
    expected_list = expected_list if expected_list is not None else [
        expected_for(case) for case in cases]
    failures, assertions = [], 0
    for case, observed, expected in zip(cases, observations, expected_list):
        assertions += count_leaves(expected)
        if not isinstance(observed, dict):
            failures.append(dict(case=case['name'], field='$', error='not-object'))
            continue
        if observed.get('name') != case['name']:
            failures.append(dict(case=case['name'], field='name', error='order/name',
                                 actual=observed.get('name'), expected=case['name']))
            continue
        expected_keys = set(expected) | {'name'}
        actual_keys = set(observed)
        for key in sorted(expected_keys - actual_keys):
            failures.append(dict(case=case['name'], field=key, error='missing',
                                 expected=expected.get(key)))
        for key in sorted(actual_keys - expected_keys):
            failures.append(dict(case=case['name'], field=key, error='unexpected',
                                 actual=observed.get(key)))
        for key in sorted(expected):
            if key not in observed:
                continue
            for row in diff_values(observed[key], expected[key], key):
                failures.append(dict(case=case['name'], field=row['path'], error=row['error'],
                                     actual=row.get('actual'), expected=row.get('expected')))
    return failures, assertions


def validate_origins(report, expected_jar):
    require(isinstance(report, dict) and report.get('targetOriginsVerified') is True,
            'Harness did not verify target origins')
    require(report.get('isolatedPlatformParent') is True,
            'Harness target loader was not parentless')
    origins = report.get('origins')
    require(isinstance(origins, dict) and set(origins) == set(TARGET_CLASSES),
            'Harness target origin set differs')
    expected = Path(expected_jar).resolve()
    require(Path(report.get('expectedJar', '')).resolve() == expected,
            'Harness expected JAR differs')
    for name in TARGET_CLASSES:
        require(Path(origins[name]).resolve() == expected,
                'Target origin differs for ' + name + ': ' + str(origins[name]))
    return True


def mutate(tree, kind):
    require(kind in MUTATIONS, 'Unknown VodInfo mutation: ' + str(kind))
    old, new, _ = MUTATIONS[kind]
    require(OWNER in tree, 'Missing VodInfo owner for mutation')
    text = tree[OWNER]
    require(text.count(old) == 1, 'Mutation anchor is not unique: ' + kind)
    changed = dict(tree)
    changed[OWNER] = text.replace(old, new, 1)
    return changed


def static_gate(reference, candidate, calibration=False):
    ref_classes = reference['allClasses']
    can_classes = candidate['allClasses']
    require(OWNER in ref_classes and OWNER in can_classes, 'Missing VodInfo owner')
    for owner in DEPENDENCIES:
        require(owner in ref_classes and owner in can_classes,
                'Missing VodInfo dependency: ' + owner)
        require(ref_classes[owner] == can_classes[owner],
                'Non-target VodInfo dependency changed: ' + owner)
    ref_text, can_text = ref_classes[OWNER], can_classes[OWNER]
    ref_methods = method_declarations(ref_text)
    can_methods = method_declarations(can_text)
    require(ref_methods == can_methods, 'VodInfo method ABI changed')
    changed_methods = sourcebean.collect.search_owner_delta(
        ref_text, can_text, sourcebean.collect.VODINFO_METHODS, 'VodInfo')
    require(ref_classes.keys() == can_classes.keys(), 'VodInfo class set differs')
    # S1-14 adds hasPlayableDetail on SourceViewModel after the S1-12 baseline
    # used here. That single reviewed method is the only other permitted delta.
    late = {}
    for name in ref_classes:
        if name == OWNER or ref_classes[name] == can_classes[name]:
            continue
        require(name == sourcebean.collect.SEARCH_VIEW_MODEL,
                'Non-target class changed outside VodInfo: ' + name)
        delta = sourcebean.collect.search_owner_delta(
            ref_classes[name], can_classes[name],
            sourcebean.collect.PLAYABLEDETAIL_METHODS, 'PlayableDetail')
        require(set(delta) <= sourcebean.collect.PLAYABLEDETAIL_METHODS,
                'Late SourceViewModel delta exceeds hasPlayableDetail')
        late[name] = delta
    target_changed = ref_text != can_text
    if calibration:
        require(not target_changed, 'Calibration run must not differ at VodInfo')
    else:
        require(target_changed, 'Candidate VodInfo is unchanged from the reference')
    return dict(status='PASS', owner=OWNER, targetChanged=target_changed,
                methodAbiPreserved=True, dependencyClassesIdentical=True,
                changedOwners=sorted(([OWNER] if target_changed else []) + list(late)),
                changedMethods=changed_methods,
                playableDetailChangedMethods=late,
                preservedOwnerCount=len(ref_classes) - 1 - len(late),
                methodCount=len(ref_methods),
                dependencyOwners=list(DEPENDENCIES),
                referenceMethodDeclarations=ref_methods,
                referenceFieldDeclarations=field_declarations(ref_text),
                candidateFieldDeclarations=field_declarations(can_text))


def actual(runner, dex, out, label, mutated_tree=None):
    out.mkdir(parents=True, exist_ok=False)
    if mutated_tree is None:
        source_dir = out / 'all-smali'
        all_classes = runner.disassemble(dex, source_dir, label + '-all')
        require(OWNER in all_classes, 'Missing actual VodInfo owner')
        for owner in SELECTED:
            require(owner in all_classes, 'Missing selected actual class: ' + owner)
        selected_tree = out / 'selected-smali'
        selected_tree.mkdir()
        for owner in SELECTED:
            sourcebean.copy_owner(all_classes, owner, selected_tree)
        full_dex_sha, complete = sha(dex), True
    else:
        all_classes = mutated_tree
        source_dir = out / 'mutated-smali'
        selected_tree = source_dir
        for owner in SELECTED:
            require(owner in all_classes, 'Mutant missing selected class: ' + owner)
            sourcebean.copy_owner(all_classes, owner, selected_tree)
        full_dex_sha, complete = None, False
    selected_dex = out / 'selected.dex'
    runner.run([runner.tools['smali'], 'assemble', selected_tree, '-o', selected_dex, '-j', '1'],
               label + '-smali')
    converted = out / 'converted.jar'
    runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', converted, selected_dex],
               label + '-dex2jar')
    require(not list(out.glob('*error*.zip')), 'dex2jar error archive: ' + label)
    expected, _ = sourcebean.converted_inventory(sourcebean.read_tree(selected_tree))
    sourcebean.check_jar_classes(converted, expected)
    jar = runner.run_frame(converted, out / 'actual.jar')
    sourcebean.check_jar_classes(jar, expected)
    require(set(expected) == set(SELECTED), 'Converted JAR class set differs: ' + str(jar))
    with zipfile.ZipFile(jar) as archive:
        bytecode = {owner: hashlib.sha256(archive.read(owner + '.class')).hexdigest()
                    for owner in SELECTED}
    origin = {}
    for owner in SELECTED:
        original = source_dir / (owner + '.smali')
        selected = selected_tree / (owner + '.smali')
        require(original.read_bytes() == selected.read_bytes(), 'Selected class was trimmed: ' + owner)
        origin[owner] = dict(
            smaliPath=str(original), smaliSha256=sha(original), fullClassUntrimmed=True,
            selectedSmaliPath=str(selected),
            methodDeclarations=method_declarations(all_classes[owner]),
            classBytecodeSha256=bytecode[owner])
    return dict(jar=jar, owners=list(SELECTED), origin=origin, actualJarSha256=sha(jar),
                selectedDexSha256=sha(out / 'selected.dex'), fullDexSha256=full_dex_sha,
                fullDexClassCount=len(all_classes) if complete else None,
                completeDexReplay=complete, allClasses=all_classes,
                convertedClassCount=len(SELECTED), selectedSmaliDir=str(selected_tree))


def run_side(runner, side, cases, out, label, json_jar, harness_classes):
    out.mkdir(parents=True, exist_ok=False)
    fixture_path = out / 'fixtures.json'
    fixture_path.write_text(json.dumps(cases, ensure_ascii=False, separators=(',', ':')) + '\n')
    output, origins = out / 'observations.json', out / 'origins.json'
    classpath = os.pathsep.join([str(harness_classes), str(json_jar)])
    runner.run([runner.java, '-ea', '-Xmx512m', '-cp', classpath, 'VodInfoHarness',
                side['jar'], fixture_path, output, origins], label + '-jvm')
    require(output.is_file() and origins.is_file(), 'VodInfo harness output missing: ' + label)
    observations = json.loads(output.read_text())
    origin_report = json.loads(origins.read_text())
    validate_origins(origin_report, side['jar'])
    return observations, output, origins, origin_report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-core', required=True, type=Path)
    parser.add_argument('--candidate-core', required=True, type=Path)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--expected-reference-sha256',
                        help='Expected reference core SHA-256; overrides the frozen S1-12 constant for phase-2 replay')
    args = parser.parse_args(argv)
    ref, can, work, report = (getattr(args, name).resolve() for name in
                              ('reference_core', 'candidate_core', 'work', 'report'))
    require(not work.exists() and not report.exists(), 'Work and report must be new')
    require(work != report and work not in report.parents and report not in work.parents,
            'Work and report must be disjoint')
    require(all(path != work and path != report and path not in work.parents
                and path not in report.parents for path in (ref, can)),
            'Outputs must not overlap either core input')
    tmp_scope(work, 'Work')
    tmp_scope(report, 'Report')
    result = dict(
        status='FAIL', calibrationOnly=False, caseCount=0, assertionCount=0,
        referenceCoreSha256=None, candidateCoreSha256=None,
        differential=dict(status='NOT_RUN'), independentExpected=dict(status='NOT_RUN'),
        targetOriginsVerified=False, negativeControls=[],
        deviceTestsExecuted=False, networkExecuted=False, androidArtExecuted=False,
        boundaries=[
            'Both sides consume their own complete core DEX bytes; only VodInfo, its nested classes, RegexUtils and Movie/its nested classes are extracted and converted.',
            'The target and dependency classes execute in isolated JVM processes under a parentless URLClassLoader; every CodeSource is checked against that side JAR.',
            'Independent expected values are computed in Python from the pinned Smali; no target Java is compiled into either replay.',
            'Seven negative controls mutate only frozen reference Smali; the candidate DEX is never modified.',
            'No Android ART, real app, device, network, signing material, UI or database is executed.'])
    runner = None
    try:
        require(ref.is_file() and can.is_file(), 'Core inputs missing: ' + str(ref) + ' / ' + str(can))
        ref_sha, can_sha = sha(ref), sha(can)
        result['referenceCoreSha256'], result['candidateCoreSha256'] = ref_sha, can_sha
        result['referenceCore'] = dict(path=str(ref), sha256=ref_sha)
        result['candidateCore'] = dict(path=str(can), sha256=can_sha)
        require(ref_sha == (args.expected_reference_sha256 or REFERENCE_SHA), 'Reference identity differs')
        calibration = ref_sha == can_sha
        result['calibrationOnly'] = calibration
        work.mkdir(parents=True)
        (work / 'logs').mkdir()
        (work / 'tmp').mkdir()
        settings = load(ROOT / 'tools/build.py', 'vodinfo_build').load_settings(args.config)
        runner = Runner(settings, work)
        result['inputsAndTools'] = record_tools(settings)
        source_hashes = {name: sha(ROOT / name) for name in RUNNER_SOURCES}
        result['sourceHashes'] = source_hashes
        asm = Path(settings['dex2jarLibraries']) / 'asm-9.5.jar'
        frame = work / 'frame'
        frame.mkdir()
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', frame,
                    HERE / 'jvm/FrameFix.java'], 'frame')
        runner.frame_cp = os.pathsep.join([str(frame), str(asm)])
        ref_side = actual(runner, ref, work / 'reference', 'reference')
        can_side = actual(runner, can, work / 'candidate', 'candidate')
        require(ref_side['completeDexReplay'] and can_side['completeDexReplay']
                and ref_side['fullDexSha256'] == ref_sha
                and can_side['fullDexSha256'] == can_sha,
                'Reference/candidate replay did not consume the exact complete DEX bytes')
        require(Path(ref_side['jar']).resolve() != Path(can_side['jar']).resolve(),
                'Reference and candidate cannot replay the same JAR')
        result['actualCoreOrigins'] = {
            name: {key: (str(value) if isinstance(value, Path) else value)
                   for key, value in side.items() if key != 'allClasses'}
            for name, side in (('reference', ref_side), ('candidate', can_side))}
        result['targetClasses'] = list(SELECTED)
        result['staticGate'] = static_gate(ref_side, can_side, calibration)
        result['profileFields'] = [name for name, _ in PROFILE_FIELDS]
        result['profileFieldCount'] = len(PROFILE_FIELDS)
        json_jar = Path(settings['libraries']['json']).resolve()
        harness_classes = work / 'harness-classes'
        harness_classes.mkdir()
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8',
                    '-cp', json_jar, '-d', harness_classes,
                    HERE / 'core_vodinfo_jvm/VodInfoHarness.java'], 'harness')
        check_no_shadows(harness_classes, json_jar)
        result['noTargetShadows'] = True
        cases = fixtures()
        result['caseCount'] = len(cases)
        result['caseNames'] = [case['name'] for case in cases]
        result['methodCoverage'] = {method: sum(1 for case in cases if case['method'] == method)
                                    for method in METHODS}
        expected = [expected_for(case) for case in cases]
        assertions = sum(count_leaves(item) for item in expected)
        result['assertionCount'] = assertions
        normalized, failures = {}, []
        result['behaviorObservations'] = {}
        for name, side in (('reference', ref_side), ('candidate', can_side)):
            observations, output, origins, origin_report = run_side(
                runner, side, cases, work / ('replay-' + name), name, json_jar, harness_classes)
            side_failures, side_assertions = compare_observations(cases, observations, expected)
            require(side_assertions == assertions, 'Assertion count differs between sides')
            failures.extend(dict(row, side=name) for row in side_failures)
            normalized[name] = observations
            result['behaviorObservations'][name] = dict(
                observations=str(output), observationsSha256=sha(output),
                origins=str(origins), originsSha256=sha(origins), originsReport=origin_report,
                fixturePath=str(output.parent / 'fixtures.json'),
                fixtureSha256=sha(output.parent / 'fixtures.json'),
                targetCodeSource=str(Path(side['jar']).resolve()),
                caseCount=len(observations), normalized=observations)
        differences = [dict(case=left.get('name'), reference=left, candidate=right)
                       for left, right in zip(normalized['reference'], normalized['candidate'])
                       if left != right]
        result['independentExpected'] = dict(
            status='PASS' if not failures else 'FAIL', assertionCount=assertions,
            failures=failures)
        result['differential'] = dict(
            status='PASS' if not differences else 'FAIL', caseCount=len(cases),
            differences=differences)
        result['targetOriginsVerified'] = True
        require(not failures and not differences,
                'VodInfo independent expected/differential checks failed; see report')
        controls, control_assertions = [], 0
        for kind, selected, _, _ in NEGATIVE_CASES:
            chosen = [case for case in cases if case['name'] in selected]
            require({case['name'] for case in chosen} == set(selected),
                    'Negative-control fixtures missing: ' + kind)
            tree = {owner: ref_side['allClasses'][owner] for owner in SELECTED}
            mutated = mutate(tree, kind)
            mutant_side = actual(runner, ref, work / ('mutant-' + kind),
                                 'mutant-' + kind, mutated_tree=mutated)
            observations, output, origins, origin_report = run_side(
                runner, mutant_side, chosen, work / ('replay-' + kind),
                'mutant-' + kind, json_jar, harness_classes)
            errors, count = compare_observations(
                chosen, observations, [expected_for(case) for case in chosen])
            control_assertions += count
            row = dict(
                name=kind, detected=bool(errors), failures=errors, cases=list(selected),
                assertionCount=count, owner=OWNER,
                mutantDexSha256=mutant_side['selectedDexSha256'],
                mutantJarSha256=mutant_side['actualJarSha256'],
                mutantSmaliSha256=mutant_side['origin'][OWNER]['smaliSha256'],
                observations=str(output), observationsSha256=sha(output),
                origins=str(origins), originsSha256=sha(origins),
                originsReport=origin_report, targetOriginsVerified=True,
                sourceCoreSha256=ref_sha, candidateCoreSha256=can_sha,
                candidateDexMutated=False, evidenceType='actual-bytecode behavior')
            controls.append(row)
            require(row['detected'], 'VodInfo mutation escaped: ' + kind)
        result['negativeControls'] = controls
        result['negativeControlSummary'] = dict(
            status='PASS' if len(controls) == len(NEGATIVE_CASES)
            and all(row['detected'] for row in controls) else 'FAIL',
            count=len(controls), names=[row['name'] for row in controls],
            allDetected=all(row['detected'] for row in controls),
            assertionCount=control_assertions)
        require(result['negativeControlSummary']['allDetected'],
                'VodInfo negative control set incomplete')
        require({name: sha(ROOT / name) for name in RUNNER_SOURCES} == source_hashes,
                'VodInfo harness sources changed during replay')
        verify_tools(result['inputsAndTools'])
        require(sha(ref) == ref_sha and sha(can) == can_sha,
                'Core input changed during replay')
        result['status'] = 'PASS'
    except Exception as error:
        result['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        result['commands'] = runner.commands if runner else []
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({key: result.get(key) for key in
                      ('status', 'caseCount', 'assertionCount', 'targetOriginsVerified')},
                     ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError) as error:
        print('CORE_VODINFO_CHECK_FAILED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
