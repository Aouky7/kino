#!/usr/bin/env python3
"""Dual-DEX JVM replay of the SourceViewModel B1a list/sort/home-rec chain.

The frozen phase-2 reference Core DEX and the B1a candidate Core DEX are each
fully disassembled, converted with dex2jar and frame-fixed into separate JARs.
SourceViewModel, its B1a inner classes and the sort/movie beans execute from
each side's own JAR; Android/LiveData/OkGo/Spider/Hawk are doubles and the
issued Gson/XStream libraries come from the pinned host APK.  Expected values
are computed independently in Python from the frozen Smali contract, never by
executing the reference DEX.  Optional negative controls mutate only the
disassembled reference tree.  No Android, device, network or plugin code runs.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_search_check as search  # noqa: E402
import core_sourcebean_check as sourcebean  # noqa: E402

require, sha = search.require, search.sha
OWNER = 'com/github/tvbox/osc/viewmodel/SourceViewModel'
VM = 'com/github/tvbox/osc/viewmodel/SourceViewModel$'
HARNESS = HERE / 'core_sourcelist_jvm'
REFERENCE_SHA = 'db15885ad8c10b52a39fae1cef886d38a01642df5b515eb4298cba48a9d0dac4'

B1A_METHODS = {
    'getSort(Ljava/lang/String;)V',
    'sortJson(Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/AbsSortXml;',
    'sortXml(Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/AbsSortXml;',
    'postSortResult(Ljava/lang/String;Lcom/github/tvbox/osc/bean/AbsSortXml;)V',
    'getList(Lcom/github/tvbox/osc/bean/MovieSort$SortData;I)V',
    'getList(Ljava/lang/String;Ljava/lang/String;)V',
    'getList(Ljava/lang/String;Ljava/lang/String;ILjava/util/Map;)V',
    'getHomeRecList(Lcom/github/tvbox/osc/bean/SourceBean;Ljava/util/ArrayList;'
    'Lcom/github/tvbox/osc/viewmodel/SourceViewModel$HomeRecCallback;)V',
    'getSortFilter(Lcom/google/gson/JsonObject;)Lcom/github/tvbox/osc/bean/MovieSort$SortFilter;',
    'cacheSort(Ljava/lang/String;Lcom/github/tvbox/osc/bean/AbsSortXml;)V',
    'attachSortSource(Ljava/lang/String;Lcom/github/tvbox/osc/bean/AbsSortXml;)Lcom/github/tvbox/osc/bean/AbsSortXml;',
    'clearSortCache(Ljava/lang/String;)V',
    'clearRuntimeCache()V',
    'cancelList(Ljava/lang/String;)V',
    'cancelSort(Ljava/lang/String;)V',
    'cancelHomeRequests(Ljava/lang/String;)V',
}
OKGO_CALLBACK = {
    'convertResponse(Lokhttp3/Response;)Ljava/lang/String;',
    'onError(Lcom/lzy/okgo/model/Response;)V',
    'onSuccess(Lcom/lzy/okgo/model/Response;)V',
}
B1A_INNER = {
    VM + '2.smali': {'run()V'},
    VM + '2$1.smali': {'call()Ljava/lang/String;'},
    VM + '2$2.smali': {'done(Ljava/util/List;)V'},
    VM + '3.smali': OKGO_CALLBACK,
    VM + '3$1.smali': {'done(Ljava/util/List;)V'},
    VM + '4.smali': OKGO_CALLBACK,
    VM + '5.smali': {'onFailure(Lokhttp3/Call;Ljava/io/IOException;)V',
                     'onResponse(Lokhttp3/Call;Lokhttp3/Response;)V'},
    VM + '6.smali': {'run()V'},
    VM + '6$1.smali': {'call()Ljava/lang/String;'},
    VM + '7.smali': OKGO_CALLBACK,
    VM + '8.smali': OKGO_CALLBACK,
    VM + '9.smali': {'run()V'},
    VM + '9$1.smali': {'call()Ljava/lang/String;'},
    VM + '10.smali': OKGO_CALLBACK,
    VM + '11.smali': OKGO_CALLBACK,
    VM + '12.smali': {'run()V'},
    VM + '12$1.smali': {'call()Ljava/lang/String;'},
    VM + '13.smali': OKGO_CALLBACK,
}
B1A_OWNERS = {OWNER: B1A_METHODS,
              **{key[:-6]: value for key, value in B1A_INNER.items()}}

SOURCES = [
    dict(key='other', name='\u5176\u4ed6', type=9, api='https://fixture.invalid/other'),
    dict(key='src-json', name='JSON\u6e90', type=1, api='https://fixture.invalid/json', ext='1'),
    dict(key='src-xml', name='XML\u6e90', type=0, api='https://fixture.invalid/xml'),
    dict(key='src-spider', name='Spider\u6e90', type=3, api='csp_SrcSpider'),
    dict(key='src-detail', name='Detail\u6e90', type=4, api='https://fixture.invalid/detail', ext='1'),
    dict(key='src-detail-empty', name='Detail\u7a7a ext', type=4, api='https://fixture.invalid/detail2', ext=''),
    dict(key='src-nodejs', name='NodeJs\u6e90', type=1, api='/spider/nodejs'),
    dict(key='src-unknown', name='\u672a\u77e5\u6e90', type=9, api='https://fixture.invalid/unknown'),
    dict(key='src-search', name='\u5f71\u89c6\u641c', type=1, api='https://fixture.invalid/search'),
    dict(key='src-douban', name='\u8c46\u74e3\u6e90', type=1, api='https://fixture.invalid/douban'),
]

HOME_JSON = ('{"class":[{"type_id":"cid1","type_name":"\u5206\u7c7b\u4e00"}],'
             '"list":[{"vod_id":"1","vod_name":"\u7247\u4e00"},'
             '{"vod_id":"2","vod_name":"\u7247\u4e8c"}]}')
CLASS_ONLY_JSON = '{"class":[{"type_id":"cid1","type_name":"\u5206\u7c7b\u4e00"}]}'
XML_SORT = ('<com.github.tvbox.osc.bean.AbsSortXml><class>'
            '<ty id="cid1"><name>\u5206\u7c7b\u4e00</name><flag>f1</flag><style>s1</style></ty>'
            '</class><list><video><id>v1</id><name>\u7247\u4e00</name></video>'
            '<video><id>v2</id><name>\u7247\u4e8c</name></video></list>'
            '</com.github.tvbox.osc.bean.AbsSortXml>')
XML_XML = ('<com.github.tvbox.osc.bean.AbsXml><list>'
           '<video><id>1</id><name>\u7247\u4e00</name></video>'
           '<video><id>2</id><name>\u7247\u4e8c</name></video></list>'
           '</com.github.tvbox.osc.bean.AbsXml>')
FILTER_JSON = ('{"class":[{"type_id":"cid1","type_name":"\u5206\u7c7b\u4e00","type_flag":"f1"},'
               '{"type_id":"cid2","type_name":"\u5206\u7c7b\u4e8c"}],'
               '"filters":{"cid1":{"key":"area","name":"\u5730\u533a",'
               '"value":[{"n":"\u5730\u533a","v":"\u5927\u9646"},{"n":"\u5e74\u4efd","v":"2024"}]},'
               '"cid2":[{"key":"kind","name":"\u7c7b\u578b","value":[{"n":"\u5267","v":"tv"}]}]},'
               '"list":[{"vod_id":"1","vod_name":"\u7247\u4e00"}]}')


def src(source_key):
    return next(item for item in SOURCES if item['key'] == source_key)


def case(name, entry, **fields):
    row = dict(name=name, entry=entry, sources=[dict(item) for item in SOURCES])
    row.update(fields)
    return row


def build_cases():
    cases = []

    def add(name, entry, **fields):
        cases.append(case(name, entry, **fields))

    # getSort: input guards, cache, JSON/XML/spider/type-4/NodeJS branches.
    add('getSort-null-key', 'getSort')
    add('getSort-empty-key', 'getSort', sourceKey='')
    add('getSort-missing-source', 'getSort', sourceKey='absent')
    add('getSort-search-name', 'getSort', sourceKey='src-search')
    add('getSort-cache-hit', 'getSort', sourceKey='src-json',
        seedSortCache={'src-json': sort_spec(sort_list=[sort_item('c0', 'C0')],
                                             video_list=[video('h1', 'H1')])})
    add('getSort-cache-hit-home-rec-0', 'getSort', sourceKey='src-json', hawk={'home_rec': 0},
        seedSortCache={'src-json': sort_spec(sort_list=[sort_item('c0', 'C0')])})
    add('getSort-cache-miss-empty-home-rec-1', 'getSort', sourceKey='src-json',
        httpBody=HOME_JSON, wait='sortResult',
        seedSortCache={'src-json': sort_spec(sort_list=[sort_item('c0', 'C0')])})
    add('getSort-json-home-rec', 'getSort', sourceKey='src-json', httpBody=HOME_JSON,
        wait='sortResult')
    add('getSort-json-home-rec-0', 'getSort', sourceKey='src-json', httpBody=HOME_JSON,
        hawk={'home_rec': 0})
    add('getSort-json-http-error', 'getSort', sourceKey='src-json', httpBody=HOME_JSON,
        httpCode=500, httpThrows=True)
    add('getSort-json-null-body', 'getSort', sourceKey='src-json')
    add('getSort-spider-success', 'getSort', sourceKey='src-spider',
        spiderHomeContent=HOME_JSON, wait='sortResult')
    add('getSort-spider-null-body', 'getSort', sourceKey='src-spider', wait='sortResult')
    add('getSort-spider-throws', 'getSort', sourceKey='src-spider',
        spiderHomeContentThrows=True, wait='sortResult')
    add('getSort-spider-home-rec-null', 'getSort', sourceKey='src-spider',
        spiderHomeContent=CLASS_ONLY_JSON, wait='sortResult')
    add('getSort-spider-home-rec-videos', 'getSort', sourceKey='src-spider',
        spiderHomeContent=CLASS_ONLY_JSON, spiderHomeVideo=HOME_JSON, wait='sortResult')
    add('getSort-xml-home-rec-0', 'getSort', sourceKey='src-xml', httpBody=XML_SORT,
        hawk={'home_rec': 0})
    add('getSort-detail-short-ext', 'getSort', sourceKey='src-detail', httpBody=HOME_JSON,
        wait='sortResult')
    add('getSort-detail-empty-ext-home-rec-0', 'getSort', sourceKey='src-detail-empty',
        httpBody=HOME_JSON, hawk={'home_rec': 0})
    add('getSort-nodejs-spider', 'getSort', sourceKey='src-nodejs',
        spiderHomeContent=HOME_JSON, wait='sortResult')

    # getSortFilter
    add('getSortFilter-full', 'getSortFilter',
        filterJson='{"key":"area","name":"\u5730\u533a","value":['
                   '{"n":"\u5168\u90e8","v":""},{"n":"\u5927\u9646","v":"1"}]}')
    add('getSortFilter-missing-nv', 'getSortFilter',
        filterJson='{"key":"k","name":"N","value":[{"n":"A"},{"v":"2"},{}]}')

    # sortJson direct
    add('sortJson-filters', 'sortJson', body=FILTER_JSON)
    add('sortJson-empty-body', 'sortJson', body='')
    add('sortJson-null-body', 'sortJson')
    add('sortJson-broken', 'sortJson', body='not-json')
    add('sortJson-filters-malformed', 'sortJson',
        body='{"class":[{"type_id":"cid1","type_name":"\u5206\u7c7b\u4e00"}],"filters":"oops"}')
    add('sortJson-empty-list', 'sortJson',
        body='{"class":[{"type_id":"cid1","type_name":"\u5206\u7c7b\u4e00"}],"list":[]}')

    # sortXml direct
    add('sortXml-success', 'sortXml', body=XML_SORT)
    add('sortXml-broken', 'sortXml', body='<broken')
    add('sortXml-empty', 'sortXml', body='')
    add('sortXml-no-list', 'sortXml',
        body='<com.github.tvbox.osc.bean.AbsSortXml><class>'
             '<ty id="cid1"><name>\u5206\u7c7b\u4e00</name></ty></class>'
             '</com.github.tvbox.osc.bean.AbsSortXml>')

    # postSortResult / attachSortSource
    add('postSortResult-null', 'postSortResult', sourceKey='src-json')
    add('postSortResult-nonnull', 'postSortResult', sourceKey='src-json',
        sortXml=sort_spec(source_key='old', sort_list=[sort_item('c1', 'C1')]))
    add('attachSortSource-null', 'attachSortSource', sourceKey='src-json')
    add('attachSortSource-nonnull', 'attachSortSource', sourceKey='src-json',
        sortXml=sort_spec(source_key='old', sort_list=[sort_item('c1', 'C1')]))

    # cacheSort
    add('cacheSort-normal', 'cacheSort', sourceKey='src-json',
        sortXml=sort_spec(video_list=[video('h1', 'H1')]))
    add('cacheSort-null', 'cacheSort', sourceKey='src-json')
    add('cacheSort-request-failed', 'cacheSort', sourceKey='src-json',
        sortXml=sort_spec(request_failed=True, video_list=[video('h1', 'H1')]))
    add('cacheSort-recommend-failed', 'cacheSort', sourceKey='src-json',
        sortXml=sort_spec(recommend_failed=True, video_list=[video('h1', 'H1')]))
    add('cacheSort-home-rec-no-videos', 'cacheSort', sourceKey='src-json',
        sortXml=sort_spec(sort_list=[sort_item('c1', 'C1')]))
    add('cacheSort-home-rec-0-no-videos', 'cacheSort', sourceKey='src-json', hawk={'home_rec': 0},
        sortXml=sort_spec(sort_list=[sort_item('c1', 'C1')]))
    douban_sources = [dict(item) for item in SOURCES if item['key'] == 'src-douban'] + \
        [dict(item) for item in SOURCES if item['key'] != 'src-douban']
    add('cacheSort-bypass-douban-first', 'cacheSort', sourceKey='src-douban',
        sources=douban_sources, sortXml=sort_spec(video_list=[video('h1', 'H1')]))
    add('cacheSort-has-action', 'cacheSort', sourceKey='src-json', hawk={'home_rec': 0},
        sortXml=sort_spec(list_videos=[video('a1', 'A1', action='act1')]))

    # cache clearing
    add('clearSortCache-existing', 'clearSortCache', sourceKey='a',
        seedSortCache={'a': sort_spec(sort_list=[sort_item('c1', 'C1')]),
                       'b': sort_spec(sort_list=[sort_item('c2', 'C2')])})
    add('clearSortCache-absent', 'clearSortCache', sourceKey='zzz',
        seedSortCache={'a': sort_spec(sort_list=[sort_item('c1', 'C1')])})
    add('clearRuntimeCache', 'clearRuntimeCache',
        seedSortCache={'a': sort_spec(sort_list=[sort_item('c1', 'C1')])},
        seedExtendCache={'e1': 'v1', 'e2': 'v2'})

    # cancellation
    add('cancelSort-key', 'cancelSort', sourceKey='k1', preloadSortTasks=['k1', 'k2'])
    add('cancelSort-empty', 'cancelSort', sourceKey='', preloadSortTasks=['k1'])
    add('cancelList-key', 'cancelList', sourceKey='k1', preloadListTasks=['k1'])
    add('cancelHomeRequests-key', 'cancelHomeRequests', sourceKey='k1',
        preloadSortTasks=['k1'], preloadListTasks=['k1'])

    # getList(SortData, page)
    add('getListSort-null-sortdata', 'getListSort', homeSourceKey='src-json')
    add('getListSort-spider-success', 'getListSort', homeSourceKey='src-spider',
        sortData=dict(id='cid1', filterSelect={'k': 'v'}), spiderCategory=HOME_JSON, wait='listResult')
    add('getListSort-spider-throws', 'getListSort', homeSourceKey='src-spider',
        sortData=dict(id='cid1'), spiderCategoryThrows=True, wait='listResult')
    add('getListSort-json-success', 'getListSort', homeSourceKey='src-json',
        sortData=dict(id='cid1'), httpBody=HOME_JSON, wait='listResult')
    add('getListSort-json-filters', 'getListSort', homeSourceKey='src-json',
        sortData=dict(id='cid1', filterSelect={'b': '2', 'a': '1'}), httpBody=HOME_JSON,
        wait='listResult')
    add('getListSort-xml-success', 'getListSort', homeSourceKey='src-xml',
        sortData=dict(id='cid1'), httpBody=XML_XML, wait='listResult')
    add('getListSort-detail-success', 'getListSort', homeSourceKey='src-detail',
        sortData=dict(id='cid1', filterSelect={'a': '1'}), httpBody=HOME_JSON, wait='listResult')
    add('getListSort-detail-empty-filters', 'getListSort', homeSourceKey='src-detail-empty',
        sortData=dict(id='cid1'), httpBody=HOME_JSON, wait='listResult')
    add('getListSort-unknown-type', 'getListSort', homeSourceKey='src-unknown',
        sortData=dict(id='cid1'), wait='listResult')

    # getList(String, String, int, Map) and the 2-arg delegate
    add('getListStrPage-missing-source', 'getListStrPage', sourceKey='absent', sortId='cid1')
    add('getListStrPage-empty-sortid', 'getListStrPage', sourceKey='src-json', sortId='')
    add('getListStr-delegates-page-1', 'getListStr', sourceKey='src-json', sortId='cid1',
        httpBody=HOME_JSON, wait='listResult')
    add('getListStrPage-page-clamp', 'getListStrPage', sourceKey='src-json', sortId='cid1',
        page=0, filters={'a': '1'}, httpBody=HOME_JSON, wait='listResult')
    add('getListStrPage-type1-empty-filters', 'getListStrPage', sourceKey='src-json', sortId='cid1',
        page=3, httpBody=HOME_JSON, wait='listResult')
    add('getListStrPage-type4-filters', 'getListStrPage', sourceKey='src-detail', sortId='cid1',
        page=2, filters={'b': '2', 'a': '1'}, httpBody=HOME_JSON, wait='listResult')
    add('getListStrPage-type4-empty-filters', 'getListStrPage', sourceKey='src-detail-empty',
        sortId='cid1', httpBody=HOME_JSON, wait='listResult')
    add('getListStrPage-type0-xml', 'getListStrPage', sourceKey='src-xml', sortId='cid1',
        httpBody=XML_XML, wait='listResult')
    add('getListStrPage-spider-success', 'getListStrPage', sourceKey='src-spider', sortId='cid1',
        spiderCategory=HOME_JSON, wait='listResult')
    add('getListStrPage-spider-null', 'getListStrPage', sourceKey='src-spider', sortId='cid1',
        wait='listResult')
    add('getListStrPage-unknown-type', 'getListStrPage', sourceKey='src-unknown', sortId='cid1')

    # getHomeRecList
    add('getHomeRecList-json', 'getHomeRecList', sourceKey='src-json', ids=['v1', 'v2'],
        httpBody=HOME_JSON, wait='callback')
    add('getHomeRecList-xml', 'getHomeRecList', sourceKey='src-xml', ids=['v1'],
        httpBody=XML_XML, wait='callback')
    add('getHomeRecList-http-error', 'getHomeRecList', sourceKey='src-json', ids=['v1'],
        httpBody=HOME_JSON, httpCode=500, httpThrows=True, wait='callback')
    add('getHomeRecList-spider-json', 'getHomeRecList', sourceKey='src-spider', ids=['v1'],
        spiderHomeVideo=HOME_JSON, wait='callback')
    add('getHomeRecList-spider-null', 'getHomeRecList', sourceKey='src-spider', ids=['v1'],
        wait='callback')
    add('getHomeRecList-unknown-type', 'getHomeRecList', sourceKey='src-unknown', ids=['v1'],
        wait='callback')

    require(len({item['name'] for item in cases}) == len(cases), 'Duplicate B1a fixture name')
    return cases


def sort_item(item_id, name, style=None, flag=None, filters=None):
    row = {'id': item_id, 'name': name}
    if style is not None:
        row['style'] = style
    if flag is not None:
        row['flag'] = flag
    if filters is not None:
        row['filters'] = filters
    return row


def video(item_id, name, action=None):
    row = {'id': item_id, 'name': name}
    if action is not None:
        row['action'] = action
    return row


def sort_spec(source_key=None, sort_list=None, list_videos=None, video_list=None,
              request_failed=False, recommend_failed=False):
    spec = {}
    if source_key is not None:
        spec['sourceKey'] = source_key
    if sort_list is not None:
        spec['sortList'] = sort_list
    if list_videos is not None:
        spec['listVideos'] = list_videos
    if video_list is not None:
        spec['videoList'] = video_list
    if request_failed:
        spec['requestFailed'] = True
    if recommend_failed:
        spec['recommendFailed'] = True
    return spec


# ---- independent expected model of the frozen SourceViewModel B1a contract ----

import xml.etree.ElementTree as ET  # noqa: E402


def _video_state(item):
    return {'id': item.get('id'), 'name': item.get('name'), 'action': item.get('action')}


def _video_summary(item):
    return {'id': item.get('id'), 'name': item.get('name')}


def _pair_filter(values):
    result, positions = [], {}
    for pair in values or []:
        key, value = pair[0], pair[1]
        if key in positions:
            result[positions[key]][1] = value
        else:
            positions[key] = len(result)
            result.append([key, value])
    return result


def _spec_filter(spec):
    return {'key': spec.get('key'), 'name': spec.get('name'),
            'values': _pair_filter(spec.get('values'))}


def _json_filter(obj):
    values = []
    for item in obj.get('value') or []:
        if not isinstance(item, dict):
            continue
        n = item.get('n') if item.get('n') is not None else ''
        v = item.get('v') if item.get('v') is not None else ''
        values.append([str(n), str(v)])
    return {'key': obj.get('key'), 'name': obj.get('name'), 'values': _pair_filter(values)}


def _filter_summary(item):
    return {'key': item.get('key'), 'name': item.get('name'),
            'values': [list(pair) for pair in item.get('values', [])]}


def _state(source_key=None, request_failed=False, recommend_failed=False, classes=None,
           list_=None, video_list=None):
    return {'sourceKey': source_key, 'requestFailed': request_failed,
            'recommendFailed': recommend_failed, 'classes': classes,
            'list': list_, 'videoList': video_list}


def _state_from_spec(spec):
    if spec is None:
        return None
    state = _state(source_key=spec.get('sourceKey'),
                   request_failed=bool(spec.get('requestFailed')),
                   recommend_failed=bool(spec.get('recommendFailed')))
    if spec.get('sortList') is not None:
        items = []
        for row in spec['sortList']:
            items.append({'id': row.get('id'), 'name': row.get('name'),
                          'style': row.get('style'), 'flag': row.get('flag'),
                          'filters': [_spec_filter(f) for f in (row.get('filters') or [])]})
        state['classes'] = {'sortList': items}
    if spec.get('listVideos') is not None:
        state['list'] = {'videos': [_video_state(v) for v in spec['listVideos']]}
    if spec.get('videoList') is not None:
        state['videoList'] = [_video_state(v) for v in spec['videoList']]
    return state


def _state_summary(state):
    if state is None:
        return None
    classes = state['classes']
    class_null = classes is None
    sort_list_null = classes is None or classes.get('sortList') is None
    items = []
    if not sort_list_null:
        for row in classes['sortList']:
            filters = row.get('filters')
            items.append({'id': row.get('id'), 'name': row.get('name'),
                          'style': row.get('style'), 'flag': row.get('flag'),
                          'filtersNull': filters is None,
                          'filters': [_filter_summary(f) for f in (filters or [])]})
    lst = state['list']
    list_null = lst is None
    list_videos = []
    if lst is not None and lst.get('videos') is not None:
        list_videos = [_video_summary(v) for v in lst['videos']]
    video_list = []
    if state.get('videoList') is not None:
        video_list = [_video_summary(v) for v in state['videoList']]
    return {'kind': 'sort', 'sourceKey': state.get('sourceKey'),
            'requestFailed': bool(state.get('requestFailed')),
            'recommendFailed': bool(state.get('recommendFailed')),
            'classesNull': class_null, 'sortListNull': sort_list_null,
            'sortList': items, 'listNull': list_null,
            'listVideos': list_videos, 'videoList': video_list}


def _state_from_json_sort(body):
    if body is None or body == '':
        return _state(classes={'sortList': []})
    try:
        doc = json.loads(body)
    except Exception:
        return None
    if not isinstance(doc, dict):
        return None
    items = []
    try:
        for row in doc.get('class') or []:
            if not isinstance(row, dict):
                continue
            type_id, type_name = row.get('type_id'), row.get('type_name')
            if type_id is None or type_name is None:
                continue
            items.append({'id': str(type_id), 'name': str(type_name), 'style': '',
                          'flag': row.get('type_flag'), 'filters': []})
        if doc.get('filters') is not None:
            fdoc = doc['filters']
            if not isinstance(fdoc, dict):
                raise ValueError('filters')
            mapping = {}
            for key, value in fdoc.items():
                if isinstance(value, dict):
                    mapping[key] = [_json_filter(value)]
                elif isinstance(value, list):
                    mapping[key] = [_json_filter(item) for item in value]
                else:
                    raise ValueError('filters-value')
            for item in items:
                if item['id'] in mapping and mapping[item['id']] is not None:
                    item['filters'] = mapping[item['id']]
    except Exception:
        pass
    list_state = None
    lst = doc.get('list')
    if isinstance(lst, list) and len(lst) > 0:
        videos = []
        for item in lst:
            if not isinstance(item, dict):
                continue
            vod_id = item.get('vod_id')
            videos.append({'id': None if vod_id is None else str(vod_id),
                           'name': item.get('vod_name'), 'action': None})
        list_state = {'videos': videos}
    return _state(classes={'sortList': items}, list_=list_state)


def _text(parent, tag):
    node = parent.find(tag)
    return None if node is None or node.text is None else node.text


def _parse_xml_sort(body):
    if not body:
        return None
    try:
        root = ET.fromstring(body)
    except Exception:
        return None
    if root.tag != 'com.github.tvbox.osc.bean.AbsSortXml':
        return None
    cls = root.find('class')
    if cls is None:
        return None
    tys = cls.findall('ty')
    if not tys:
        return None
    items = []
    for ty in tys:
        items.append({'id': ty.attrib.get('id'), 'name': _text(ty, 'name'),
                      'style': _text(ty, 'style'), 'flag': _text(ty, 'flag'), 'filters': []})
    list_state = None
    lst = root.find('list')
    if lst is not None:
        videos = []
        for video in lst.findall('video'):
            videos.append({'id': _text(video, 'id'), 'name': _text(video, 'name'), 'action': None})
        list_state = {'videos': videos}
    return _state(classes={'sortList': items}, list_=list_state)


def _parse_xml_abs(body):
    if not body:
        return None
    try:
        root = ET.fromstring(body)
    except Exception:
        return None
    if root.tag != 'com.github.tvbox.osc.bean.AbsXml':
        return None
    lst = root.find('list')
    movie = None
    if lst is not None:
        videos = []
        for video in lst.findall('video'):
            videos.append({'id': _text(video, 'id'), 'name': _text(video, 'name'), 'action': None})
        movie = {'videos': videos}
    return {'movie': movie}


def _json_abs_videos(body):
    if body is None:
        return None
    try:
        doc = json.loads(body)
    except Exception:
        return None
    if not isinstance(doc, dict):
        return None
    lst = doc.get('list')
    videos = []
    if isinstance(lst, list):
        for item in lst:
            if not isinstance(item, dict):
                continue
            vod_id = item.get('vod_id')
            videos.append({'id': None if vod_id is None else str(vod_id),
                           'name': item.get('vod_name'), 'action': None})
    return videos


def _xml_summary_from_videos(key, videos):
    return {'kind': 'xml', 'sourceKey': key, 'searchToken': '', 'movieNull': False,
            'videoListNull': False, 'videos': [_video_summary(v) for v in videos]}


def _xml_summary_from_parsed(key, parsed):
    if parsed is None:
        return None
    movie = parsed.get('movie')
    if movie is None:
        return {'kind': 'xml', 'sourceKey': key, 'searchToken': '', 'movieNull': True,
                'videoListNull': True, 'videos': []}
    videos = movie.get('videos')
    return {'kind': 'xml', 'sourceKey': key, 'searchToken': '', 'movieNull': False,
            'videoListNull': videos is None,
            'videos': [_video_summary(v) for v in (videos or [])]}


def _describe_map(value):
    if value is None:
        return 'null'
    return '{' + ','.join('%s=%s' % (key, value[key]) for key in sorted(value)) + '}'


def _compact_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), sort_keys=True)


class _Sim:
    def __init__(self, case):
        self.case = case
        self.sources = [dict(item) for item in case.get('sources', [])]
        self.by_key = {item['key']: item for item in self.sources}
        self.events, self.requests, self.future_cancels = [], [], []
        self.sort_cache = {key: _state_from_spec(value)
                           for key, value in (case.get('seedSortCache') or {}).items()}
        self.extend_keys = sorted((case.get('seedExtendCache') or {}).keys())
        self.sort_task_futures = {key: True for key in (case.get('preloadSortTasks') or [])}
        self.list_task_futures = {key: True for key in (case.get('preloadListTasks') or [])}
        hawk = case.get('hawk') or {}
        self.home_rec = hawk.get('home_rec', 1)
        self.http_body = case.get('httpBody')
        self.http_code = case.get('httpCode', 200)
        self.http_throws = bool(case.get('httpThrows'))
        self.sort_result, self.list_result = None, None
        self.callback = {'done': False, 'nullList': False, 'videos': []}
        self.ret = None

    def _bean(self, key):
        self.events.append('apiConfig.getSource:' + str(key))
        return self.by_key.get(key)

    def _is_spider(self, bean):
        if bean is None:
            return False
        api = bean.get('api') or ''
        return bean.get('type') == 3 or (api.startswith('/spider/') and '://' not in api)

    def _is_douban(self, bean):
        if bean is None:
            return False
        for field in ('key', 'name', 'api', 'ext'):
            value = bean.get(field) or ''
            if 'douban' in value.lower() or '\u8c46\u74e3' in value:
                return True
        return False

    def _should_bypass(self, key, bean):
        if not self.sources:
            return False
        if self.sources[0] is not None and self.sources[0].get('key') == key:
            return self._is_douban(bean)
        return False

    @staticmethod
    def _has_home_videos(state):
        values = state.get('videoList')
        return isinstance(values, list) and len(values) > 0

    @staticmethod
    def _has_action(state):
        pools = list(state.get('videoList') or [])
        if state.get('list') is not None:
            pools += list(state['list'].get('videos') or [])
        return any(item.get('action') is not None for item in pools)

    def _post_sort(self, key, state):
        if state is None:
            state = _state(source_key=None, request_failed=True)
        state['sourceKey'] = key
        self.events.append('postValue:com.github.tvbox.osc.bean.AbsSortXml')
        self.sort_result = state

    def _cache_sort(self, key, state):
        if state is None or state.get('requestFailed') or state.get('recommendFailed'):
            return
        state['sourceKey'] = key
        self.events.append('apiConfig.getSource:' + str(key))
        bean = self.by_key.get(key)
        if self.home_rec == 1 and not self._has_home_videos(state):
            return
        if not self._should_bypass(key, bean) and not self._has_action(state):
            self.sort_cache[key] = state

    def _abs_json(self, key, body):
        videos = _json_abs_videos(body)
        if videos is None:
            return None
        self.events.append('apiConfig.getSource:' + str(key))
        return videos

    def _json_to_list_result(self, key, body):
        videos = _json_abs_videos(body)
        if videos is None:
            self.events.append('postValue:null')
            self.list_result = None
            return
        self.events.append('apiConfig.getSource:' + str(key))
        self.events.append('postValue:com.github.tvbox.osc.bean.AbsXml')
        self.list_result = _xml_summary_from_videos(key, videos)

    def _xml_to_list_result(self, key, body):
        parsed = _parse_xml_abs(body)
        if parsed is None:
            self.events.append('postValue:null')
            self.list_result = None
            return
        self.events.append('apiConfig.getSource:' + str(key))
        self.events.append('postValue:com.github.tvbox.osc.bean.AbsXml')
        self.list_result = _xml_summary_from_parsed(key, parsed)

    def _home_rec_list(self, bean, ids, callback):
        if self._is_spider(bean):
            key = bean['key']
            self.events.append('apiConfig.getCSP:' + key)
            self.events.append('spider.homeVideoContent:' + key)
            body = None if self.case.get('spiderHomeVideoThrows') else self.case.get('spiderHomeVideo')
            if body is None:
                callback(None)
                return
            videos = self._abs_json(key, body)
            callback(None if videos is None else videos)
            return
        type_ = bean['type']
        if type_ not in (0, 1):
            callback(None)
            return
        key, api = bean['key'], bean.get('api')
        self.requests.append('GET:' + api)
        self.requests.append('tag:detail')
        self.requests.append('params:ac=' + ('videolist' if type_ == 0 else 'detail'))
        self.requests.append('params:ids=' + ','.join(ids or []))
        self.requests.append('execute:' + api)
        if self.http_throws or self.http_code >= 400 or self.http_body is None:
            callback(None)
            return
        self.events.append('body.string')
        if type_ == 0:
            parsed = _parse_xml_abs(self.http_body)
            if parsed is None:
                callback(None)
                return
            self.events.append('apiConfig.getSource:' + str(key))
            movie = parsed.get('movie')
            callback(movie.get('videos') if movie is not None else None)
        else:
            videos = self._abs_json(key, self.http_body)
            callback(None if videos is None else videos)

    def do_get_sort(self):
        case = self.case
        key = case.get('sourceKey')
        if key is None:
            self._post_sort(None, None)
            return
        if key:
            self.requests.append('cancelTag:' + key + '_sort')
        bean = self._bean(key)
        if bean is None:
            self._post_sort(key, None)
            return
        name = bean.get('name') or ''
        if len(name) <= 3 and name.endswith('\u641c'):
            self._post_sort(key, None)
            return
        if not self._should_bypass(key, bean):
            cached = self.sort_cache.get(key)
            if cached is not None:
                usable = self._has_home_videos(cached) if self.home_rec == 1 else True
                if usable:
                    cached['sourceKey'] = key
                    self._post_sort(key, cached)
                    return
        type_ = bean.get('type')
        if self._is_spider(bean):
            self.sort_task_futures[key] = True
            self._spider_sort(bean, key)
        elif type_ in (0, 1):
            self._http_sort_01(bean, key, type_)
        elif type_ == 4:
            self._http_sort_4(bean, key)
        else:
            self._post_sort(key, None)

    def _spider_sort(self, bean, key):
        self.events.append('apiConfig.getCSP:' + key)
        self.events.append('spider.homeContent:' + key + ':true')
        body = None if self.case.get('spiderHomeContentThrows') else self.case.get('spiderHomeContent')
        if body is None:
            self._post_sort(key, None)
            return
        state = _state_from_json_sort(body)
        if state is None:
            self._post_sort(key, None)
            return
        state['sourceKey'] = key
        if self.home_rec == 1:
            videos = self._abs_json(key, body)
            if videos:
                state['videoList'] = videos
                self._post_sort(key, state)
                self._cache_sort(key, state)
                return
            def done(values):
                state['recommendFailed'] = values is None
                state['videoList'] = values
                self._post_sort(key, state)
                self._cache_sort(key, state)
            self._home_rec_list(bean, None, done)
            return
        self._post_sort(key, state)
        self._cache_sort(key, state)

    def _http_sort_01(self, bean, key, type_):
        api = bean.get('api')
        self.requests.extend(['GET:' + api, 'tag:' + key + '_sort', 'execute:' + api])
        if self.http_throws or self.http_code >= 400 or self.http_body is None:
            self._post_sort(key, None)
            return
        self.events.append('body.string')
        state = _parse_xml_sort(self.http_body) if type_ == 0 else _state_from_json_sort(self.http_body)
        if state is None:
            self._post_sort(key, None)
            return
        state['sourceKey'] = key
        list_videos = (state['list'].get('videos') if state['list'] is not None else None) or []
        if self.home_rec == 1 and list_videos:
            ids = [item.get('id') for item in list_videos]
            def done(values):
                state['recommendFailed'] = values is None
                state['videoList'] = values
                self._post_sort(key, state)
                self._cache_sort(key, state)
            self._home_rec_list(bean, ids, done)
            return
        self._post_sort(key, state)
        self._cache_sort(key, state)

    def _http_sort_4(self, bean, key):
        api = bean.get('api')
        ext = bean.get('ext') or ''
        fix_url = ext if ext and not ext.startswith('http') else ''
        self.requests.extend(['GET:' + api, 'tag:' + key + '_sort', 'params:filter=true'])
        if fix_url:
            self.requests.append('params:extend=' + fix_url)
        self.requests.append('execute:' + api)
        if self.http_throws or self.http_code >= 400 or self.http_body is None:
            self._post_sort(key, None)
            return
        self.events.append('body.string')
        state = _state_from_json_sort(self.http_body)
        if state is None:
            self._post_sort(key, None)
            return
        state['sourceKey'] = key
        if self.home_rec == 1:
            videos = self._abs_json(key, self.http_body)
            if videos:
                state['videoList'] = videos
        self._post_sort(key, state)
        self._cache_sort(key, state)

    def do_get_sort_filter(self):
        self.ret = _filter_summary(_json_filter(json.loads(self.case.get('filterJson'))))

    def do_sort_json(self):
        self.ret = _state_summary(_state_from_json_sort(self.case.get('body')))

    def do_sort_xml(self):
        self.ret = _state_summary(_parse_xml_sort(self.case.get('body')))

    def do_post_sort_result(self):
        state = _state_from_spec(self.case.get('sortXml'))
        self._post_sort(self.case.get('sourceKey'), state)

    def do_attach_sort_source(self):
        state = _state_from_spec(self.case.get('sortXml'))
        if state is not None:
            state['sourceKey'] = self.case.get('sourceKey')
        self.ret = _state_summary(state)

    def do_cache_sort(self):
        self._cache_sort(self.case.get('sourceKey'), _state_from_spec(self.case.get('sortXml')))

    def do_clear_sort_cache(self):
        self.sort_cache.pop(self.case.get('sourceKey'), None)

    def do_clear_runtime_cache(self):
        self.sort_cache.clear()
        self.extend_keys = []

    def do_cancel_sort(self):
        key = self.case.get('sourceKey')
        if not key:
            return
        self.requests.append('cancelTag:' + key + '_sort')
        if self.sort_task_futures.pop(key, None) is not None:
            self.future_cancels.append(key)

    def do_cancel_list(self):
        key = self.case.get('sourceKey')
        if not key:
            return
        self.requests.append('cancelTag:' + key + '_list')
        if self.list_task_futures.pop(key, None) is not None:
            self.future_cancels.append(key)

    def do_cancel_home_requests(self):
        self.do_cancel_sort()
        self.do_cancel_list()

    def do_list_sort(self):
        case = self.case
        home_key = case.get('homeSourceKey')
        sort_data = case.get('sortData')
        if sort_data is None:
            self.events.append('postValue:null')
            return
        self.events.append('apiConfig.getHomeSourceBean:' + str(home_key))
        bean = self.by_key.get(home_key)
        if bean is not None:
            self.requests.append('cancelTag:' + bean['key'] + '_list')
        type_, key = bean.get('type'), bean['key']
        page = case.get('page', 1)
        filters = sort_data.get('filterSelect') if 'filterSelect' in sort_data else {}
        if self._is_spider(bean):
            self.list_task_futures[key] = True
            self.events.append('apiConfig.getCSP:' + key)
            self.events.append('spider.categoryContent:' + key + ':' + str(sort_data.get('id', ''))
                               + ':' + str(page) + ':true:' + _describe_map(filters))
            body = None if case.get('spiderCategoryThrows') else case.get('spiderCategory')
            if body is None:
                self.events.append('postValue:null')
                return
            self._json_to_list_result(key, body)
            return
        if type_ in (0, 1):
            api = bean.get('api')
            self.requests.append('GET:' + api)
            self.requests.append('tag:' + key + '_list')
            self.requests.append('params:ac=' + ('videolist' if type_ == 0 else 'detail'))
            self.requests.append('params:t=' + str(sort_data.get('id', '')))
            self.requests.append('params:pg=' + str(page))
            for name in sorted((filters or {}).keys()):
                self.requests.append('params:' + name + '=' + str(filters[name]))
            self.requests.append('params:f=' + (_compact_json(filters) if filters else ''))
            self.requests.append('execute:' + api)
            if self.http_throws or self.http_code >= 400 or self.http_body is None:
                self.events.append('postValue:null')
                return
            self.events.append('body.string')
            if type_ == 0:
                self._xml_to_list_result(key, self.http_body)
            else:
                self._json_to_list_result(key, self.http_body)
            return
        if type_ == 4:
            api = bean.get('api')
            ext = bean.get('ext') or ''
            fix_url = ext if ext and not ext.startswith('http') else ''
            ext64 = _compact_json(filters) if filters else '{}'
            self.requests.append('GET:' + api)
            self.requests.append('tag:' + key + '_list')
            self.requests.append('params:ac=detail')
            self.requests.append('params:filter=true')
            self.requests.append('params:t=' + str(sort_data.get('id', '')))
            self.requests.append('params:pg=' + str(page))
            self.requests.append('params:ext=' + ext64)
            if fix_url:
                self.requests.append('params:extend=' + fix_url)
            self.requests.append('execute:' + api)
            if self.http_throws or self.http_code >= 400 or self.http_body is None:
                self.events.append('postValue:null')
                return
            self.events.append('body.string')
            self._json_to_list_result(key, self.http_body)
            return
        self.events.append('postValue:null')

    def _list_str_page(self, page=None, filters='default'):
        case = self.case
        key, sort_id = case.get('sourceKey'), case.get('sortId')
        page = max(case.get('page', 1) if page is None else page, 1)
        filters = case.get('filters') if filters == 'default' else filters
        bean = self._bean(key)
        if bean is None or not sort_id:
            self.events.append('postValue:null')
            return
        params = dict(filters) if filters else {}
        type_, bean_key, api = bean.get('type'), bean['key'], bean.get('api')
        if self._is_spider(bean):
            self.events.append('apiConfig.getCSP:' + bean_key)
            self.events.append('spider.categoryContent:' + bean_key + ':' + str(sort_id) + ':'
                               + str(page) + ':true:' + _describe_map(params))
            body = None if case.get('spiderCategoryThrows') else case.get('spiderCategory')
            if body is None:
                self.events.append('postValue:null')
                return
            self._json_to_list_result(bean_key, body)
            return
        if type_ in (0, 1):
            self.requests.append('GET:' + api)
            self.requests.append('tag:' + bean_key + '_folder')
            self.requests.append('params:ac=' + ('videolist' if type_ == 0 else 'detail'))
            self.requests.append('params:t=' + str(sort_id))
            self.requests.append('params:pg=' + str(page))
            for name in sorted(params):
                self.requests.append('params:' + name + '=' + str(params[name]))
            if params:
                self.requests.append('params:f=' + _compact_json(params))
            self.requests.append('execute:' + api)
            if self.http_throws or self.http_code >= 400 or self.http_body is None:
                self.events.append('postValue:null')
                return
            self.events.append('body.string')
            if type_ == 0:
                self._xml_to_list_result(bean_key, self.http_body)
            else:
                self._json_to_list_result(bean_key, self.http_body)
            return
        if type_ == 4:
            ext = bean.get('ext') or ''
            fix_url = ext if ext and not ext.startswith('http') else ''
            ext64 = _compact_json(params) if params else '{}'
            self.requests.append('GET:' + api)
            self.requests.append('tag:' + bean_key + '_folder')
            self.requests.append('params:ac=detail')
            self.requests.append('params:filter=true')
            self.requests.append('params:t=' + str(sort_id))
            self.requests.append('params:pg=' + str(page))
            self.requests.append('params:ext=' + ext64)
            if fix_url:
                self.requests.append('params:extend=' + fix_url)
            self.requests.append('execute:' + api)
            if self.http_throws or self.http_code >= 400 or self.http_body is None:
                self.events.append('postValue:null')
                return
            self.events.append('body.string')
            self._json_to_list_result(bean_key, self.http_body)
            return
        self.events.append('postValue:null')

    def do_list_str_page(self):
        self._list_str_page()

    def do_list_str(self):
        self._list_str_page(page=1, filters=None)

    def do_home_rec_list(self):
        case = self.case
        bean = self.by_key.get(case.get('sourceKey'))
        ids = case.get('ids') or []
        result = {'done': False, 'nullList': False, 'videos': []}

        def done(values):
            result['done'] = True
            if values is None:
                result['nullList'] = True
                return
            for item in values:
                if item is None:
                    result['videos'].append('null|null')
                else:
                    result['videos'].append(str(item.get('id')) + '|' + str(item.get('name')))
        self._home_rec_list(bean, ids, done)
        self.callback = result

    def observation(self):
        return {
            'name': self.case['name'],
            'sortResult': _state_summary(self.sort_result),
            'listResult': self.list_result,
            'callback': self.callback,
            'sortCache': {key: _state_summary(self.sort_cache[key]) for key in sorted(self.sort_cache)},
            'extendCacheKeys': list(self.extend_keys),
            'sortTasks': sorted(self.sort_task_futures),
            'listTasks': sorted(self.list_task_futures),
            'ret': self.ret,
            'events': list(self.events),
            'requests': list(self.requests),
            'futureCancels': list(self.future_cancels),
        }


ENTRIES = {
    'getSort': _Sim.do_get_sort,
    'getSortFilter': _Sim.do_get_sort_filter,
    'sortJson': _Sim.do_sort_json,
    'sortXml': _Sim.do_sort_xml,
    'postSortResult': _Sim.do_post_sort_result,
    'attachSortSource': _Sim.do_attach_sort_source,
    'cacheSort': _Sim.do_cache_sort,
    'clearSortCache': _Sim.do_clear_sort_cache,
    'clearRuntimeCache': _Sim.do_clear_runtime_cache,
    'cancelSort': _Sim.do_cancel_sort,
    'cancelList': _Sim.do_cancel_list,
    'cancelHomeRequests': _Sim.do_cancel_home_requests,
    'getListSort': _Sim.do_list_sort,
    'getListStrPage': _Sim.do_list_str_page,
    'getListStr': _Sim.do_list_str,
    'getHomeRecList': _Sim.do_home_rec_list,
}


def expected(case):
    sim = _Sim(case)
    ENTRIES[case['entry']](sim)
    return sim.observation()


def _canonical_requests(items):
    result, pending = [], []
    for item in items or []:
        if item.startswith('params:'):
            pending.append(item)
            continue
        if pending:
            result.extend(sorted(pending))
            pending = []
        result.append(item)
    result.extend(sorted(pending))
    return result


def normalise(observation):
    view = dict(observation)
    view['events'] = [event for event in observation.get('events', [])
                      if not event.startswith('log.')]
    view['requests'] = _canonical_requests(observation.get('requests', []))
    return view


def check_results(cases, reference, candidate):
    require(isinstance(reference, list) and isinstance(candidate, list),
            'JVM results must be case lists')
    require(len(reference) == len(cases), 'Reference result count differs from case count')
    require(len(candidate) == len(cases), 'Candidate result count differs from case count')
    for index, case in enumerate(cases):
        require(isinstance(reference[index], dict) and isinstance(candidate[index], dict)
                and reference[index].get('name') == case['name']
                and candidate[index].get('name') == case['name'],
                'JVM case order differs at index ' + str(index))


def compare(cases, reference, candidate):
    check_results(cases, reference, candidate)
    failures, assertions = [], 0
    for case, ref, cand in zip(cases, reference, candidate):
        ref_view, cand_view = normalise(ref), normalise(cand)
        expected_view = normalise(expected(case))
        for key, value in expected_view.items():
            assertions += 1
            if ref_view.get(key) != value:
                failures.append(dict(case=case['name'], kind='reference-expectation',
                                     field=key, expected=value, actual=ref_view.get(key)))
        assertions += 1
        if ref_view != cand_view:
            failures.append(dict(case=case['name'], kind='differential',
                                 reference=ref_view, candidate=cand_view))
    return failures, assertions


def case_rows(cases, reference, candidate):
    check_results(cases, reference, candidate)
    return [dict(name=case['name'], expected=normalise(expected(case)),
                 observed=normalise(reference[index]),
                 candidateObserved=normalise(candidate[index]))
            for index, case in enumerate(cases)]


# ---- DEX conversion, harness replay, origin binding and negative controls ----

ORIGIN_CLASSES = (
    'com.github.tvbox.osc.viewmodel.SourceViewModel',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$1',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$2',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$2$1',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$2$2',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$3',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$3$1',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$4',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$5',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$6',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$6$1',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$7',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$8',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$9',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$9$1',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$10',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$11',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$12',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$12$1',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$13',
    'com.github.tvbox.osc.viewmodel.SourceViewModel$25',
    'com.github.tvbox.osc.bean.AbsSortXml',
    'com.github.tvbox.osc.bean.AbsSortJson',
    'com.github.tvbox.osc.bean.MovieSort',
    'com.github.tvbox.osc.bean.MovieSort$SortData',
    'com.github.tvbox.osc.bean.MovieSort$SortFilter',
    'com.github.tvbox.osc.bean.Movie',
    'com.github.tvbox.osc.bean.Movie$Video',
)
LIBRARY_CLASSES = (
    'com.google.gson.Gson',
    'com.google.gson.JsonParser',
    'com.thoughtworks.xstream.XStream',
)

# Each control changes exactly one unique fragment of a frozen B1a method.
MUTANTS = {
    'attach-sort-source-skipped': (
        OWNER,
        '    if-eqz p1, :cond_4\n\n    .line 226\n'
        '    iput-object p0, p1, Lcom/github/tvbox/osc/bean/AbsSortXml;->sourceKey:Ljava/lang/String;',
        '    if-nez p1, :cond_4\n\n    .line 226\n'
        '    iput-object p0, p1, Lcom/github/tvbox/osc/bean/AbsSortXml;->sourceKey:Ljava/lang/String;',
    ),
    'clear-runtime-skips-extend-cache': (
        OWNER,
        '    .line 221\n'
        '    sget-object v0, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        '->extendCache:Ljava/util/concurrent/ConcurrentHashMap;\n\n'
        '    invoke-virtual {v0}, Ljava/util/concurrent/ConcurrentHashMap;->clear()V',
        '    .line 221\n'
        '    sget-object v0, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        '->extendCache:Ljava/util/concurrent/ConcurrentHashMap;',
    ),
    'cancel-sort-tag-suffix': (
        OWNER,
        '    const-string v2, "_sort"\n\n'
        '    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)'
        'Ljava/lang/StringBuilder;',
        '    const-string v2, "_sortq"\n\n'
        '    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)'
        'Ljava/lang/StringBuilder;',
    ),
    'cancel-list-tag-suffix': (
        OWNER,
        '    const-string v2, "_list"\n\n'
        '    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)'
        'Ljava/lang/StringBuilder;',
        '    const-string v2, "_listq"\n\n'
        '    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)'
        'Ljava/lang/StringBuilder;',
    ),
    'cache-sort-uses-extend-cache': (
        OWNER,
        'sget-object v0, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;->sortCache:Ljava/util/Map;\n\n'
        '    invoke-interface {v0, p0, p1}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)'
        'Ljava/lang/Object;',
        'sget-object v0, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        '->extendCache:Ljava/util/concurrent/ConcurrentHashMap;\n\n'
        '    invoke-interface {v0, p0, p1}, Ljava/util/Map;->put(Ljava/lang/Object;Ljava/lang/Object;)'
        'Ljava/lang/Object;',
    ),
    'post-sort-result-channel': (
        OWNER,
        '    :cond_a\n    iget-object p0, p0, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        '->sortResult:Landroidx/lifecycle/MutableLiveData;',
        '    :cond_a\n    iget-object p0, p0, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        '->actionResult:Landroidx/lifecycle/MutableLiveData;',
    ),
    'sort-json-filters-key': (
        OWNER,
        '    .line 1851\n    const-string p1, "filters"',
        '    .line 1851\n    const-string p1, "filtersx"',
    ),
    'sort-filter-value-key': (
        OWNER,
        '    .line 1834\n    const-string v1, "value"\n\n'
        '    invoke-virtual {p1, v1}, Lcom/google/gson/JsonObject;->getAsJsonArray('
        'Ljava/lang/String;)Lcom/google/gson/JsonArray;',
        '    .line 1834\n    const-string v1, "values"\n\n'
        '    invoke-virtual {p1, v1}, Lcom/google/gson/JsonObject;->getAsJsonArray('
        'Ljava/lang/String;)Lcom/google/gson/JsonArray;',
    ),
    'home-rec-list-tag': (
        OWNER,
        '    .line 865\n    :cond_20\n    :goto_20\n'
        '    invoke-virtual {p1}, Lcom/github/tvbox/osc/bean/SourceBean;->getApi()Ljava/lang/String;\n\n'
        '    move-result-object v0\n\n'
        '    invoke-static {v0}, Lcom/lzy/okgo/OkGo;->get(Ljava/lang/String;)'
        'Lcom/lzy/okgo/request/GetRequest;\n\n    move-result-object v0\n\n'
        '    .line 866\n    const-string v1, "detail"',
        '    .line 865\n    :cond_20\n    :goto_20\n'
        '    invoke-virtual {p1}, Lcom/github/tvbox/osc/bean/SourceBean;->getApi()Ljava/lang/String;\n\n'
        '    move-result-object v0\n\n'
        '    invoke-static {v0}, Lcom/lzy/okgo/OkGo;->get(Ljava/lang/String;)'
        'Lcom/lzy/okgo/request/GetRequest;\n\n    move-result-object v0\n\n'
        '    .line 866\n    const-string v1, "detailx"',
    ),
}

SOURCE_FILES = (
    'host/tests/core_sourcelist_check.py',
    'host/tests/core_search_check.py',
    'host/tests/core_sourcebean_check.py',
    'host/tests/compatibility_check.py',
    'host/tests/jvm/FrameFix.java',
    'tools/test_core_sourcelist_check.py',
)


def source_hashes():
    paths = [ROOT / name for name in SOURCE_FILES]
    paths.extend(sorted(p for p in HARNESS.rglob('*.java')))
    result = {}
    for path in paths:
        require(path.is_file(), 'Missing source for hashing: ' + str(path))
        result[path.relative_to(ROOT).as_posix()] = sha(path)
    return dict(sorted(result.items()))


def _method_blocks(text):
    result, current, body = {}, None, []
    for line in text.splitlines():
        if line.startswith('.method '):
            current, body = line.split()[-1], [line]
        elif current is not None:
            body.append(line)
            if line.startswith('.end method'):
                result[current] = '\n'.join(body)
                current = None
    return result


def structural_binding(reference_tree, candidate_tree, planned=None):
    """The candidate must differ from its baseline only in the planned method bodies."""
    plan = B1A_OWNERS if planned is None else planned
    require(isinstance(reference_tree, dict) and isinstance(candidate_tree, dict),
            'Disassembled trees must be mappings')
    require(set(reference_tree) == set(candidate_tree),
            'Candidate class set differs from the reference baseline')
    changed = []
    for owner in sorted(reference_tree):
        before, after = reference_tree[owner], candidate_tree[owner]
        if before == after:
            require(owner not in plan, 'Planned owner is unchanged: ' + owner)
            continue
        require(owner in plan, 'Unplanned owner changed in candidate: ' + owner)
        old, new = _method_blocks(before), _method_blocks(after)
        require(set(old) == set(new), 'Owner method set changed: ' + owner)
        rows = sorted(name for name in old if old[name] != new[name])
        require(rows == sorted(plan[owner]),
                'Changed methods differ for ' + owner + ': ' + repr(rows))
        changed.append(owner)
    require(set(changed) == set(plan), 'Changed owner set differs from plan')
    return {'changedOwners': changed,
            'changedMethodCount': sum(len(rows) for rows in plan.values()),
            'nonTargetOwnersByteIdentical': True}


def validate_origins(report, expected_source, expected_library):
    require(isinstance(report, dict) and report.get('targetOriginsVerified') is True,
            'SourceListHarness did not verify target origins')
    require(report.get('libraryOriginVerified') is True,
            'SourceListHarness did not verify library origins')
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
                'Target origin differs for ' + name + ': ' + str(origins[name]))
    for name in LIBRARY_CLASSES:
        require(Path(origins[name]).resolve() == expected_library.resolve(),
                'Library origin differs for ' + name + ': ' + str(origins[name]))
    return True


def compile_harness(runner, work, classpath, json_jar):
    classes = work / 'harness-classes'
    if classes.exists():
        shutil.rmtree(classes)
    classes.mkdir(parents=True)
    sources = sorted(str(path) for path in HARNESS.rglob('*.java'))
    require(sources, 'No B1a harness sources found')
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
    runner.run([runner.tools['java'], '-ea', '-Xmx512m', '-cp', classpath, 'SourceListHarness',
                str(fixture), str(result), str(expected_source), str(expected_library), str(origins)],
               label)
    require(result.is_file() and origins.is_file(), 'SourceListHarness output missing: ' + label)
    observations = json.loads(result.read_text(encoding='utf-8'))
    require(isinstance(observations, list), 'SourceListHarness result is not a case list')
    validate_origins(json.loads(origins.read_text(encoding='utf-8')), expected_source, expected_library)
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
    runner.run([runner.tools['smali'], 'assemble', str(smali_dir), '-o', str(dex), '-j', '2'],
               'mutant-smali-' + kind)
    converted = directory / 'converted.jar'
    runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', str(converted),
                str(dex)], 'mutant-dex2jar-' + kind)
    require(not list(directory.glob('*error*.zip')), 'dex2jar error archive: ' + kind)
    jar = runner.run_frame(converted, directory / 'actual.jar')
    return dex, jar


def load_settings(config=None):
    spec = importlib.util.spec_from_file_location('sourcelist_build', ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    return build.load_settings(config)


def validate_locations(reference_dex, candidate_dex, work, report_path):
    require(reference_dex.is_file() and candidate_dex.is_file(), 'Both core DEX inputs must exist')
    require(not work.exists(), 'Work directory must be new: ' + str(work))
    require(not report_path.exists(), 'Report must be new: ' + str(report_path))
    require(work != report_path and work not in report_path.parents
            and report_path not in work.parents, 'Work and report must be disjoint')
    for path in (reference_dex, candidate_dex):
        require(path != work and path != report_path
                and path not in work.parents and path not in report_path.parents,
                'Outputs must not overlap core inputs: ' + str(path))
    require(ROOT not in work.parents or (ROOT / 'build').resolve() in work.parents,
            'In-tree intermediates belong under build/')
    return True


def initial_report(reference_sha=None, candidate_sha=None, apk_sha=None):
    return dict(status='FAIL', failures=[], referenceDexSha256=reference_sha,
                candidateDexSha256=candidate_sha, dependencyApkSha256=apk_sha,
                caseCount=0, assertionCount=0, cases=[], negativeControls=[],
                replays={}, fixtureSha256=None, sourceHashes={}, commands=[],
                batchBinding={}, deviceTestsExecuted=False, networkExecuted=False,
                pluginExecuted=False, androidArtExecuted=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-core', required=True, type=Path)
    parser.add_argument('--candidate-core', type=Path)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--negatives', action='store_true')
    parser.add_argument('--expected-reference-sha256',
                        help='Expected phase-2 baseline core SHA-256 override')
    args = parser.parse_args(argv)
    reference_dex = args.reference_core.resolve()
    candidate_dex = (args.candidate_core or args.reference_core).resolve()
    work, report_path = args.work.resolve(), args.report.resolve()
    validate_locations(reference_dex, candidate_dex, work, report_path)
    report = initial_report()
    report['sourceHashes'] = source_hashes()
    report['boundaries'] = [
        'Each side is fully disassembled, reassembled, dex2jar-converted and frame-fixed from its own Core DEX.',
        'SourceViewModel, its B1a inner classes and sort/movie beans report that side JAR as CodeSource; issued Gson/XStream report the library JAR extracted from the pinned APK classes2.dex.',
        'Android/LiveData/OkGo/Spider/Hawk types are doubles from host/tests/core_sourcelist_jvm; JDK java.* classes are standard.',
        'Expected values are computed independently in Python from the frozen Smali contract, never by executing the reference DEX.',
        'Negative controls mutate only the disassembled frozen reference tree; neither input DEX is modified.',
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
                'Reference core DEX is not the frozen phase-2 baseline')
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
        reference_core = search.convert_dex(runner, reference_dex,
                                            work / 'reference-core', 'reference')
        candidate_core = search.convert_dex(runner, candidate_dex,
                                            work / 'candidate-core', 'candidate')
        report['batchBinding'] = structural_binding(reference_core['tree'], candidate_core['tree'])
        provided = set(reference_core['tree']) | set(candidate_core['tree'])
        libraries = search.extract_libraries(runner, apk, work / 'libraries', provided)
        reference_jar, candidate_jar, library_jar = (
            work / 'reference-core' / 'actual.jar', work / 'candidate-core' / 'actual.jar',
            Path(libraries['jar']))
        for label, core, expected_jar in (('reference', reference_core, reference_jar),
                                          ('candidate', candidate_core, candidate_jar)):
            require(Path(core['jar']).resolve() == expected_jar.resolve(),
                    label + ' replay uses a different JAR than its converted DEX')
        json_jar = Path(settings['libraries']['json']).resolve()
        classes = compile_harness(runner, work, os.pathsep.join((str(library_jar), str(reference_jar))),
                                  json_jar)
        cases = build_cases()
        reference, fixture, _ = run_harness(
            runner, classes, reference_jar, library_jar, cases, work / 'reference', 'replay-reference',
            json_jar, reference_jar, library_jar)
        candidate, _, _ = run_harness(
            runner, classes, candidate_jar, library_jar, cases, work / 'candidate', 'replay-candidate',
            json_jar, candidate_jar, library_jar)
        failures, assertions = compare(cases, reference, candidate)
        report.update(caseCount=len(cases), assertionCount=assertions,
                      fixtureSha256=sha(fixture), failures=failures,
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
                controls.append(dict(name=kind, detected=True,
                                     divergedCount=len(diverged), divergedCases=diverged[:6]))
            report['negativeControls'] = controls
        report['status'] = 'FAIL' if failures else 'PASS'
        require(not failures, 'B1a replay regression: ' + str(len(failures)) + ' failed comparisons')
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
