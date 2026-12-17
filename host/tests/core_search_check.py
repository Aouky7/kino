#!/usr/bin/env python3
"""Behaviour replay of the core search seam on a controlled JVM.

The issued core DEX is disassembled, reassembled, converted with dex2jar and
frame-fixed, so the search entry points, the `$17`/`$18`/`$18$1` callbacks and
the `json(...)`/`xml(...)`/`absXml(...)` parse chain execute their real
bytecode. Android, OkGo/OkHttp, LiveData, Handler, EventBus and RefreshEvent are
test doubles; Gson and XStream are the issued APK copies. This is neither
Android nor device testing, and no network or plugin is executed.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_sourcebean_check as sourcebean  # noqa: E402

require, sha = sourcebean.require, sourcebean.sha
OWNER = 'com/github/tvbox/osc/viewmodel/SourceViewModel'
SUCCESS = OWNER + '$17'
DISPATCH = OWNER + '$18'
INLINE = OWNER + '$18$1'
REFERENCE_SHA = '2241016d0f1f30e6273110ce8f2abb54c1dc541cdef4a79c1961048b8bc8bced'
HARNESS = HERE / 'core_search_jvm'
MANIFEST_NAME = 'search-inputs.json'
MANIFEST_SCHEMA = 1
TARGET_CLASSES = tuple(name.replace('/', '.') for name in (OWNER, SUCCESS, DISPATCH, INLINE))
LIB_PREFIXES = ('com/google/gson/', 'com/thoughtworks/xstream/')
TYPED = re.compile(r'L([A-Za-z0-9_$/]+);')
FIXTURE_BODY = ('{"code":200,"msg":"ok","page":1,"pagecount":1,"total":2,"list":['
               '{"vod_id":1,"vod_name":"\u7532","vod_pic":"p1","vod_remarks":"\u66f4\u65b0"},'
               '{"vod_id":2,"vod_name":"\u4e59"}]}')
FIXTURE_XML = ('<com.github.tvbox.osc.bean.AbsXml><list>'
               '<video><id>1</id><name>\u7532</name></video>'
               '<video><id>2</id><name>\u4e59</name></video></list></com.github.tvbox.osc.bean.AbsXml>')
FIXTURE_RSS = '<rss><list><video><id>1</id><name>\u7532</name></video></list></rss>'
# Two videos without play URLs: checkPush/checkThunder cannot add push traffic to the detail channel.
FIXTURE_BODY_NO_URLS = '{"code":200,"msg":"ok","list":[{"vod_id":1},{"vod_id":2}]}'
FIXTURE_BROKEN = 'not-json'
FIXTURE_XML_BROKEN = '<broken'
FIXTURE_MINIFY = '  {"a": 1, "b": 2}  '
FIXTURE_MINIFY_RESULT = '{"a":1,"b":2}'
FIXTURE_UNPARSABLE = '  not json  '
FIXTURE_UNPARSABLE_RESULT = 'not json'

SOURCES = (
    dict(key='src-json', name='JSON \u6e90', type=1, api='https://fixture.invalid/json', ext='ext-json', searchable=1),
    dict(key='src-xml', name='XML \u6e90', type=0, api='https://fixture.invalid/xml', searchable=1),
    dict(key='src-spider', name='Spider \u6e90', type=3, api='csp_SrcSpider', searchable=1),
    dict(key='src-detail', name='Detail \u6e90', type=4, api='https://fixture.invalid/detail', ext='1', searchable=1),
    dict(key='src-detail-empty-ext', name='Detail \u7a7a ext', type=4, api='https://fixture.invalid/detail2', ext='', searchable=1),
    dict(key='src-unknown', name='\u672a\u77e5\u7c7b\u578b', type=9, api='https://fixture.invalid/unknown', searchable=0),
    dict(key='src-nodejs', name='NodeJs \u6e90', type=1, api='/spider/nodejs', searchable=1),
    dict(key='src-nodejs-url', name='NodeJs URL \u6e90', type=1,
         api='https://fixture.invalid/spider/nodejs', searchable=1),
)

MUTANTS = {
    'search-no-source-guard': (OWNER, '    if-nez v9, :cond_20', '    if-eqz v9, :cond_20'),
    'search-wd-parameter-renamed': (OWNER, '    const-string v11, "wd"', '    const-string v11, "word"'),
    'search-detail-flag-dropped': (OWNER, 'if-ne v0, v6, :cond_be\n\n    const-string v10, "detail"',
                                   'if-ne v0, v6, :cond_be\n\n    const-string v10, "detail2"'),
    'search-empty-result-channel': (OWNER, '    new-instance p1, Lcom/github/tvbox/osc/event/RefreshEvent;\n\n    const/4 p2, 0x6',
                                   '    new-instance p1, Lcom/github/tvbox/osc/event/RefreshEvent;\n\n    const/4 p2, 0x7'),
    'json-search-channel-branch': (OWNER, '    if-ne v1, p1, :cond_3f', '    if-eq v1, p1, :cond_3f'),
    'json-static-token': (OWNER, '    .line 2135\n    const-string v0, ""',
                          '    .line 2135\n    const-string v0, "tok"'),
    'absxml-split-limit': (OWNER, '    .line 1932\n    const-string v8, "\\\\$"\n\n    const/4 v9, 0x2',
                           '    .line 1932\n    const-string v8, "\\\\$"\n\n    const/4 v9, 0x3'),
    'post-empty-search-channel': (OWNER, 'if-ne p2, p1, :cond_1b', 'if-eq p2, p1, :cond_1b'),
    'post-result-fallback-direct': (
        OWNER,
        '    .line 2242\n    iget-object v0, p0, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        '->detailFallbackSearchResult:Landroidx/lifecycle/MutableLiveData;',
        '    .line 2242\n    iget-object v0, p0, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        '->searchResult:Landroidx/lifecycle/MutableLiveData;'),
    'minify-fallback-value': (OWNER, '    :catch_f\n    return-object p1',
                              '    :catch_f\n    const-string p1, "fallback"\n\n    return-object p1'),
    'dispatch-quick-flag': (DISPATCH, '    const-string v5, "quick"', '    const-string v5, "quick "'),
    'success-xml-uses-json': (
        SUCCESS,
        '    invoke-static {v0, v1, p1, v3, v4}, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        '->-$$Nest$mxml(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;Landroidx/lifecycle/MutableLiveData;'
        'Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/AbsXml;',
        '    invoke-static {v0, v1, p1, v3, v4}, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        '->-$$Nest$mjson(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;Landroidx/lifecycle/MutableLiveData;'
        'Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/AbsXml;'),
}

# build.20 smali differs from build.13 in line numbers and in the register
# allocation of the ported getSearch; each entry lists build.20-only anchors.
MUTANT_ALTERNATES = {
    'search-wd-parameter-renamed': [('    const-string v12, "wd"', '    const-string v12, "word"')],
    'search-detail-flag-dropped': [('if-ne v0, v6, :cond_c1\n\n    const-string v10, "detail"',
                                    'if-ne v0, v6, :cond_c1\n\n    const-string v10, "detail2"')],
    'json-static-token': [('    .line 2140\n    const-string v0, ""',
                           '    .line 2140\n    const-string v0, "tok"')],
    'absxml-split-limit': [('    .line 1937\n    const-string v8, "\\\\$"\n\n    const/4 v9, 0x2',
                            '    .line 1937\n    const-string v8, "\\\\$"\n\n    const/4 v9, 0x3')],
    'post-result-fallback-direct': [
        ('    .line 2247\n    iget-object v0, p0, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
         '->detailFallbackSearchResult:Landroidx/lifecycle/MutableLiveData;',
         '    .line 2247\n    iget-object v0, p0, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
         '->searchResult:Landroidx/lifecycle/MutableLiveData;'),
    ],
}


def build_cases(nodejs=False):
    cases = []

    def add(name, **fields):
        case = dict(name=name, entry='getSearch', target='own', requestTag='detail_fallback_search',
                    searchToken='tok-' + name, word='\u5173\u952e\u8bcd', sources=list(SOURCES))
        case.update(fields)
        cases.append(case)

    add('lookup-missing-source', sourceKey='absent')
    add('lookup-empty-key', sourceKey='')
    add('lookup-missing-search-channel', sourceKey='absent', target='searchResult')
    add('lookup-missing-quick-channel', sourceKey='absent', target='quickSearchResult')
    add('type1-search-channel', sourceKey='src-json', target='searchResult', httpBody=FIXTURE_BODY)
    add('type1-quick-channel', sourceKey='src-json', target='quickSearchResult', httpBody=FIXTURE_BODY)
    add('type1-own-target', sourceKey='src-json', httpBody=FIXTURE_BODY)
    add('type1-fallback-entry', sourceKey='src-json', entry='getDetailFallbackSearch',
        target='detailFallbackSearchResult', httpBody=FIXTURE_BODY)
    add('type1-fallback-own-target', sourceKey='src-json', entry='getDetailFallbackSearch', httpBody=FIXTURE_BODY)
    add('type1-null-body', sourceKey='src-json', httpBody=None)
    add('type1-empty-body', sourceKey='src-json', httpBody='')
    add('type1-malformed-json', sourceKey='src-json', httpBody='not-json')
    add('type1-json-empty-list', sourceKey='src-json',
        httpBody='{"code":200,"msg":"ok","list":[]}')
    add('type1-json-missing-list', sourceKey='src-json', httpBody='{"code":200,"msg":"ok"}')
    add('type1-http-error', sourceKey='src-json', httpBody=FIXTURE_BODY, httpCode=500, httpThrows=True)
    add('type0-xml-fqn-root', sourceKey='src-xml', httpBody=FIXTURE_XML)
    add('type0-xml-rss-root', sourceKey='src-xml', httpBody=FIXTURE_RSS)
    add('type0-xml-malformed', sourceKey='src-xml', httpBody='<broken')
    add('type3-spider-result', sourceKey='src-spider', spiderResult=FIXTURE_BODY)
    add('type3-spider-null', sourceKey='src-spider', spiderResult=None)
    add('type3-spider-empty', sourceKey='src-spider', spiderResult='')
    add('type3-spider-throws', sourceKey='src-spider', spiderThrows=True)
    add('type4-detail-extend', sourceKey='src-detail', httpBody=FIXTURE_BODY, awaitAsync=True)
    add('type4-detail-empty-ext', sourceKey='src-detail-empty-ext', httpBody=FIXTURE_BODY, awaitAsync=True)
    add('type4-detail-error', sourceKey='src-detail', httpBody=FIXTURE_BODY, httpCode=502, httpThrows=True, awaitAsync=True)
    add('type9-unknown', sourceKey='src-unknown')

    def add_parse(name, entry, **fields):
        case = dict(name=name, entry=entry, target='own', requestTag='parse',
                    searchToken='tok-' + name, word='\u5173\u952e\u8bcd', sources=list(SOURCES),
                    sourceKey='src-json')
        case.update(fields)
        cases.append(case)

    add_parse('parse-json4-search-channel', 'json4', target='searchResult', body=FIXTURE_BODY)
    add_parse('parse-json4-quick-channel', 'json4', target='quickSearchResult', body=FIXTURE_BODY)
    add_parse('parse-json4-fallback-channel', 'json4', target='detailFallbackSearchResult',
              body=FIXTURE_BODY_NO_URLS)
    add_parse('parse-json4-detail-channel', 'json4', target='detailResult', body=FIXTURE_BODY_NO_URLS)
    add_parse('parse-json4-own-channel', 'json4', body=FIXTURE_BODY)
    add_parse('parse-json4-broken-search', 'json4', target='searchResult', body=FIXTURE_BROKEN)
    add_parse('parse-json4-broken-detail', 'json4', target='detailResult', body=FIXTURE_BROKEN)
    add_parse('parse-json4-broken-own', 'json4', body=FIXTURE_BROKEN)
    add_parse('parse-json4-empty-body', 'json4', target='searchResult', body='')
    add_parse('parse-json3-empty-token', 'json3', target='searchResult', body=FIXTURE_BODY)
    add_parse('parse-xml4-own-channel', 'xml4', body=FIXTURE_XML, sourceKey='src-xml')
    add_parse('parse-xml4-search-channel', 'xml4', target='searchResult', body=FIXTURE_XML, sourceKey='src-xml')
    add_parse('parse-xml4-broken-own', 'xml4', body=FIXTURE_XML_BROKEN, sourceKey='src-xml')
    add_parse('parse-xml3-empty-token', 'xml3', target='quickSearchResult', body=FIXTURE_XML, sourceKey='src-xml')
    add_parse('parse-absxml-url-split', 'absXml', videos=[
        dict(name='v1', urls=['a$b#c$d']),
        dict(name='v2', urls=['solo']),
        dict(name='v3', urls=['p$q#r']),
    ])
    add_parse('parse-absxml-empty-video-list', 'absXml', videos=[])
    add_parse('parse-minify-json', 'tryMinifyJson', body=FIXTURE_MINIFY)
    add_parse('parse-minify-broken', 'tryMinifyJson', body=FIXTURE_UNPARSABLE)
    add_parse('post-search-result-fallback', 'postSearchResult', target='detailFallbackSearchResult',
              fixtureSourceKey='fixture', videos=[dict(name='v1', urls=[]), dict(name='v2', urls=[])])
    add_parse('post-search-result-search-channel', 'postSearchResult', target='searchResult',
              fixtureSourceKey='fixture', videos=[dict(name='v1', urls=[])])
    add_parse('post-search-result-null', 'postSearchResult', nullResult=True)
    add_parse('post-empty-search-channel', 'postEmptySearchResult', target='searchResult')
    add_parse('post-empty-quick-channel', 'postEmptySearchResult', target='quickSearchResult')
    add_parse('post-empty-fallback-channel', 'postEmptySearchResult', target='detailFallbackSearchResult')
    add_parse('post-empty-own-channel', 'postEmptySearchResult')
    if nodejs:
        # build.20 resolves nodejs sources through the spider branch; the frozen
        # build.13 contract keeps its 51 cases, so these are opt-in.
        add('type1-nodejs-spider', sourceKey='src-nodejs', spiderResult=FIXTURE_BODY)
        add('type1-nodejs-spider-empty', sourceKey='src-nodejs', spiderResult=None)
        add('type1-nodejs-url-api', sourceKey='src-nodejs-url', httpBody=FIXTURE_BODY)
    return cases


def request_block(case):
    source = next(item for item in case['sources'] if item['key'] == case['sourceKey'])
    kind = source['type']
    if kind in (0, 1):
        api = source['api']
        lines = ['GET:' + api, 'params:wd=' + case['word']]
        if kind == 1:
            lines.append('params:ac=detail')
        else:
            # getSearch passes a null key/value pair for type 0; OkGo records it as a null param.
            lines.append('params:null=null')
        lines += ['tag:' + case['requestTag'], 'execute:' + api]
        return lines
    if kind == 4:
        api = source['api']
        lines = ['GET:' + api, 'tag:' + case['requestTag'], 'params:wd=' + case['word'],
                 'params:ac=detail', 'params:quick=false']
        ext = source.get('ext') or ''
        if ext:
            lines.append('params:extend=' + ext)
        lines += ['execute:' + api]
        return lines
    return []


def publish(case, key, token, videos):
    """Events emitted when an AbsXml carrying this source/token reaches its channel."""
    if case['entry'] == 'getDetailFallbackSearch':
        # postSearchResult routes the fallback channel through the main Handler.
        return ['handler.post', 'setValue:com.github.tvbox.osc.bean.AbsXml']
    if case['entry'] == 'postSearchResult':
        # The seam method itself only publishes the channel value; the EventBus refreshes
        # 6/7 belong to postEmptySearchResult, the json/xml catch block and the search entry.
        return ['postValue:com.github.tvbox.osc.bean.AbsXml']
    target = case['target']
    if target == 'searchResult':
        return ['eventbus.post:RefreshEvent:6:sourceKey=%s:searchToken=%s:videos=%s' % (key, token, videos)]
    if target == 'quickSearchResult':
        return ['postValue:com.github.tvbox.osc.bean.AbsXml',
                'eventbus.post:RefreshEvent:7:sourceKey=%s:searchToken=%s:videos=%s' % (key, token, videos)]
    return ['postValue:com.github.tvbox.osc.bean.AbsXml']


def empty_result(key, token):
    return dict(sourceKey=key, searchToken=token, movieNull=True, videoCount=-1)


def parse_failure(case, key, token):
    """The json()/xml() catch block: search channels get an empty AbsXml, other targets get null."""
    if case['entry'] == 'getDetailFallbackSearch' or case['target'] in ('searchResult', 'quickSearchResult'):
        return publish(case, key, token, -1), empty_result(key, token)
    return ['postValue:null'], None


PARSE_ENTRIES = ('json3', 'json4', 'xml3', 'xml4', 'absXml', 'tryMinifyJson',
                 'postSearchResult', 'postEmptySearchResult')
ABSXML = 'com.github.tvbox.osc.bean.AbsXml'
SEARCH_CHANNELS = ('searchResult', 'quickSearchResult', 'detailFallbackSearchResult')


def java_str(value):
    """Java's String.valueOf semantics for the recorded event text."""
    return 'null' if value is None else str(value)


def channel_publish(case, key, token, videos):
    """Events the parser emits once an AbsXml reaches the requested channel."""
    target = case['target']
    if target == 'searchResult':
        return ['eventbus.post:RefreshEvent:6:sourceKey=%s:searchToken=%s:videos=%s'
                % (key, java_str(token), videos)]
    if target == 'quickSearchResult':
        return ['postValue:' + ABSXML,
                'eventbus.post:RefreshEvent:7:sourceKey=%s:searchToken=%s:videos=%s'
                % (key, java_str(token), videos)]
    if target == 'detailFallbackSearchResult':
        # postSearchResult routes the fallback channel through the main Handler.
        return ['handler.post', 'setValue:' + ABSXML]
    return ['postValue:' + ABSXML]


def url_parts(urls):
    """absXml splits on '#' with no limit; java.util split drops trailing empty pieces here."""
    if '#' in urls:
        parts = urls.split('#')
        while parts and parts[-1] == '':
            parts.pop()
        return parts
    return [urls]


def beans_for(urls):
    """Each piece splits into at most two fields on '$'; a single field is numbered."""
    beans = []
    for part in url_parts(urls):
        if '$' in part:
            head, tail = part.split('$', 1)
            beans.append([head, tail])
        else:
            beans.append([str(len(beans) + 1), part])
    return beans


def absxml_structure(case):
    key, token = case['sourceKey'], case['searchToken']
    videos = []
    for spec in case.get('videos') or []:
        infos = [dict(urls=urls, beanListNull=False, beans=beans_for(urls))
                 for urls in spec.get('urls') or []]
        videos.append(dict(name=spec.get('name'), sourceKey=key, urlBeanNull=False, infoList=infos))
    return dict(present=True, sourceKey=key, searchToken=token, movieNull=False,
                videoListNull=False, videos=videos)


def parse_expected(case):
    entry, key, token = case['entry'], case['sourceKey'], case['searchToken']
    if entry == 'absXml':
        return dict(events=[], requests=[], result=None, structure=absxml_structure(case))
    if entry == 'tryMinifyJson':
        text = (case.get('body') or '').strip()
        # Gson re-serialises a parseable document; the catch block returns the trimmed input.
        return dict(events=[], requests=[], result=None,
                    ret=FIXTURE_MINIFY_RESULT if text == FIXTURE_MINIFY.strip() else text)
    if entry == 'postSearchResult':
        fixture = case.get('videos') or []
        if case.get('nullResult'):
            return dict(events=['postValue:null'], requests=[], result=None)
        # postSearchResult itself never posts a RefreshEvent: the fallback channel goes
        # through the main Handler, every other channel is a plain postValue.
        events = ['handler.post', 'setValue:' + ABSXML] if case['target'] == 'detailFallbackSearchResult' \
            else ['postValue:' + ABSXML]
        return dict(events=events, requests=[],
                    result=dict(sourceKey=case.get('fixtureSourceKey'), searchToken=None,
                                movieNull=False, videoCount=len(fixture)))
    if entry == 'postEmptySearchResult':
        return dict(events=channel_publish(case, key, token, -1), requests=[],
                    result=empty_result(key, token))

    body = case.get('body')
    is_xml = entry.startswith('xml')
    used_token = '' if entry.endswith('3') else token
    parsed = body == FIXTURE_XML if is_xml else body in (FIXTURE_BODY, FIXTURE_BODY_NO_URLS)
    if parsed:
        return dict(events=['apiConfig.getSource:' + key] + channel_publish(case, key, used_token, 2),
                    requests=[], retClass='AbsXml',
                    result=dict(sourceKey=key, searchToken=used_token, movieNull=False, videoCount=2))
    if case['target'] in SEARCH_CHANNELS:
        return dict(events=channel_publish(case, key, used_token, -1), requests=[], retClass='null',
                    result=empty_result(key, used_token))
    if case['target'] == 'detailResult':
        # The catch block only stamps the source key on the detail channel.
        return dict(events=['postValue:' + ABSXML], requests=[], retClass='null',
                    result=dict(sourceKey=key, searchToken=None, movieNull=True, videoCount=-1))
    return dict(events=['postValue:null'], requests=[], result=None, retClass='null')


def is_spider(source):
    """build.20 also routes nodejs sources (a /spider/ API path, not a URL) to the spider branch."""
    api = source.get('api') or ''
    return source['type'] == 3 or (api.startswith('/spider/') and '://' not in api)


def expected(case):
    if case['entry'] in PARSE_ENTRIES:
        return parse_expected(case)
    source = next((item for item in case['sources'] if item['key'] == case['sourceKey']), None)
    key, token = case['sourceKey'], case['searchToken']
    events, requests = ['apiConfig.getSource:' + key], []

    if source is None:
        return dict(events=events + publish(case, key, token, -1), requests=requests,
                    result=empty_result(key, token))

    kind = source['type']
    if is_spider(source):
        events += ['apiConfig.getCSP:' + key, 'spider.searchContent:%s:false' % case['word']]
        if case.get('spiderThrows') or not case.get('spiderResult'):
            # getSearch replays an empty Spider payload as an empty body through json(...).
            extra, result = parse_failure(case, key, token)
            return dict(events=events + extra, requests=requests, result=result)
        events += ['apiConfig.getSource:' + key] + publish(case, key, token, 2)
        return dict(events=events, requests=requests,
                    result=dict(sourceKey=key, searchToken=token, movieNull=False, videoCount=2))

    if kind not in (0, 1, 4):
        return dict(events=events + publish(case, key, token, -1), requests=requests,
                    result=empty_result(key, token))

    requests.extend(request_block(case))
    if case.get('httpThrows') or (case.get('httpCode') or 200) >= 400:
        return dict(events=events + publish(case, key, token, -1), requests=requests,
                    result=empty_result(key, token))

    body = case.get('httpBody')
    if body is None:
        # convertResponse throws IllegalStateException("网络请求错误") when body() is null,
        # so OkGo reports the request as failed and the callback publishes an empty result.
        return dict(events=events + publish(case, key, token, -1), requests=requests,
                    result=empty_result(key, token))

    events.append('body.string')
    if kind == 4:
        # $18$1.onSuccess hands the body to json(...); its onError publishes an empty result.
        if body == FIXTURE_BODY:
            events.append('apiConfig.getSource:' + key)
            events += publish(case, key, token, 2)
            return dict(events=events, requests=requests,
                        result=dict(sourceKey=key, searchToken=token, movieNull=False, videoCount=2))
        extra, result = parse_failure(case, key, token)
        return dict(events=events + extra, requests=requests, result=result)

    if kind == 0:
        if body == FIXTURE_XML:
            events.append('apiConfig.getSource:' + key)
            events += publish(case, key, token, 2)
            return dict(events=events, requests=requests,
                        result=dict(sourceKey=key, searchToken=token, movieNull=False, videoCount=2))
        extra, result = parse_failure(case, key, token)
        return dict(events=events + extra, requests=requests, result=result)

    if body in ('', 'not-json'):
        # Gson returns null for an empty document and throws on malformed JSON; toAbsXml then fails.
        extra, result = parse_failure(case, key, token)
        return dict(events=events + extra, requests=requests, result=result)
    # A parsed document always yields a Movie: a missing or empty list is zero videos, not a failure.
    videos = 0 if body in ('{"code":200,"msg":"ok"}', '{"code":200,"msg":"ok","list":[]}') else 2
    events.append('apiConfig.getSource:' + key)
    events += publish(case, key, token, videos)
    return dict(events=events, requests=requests,
                result=dict(sourceKey=key, searchToken=token, movieNull=False, videoCount=videos))


def normalise(observation):
    # Diagnostic logger output carries wall-clock timings, so it is not part of the seam contract.
    events = [event for event in observation.get('events', []) if not event.startswith('log.')]
    view = dict(events=events, requests=observation.get('requests', []))
    result = observation.get('result')
    if observation.get('exception'):
        view['exception'] = observation['exception']
    if isinstance(result, dict):
        view['result'] = dict(sourceKey=result.get('sourceKey'), searchToken=result.get('searchToken'),
                              movieNull=result.get('movieNull'),
                              videoCount=result.get('videoCount'))
    else:
        view['result'] = None
    for key in ('ret', 'retClass', 'structure'):
        if key in observation:
            view[key] = observation[key]
    return view


def replay_paths(out, label):
    fixture = out.parent / (label + '-fixtures.json')
    result = out.parent / (label + '-results.json')
    origins = out.parent / (label + '-origins.json')
    return fixture, result, origins


def prepare_replay(out, label, cases):
    if out.exists():
        import shutil
        shutil.rmtree(out)
    fixture, result, origins = replay_paths(out, label)
    for stale in (result, origins):
        stale.unlink(missing_ok=True)
    fixture.write_text(json.dumps(cases, ensure_ascii=False, separators=(',', ':')) + '\n')
    return fixture, result, origins


def validate_origins(origins, expected_jar):
    require(isinstance(origins, dict) and origins.get('targetOriginsVerified') is True,
            'SearchHarness did not verify target origins')
    actual = origins.get('origins')
    require(isinstance(actual, dict) and set(actual) == set(TARGET_CLASSES),
            'SearchHarness target origin set differs')
    expected = Path(expected_jar).resolve()
    for name in TARGET_CLASSES:
        require(Path(actual[name]).resolve() == expected,
                'Target origin differs for ' + name + ': ' + str(actual[name]))
    return True


def manifest_inputs(reference_dex, candidate_dex, apk):
    return dict(referenceDexSha256=sha(reference_dex),
                candidateDexSha256=sha(candidate_dex),
                dependencyApkSha256=sha(apk))


def new_manifest(inputs):
    return dict(schema=MANIFEST_SCHEMA, inputs=dict(inputs), artifacts={})


def verify_manifest(manifest, inputs):
    require(isinstance(manifest, dict) and manifest.get('schema') == MANIFEST_SCHEMA,
            'Resume work manifest has an unsupported format')
    saved = manifest.get('inputs')
    require(isinstance(saved, dict), 'Resume work manifest has no input binding')
    if saved != inputs:
        changed = sorted(key for key in set(saved) | set(inputs) if saved.get(key) != inputs.get(key))
        require(False, 'Resume inputs differ from work directory: ' + ', '.join(changed))
    artifacts = manifest.get('artifacts')
    require(isinstance(artifacts, dict), 'Resume work manifest has no artifact table')
    return artifacts


def save_manifest(path, manifest):
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')


def load_manifest(work, inputs):
    path = work / MANIFEST_NAME
    require(path.is_file(), 'Resume requires an input-bound work manifest: ' + str(path))
    manifest = json.loads(path.read_text())
    verify_manifest(manifest, inputs)
    return manifest


def artifact_reusable(artifacts, name, dex_sha, jar, tree_dir):
    record = artifacts.get(name)
    if not isinstance(record, dict) or record.get('dexSha256') != dex_sha:
        return False
    if not jar.is_file() or not tree_dir.is_dir():
        return False
    return record.get('jarSha256') == sha(jar)


def record_artifact(manifest, path, name, dex_sha, jar, **extra):
    record = dict(dexSha256=dex_sha, jarSha256=sha(jar))
    record.update(extra)
    manifest['artifacts'][name] = record
    save_manifest(path, manifest)


def replay_jars(core, libraries):
    return [Path(core['jar']), Path(libraries['jar'])]


def validate_replay_binding(side, core, dex_sha, expected_jar):
    require(core.get('dexSha256') == dex_sha,
            side + ' core conversion is bound to another DEX')
    require(Path(core['jar']).resolve() == Path(expected_jar).resolve(),
            side + ' replay uses a different JAR than its converted DEX')
    require(Path(core['jar']).is_file(), side + ' converted JAR is missing')


def replay_binding(dex_sha, jar, origins_verified):
    require(origins_verified is True, 'Target origins were not verified')
    require(Path(jar).is_file(), 'Converted JAR is missing: ' + str(jar))
    return dict(dexSha256=dex_sha, jarSha256=sha(jar), targetOriginsVerified=True)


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


class Runner(sourcebean.Runner):
    def javac(self, args, label):
        return self.run([self.tools['javac'], '--release', '8', '-encoding', 'UTF-8'] + list(args), label)

    def run_frame(self, converted, out, mode='interface-static'):
        args = [self.tools['java'], '-cp', self.frame_cp, 'FrameFix', converted, out]
        if mode:
            args.append(mode)
        self.run(args, 'frames')
        return out


def convert_dex(runner, dex, out, label):
    out.mkdir(parents=True, exist_ok=False)
    tree = runner.disassemble(dex, out / 'all-smali', label + '-all')
    converted = out / 'converted.jar'
    runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', converted, dex], label + '-dex2jar')
    require(not list(out.glob('*error*.zip')), 'dex2jar error archive: ' + label)
    expected, renamed = sourcebean.converted_inventory(tree)
    sourcebean.check_jar_classes(converted, expected)
    jar = runner.run_frame(converted, out / 'actual.jar')
    sourcebean.check_jar_classes(jar, expected)
    return dict(jar=jar, tree=tree, classCount=len(expected), renamed=renamed, dexSha256=sha(dex))


def convert_or_reuse(runner, dex, out, label, name, manifest, manifest_path, reuse):
    dex_sha = sha(dex)
    tree_dir = out / 'all-smali'
    jar = out / 'actual.jar'
    artifacts = manifest['artifacts']
    record = artifacts.get(name)
    if record is not None:
        require(isinstance(record, dict) and record.get('dexSha256') == dex_sha,
                'Work artifact %s is bound to another DEX' % name)
    if reuse and artifact_reusable(artifacts, name, dex_sha, jar, tree_dir):
        tree = sourcebean.read_tree(tree_dir)
        expected, renamed = sourcebean.converted_inventory(tree)
        sourcebean.check_jar_classes(jar, expected)
        return dict(jar=jar, tree=tree, classCount=len(expected), renamed=renamed, dexSha256=dex_sha)
    if out.exists():
        import shutil
        shutil.rmtree(out)
    converted = convert_dex(runner, dex, out, label)
    record_artifact(manifest, manifest_path, name, converted['dexSha256'], converted['jar'])
    return converted


def extract_libraries(runner, apk, out, provided):
    out.mkdir(parents=True, exist_ok=False)
    dex = out / 'classes2.dex'
    with zipfile.ZipFile(apk) as archive:
        dex.write_bytes(archive.read('classes2.dex'))
    available = [line.strip()[1:-1] for line in
                 runner.run([runner.tools['baksmali'], 'list', 'classes', str(dex)], 'lib-list').splitlines()
                 if line.strip().startswith('L')]
    selected = {owner for owner in available if owner.startswith(LIB_PREFIXES)}
    require(selected, 'No library classes found in the pinned APK')
    skipped = ('android/', 'androidx/', 'kotlin/', 'kotlinx/', 'okhttp3/', 'okio/', 'java/', 'javax/', 'org/json/')
    tree = None
    for attempt in range(3):
        tree = out / ('smali-' + str(attempt))
        runner.run([runner.tools['baksmali'], 'disassemble', str(dex), '--classes',
                    ','.join('L' + owner + ';' for owner in sorted(selected)), '-o', str(tree), '-j', '2'],
                   'lib-select-' + str(attempt))
        text = sourcebean.read_tree(tree)
        require(set(text) == selected, 'Library selection differs from the disassembled set')
        extra = set()
        for owner in selected:
            for name in TYPED.findall(text[owner]):
                if name in selected or name in provided or name not in available:
                    continue
                if name.startswith(skipped):
                    continue
                extra.add(name)
        if not extra:
            break
        selected |= extra
    else:
        raise ValueError('Library closure did not settle')
    actual = sourcebean.read_tree(tree)
    require(set(actual) == selected, 'Final library set differs from the disassembled set')
    converted = out / 'converted.jar'
    runner.run([runner.tools['smali'], 'assemble', str(tree), '-o', str(out / 'libs.dex'), '-j', '2'], 'lib-smali')
    runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', converted, out / 'libs.dex'], 'lib-dex2jar')
    require(not list(out.glob('*error*.zip')), 'dex2jar error archive for libraries')
    expected, _ = sourcebean.converted_inventory(actual)
    sourcebean.check_jar_classes(converted, expected)
    # Gson/XStream interfaces carry static members, so the library jar needs version 52 with frames.
    jar = runner.run_frame(converted, out / 'libs.jar', 'interface-static8')
    sourcebean.check_jar_classes(jar, expected)
    return dict(jar=jar, classCount=len(expected), dexSha256=sha(dex), owners=sorted(selected))


def libraries_or_reuse(runner, apk, out, provided, manifest, manifest_path, reuse):
    name = 'libraries'
    provided_sha = hashlib.sha256('\n'.join(sorted(provided)).encode('utf-8')).hexdigest()
    jar = out / 'libs.jar'
    dex = out / 'classes2.dex'
    tree_dir = out / 'smali-0'
    artifacts = manifest['artifacts']
    record = artifacts.get(name)
    if record is not None:
        require(isinstance(record, dict) and record.get('providedSha256') == provided_sha,
                'Library conversion is bound to another core class set')
    if reuse and dex.is_file() and artifact_reusable(artifacts, name, sha(dex), jar, tree_dir):
        actual = sourcebean.read_tree(tree_dir)
        expected, _ = sourcebean.converted_inventory(actual)
        sourcebean.check_jar_classes(jar, expected)
        return dict(jar=jar, classCount=len(expected), dexSha256=record['dexSha256'],
                    owners=sorted(actual))
    if out.exists():
        import shutil
        shutil.rmtree(out)
    result = extract_libraries(runner, apk, out, provided)
    record_artifact(manifest, manifest_path, name, result['dexSha256'], result['jar'],
                    providedSha256=provided_sha)
    return result


def compile_harness(runner, work, classpath, json_jar):
    classes = work / 'harness-classes'
    if classes.exists():
        import shutil
        shutil.rmtree(classes)
    classes.mkdir(parents=True)
    sources = sorted(str(path) for path in HARNESS.rglob('*.java'))
    require(sources, 'No harness sources found')
    runner.javac(['-cp', os.pathsep.join((classpath, str(json_jar))), '-d', str(classes)] + sources, 'javac-harness')
    return classes


def replay(runner, classes, jars, cases, out, label, json_jar, expected_core_jar=None):
    fixture, result_path, origins_path = prepare_replay(out, label, cases)
    command = [runner.tools['java'], '-ea', '-Xmx512m', '-cp',
               os.pathsep.join([str(classes)] + [str(jar) for jar in jars] + [str(json_jar)]),
               'SearchHarness', str(fixture), str(result_path)]
    if expected_core_jar is not None:
        command += [str(expected_core_jar), str(origins_path)]
    runner.run(command, label + '-jvm')
    require(result_path.is_file(), 'SearchHarness result file is missing: ' + str(result_path))
    observations = json.loads(result_path.read_text())
    require(isinstance(observations, list), 'SearchHarness result is not a case list')
    verified = None
    if expected_core_jar is not None:
        require(origins_path.is_file(), 'SearchHarness origin report is missing')
        verified = validate_origins(json.loads(origins_path.read_text()), expected_core_jar)
    return observations, fixture, verified


def compare(cases, reference, candidate):
    check_results(cases, reference, candidate)
    failures, assertions = [], 0
    for case, ref, cand in zip(cases, reference, candidate):
        for key, value in expected(case).items():
            assertions += 1
            if normalise(ref).get(key) != value:
                failures.append(dict(case=case['name'], kind='reference-expectation', field=key,
                                     expected=value, actual=normalise(ref).get(key)))
        assertions += 1
        if normalise(ref) != normalise(cand):
            failures.append(dict(case=case['name'], kind='differential',
                                 reference=normalise(ref), candidate=normalise(cand)))
    return failures, assertions


def case_rows(cases, reference, candidate):
    check_results(cases, reference, candidate)
    return [dict(name=case['name'], expected=expected(case),
                 observed=normalise(reference[index]),
                 candidateObserved=normalise(candidate[index]))
            for index, case in enumerate(cases)]


def mutate(tree, kind):
    owner, old, new = MUTANTS[kind]
    text = tree[owner]
    for anchor_old, anchor_new in [(old, new)] + list(MUTANT_ALTERNATES.get(kind, ())):
        if text.count(anchor_old) == 1:
            changed = dict(tree)
            changed[owner] = text.replace(anchor_old, anchor_new)
            return changed
    require(False, 'Mutation anchor is not unique: ' + kind)


def single_owner_tree(tree, owner):
    return {owner: tree[owner]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dex', 'work', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--candidate-dex', type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--negatives', action='store_true')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--nodejs-cases', action='store_true',
                        help='Add the build.20 nodejs-source cases (opt-in; the frozen build.13 contract has 51 cases)')
    parser.add_argument('--expected-reference-sha256',
                        help='Expected reference core SHA-256; overrides the frozen S1-0 constant for phase-2 replay')
    args = parser.parse_args(argv)
    spec = importlib.util.spec_from_file_location('search_build_settings', ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    settings = build.load_settings(args.config)
    reference_dex, work, report_path = args.reference_dex.resolve(), args.work.resolve(), args.report.resolve()
    candidate_dex = args.candidate_dex.resolve() if args.candidate_dex else reference_dex
    require(reference_dex.is_file() and candidate_dex.is_file(), 'Both DEX inputs must exist')
    require(sha(reference_dex) == (args.expected_reference_sha256 or REFERENCE_SHA),
            'Reference DEX is not the frozen core DEX')
    require(args.resume or not work.exists(), 'Work directory must be new: ' + str(work))
    require(not report_path.exists(), 'Report must be new: ' + str(report_path))
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'In-tree intermediates belong in build/')
    apk = settings['inputs']['host']
    inputs = manifest_inputs(reference_dex, candidate_dex, apk)
    manifest_path = work / MANIFEST_NAME
    resume_existing = args.resume and work.exists()
    if resume_existing:
        manifest = load_manifest(work, inputs)
    else:
        work.mkdir(parents=True, exist_ok=args.resume)
        manifest = new_manifest(inputs)
        save_manifest(manifest_path, manifest)
    (work / 'logs').mkdir(exist_ok=True)
    (work / 'tmp').mkdir(exist_ok=True)
    runner = Runner(settings, work)
    report = dict(status='FAIL', referenceDexSha256=sha(reference_dex), candidateDexSha256=sha(candidate_dex),
                  dependencyApkSha256=sha(apk), deviceTestsExecuted=False, networkExecuted=False,
                  pluginExecuted=False, boundaries=[
                      'Only the core search seam executes real DEX bytecode; Android, OkGo/OkHttp, LiveData, Handler, EventBus and RefreshEvent are doubles.',
                      'Gson and XStream are the issued APK copies converted from classes2.dex; no third-party jar is substituted.',
                      'The reference and candidate sides are each converted from their own DEX; the candidate defaults to the reference DEX when omitted.',
                      'Each side runs only its own frame-fixed JAR, and SearchHarness checks the CodeSource of SourceViewModel/$17/$18/$18$1 against that side JAR.',
                      'No device, ART, real network, plugin provider, coroutine dispatcher or UI composition is exercised.',
                  ])
    try:
        frame_classes = work / 'frame-classes'
        frame_classes.mkdir(exist_ok=True)
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        runner.javac(['-cp', str(asm), '-d', str(frame_classes), str(HERE / 'jvm/FrameFix.java')], 'javac-frame-fix')
        runner.frame_cp = os.pathsep.join(map(str, (frame_classes, asm)))
        reference_core = convert_or_reuse(runner, reference_dex, work / 'core', 'core',
                                          'reference', manifest, manifest_path, resume_existing)
        candidate_core = convert_or_reuse(runner, candidate_dex, work / 'candidate-core', 'candidate-core',
                                          'candidate', manifest, manifest_path, resume_existing)
        provided = set(reference_core['tree']) | set(candidate_core['tree'])
        libraries = libraries_or_reuse(runner, apk, work / 'libraries', provided,
                                       manifest, manifest_path, resume_existing)
        reference_jar = work / 'core' / 'actual.jar'
        candidate_jar = work / 'candidate-core' / 'actual.jar'
        validate_replay_binding('reference', reference_core, sha(reference_dex), reference_jar)
        validate_replay_binding('candidate', candidate_core, sha(candidate_dex), candidate_jar)
        reference_jars = replay_jars(reference_core, libraries)
        candidate_jars = replay_jars(candidate_core, libraries)
        require(reference_jars[0].resolve() != candidate_jars[0].resolve(),
                'Reference and candidate cannot replay the same JAR')
        classpath = os.pathsep.join(map(str, (libraries['jar'], reference_core['jar'])))
        json_jar = settings['libraries']['json']
        classes = compile_harness(runner, work, classpath, json_jar)
        cases = build_cases(nodejs=args.nodejs_cases)
        reference, fixture, reference_origins = replay(
            runner, classes, reference_jars, cases, work / 'reference', 'reference', json_jar,
            expected_core_jar=reference_jar)
        candidate, _, candidate_origins = replay(
            runner, classes, candidate_jars, cases, work / 'candidate', 'candidate', json_jar,
            expected_core_jar=candidate_jar)
        failures, assertions = compare(cases, reference, candidate)
        report.update(caseCount=len(cases), assertionCount=assertions, fixtureSha256=sha(fixture),
                      coreClassCount=reference_core['classCount'], libraryClassCount=libraries['classCount'],
                      libraryOwners=libraries['owners'], failures=failures,
                      replays=dict(
                          reference=replay_binding(sha(reference_dex), reference_jar, reference_origins),
                          candidate=replay_binding(sha(candidate_dex), candidate_jar, candidate_origins)),
                      cases=case_rows(cases, reference, candidate))
        if args.negatives:
            controls = []
            for kind in MUTANTS:
                target_owner = MUTANTS[kind][0]
                tree = single_owner_tree(reference_core['tree'], target_owner)
                mutant = mutate(tree, kind)
                directory = work / ('mutant-' + kind)
                directory.mkdir()
                smali = directory / 'smali'
                smali.mkdir()
                (smali / (target_owner + '.smali')).parent.mkdir(parents=True, exist_ok=True)
                (smali / (target_owner + '.smali')).write_text(mutant[target_owner])
                dex = directory / 'mutant.dex'
                runner.run([runner.tools['smali'], 'assemble', str(smali), '-o', str(dex), '-j', '2'], 'mutant-smali-' + kind)
                converted = directory / 'converted.jar'
                runner.run([runner.tools['bash'], runner.tools['dex2jar'], '--force', '-o', converted, dex], 'mutant-dex2jar-' + kind)
                require(not list(directory.glob('*error*.zip')), 'dex2jar error archive: ' + kind)
                jar = runner.run_frame(converted, directory / 'actual.jar')
                observed, _, _ = replay(runner, classes, [jar] + reference_jars, cases,
                                        directory / 'run', 'mutant-' + kind, json_jar)
                diverged = [case['name'] for index, case in enumerate(cases)
                            if normalise(observed[index]) != normalise(reference[index])]
                require(diverged, 'Negative control survived: ' + kind)
                controls.append(dict(name=kind, detected=True, divergedCases=diverged[:6],
                                     divergedCount=len(diverged)))
            report['negativeControls'] = controls
        report['status'] = 'FAIL' if failures else 'PASS'
        require(not failures, 'Search regression: ' + str(len(failures)) + ' failed comparisons')
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['commands'] = runner.commands
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'caseCount': report.get('caseCount'),
                      'assertionCount': report.get('assertionCount'), 'report': str(report_path)},
                     ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
