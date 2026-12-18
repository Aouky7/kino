#!/usr/bin/env python3
"""Dual-DEX JVM replay of the SourceViewModel B1b summary/judgement initialiser seam.

Reference: the B1a-verified Core DEX.  Candidate: the B1a+B1b Core DEX.  Both are
disassembled, dex2jar-converted and frame-fixed into separate JARs; SourceViewModel,
its `$1` LRU map and the bean graph execute from each side's own JAR.  Android,
LiveData, OkGo, Spider and Hawk are doubles; Gson/XStream come from the pinned APK.
Expected values are computed independently in Python from the frozen Smali contract.
Negative controls mutate only the disassembled reference tree.  No Android, device,
network or plugin code is executed.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_search_check as search  # noqa: E402
import core_sourcelist_check as base  # noqa: E402

require, sha = search.require, search.sha
OWNER = 'com/github/tvbox/osc/viewmodel/SourceViewModel'
LRU = 'com/github/tvbox/osc/viewmodel/SourceViewModel$1'
HARNESS = HERE / 'core_sourcelist_jvm'
# The B1a-verified candidate; the B1b gate replays forward from it.
REFERENCE_SHA = '15867a768fbd38e704d1dc139eaaef3142b40b573fb5373d66c873f6887f50a6'

B1B_MAIN = {
    'hasActionSort(Lcom/github/tvbox/osc/bean/AbsSortXml;)Z',
    'hasActionVideo(Ljava/util/List;)Z',
    'hasHomeRecVideos(Lcom/github/tvbox/osc/bean/AbsSortXml;)Z',
    'appendVideoSummary(Ljava/lang/StringBuilder;Ljava/util/List;)V',
    'summarizeSort(Lcom/github/tvbox/osc/bean/AbsSortXml;)Ljava/lang/String;',
    'summarizeXml(Lcom/github/tvbox/osc/bean/AbsXml;)Ljava/lang/String;',
    'containsDouban(Ljava/lang/String;)Z',
    'isDoubanSource(Lcom/github/tvbox/osc/bean/SourceBean;)Z',
    'sourceName(Lcom/github/tvbox/osc/bean/SourceBean;)Ljava/lang/String;',
    'isFirstSource(Ljava/lang/String;)Z',
    'shouldBypassSortCache(Ljava/lang/String;Lcom/github/tvbox/osc/bean/SourceBean;)Z',
    'setResolvePushDetails(Z)V',
    'onCleared()V',
    'safe(Ljava/lang/String;)Ljava/lang/String;',
    'trace(Ljava/lang/String;Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;Ljava/lang/String;)V',
    '<init>()V',
    '<clinit>()V',
}
B1B_OWNERS = {
    OWNER: B1B_MAIN,
    LRU: {'<init>(IFZ)V', 'removeEldestEntry(Ljava/util/Map$Entry;)Z'},
}

ORIGIN_CLASSES = (
    'com.github.tvbox.osc.viewmodel.SourceViewModel',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$1',
    'com.github.tvbox.osc.bean.AbsSortXml',
    'com.github.tvbox.osc.bean.MovieSort',
    'com.github.tvbox.osc.bean.MovieSort$SortData',
    'com.github.tvbox.osc.bean.Movie',
    'com.github.tvbox.osc.bean.Movie$Video',
    'com.github.tvbox.osc.bean.AbsXml',
    'com.github.tvbox.osc.bean.SourceBean',
)
LIBRARY_CLASSES = ('com.google.gson.Gson',)

SOURCES = [
    dict(key='first', name='\u9996\u9875\u6e90', type=1, api='https://fixture.invalid/a'),
    dict(key='second', name='\u5907\u7528\u6e90', type=3, api='csp_Second'),
]


def video(video_id=None, name=None, action=None, note=None, state=None, tag=None,
          year_text=None, year=None, style=None):
    row = {}
    if video_id is not None:
        row['id'] = video_id
    if name is not None:
        row['name'] = name
    if action is not None:
        row['action'] = action
    if note is not None:
        row['note'] = note
    if state is not None:
        row['state'] = state
    if tag is not None:
        row['tag'] = tag
    if year_text is not None:
        row['yearText'] = year_text
    if year is not None:
        row['year'] = year
    if style is not None:
        row['style'] = style
    return row


def sort_spec(sort_list=None, sort_list_null=False, list_videos=None, video_list=None,
              source_key=None):
    spec = {}
    if source_key is not None:
        spec['sourceKey'] = source_key
    if sort_list_null:
        spec['sortListNull'] = True
    elif sort_list is not None:
        spec['sortList'] = sort_list
    if list_videos is not None:
        spec['listVideos'] = list_videos
    if video_list is not None:
        spec['videoList'] = video_list
    return spec


def xml_spec(msg=None, movie_videos=None, movie_null_videos=False):
    spec = {}
    if msg is not None:
        spec['msg'] = msg
    if movie_null_videos:
        spec['movieNullVideos'] = True
    elif movie_videos is not None:
        spec['movieVideos'] = movie_videos
    return spec


def case(name, entry, **fields):
    row = dict(name=name, entry=entry)
    row.update(fields)
    return row


def build_cases():
    cases = []

    def add(name, entry, **fields):
        row = {'sources': [dict(item) for item in SOURCES]}
        row.update(fields)
        cases.append(case(name, entry, **row))

    many = [video(video_id='id%d' % index, name='n%d' % index) for index in range(35)]

    # summarizeSort
    add('summarizeSort-null', 'summarizeSort')
    add('summarizeSort-empty', 'summarizeSort', sortXml=sort_spec())
    add('summarizeSort-classes-null', 'summarizeSort', sortXml=sort_spec(sort_list_null=True))
    add('summarizeSort-classes', 'summarizeSort',
        sortXml=sort_spec(sort_list=[{'id': 'c1', 'name': 'C1', 'style': 's1', 'flag': 'f1'},
                                     {'id': 'c2'}]))
    add('summarizeSort-list-videos', 'summarizeSort',
        sortXml=sort_spec(list_videos=[video(video_id='v1', name='V1', note='n', state='s',
                                            tag='t', year_text='2024', year=2024, style='st')]))
    add('summarizeSort-home-overrides-list', 'summarizeSort',
        sortXml=sort_spec(list_videos=[video(video_id='v1')], video_list=[video(video_id='h1')]))
    add('summarizeSort-truncates', 'summarizeSort', sortXml=sort_spec(video_list=many))
    add('summarizeSort-null-entry', 'summarizeSort',
        sortXml=sort_spec(video_list=[None, video(video_id='v9')]))
    add('summarizeSort-empty-videos', 'summarizeSort', sortXml=sort_spec(video_list=[]))

    # summarizeXml
    add('summarizeXml-null', 'summarizeXml')
    add('summarizeXml-no-movie', 'summarizeXml', absXml=xml_spec(msg='ok'))
    add('summarizeXml-null-videos', 'summarizeXml', absXml=xml_spec(movie_null_videos=True))
    add('summarizeXml-videos', 'summarizeXml',
        absXml=xml_spec(msg='m', movie_videos=[video(video_id='v1', name='V1')]))
    add('summarizeXml-truncates', 'summarizeXml', absXml=xml_spec(movie_videos=many))
    add('summarizeXml-empty-movie', 'summarizeXml', absXml=xml_spec(movie_videos=[]))

    # appendVideoSummary
    add('appendVideoSummary-null', 'appendVideoSummary', prefix='pre')
    add('appendVideoSummary-empty', 'appendVideoSummary', prefix='pre', videos=[])
    add('appendVideoSummary-one', 'appendVideoSummary', prefix='',
        videos=[video(video_id='v1', name='V1')])
    add('appendVideoSummary-truncates', 'appendVideoSummary', prefix='x', videos=many)
    add('appendVideoSummary-null-entry-skipped', 'appendVideoSummary', prefix='',
        videos=[None, video(video_id='v2')])

    # helpers
    add('safe-null', 'safe')
    add('safe-empty', 'safe', value='')
    add('safe-text', 'safe', value='abc')
    add('sourceName-null', 'sourceName')
    add('sourceName-bean', 'sourceName', source={'key': 'k', 'name': 'N'})
    add('sourceName-key-null', 'sourceName', source={'keyNull': True, 'name': 'N'})
    add('containsDouban-null', 'containsDouban')
    add('containsDouban-empty', 'containsDouban', value='')
    add('containsDouban-ascii', 'containsDouban', value='DouBan Top')
    add('containsDouban-cn', 'containsDouban', value='\u8c46\u74e3\u7535\u5f71')
    add('containsDouban-plain', 'containsDouban', value='plain')
    add('isDoubanSource-null', 'isDoubanSource')
    add('isDoubanSource-key', 'isDoubanSource', source={'key': 'douban', 'name': 'N'})
    add('isDoubanSource-api', 'isDoubanSource',
        source={'key': 'k', 'name': 'N', 'api': 'https://douban.example/x'})
    add('isDoubanSource-ext', 'isDoubanSource',
        source={'key': 'k', 'name': 'N', 'ext': '\u8c46\u74e3'})
    add('isDoubanSource-none', 'isDoubanSource', source={'key': 'k', 'name': 'N'})
    add('isFirstSource-first', 'isFirstSource', sourceKey='first')
    add('isFirstSource-second', 'isFirstSource', sourceKey='second')
    add('isFirstSource-absent', 'isFirstSource', sourceKey='absent')
    add('isFirstSource-empty-list', 'isFirstSource', sourceKey='first', sources=[])
    add('isFirstSource-null-first', 'isFirstSource', sourceKey='first', firstNullSource=True)
    add('hasActionVideo-null', 'hasActionVideo')
    add('hasActionVideo-empty', 'hasActionVideo', videos=[])
    add('hasActionVideo-null-entry', 'hasActionVideo', videos=[None, video(video_id='v1')])
    add('hasActionVideo-action', 'hasActionVideo',
        videos=[video(video_id='v1', action='a1')])
    add('hasActionVideo-no-action', 'hasActionVideo', videos=[video(video_id='v1')])
    add('hasActionSort-null', 'hasActionSort')
    add('hasActionSort-home-action', 'hasActionSort',
        sortXml=sort_spec(video_list=[video(action='a')]))
    add('hasActionSort-list-action', 'hasActionSort',
        sortXml=sort_spec(list_videos=[video(action='a')]))
    add('hasActionSort-none', 'hasActionSort',
        sortXml=sort_spec(list_videos=[video(video_id='v1')]))
    add('hasHomeRecVideos-null', 'hasHomeRecVideos')
    add('hasHomeRecVideos-empty', 'hasHomeRecVideos', sortXml=sort_spec(video_list=[]))
    add('hasHomeRecVideos-filled', 'hasHomeRecVideos',
        sortXml=sort_spec(video_list=[video(video_id='v1')]))
    add('hasHomeRecVideos-list-only', 'hasHomeRecVideos',
        sortXml=sort_spec(list_videos=[video(video_id='v1')]))
    add('shouldBypass-first-douban', 'shouldBypassSortCache',
        sourceKey='first', source={'key': 'first', 'name': '\u8c46\u74e3'})
    add('shouldBypass-first-plain', 'shouldBypassSortCache',
        sourceKey='first', source={'key': 'first', 'name': 'N'})
    add('shouldBypass-second-douban', 'shouldBypassSortCache',
        sourceKey='second', source={'key': 'second', 'name': '\u8c46\u74e3'})
    add('usesSpider-type3', 'usesSpider', source={'key': 'k', 'type': 3})
    add('usesSpider-nodejs', 'usesSpider', source={'key': 'k', 'type': 1, 'api': '/spider/n'})
    add('usesSpider-http', 'usesSpider',
        source={'key': 'k', 'type': 1, 'api': 'https://fixture.invalid/a'})
    add('usesSpider-null', 'usesSpider')
    add('trace-null-bean', 'trace', step='sort', stage='start', detail='d')
    add('trace-bean', 'trace', step='sort', source={'key': 'k', 'name': 'N'},
        stage='start', detail='d')
    add('trace-key-null', 'trace', step='sort', source={'keyNull': True, 'name': 'N'},
        stage='start', detail='d')
    add('setResolvePushDetails-false', 'setResolvePushDetails', value=False)
    add('setResolvePushDetails-true', 'setResolvePushDetails', value=True)

    # initialisers and the $1 LRU
    add('lifecycle-default', 'lifecycle')
    add('sortCache-lru', 'sortCacheLru', insert=['a', 'b', 'c', 'd', 'e', 'f'])
    add('sortCache-access-order', 'sortCacheLru', insert=['a', 'b', 'c', 'd', 'e'],
        touch=['b'], insertAfterTouch=['f'])
    add('onCleared-super', 'onCleared')

    require(len({item['name'] for item in cases}) == len(cases), 'Duplicate B1b fixture name')
    return cases


# ---- independent expected model of the frozen B1b contract ----


def _safe(value):
    return 'null' if value is None else value


def _append_video_summary(prefix, videos):
    if videos is None:
        return prefix
    limit = min(len(videos), 30)
    parts = [prefix]
    for index in range(limit):
        item = videos[index]
        if item is None:
            continue
        parts.append(' | vod{id=' + _safe(item.get('id'))
                     + ',name=' + _safe(item.get('name'))
                     + ',remarks=' + _safe(item.get('note'))
                     + ',state=' + _safe(item.get('state'))
                     + ',tag=' + _safe(item.get('tag'))
                     + ',yearText=' + _safe(item.get('yearText'))
                     + ',year=' + str(item.get('year', 0))
                     + ',style=' + _safe(item.get('style')) + '}')
    if len(videos) > limit:
        parts.append(' | ...' + str(len(videos) - limit) + ' more')
    return ''.join(parts)


def _sort_summary(spec):
    if spec is None:
        return 'result=null'
    classes = None if spec.get('sortListNull') else spec.get('sortList')
    sort_list = classes
    videos = spec.get('videoList')
    movie = spec.get('listVideos')
    class_count = len(sort_list) if sort_list is not None else 0
    list_count = len(movie) if movie is not None else 0
    home_count = len(videos) if videos is not None else 0
    text = 'classes=%d list=%d home=%d' % (class_count, list_count, home_count)
    for row in sort_list or []:
        text += (' | class{id=' + _safe(row.get('id')) + ',name=' + _safe(row.get('name'))
                 + ',style=' + _safe(row.get('style')) + ',flag=' + _safe(row.get('flag')) + '}')
    pool = videos if videos is not None else movie
    return _append_video_summary(text, pool)


def _xml_summary(spec):
    if spec is None:
        return 'result=null'
    movie = spec.get('movieVideos')
    null_videos = spec.get('movieNullVideos') is True
    count = len(movie) if (movie is not None and not null_videos) else 0
    text = 'videos=%d msg=%s' % (count, _safe(spec.get('msg')))
    return _append_video_summary(text, movie if not null_videos else None)


def _is_douban(value):
    if value is None or value == '':
        return False
    return 'douban' in value.lower() or '\u8c46\u74e3' in value


def expected(case):
    entry = case['entry']
    sources = case.get('sources', [])
    if entry == 'summarizeSort':
        return {'ret': _sort_summary(case.get('sortXml'))}
    if entry == 'summarizeXml':
        return {'ret': _xml_summary(case.get('absXml'))}
    if entry == 'appendVideoSummary':
        return {'ret': _append_video_summary(case.get('prefix', ''), case.get('videos'))}
    if entry == 'safe':
        return {'ret': _safe(case.get('value'))}
    if entry == 'sourceName':
        source = case.get('source')
        if source is None:
            return {'ret': 'null'}
        name = None if source.get('nameNull') else source.get('name')
        return {'ret': _safe(name)}
    if entry == 'containsDouban':
        return {'ret': _is_douban(case.get('value'))}
    if entry == 'isDoubanSource':
        source = case.get('source')
        if source is None:
            return {'ret': False}
        fields = [source.get('key'), source.get('name'), source.get('api'), source.get('ext')]
        return {'ret': any(_is_douban(value) for value in fields)}
    if entry == 'isFirstSource':
        key = case.get('sourceKey')
        ordered = sources
        if ordered:
            first = ordered[0]
            if case.get('firstNullSource') or first is None:
                return {'ret': False}
            if key is not None and first.get('key') == key:
                return {'ret': True}
        return {'ret': False}
    if entry == 'hasActionVideo':
        videos = case.get('videos')
        if videos is None:
            return {'ret': False}
        return {'ret': any(item is not None and item.get('action') is not None for item in videos)}
    if entry == 'hasActionSort':
        spec = case.get('sortXml')
        if spec is None:
            return {'ret': False}
        pools = []
        if spec.get('videoList') is not None:
            pools.append(spec['videoList'])
        if spec.get('listVideos') is not None:
            pools.append(spec['listVideos'])
        return {'ret': any(item is not None and item.get('action') is not None
                           for pool in pools for item in pool)}
    if entry == 'hasHomeRecVideos':
        spec = case.get('sortXml')
        videos = None if spec is None else spec.get('videoList')
        return {'ret': videos is not None and len(videos) > 0}
    if entry == 'shouldBypassSortCache':
        key = case.get('sourceKey')
        source = case.get('source')
        ordered = sources
        first = ordered[0].get('key') if ordered else None
        if case.get('firstNullSource'):
            first = None
        is_first = first is not None and key == first
        fields = [] if source is None else [source.get('key'), source.get('name'),
                                            source.get('api'), source.get('ext')]
        return {'ret': is_first and any(_is_douban(value) for value in fields)}
    if entry == 'usesSpider':
        source = case.get('source')
        if source is None:
            return {'ret': False}
        api = source.get('api') or ''
        return {'ret': source.get('type') == 3 or (api.startswith('/spider/') and '://' not in api)}
    if entry == 'trace':
        source = case.get('source')
        # A null bean passes a null key (StringBuilder -> "null"); a present bean's
        # getKey()/getName() return safeString(...) == "" for a null field.
        if source is None:
            key, name = 'null', 'null'
        else:
            key = '' if source.get('keyNull') else (source.get('key') or '')
            name = source.get('name') or ''
        detail = (case.get('step', '') + '|' + key + '|' + name
                  + '|' + case.get('stage', '') + '|' + case.get('detail', ''))
        return {'ret': None, 'events': ['log.trace:' + detail]}
    if entry == 'setResolvePushDetails':
        return {'ret': bool(case.get('value'))}
    if entry == 'lifecycle':
        return {'ret': {
            'liveData': ['MutableLiveData'] * 8, 'distinctLiveData': 8,
            'gsonNull': False, 'mainHandlerNull': False, 'playRequestSeq': '0',
            'resolvePushDetails': 'true', 'listTasksEmpty': True, 'sortTasksEmpty': True,
            'sortCacheClass': 'com.github.tvbox.osc.viewmodel.SourceViewModel$1', 'sortCacheEmpty': True,
            'extendCacheClass': 'java.util.concurrent.ConcurrentHashMap', 'extendCacheEmpty': True,
            'spThreadPoolNull': False, 'httpPrepareThreadPoolNull': False}}
    if entry == 'sortCacheLru':
        result = _lru(case.get('insert'), case.get('touch'), case.get('insertAfterTouch'))
        return {'ret': result}
    if entry == 'onCleared':
        return {'ret': {'superCalls': 1}}
    raise ValueError('unknown entry ' + entry)


def _lru(insert, touch, insert_after_touch):
    order = list(insert or [])
    while len(order) > 5:
        order.pop(0)
    result = {'keysAfterInsert': list(order)}
    if touch is not None:
        for key in touch:
            if key in order:
                order.remove(key)
                order.append(key)
        result['keysAfterTouch'] = list(order)
        for key in insert_after_touch or []:
            if key in order:
                order.remove(key)
            order.append(key)
            while len(order) > 5:
                order.pop(0)
        result['keysAfterInsert2'] = list(order)
    return result


ENTRY_KEYS = ('ret', 'events')


def normalise(observation):
    return {'name': observation.get('name'), 'ret': observation.get('ret'),
            'events': list(observation.get('events') or [])}


def expected_view(case):
    row = expected(case)
    return {'name': case['name'], 'ret': row.get('ret'), 'events': row.get('events', [])}


def compare(cases, reference, candidate):
    require(isinstance(reference, list) and isinstance(candidate, list),
            'JVM results must be case lists')
    require(len(reference) == len(cases) and len(candidate) == len(cases),
            'JVM result count differs from case count')
    failures, assertions = [], 0
    for index, case in enumerate(cases):
        for side, rows in (('reference', reference), ('candidate', candidate)):
            require(isinstance(rows[index], dict) and rows[index].get('name') == case['name'],
                    side + ' case order differs at index ' + str(index))
        exp = expected_view(case)
        ref_view, cand_view = normalise(reference[index]), normalise(candidate[index])
        for key in ENTRY_KEYS:
            assertions += 1
            if ref_view.get(key) != exp.get(key):
                failures.append(dict(case=case['name'], kind='reference-expectation',
                                     field=key, expected=exp.get(key), actual=ref_view.get(key)))
        assertions += 1
        if ref_view != cand_view:
            failures.append(dict(case=case['name'], kind='differential',
                                 reference=ref_view, candidate=cand_view))
    return failures, assertions


def case_rows(cases, reference, candidate):
    return [dict(name=case['name'], expected=expected_view(case),
                 observed=normalise(reference[index]),
                 candidateObserved=normalise(candidate[index]))
            for index, case in enumerate(cases)]


MUTANTS = {
    'safe-null-text': (
        OWNER,
        '.method public static safe(Ljava/lang/String;)Ljava/lang/String;\n'
        '    .registers 1\n\n    if-nez p0, :cond_4\n\n    .line 127\n'
        '    const-string p0, "null"',
        '.method public static safe(Ljava/lang/String;)Ljava/lang/String;\n'
        '    .registers 1\n\n    if-nez p0, :cond_4\n\n    .line 127\n'
        '    const-string p0, ""',
    ),
    'append-summary-limit': (
        OWNER, '    const/16 v1, 0x1e', '    const/16 v1, 0x1f'),
    'home-rec-empty-inverted': (
        OWNER,
        '    invoke-interface {p0}, Ljava/util/List;->isEmpty()Z\n\n    move-result p0\n\n'
        '    if-nez p0, :cond_e',
        '    invoke-interface {p0}, Ljava/util/List;->isEmpty()Z\n\n    move-result p0\n\n'
        '    if-eqz p0, :cond_e',
    ),
    'douban-cn-text': (
        OWNER, '    const-string v0, "\\u8c46\\u74e3"', '    const-string v0, "\\u8c46\\u74e4"'),
    'first-source-index': (
        OWNER,
        '    const/4 v2, 0x0\n\n    if-nez v1, :cond_27\n\n'
        '    invoke-interface {v0, v2}, Ljava/util/List;->get(I)Ljava/lang/Object;',
        '    const/4 v2, 0x0\n\n    if-nez v1, :cond_27\n\n    const/4 v2, 0x1\n\n'
        '    invoke-interface {v0, v2}, Ljava/util/List;->get(I)Ljava/lang/Object;',
    ),
    'bypass-cache-first-branch': (
        OWNER,
        '    if-eqz p0, :cond_e\n\n'
        '    invoke-static {p1}, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;->isDoubanSource',
        '    if-nez p0, :cond_e\n\n'
        '    invoke-static {p1}, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;->isDoubanSource',
    ),
    'summarize-sort-home-label': (
        OWNER, '    const-string v1, " home="', '    const-string v1, " home2="'),
    'summarize-xml-videos-label': (
        OWNER, '    const-string v2, "videos="', '    const-string v2, "videos2="'),
    'clinit-lru-access-order': (
        OWNER,
        '    const/4 v2, 0x1\n\n    const/4 v3, 0x5\n\n    invoke-direct {v0, v3, v1, v2}',
        '    const/4 v2, 0x0\n\n    const/4 v3, 0x5\n\n    invoke-direct {v0, v3, v1, v2}',
    ),
    'lru-capacity': (LRU, '    const/4 p1, 0x5', '    const/4 p1, 0x4'),
    'on-cleared-skips-super': (
        OWNER,
        '    .line 2261\n    invoke-super {p0}, Landroidx/lifecycle/ViewModel;->onCleared()V',
        '    .line 2261',
    ),
}

SOURCE_FILES = (
    'host/tests/core_summary_check.py',
    'host/tests/core_sourcelist_check.py',
    'host/tests/core_search_check.py',
    'host/tests/core_sourcebean_check.py',
    'host/tests/compatibility_check.py',
    'host/tests/jvm/FrameFix.java',
    'tools/test_core_summary_check.py',
)


def source_hashes():
    paths = [ROOT / name for name in SOURCE_FILES]
    paths.extend(sorted(p for p in HARNESS.rglob('*.java')))
    result = {}
    for path in paths:
        require(path.is_file(), 'Missing source for hashing: ' + str(path))
        result[path.relative_to(ROOT).as_posix()] = sha(path)
    return dict(sorted(result.items()))


def validate_origins(report, expected_source, expected_library):
    require(isinstance(report, dict) and report.get('targetOriginsVerified') is True,
            'SummaryHarness did not verify target origins')
    require(report.get('libraryOriginVerified') is True,
            'SummaryHarness did not verify library origins')
    require(Path(report.get('expectedSourceJar', '')).resolve() == expected_source.resolve(),
            'Harness expected source JAR differs')
    require(Path(report.get('expectedLibraryJar', '')).resolve() == expected_library.resolve(),
            'Harness expected library JAR differs')
    origins = report.get('origins')
    names = set(ORIGIN_CLASSES) | set(LIBRARY_CLASSES)
    require(isinstance(origins, dict) and set(origins) == names,
            'Harness origin class set differs')
    for name in ORIGIN_CLASSES:
        require(Path(origins[name]).resolve() == expected_source.resolve(),
                'Target origin differs for ' + name)
    for name in LIBRARY_CLASSES:
        require(Path(origins[name]).resolve() == expected_library.resolve(),
                'Library origin differs for ' + name)
    return True


def compile_harness(runner, work, classpath, json_jar):
    classes = work / 'harness-classes'
    if classes.exists():
        import shutil
        shutil.rmtree(classes)
    classes.mkdir(parents=True)
    sources = sorted(str(path) for path in HARNESS.rglob('*.java'))
    require(sources, 'No harness sources found')
    runner.javac(['-cp', os.pathsep.join((classpath, str(json_jar))),
                  '-d', str(classes)] + sources, 'javac-harness')
    for name in ORIGIN_CLASSES:
        require(not (classes / (name.replace('.', '/') + '.class')).exists(),
                'Target class shadowed in harness: ' + name)
    return classes


def run_harness(runner, classes, source_jar, libraries_jar, cases, out, label,
                json_jar, expected_source, expected_library):
    out.mkdir(parents=True, exist_ok=False)
    fixture, result, origins = out / 'fixtures.json', out / 'observations.json', out / 'origins.json'
    fixture.write_text(json.dumps(cases, ensure_ascii=False, separators=(',', ':')) + '\n')
    classpath = os.pathsep.join([str(classes), str(source_jar), str(libraries_jar), str(json_jar)])
    runner.run([runner.tools['java'], '-ea', '-Xmx512m', '-cp', classpath, 'SummaryHarness',
                str(fixture), str(result), str(expected_source), str(expected_library), str(origins)],
               label)
    require(result.is_file() and origins.is_file(), 'SummaryHarness output missing: ' + label)
    observations = json.loads(result.read_text(encoding='utf-8'))
    require(isinstance(observations, list), 'SummaryHarness result is not a case list')
    validate_origins(json.loads(origins.read_text(encoding='utf-8')),
                     expected_source, expected_library)
    return observations, fixture, origins


def build_mutant(runner, reference_tree, kind, directory):
    owner, old, new = MUTANTS[kind]
    require(owner in reference_tree, 'Mutation owner missing: ' + owner)
    text = reference_tree[owner]
    require(text.count(old) == 1, 'Mutation anchor is not unique: ' + kind)
    tree = dict(reference_tree)
    tree[owner] = text.replace(old, new, 1)
    directory.mkdir(parents=True, exist_ok=False)
    smali_dir = directory / 'smali'
    for name, body in tree.items():
        path = smali_dir / (name + '.smali')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding='utf-8')
    dex = directory / 'mutant.dex'
    runner.run([runner.tools['smali'], 'assemble', str(smali_dir), '-o', str(dex), '-j', '1'],
               'mutant-smali-' + kind)
    converted = directory / 'converted.jar'
    runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', str(converted),
                str(dex)], 'mutant-dex2jar-' + kind)
    require(not list(directory.glob('*error*.zip')), 'dex2jar error archive: ' + kind)
    return dex, runner.run_frame(converted, directory / 'actual.jar')


def load_settings(config=None):
    spec = importlib.util.spec_from_file_location('summary_build', ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    return build.load_settings(config)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-core', required=True, type=Path)
    parser.add_argument('--candidate-core', type=Path)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--negatives', action='store_true')
    parser.add_argument('--expected-reference-sha256')
    args = parser.parse_args(argv)
    reference_dex = args.reference_core.resolve()
    candidate_dex = (args.candidate_core or args.reference_core).resolve()
    work, report_path = args.work.resolve(), args.report.resolve()
    base.validate_locations(reference_dex, candidate_dex, work, report_path)
    report = base.initial_report()
    report['sourceHashes'] = source_hashes()
    report['boundaries'] = [
        'Each side is fully disassembled, reassembled, dex2jar-converted and frame-fixed from its own Core DEX.',
        'SourceViewModel, its $1 LRU map and the bean graph report that side JAR as CodeSource; issued Gson reports the APK library JAR.',
        'Android/LiveData/OkGo/Spider/Hawk types are doubles from host/tests/core_sourcelist_jvm; JDK java.* classes are standard.',
        'Expected values are computed independently in Python from the frozen Smali contract.',
        'Negative controls mutate only the disassembled reference tree; neither input DEX is modified.',
        'No Android ART, device, network, plugin provider or real app UI is executed.',
    ]
    runner = None
    try:
        settings = load_settings(args.config)
        apk = Path(settings['inputs']['host']).resolve()
        require(apk.is_file(), 'Dependency APK missing: ' + str(apk))
        reference_sha, candidate_sha, apk_sha = sha(reference_dex), sha(candidate_dex), sha(apk)
        report.update(referenceDexSha256=reference_sha, candidateDexSha256=candidate_sha,
                      dependencyApkSha256=apk_sha)
        require(reference_sha == (args.expected_reference_sha256 or REFERENCE_SHA),
                'Reference core DEX is not the B1a-verified baseline')
        work.mkdir(parents=True)
        (work / 'logs').mkdir()
        (work / 'tmp').mkdir()
        runner = search.Runner(settings, work)
        frame_classes = work / 'frame-classes'
        frame_classes.mkdir()
        asm = Path(settings['dex2jarLibraries']).resolve() / 'asm-9.5.jar'
        runner.javac(['-cp', str(asm), '-d', str(frame_classes),
                      str(HERE / 'jvm/FrameFix.java')], 'javac-frame-fix')
        runner.frame_cp = os.pathsep.join(map(str, (frame_classes, asm)))
        reference_core = search.convert_dex(runner, reference_dex, work / 'reference-core', 'reference')
        candidate_core = search.convert_dex(runner, candidate_dex, work / 'candidate-core', 'candidate')
        report['batchBinding'] = base.structural_binding(
            reference_core['tree'], candidate_core['tree'], B1B_OWNERS)
        provided = set(reference_core['tree']) | set(candidate_core['tree'])
        libraries = search.extract_libraries(runner, apk, work / 'libraries', provided)
        reference_jar = work / 'reference-core' / 'actual.jar'
        candidate_jar = work / 'candidate-core' / 'actual.jar'
        library_jar = Path(libraries['jar'])
        for label, core, expected_jar in (('reference', reference_core, reference_jar),
                                          ('candidate', candidate_core, candidate_jar)):
            require(Path(core['jar']).resolve() == expected_jar.resolve(),
                    label + ' replay uses a different JAR than its converted DEX')
        json_jar = Path(settings['libraries']['json']).resolve()
        classes = compile_harness(runner, work,
                                  os.pathsep.join((str(library_jar), str(reference_jar))), json_jar)
        cases = build_cases()
        reference, fixture, _ = run_harness(
            runner, classes, reference_jar, library_jar, cases, work / 'reference',
            'replay-reference', json_jar, reference_jar, library_jar)
        candidate, _, _ = run_harness(
            runner, classes, candidate_jar, library_jar, cases, work / 'candidate',
            'replay-candidate', json_jar, candidate_jar, library_jar)
        failures, assertions = compare(cases, reference, candidate)
        report.update(caseCount=len(cases), assertionCount=assertions, fixtureSha256=sha(fixture),
                      failures=failures,
                      replays={
                          'reference': dict(dexSha256=reference_sha, jarSha256=sha(reference_jar),
                                            targetOriginsVerified=True),
                          'candidate': dict(dexSha256=candidate_sha, jarSha256=sha(candidate_jar),
                                            targetOriginsVerified=True)},
                      cases=case_rows(cases, reference, candidate))
        if args.negatives:
            controls = []
            for kind in MUTANTS:
                directory = work / ('mutant-' + kind)
                _, mutant_jar = build_mutant(runner, reference_core['tree'], kind, directory)
                observed, _, _ = run_harness(
                    runner, classes, mutant_jar, library_jar, cases, directory / 'run',
                    'replay-mutant-' + kind, json_jar, mutant_jar, library_jar)
                diverged = [cases[index]['name'] for index in range(len(cases))
                            if normalise(observed[index]) != normalise(reference[index])]
                require(diverged, 'Negative control survived: ' + kind)
                controls.append(dict(name=kind, detected=True, divergedCount=len(diverged),
                                     divergedCases=diverged[:6]))
            report['negativeControls'] = controls
        report['status'] = 'FAIL' if failures else 'PASS'
        require(not failures, 'B1b replay regression: ' + str(len(failures)) + ' failed comparisons')
    except Exception as error:
        report['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        report['commands'] = runner.commands if runner is not None else []
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'caseCount': report.get('caseCount'),
                      'assertionCount': report.get('assertionCount'),
                      'negativeControls': len(report.get('negativeControls', [])),
                      'report': str(report_path)}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
