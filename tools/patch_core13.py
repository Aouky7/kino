#!/usr/bin/env python3
"""Build core13 from pinned routing and the reviewed source-owned core models.

The fixed upstream core retains Room, UI contracts and metadata; only the
reviewed collection/history seams and SourceBean model are overlaid.
Packaging and signing stay with the caller.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'mpv-channel')]
from rewrite_dex import patch_smali
from package_subtitles import dex_facts

INPUT_SHA = {
    'original': '37626c5ab1faf9e43d6412f07f35544231f4193dc065a7473f97976e94e4bb3f',
    'own': 'c33ce020779b18c1e95860dc74c84bf5c8c2f72cb208663247365086f0083fef',
    'upstream': '2d0d7e14d7c05a28355123b9f07d7fc409cbefab858f9ddcba3713bc6e197e29',
}
PREFIX = 'com/github/tvbox/osc/'
EXPECTED_METHODS = {
    PREFIX + 'util/PlayerHelper.smali': {
        'getPlayersInfo()Ljava/util/HashMap;',
        'updateCfg(Lxyz/doikki/videoplayer/player/VideoView;)V',
        'updateCfg(Lxyz/doikki/videoplayer/player/VideoView;Lorg/json/JSONObject;I)V',
    },
    PREFIX + 'bean/LivePlayerManager.smali': {
        'changeLivePlayerType(Lxyz/doikki/videoplayer/player/VideoView;I)V',
        'getLivePlayerType()I',
        'switchLivePlayer(Lxyz/doikki/videoplayer/player/VideoView;)Z',
    },
}
METHOD = re.compile(r'^\.method [^\n]+\n.*?^\.end method$', re.M | re.S)
FIELD = re.compile(r'^\.field ([^\n]*?)([A-Za-z$0-9_]+):(\S+)$', re.M)
# Kotlin marks captured values of an anonymous class as `public final synthetic`;
# javac never emits ACC_SYNTHETIC for a source-declared field, so the flag is
# restored from the frozen reference class instead of the compiled class.
CAPTURED_FIELD = re.compile(r'^(this\$\d+|val\$[A-Za-z$0-9_]+)$')
TRACK_CLASSES = [PREFIX + 'player/' + name + '.smali' for name in ('TrackInfo', 'TrackInfoBean')]
MODEL = PREFIX + 'cache/VodCollect.smali'
STORE = PREFIX + 'cache/VodCollectStore.smali'
HISTORY_MODEL = PREFIX + 'cache/VodRecord.smali'
HISTORY_STORE = PREFIX + 'cache/VodHistoryStore.smali'
FACADE = PREFIX + 'cache/RoomDataManger.smali'
COLLECT_METHODS = {
    'insertVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V': 2,
    'deleteVodCollect(I)V': 1,
    'deleteVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V': 2,
    'deleteVodCollectAll()V': 0,
}
HISTORY_METHODS = {
    'getVodInfo(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/VodInfo;': 3,
    'saveHistory(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V': 4,
    'removeSameNameVodRecords(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V': 4,
}
COLLECTION_JAVA_SOURCES = {name: 'core-src/java/' + name[:-6] + '.java' for name in (MODEL, STORE)}
HISTORY_JAVA_SOURCES = {name: 'core-src/java/' + name[:-6] + '.java' for name in (HISTORY_MODEL, HISTORY_STORE)}
SOURCE_BEAN = PREFIX + 'bean/SourceBean.smali'
SOURCE_BEAN_JAVA_SOURCES = {SOURCE_BEAN: 'core-src/java/' + SOURCE_BEAN[:-6] + '.java'}
SEARCH_OWNER = PREFIX + 'viewmodel/SourceViewModel.smali'
PLAYABLEDETAIL_METHOD = 'hasPlayableDetail(Lcom/github/tvbox/osc/bean/AbsXml;)Z'
PLAYABLEDETAIL_METHODS = {PLAYABLEDETAIL_METHOD}
SEARCH_METHODS = {
    'getSearch(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;)V',
    'getDetailFallbackSearch(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V',
    # S1-6 callback result and json(...)/xml(...) parse chain.
    'json(Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/AbsXml;',
    'json(Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/AbsXml;',
    'xml(Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/AbsXml;',
    'xml(Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/AbsXml;',
    'absXml(Lcom/github/tvbox/osc/bean/AbsXml;Ljava/lang/String;Ljava/lang/String;)V',
    'tryMinifyJson(Ljava/lang/String;)Ljava/lang/String;',
    'postSearchResult(Landroidx/lifecycle/MutableLiveData;Lcom/github/tvbox/osc/bean/AbsXml;)V',
    'postEmptySearchResult(Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;Ljava/lang/String;)V',
}
SEARCH_DECLARED = SEARCH_METHODS | {
    '<init>()V', '<clinit>()V',
    'safe(Ljava/lang/String;)Ljava/lang/String;',
    'trace(Ljava/lang/String;Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;Ljava/lang/String;)V',
    'checkPush(Lcom/github/tvbox/osc/bean/AbsXml;)Lcom/github/tvbox/osc/bean/AbsXml;',
    'checkThunder(Lcom/github/tvbox/osc/bean/AbsXml;I)V',
    'summarizeXml(Lcom/github/tvbox/osc/bean/AbsXml;)Ljava/lang/String;',
    'getFixUrlDirect(Ljava/lang/String;)Ljava/lang/String;',
    # Delayed migration: compiled with the search owner, spliced after VodInfo.
    PLAYABLEDETAIL_METHOD,
}
SEARCH_COMPILE_ONLY = SEARCH_DECLARED - SEARCH_METHODS - PLAYABLEDETAIL_METHODS
# S1-6 callback owners: the frozen anonymous classes keep their shell, fields and
# constructor; only the response/run bodies are spliced from the Java sources.
SEARCH_CALLBACK_METHODS = {
    PREFIX + 'viewmodel/SourceViewModel$17.smali': {
        'convertResponse(Lokhttp3/Response;)Ljava/lang/String;',
        'onError(Lcom/lzy/okgo/model/Response;)V',
        'onSuccess(Lcom/lzy/okgo/model/Response;)V',
    },
    PREFIX + 'viewmodel/SourceViewModel$18.smali': {'run()V'},
    PREFIX + 'viewmodel/SourceViewModel$18$1.smali': {
        'convertResponse(Lokhttp3/Response;)Ljava/lang/String;',
        'onError(Lcom/lzy/okgo/model/Response;)V',
        'onSuccess(Lcom/lzy/okgo/model/Response;)V',
    },
}
SEARCH_OWNERS = {SEARCH_OWNER: SEARCH_METHODS, **SEARCH_CALLBACK_METHODS}
SEARCH_MIGRATED = {('L' + owner[:-6] + ';->' + name) for owner, targets in SEARCH_OWNERS.items()
                   for name in targets}
SEARCH_JAVA_SOURCES = {owner: 'core-src/java/' + owner[:-6] + '.java' for owner in SEARCH_OWNERS}
SEARCH_SOURCE_INDEX = {owner: order for order, owner in enumerate(SEARCH_OWNERS)}
SEARCH_OWNER_SHAPE = 'core-src/compile-stubs/com/github/tvbox/osc/viewmodel/SourceViewModelShape.java'
SEARCH_STUBS = tuple('core-src/compile-stubs/' + path for path in (
    'android/os/Handler.java', 'android/text/TextUtils.java',
    'androidx/lifecycle/MutableLiveData.java', 'androidx/lifecycle/ViewModel.java',
    'com/github/catvod/crawler/Spider.java',
    PREFIX + 'api/ApiConfig.java', PREFIX + 'bean/AbsJson.java', PREFIX + 'bean/AbsXml.java',
    PREFIX + 'bean/Movie.java', PREFIX + 'bean/Movie$Video.java', PREFIX + 'bean/Movie$Video$UrlBean.java',
    PREFIX + 'bean/Movie$Video$UrlBean$UrlInfo.java', PREFIX + 'bean/Movie$Video$UrlBean$UrlInfo$InfoBean.java',
    PREFIX + 'event/RefreshEvent.java', PREFIX + 'util/LOG.java',
    PREFIX + 'viewmodel/SourceViewModel$27.java', PREFIX + 'viewmodel/SourceViewModel$28.java',
    'com/google/gson/Gson.java', 'com/google/gson/JsonElement.java', 'com/google/gson/JsonParser.java',
    'com/google/gson/reflect/TypeToken.java',
    'com/lzy/okgo/OkGo.java', 'com/lzy/okgo/callback/AbsCallback.java', 'com/lzy/okgo/callback/Callback.java',
    'com/lzy/okgo/model/Response.java', 'com/lzy/okgo/request/GetRequest.java',
    'com/lzy/okgo/request/base/Request.java',
    'com/thoughtworks/xstream/XStream.java', 'com/thoughtworks/xstream/io/HierarchicalStreamDriver.java',
    'com/thoughtworks/xstream/io/xml/DomDriver.java',
    'okhttp3/Response.java', 'okhttp3/ResponseBody.java',
    'okio/$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.java',
    'org/greenrobot/eventbus/EventBus.java'))
JAVA_SOURCES = {**COLLECTION_JAVA_SOURCES, **HISTORY_JAVA_SOURCES, **SOURCE_BEAN_JAVA_SOURCES,
                **SEARCH_JAVA_SOURCES}
COMPILE_STUBS = tuple('core-src/compile-stubs/' + path for path in (
    PREFIX + 'bean/VodInfo.java', PREFIX + 'cache/VodCollectDao.java', PREFIX + 'cache/VodRecordDao.java',
    PREFIX + 'cache/RoomDataManger.java', PREFIX + 'cache/RoomDataManger$2.java',
    PREFIX + 'cache/RoomDataManger$4.java', PREFIX + 'data/AppDataBase.java',
    PREFIX + 'data/AppDataManager.java', 'com/google/gson/Gson.java', 'com/google/gson/JsonElement.java',
    'com/google/gson/reflect/TypeToken.java',
    'com/orhanobut/hawk/Hawk.java', 'android/text/TextUtils.java', 'androidx/lifecycle/LiveData.java',
    'androidx/room/RoomDatabase.java', 'androidx/room/migration/Migration.java',
    'androidx/sqlite/db/SupportSQLiteDatabase.java'))
# S1-10: the application Room database lifecycle facade. The main owner keeps its
# <clinit> and private constructor frozen; the two nested owners keep their
# constructors and enclosing metadata frozen. Only the reviewed member bodies are
# spliced from source.
APPDATA_OWNER = PREFIX + 'data/AppDataManager.smali'
APPDATA_MIGRATION = PREFIX + 'data/AppDataManager$1.smali'
APPDATA_CALLBACK = PREFIX + 'data/AppDataManager$2.smali'
APPDATA_METHODS = {
    APPDATA_OWNER: {
        'init()V',
        'get()Lcom/github/tvbox/osc/data/AppDataBase;',
        'dbPath()Ljava/lang/String;',
        'backup(Ljava/io/File;)Z',
        'restore(Ljava/io/File;)Z',
    },
    APPDATA_MIGRATION: {'migrate(Landroidx/sqlite/db/SupportSQLiteDatabase;)V'},
    APPDATA_CALLBACK: {
        'onCreate(Landroidx/sqlite/db/SupportSQLiteDatabase;)V',
        'onOpen(Landroidx/sqlite/db/SupportSQLiteDatabase;)V',
    },
}
APPDATA_OWNERS = APPDATA_METHODS
APPDATA_FROZEN_METHODS = {
    APPDATA_OWNER: {'<init>()V', '<clinit>()V'},
    APPDATA_MIGRATION: {'<init>(II)V'},
    APPDATA_CALLBACK: {'<init>()V'},
}
APPDATA_JAVA_SOURCES = {owner: 'core-src/java/' + owner[:-6] + '.java' for owner in APPDATA_OWNERS}
APPDATA_STUBS = tuple('core-src/compile-stubs/' + path for path in (
    PREFIX + 'data/AppDataBaseShape.java',
    'androidx/room/Room.java', 'androidx/room/RoomDatabase.java',
    'androidx/room/migration/Migration.java', 'androidx/sqlite/db/SupportSQLiteDatabase.java',
    PREFIX + 'base/App.java', PREFIX + 'util/FileUtils.java',
    'org/xwalk/core/$$ExternalSynthetic$kp$247fdc3553c8fbcc43585ba6542494ad.java'))
APPDATA_STUB_CLASSES = {
    PREFIX + 'data/AppDataBase', 'androidx/room/Room', 'androidx/room/RoomDatabase',
    'androidx/room/RoomDatabase$Builder', 'androidx/room/RoomDatabase$JournalMode',
    'androidx/room/RoomDatabase$Callback', 'androidx/room/migration/Migration',
    'androidx/sqlite/db/SupportSQLiteDatabase', PREFIX + 'base/App', PREFIX + 'util/FileUtils',
    'org/xwalk/core/$$ExternalSynthetic$kp$247fdc3553c8fbcc43585ba6542494ad'}
JAVA_SOURCES.update(APPDATA_JAVA_SOURCES)
# S1-11: HistoryHelper owns the search/API history and API-line helpers backed
# by Hawk. Every declared reference member (including <clinit>) compiles from
# Java; the javac-generated private constructor is compile scaffolding and is
# discarded while the frozen class shell, field and <source> metadata stay.
HISTORYHELPER_OWNER = PREFIX + 'util/HistoryHelper.smali'
HISTORYHELPER_METHODS = {
    '<clinit>()V',
    'setSearchHistory(Ljava/lang/String;)V',
    'clearSearchHistory()V',
    'setLiveApiHistory(Ljava/lang/String;)V',
    'setApiHistory(Ljava/lang/String;)V',
    'buildApiLine(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
    'getApiLineName(Ljava/lang/String;)Ljava/lang/String;',
    'getApiLineUrl(Ljava/lang/String;)Ljava/lang/String;',
    'mergeApiLines(Ljava/util/List;Ljava/util/List;)Ljava/util/ArrayList;',
    'clearApiLineList()V',
}
HISTORYHELPER_JAVA_SOURCE = 'core-src/java/' + HISTORYHELPER_OWNER[:-6] + '.java'
JAVA_SOURCES[HISTORYHELPER_OWNER] = HISTORYHELPER_JAVA_SOURCE
HISTORYHELPER_STUB = 'core-src/compile-stubs/com/orhanobut/hawk/Hawk.java'
# S1-12: complete Java source for RoomDataManger business methods. The two
# D8-generated lambda bridges keep their frozen bodies; every public method and
# <clinit> are compiled from source and spliced into the frozen class shell.
ROOMDATA_OWNER = FACADE
ROOMDATA_SOURCE_METHODS = {
    '<clinit>()V',
    'currentHistoryApi()Ljava/lang/String;',
    'deleteVodCollect(I)V',
    'deleteVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
    'deleteVodCollectAll()V',
    'getVodInfo(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/VodInfo;',
    'getVodInfoGson()Lcom/google/gson/Gson;',
    'getVodRecordName(Lcom/github/tvbox/osc/bean/VodInfo;)Ljava/lang/String;',
    'insertVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
    'insertVodRecord(Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
    'removeSameNameVodRecords(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
    'saveHistory(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
    'setVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;Z)V',
}
ROOMDATA_FROZEN_METHODS = {
    '$r8$lambda$kdFnrFZuvtm9gAt8hE5269Fujk0(ZLjava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
    '$r8$lambda$oGIzWxFQVFGXnchyW_rIXWwakDA(Lcom/github/tvbox/osc/data/AppDataBase;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
}
ROOMDATA_JAVA_SOURCE = 'core-src/java/' + ROOMDATA_OWNER[:-6] + '.java'
JAVA_SOURCES[ROOMDATA_OWNER] = ROOMDATA_JAVA_SOURCE
ROOMDATA_MODEL_SOURCES = (COLLECTION_JAVA_SOURCES[MODEL], HISTORY_JAVA_SOURCES[HISTORY_MODEL])
ROOMDATA_STUBS = tuple('core-src/compile-stubs/' + path for path in (
    PREFIX + 'bean/VodInfo.java', PREFIX + 'cache/VodCollectDao.java',
    PREFIX + 'cache/VodRecordDao.java', PREFIX + 'cache/VodCollectStore.java',
    PREFIX + 'cache/VodHistoryStore.java', PREFIX + 'cache/RoomDataManger$1.java',
    PREFIX + 'cache/$$ExternalSynthetic$kp$113ec91f8c0326b50903821e102e6c9f.java',
    PREFIX + 'cache/$$ExternalSynthetic$kp$c63fa0ff873f0af69e07720813413a61.java',
    PREFIX + 'data/AppDataBase.java', PREFIX + 'data/AppDataManager.java',
    'androidx/lifecycle/LiveData.java', 'androidx/room/RoomDatabase.java',
    'androidx/room/migration/Migration.java',
    'androidx/sqlite/db/SupportSQLiteDatabase.java',
    'com/google/gson/Gson.java', 'com/google/gson/JsonElement.java',
    'com/google/gson/GsonBuilder.java', 'com/google/gson/ExclusionStrategy.java',
    'com/orhanobut/hawk/Hawk.java'))
ROOMDATA_STUB_CLASSES = {
    'androidx/lifecycle/LiveData', 'androidx/room/RoomDatabase',
    'androidx/room/RoomDatabase$Builder', 'androidx/room/RoomDatabase$Callback',
    'androidx/room/RoomDatabase$JournalMode', 'androidx/room/migration/Migration',
    'androidx/sqlite/db/SupportSQLiteDatabase', PREFIX + 'bean/VodInfo',
    PREFIX + 'cache/$$ExternalSynthetic$kp$113ec91f8c0326b50903821e102e6c9f',
    PREFIX + 'cache/$$ExternalSynthetic$kp$c63fa0ff873f0af69e07720813413a61',
    PREFIX + 'cache/RoomDataManger$1', PREFIX + 'cache/VodCollectDao',
    PREFIX + 'cache/VodCollectStore', PREFIX + 'cache/VodHistoryStore',
    PREFIX + 'cache/VodRecordDao', PREFIX + 'data/AppDataBase',
    PREFIX + 'data/AppDataManager', 'com/google/gson/ExclusionStrategy',
    'com/google/gson/Gson', 'com/google/gson/GsonBuilder',
    'com/google/gson/JsonElement', 'com/orhanobut/hawk/Hawk',
}
VODINFO_OWNER = PREFIX + 'bean/VodInfo.smali'
VODINFO_METHODS = {'extractNumber(Ljava/lang/String;)I', 'isReverse(Ljava/util/List;)Z',
                   'reverse()V', 'setVideo(Lcom/github/tvbox/osc/bean/Movie$Video;)V'}
VODINFO_FROZEN = {'<init>()V', '<clinit>()V'}
JAVA_SOURCES[VODINFO_OWNER] = 'core-src/java/' + VODINFO_OWNER[:-6] + '.java'
VODINFO_STUB_CLASSES = {PREFIX + name for name in (
    'bean/Movie$Video', 'bean/Movie$Video$UrlBean', 'bean/Movie$Video$UrlBean$UrlInfo',
    'bean/Movie$Video$UrlBean$UrlInfo$InfoBean', 'bean/VodInfo$VodSeries',
    'bean/VodInfo$VodSeriesFlag', 'util/RegexUtils')}
VODINFO_STUBS = tuple('core-src/compile-stubs/' + name + '.java' for name in sorted(VODINFO_STUB_CLASSES))

# Frozen core baselines live beside the code, not in the cleanable out/ tree: the S1-0,
# S1-1 and S1-3 references were deleted once by an out/ cleanup on 2026-12-13 and had to be
# recovered from archived evidence. See reports/source-s1-8-20261213/frozen-baseline-restore.json.
S1_BASELINE_PATH = 'tools/baselines/core-route-s1.dex'
S1_HISTORY_BASELINE_PATH = 'tools/baselines/core-history-s1.dex'
S1_SOURCE_BEAN_BASELINE_PATH = 'tools/baselines/core-sourcebean-s1.dex'
S1_BASELINE_SHA = '2241016d0f1f30e6273110ce8f2abb54c1dc541cdef4a79c1961048b8bc8bced'
# The S1-1 byte artifact (bfcceff1…) was destroyed with its out/ tree. Its canonical content is
# preserved in S1_HISTORY_CANONICAL_PATH; the restored bytes below rebuild that artifact and were
# proven canonically identical (511/511 owners) before being pinned.
S1_HISTORY_BASELINE_SHA = '6f871f27f1440c89310fd8789a72ada5c55960d527caaf69944058881f8a2524'
S1_HISTORY_CANONICAL_PATH = 'tools/baselines/history-s1-canonical.json'
S1_HISTORY_CANONICAL_SHA = 'cdb363fa44efef0c0ec9d1eb6059d4c1043888239df7bbf4081320570860b8a2'
S1_HISTORY_CANONICAL_CLASS_COUNT = 511
S1_SOURCE_BEAN_BASELINE_SHA = 'a6e1c2d6877cf711adcc4374e8600cffe4ef737a42f7881c53fb31c817eb2051'
# S1-10 reference: the core build immediately before the AppData splice. The fresh
# `pre-appdata.dex` rebuild of every batch is compared to this frozen artifact by canonical
# Smali tree, because d8 does not reproduce bytes across runs.
S1_APPDATA_BASELINE_PATH = 'tools/baselines/core-appdata-s1.dex'
S1_APPDATA_BASELINE_SHA = '2ccace53de39aa3f300ee59ca946acc3bd05b1257db0e11093e4429776196dcf'
# S1-11 reference: the S1-10 final core immediately before the HistoryHelper
# splice. The fresh pre-historyhelper rebuild must canonically match it.
S1_HISTORYHELPER_BASELINE_PATH = 'tools/baselines/core-historyhelper-s1.dex'
S1_HISTORYHELPER_BASELINE_SHA = '3abcd9c6efc1a1bc8059be110d1807fbe8f97a63ecda381d8b99a82f065b8bc4'
# S1-12 reference: the S1-11 final core immediately before the RoomDataManger
# business-method splice. The fresh pre-roomdata rebuild must canonically match it.
S1_ROOMDATA_BASELINE_PATH = 'tools/baselines/core-roomdata-s1.dex'
S1_ROOMDATA_BASELINE_SHA = '3e95f2cc72bf6ee624fab9059cc97b44b9ba0b67a5a5e42314b231c9ec9208b0'
# S1-12 release13-s1-12e, before the four episode methods are replaced.
S1_VODINFO_BASELINE_PATH = 'tools/baselines/core-vodinfo-s1.dex'
S1_VODINFO_BASELINE_SHA = '9bcf0a3f21282525d833687dbad42d240e8a641cef92cf44825dd5b2acf4019f'
# S1-13 final core (512 owners), before hasPlayableDetail is replaced.
S1_PLAYABLEDETAIL_BASELINE_PATH = 'tools/baselines/core-playabledetail-s1.dex'
S1_PLAYABLEDETAIL_BASELINE_SHA = '43dadb8c514dcb970621c79e0ccf853729323a32d955de40979e7faa35515b75'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def text_sha(text):
    return digest(text.encode('utf-8'))


def methods(text):
    matches = list(METHOD.finditer(text))
    result = {m.group().splitlines()[0].split()[-1]: m for m in matches}
    require(len(result) == len(matches) == len(re.findall(r'^\.method\b', text, re.M)) ==
            len(re.findall(r'^\.end method\b', text, re.M)), 'Duplicate or incomplete Smali method')
    return result


def merge_class(original, own, upstream):
    """Keep the upstream class shell and non-conflicting methods byte for byte."""
    before, ours, theirs = (methods(t) for t in (original, own, upstream))
    require(before.keys() == ours.keys(), 'Own method declarations added or removed')
    require(METHOD.sub('', original) == METHOD.sub('', own), 'Own non-method content changed')
    changed = {}
    for identity in sorted(before):
        old, new = before[identity].group(), ours[identity].group()
        if old == new:
            continue
        require(old.splitlines()[0] == new.splitlines()[0], 'Own method declaration changed: ' + identity)
        require(identity in theirs, 'Upstream removed Own target: ' + identity)
        current = theirs[identity].group()
        require(current in (old, new), 'Three-way method conflict: ' + identity)
        changed[identity] = new
    merged = METHOD.sub(lambda m: changed.get(m.group().splitlines()[0].split()[-1], m.group()), upstream)
    return merged, changed


def read_tree(tree):
    result = {}
    for path in sorted(tree.rglob('*.smali')):
        require(path.is_file() and not path.is_symlink(), 'Smali must be a regular file: ' + str(path))
        name = path.relative_to(tree).as_posix()
        text = path.read_text(encoding='utf-8')
        owners = [row.split()[-1] for row in re.findall(r'^\.class ([^\n]+)$', text, re.M)]
        require(owners == ['L' + name[:-6] + ';'], 'Smali class/path mismatch: ' + name)
        methods(text)
        result[name] = text
    require(result, 'Empty Smali tree: ' + str(tree))
    return result


def normalize_tree(tree, signer):
    result, counts = {}, Counter()
    for name, text in tree.items():
        result[name], changed = patch_smali(text, signer)
        counts.update(changed)
    return result, dict(counts)


def merge_trees(original, own, upstream):
    require(original.keys() == own.keys(), 'Pinned Own core class set changed')
    merged, changed = dict(upstream), {}
    for name in sorted(original):
        if original[name] == own[name]:
            continue
        require(name in upstream, 'Upstream removed changed Own class: ' + name)
        merged[name], bodies = merge_class(original[name], own[name], upstream[name])
        if bodies:
            changed[name] = set(bodies)
    require(changed == EXPECTED_METHODS, 'Own routing change set differs from the six reviewed methods')
    for name in TRACK_CLASSES:
        require(original[name] == own[name] == upstream[name], 'Track API/body drift: ' + name)
    return merged, changed


def verify_readback(expected, actual):
    require(expected.keys() == actual.keys(), 'Actual DEX class set differs from staged sources')
    drift = sorted(name for name in expected if expected[name] != actual[name])
    require(not drift, 'Actual DEX Smali body differs: ' + ', '.join(drift[:8]))


def checked_inputs(inputs_dir):
    record_path = inputs_dir / 'input-record.json'
    record = json.loads(record_path.read_text(encoding='utf-8'))
    require(record.get('status') == 'PASS', 'Payload authentication preparation did not pass')
    result = {}
    for branch, expected in INPUT_SHA.items():
        path = inputs_dir / (branch + '-core/classes.dex')
        require(path.is_file() and digest(path.read_bytes()) == expected, 'Pinned core input changed: ' + branch)
        row = record['payloads'][branch + '-core']
        require(row.get('dexSha256') == expected and row.get('aesGcmVerified') is True and
                row.get('rsa_signature', row.get('rsaSignatureVerified')) is True,
                'Core authentication record differs: ' + branch)
        result[branch] = path
    return result, {'path': str(record_path), 'sha256': digest(record_path.read_bytes())}


def source_snapshot(root):
    expected = (set(JAVA_SOURCES.values()) | set(COMPILE_STUBS) | set(SEARCH_STUBS)
                | set(APPDATA_STUBS) | set(ROOMDATA_STUBS) | set(VODINFO_STUBS) | {SEARCH_OWNER_SHAPE})
    actual = {p.relative_to(root).as_posix() for p in (root / 'core-src').rglob('*.java')}
    require(actual == expected, 'Core Java/stub input set differs: ' + repr(sorted(actual ^ expected)))
    paths = expected | {'tools/patch_core13.py', 'tools/build.py', 'tools/build_host13.py',
                        'rewrite_dex.py', 'binary_patch.py', 'mpv-channel/package_subtitles.py',
                        'verify_dex_order.py'}
    return {name: digest((root / name).read_bytes()) for name in sorted(paths)}


def compile_sources(ctx, work, sources, model_owner, store_owner, label):
    root, java = Path(ctx.root), work / ('java-' + label)
    classes, stubs, model_classes = java / 'classes', java / 'stub-classes', java / 'model-classes'
    classes.mkdir(parents=True)
    stubs.mkdir()
    model_classes.mkdir()
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    android = ctx.tools['android']
    model_sources = [root / JAVA_SOURCES[name] for name in (MODEL, HISTORY_MODEL)]
    ctx.run([*common, '-bootclasspath', android, '-d', model_classes, *model_sources],
            'core13-javac-' + label + '-model-classpath')
    ctx.run([*common, '-bootclasspath', android, '-d', classes, root / sources[model_owner]],
            'core13-javac-' + label + '-model')
    stub_files = [root / name for name in COMPILE_STUBS]
    ctx.run([*common, '-bootclasspath', android, '-classpath', model_classes, '-d', stubs, *stub_files],
            'core13-javac-' + label + '-stubs')
    ctx.run([*common, '-bootclasspath', android, '-classpath', os.pathsep.join((str(classes), str(stubs), str(model_classes))),
             '-d', classes, root / sources[store_owner]], 'core13-javac-' + label + '-store')
    files = sorted(classes.rglob('*.class'))
    expected_owners = {p.relative_to(classes).with_suffix('.smali').as_posix() for p in files}
    require(expected_owners == {name.removeprefix('core-src/java/')[:-5] + '.smali' for name in sources.values()},
            'Core javac emitted an extra or missing ' + label + ' owner')
    expected_stubs = {name.removeprefix('core-src/compile-stubs/') for name in COMPILE_STUBS}
    stub_owners = {p.relative_to(stubs).with_suffix('.java').as_posix() for p in stubs.rglob('*.class')}
    nested_allowed = {name for name in stub_owners if name not in expected_stubs
                      and (Path(name).parent / (Path(name).stem.split('$', 1)[0] + '.java')).as_posix()
                      in expected_stubs}
    require(stub_owners - nested_allowed == expected_stubs,
            'Compile-only core stub class set differs')
    jars = []
    for folder, name in ((classes, label + '-source.jar'), (stubs, label + '-compile-stubs.jar')):
        jar = java / name
        with zipfile.ZipFile(jar, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(folder.rglob('*.class')):
                info = zipfile.ZipInfo(path.relative_to(folder).as_posix(), (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, path.read_bytes())
        jars.append(jar)
    dex_dir = work / (label + '-source-dex')
    dex_dir.mkdir()
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android, '--classpath', jars[1],
             '--output', dex_dir, jars[0]], 'core13-d8-' + label + '-sources')
    require({p.name for p in dex_dir.iterdir()} == {'classes.dex'}, 'Core source D8 emitted unexpected files')
    dex = (dex_dir / 'classes.dex').read_bytes()
    tree = work / (label + '-source-smali')
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree, dex_dir / 'classes.dex'],
            'core13-disassemble-' + label + '-sources')
    result = read_tree(tree)
    expected_smali = {name.removeprefix('core-src/java/')[:-5] + '.smali' for name in sources.values()}
    require(result.keys() == expected_smali, 'Core D8 contains a stub, nested or unrelated ' + label + ' owner')
    return result, dex_facts(dex, 'core-' + label + '-source'), {
        'owners': sorted('L' + name[:-6] + ';' for name in result),
        'sourceDexSha256': digest(dex), 'sourceJarSha256': digest(jars[0].read_bytes()),
        'compileStubJarSha256': digest(jars[1].read_bytes()),
        'classSha256': {p.relative_to(classes).as_posix(): digest(p.read_bytes()) for p in files},
        'compileOnlyStubsExcluded': True, 'sourceOwnerCount': len(sources),
    }


def compile_collect(ctx, work):
    return compile_sources(ctx, work, COLLECTION_JAVA_SOURCES, MODEL, STORE, 'collection')


def compile_history(ctx, work):
    return compile_sources(ctx, work, HISTORY_JAVA_SOURCES, HISTORY_MODEL, HISTORY_STORE, 'history')


def compile_sourcebean(ctx, work):
    java = work / 'java-sourcebean'
    classes = java / 'classes'
    classes.mkdir(parents=True)
    ctx.run([ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8',
             '-bootclasspath', ctx.tools['android'], '-d', classes,
             Path(ctx.root) / SOURCE_BEAN_JAVA_SOURCES[SOURCE_BEAN]], 'core13-javac-sourcebean')
    files = sorted(classes.rglob('*.class'))
    require([path.relative_to(classes).as_posix() for path in files] == [SOURCE_BEAN[:-6] + '.class'],
            'SourceBean javac emitted a nested, stub or unrelated owner')
    jar = java / 'sourcebean-source.jar'
    with zipfile.ZipFile(jar, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        info = zipfile.ZipInfo(SOURCE_BEAN[:-6] + '.class', (1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, files[0].read_bytes())
    dex_dir = work / 'sourcebean-source-dex'
    dex_dir.mkdir()
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', ctx.tools['android'],
             '--output', dex_dir, jar], 'core13-d8-sourcebean')
    require({path.name for path in dex_dir.iterdir()} == {'classes.dex'}, 'SourceBean D8 output differs')
    dex = (dex_dir / 'classes.dex').read_bytes()
    tree = work / 'sourcebean-source-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree, dex_dir / 'classes.dex'],
            'core13-disassemble-sourcebean')
    compiled = read_tree(tree)
    require(set(compiled) == {SOURCE_BEAN}, 'SourceBean D8 contains a nested, stub or unrelated owner')
    return compiled, dex_facts(dex, 'core-sourcebean-source'), {
        'owners': ['L' + SOURCE_BEAN[:-6] + ';'], 'sourceOwnerCount': 1,
        'sourceDexSha256': digest(dex), 'sourceJarSha256': digest(jar.read_bytes()),
        'classSha256': {SOURCE_BEAN[:-6] + '.class': digest(files[0].read_bytes())},
        'compileOnlyStubsExcluded': True,
    }


def stage_sourcebean(baseline, compiled):
    require(len(baseline) == 512 and SOURCE_BEAN in baseline and set(compiled) == {SOURCE_BEAN},
            'SourceBean model-only owner set differs')
    original, model_source = baseline[SOURCE_BEAN], compiled[SOURCE_BEAN]
    old, new = methods(original), methods(model_source)
    require(len(old) == len(new) == 42 and old.keys() == new.keys(), 'SourceBean method ABI differs')
    require(len(re.findall(r'^\.field\b', original, re.M)) == 22
            and re.findall(r'^\.field[^\n]*', original, re.M) == re.findall(r'^\.field[^\n]*', model_source, re.M),
            'SourceBean field order/ABI differs')
    require(all(old[name].group().splitlines()[0] == new[name].group().splitlines()[0] for name in old),
            'SourceBean method declarations differ')
    def shell(text):
        return re.sub(r'^\.source[^\n]*\n?', '', METHOD.sub('', text), flags=re.M)
    require(not re.search(r'^\.(?:annotation|implements)\b', original, re.M)
            and re.findall(r'^\.class[^\n]*', model_source, re.M) == ['.class public L' + SOURCE_BEAN[:-6] + ';']
            and re.findall(r'^\.super[^\n]*', model_source, re.M) == ['.super Ljava/lang/Object;']
            and not re.search(r'^\.(?:annotation|implements)\b', model_source, re.M),
            'SourceBean class shell/metadata differs')
    original_shell = [line.strip() for line in shell(original).splitlines()
                      if line.strip() and not line.lstrip().startswith('#')]
    compiled_shell = [line.strip() for line in shell(model_source).splitlines()
                      if line.strip() and not line.lstrip().startswith('#')]
    require(original_shell == compiled_shell, 'SourceBean non-method declarations differ')
    model = METHOD.sub(lambda match: new[match.group().splitlines()[0].split()[-1]].group(), original)
    staged = dict(baseline, **{SOURCE_BEAN: model})
    require(all(text == staged[name] for name, text in baseline.items() if name != SOURCE_BEAN),
            'SourceBean staging changed a non-target owner')
    return staged, {'completeSourceOwners': ['L' + SOURCE_BEAN[:-6] + ';'],
                    'fieldCount': 22, 'methodCount': 42, 'modelAbiPreserved': True,
                    'classAndFieldMetadataPreserved': True, 'fieldOrderPreserved': True,
                    'allFixedOwnersPreserved': True}


def compile_search(ctx, work):
    """Compile the partial search owner and its callbacks, keeping only owner classes."""
    root, java = Path(ctx.root), work / 'java-search'
    classes, stubs, model_classes, joint = (java / 'classes', java / 'stub-classes',
                                            java / 'model-classes', java / 'joint')
    shim = java / 'owner-shape'
    for folder in (classes, stubs, model_classes, joint, shim):
        folder.mkdir(parents=True)
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    android = ctx.tools['android']
    ctx.run([*common, '-bootclasspath', android, '-d', model_classes,
             root / JAVA_SOURCES[SOURCE_BEAN]], 'core13-javac-search-model-classpath')
    # The owner shape exists only so the helper stubs can name the owner in their
    # constructor signatures; it is a separate directory and never dexed.
    ctx.run([*common, '-bootclasspath', android, '-classpath', model_classes, '-d', shim,
             root / SEARCH_OWNER_SHAPE], 'core13-javac-search-owner-shape')
    ctx.run([*common, '-bootclasspath', android, '-classpath', os.pathsep.join((str(model_classes), str(shim))),
             '-d', stubs, *[root / name for name in SEARCH_STUBS]], 'core13-javac-search-stubs')
    joint_files = [root / name for name in SEARCH_JAVA_SOURCES.values()]
    ctx.run([*common, '-bootclasspath', android,
             '-classpath', os.pathsep.join((str(model_classes), str(stubs))), '-d', joint, *joint_files],
            'core13-javac-search-owners')
    expected_joint = sorted(owner[:-6] + '.class' for owner in SEARCH_OWNERS)
    require(sorted(p.relative_to(joint).as_posix() for p in joint.rglob('*.class')) == expected_joint,
            'Search javac emitted an unexpected owner set')
    for owner in SEARCH_OWNERS:
        staged_class = classes / (owner[:-6] + '.class')
        staged_class.parent.mkdir(parents=True, exist_ok=True)
        staged_class.write_bytes((joint / (owner[:-6] + '.class')).read_bytes())

    def pack(folder, name):
        path = java / name
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for item in sorted(folder.rglob('*.class')):
                info = zipfile.ZipInfo(item.relative_to(folder).as_posix(), (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, item.read_bytes())
        return path

    source_jar, stub_jar, model_jar, joint_jar = (pack(classes, 'search-source.jar'), pack(stubs, 'search-stubs.jar'),
                                                  pack(model_classes, 'search-model.jar'), pack(joint, 'search-joint.jar'))
    dex_dir = java / 'search-source-dex'
    dex_dir.mkdir()
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android,
             '--classpath', str(stub_jar), '--classpath', str(model_jar), '--classpath', str(joint_jar),
             '--output', dex_dir, source_jar], 'core13-d8-search-sources')
    require({p.name for p in dex_dir.iterdir()} == {'classes.dex'}, 'Search D8 emitted unexpected files')
    dex = (dex_dir / 'classes.dex').read_bytes()
    tree = java / 'search-source-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree, dex_dir / 'classes.dex'],
            'core13-disassemble-search-sources')
    compiled = read_tree(tree)
    require(set(compiled) == set(SEARCH_OWNERS), 'Search D8 contains a stub, nested or unrelated owner')
    declared = set(methods(compiled[SEARCH_OWNER]))
    expected = set(SEARCH_DECLARED)
    require(declared == expected, 'Search owner method set differs: ' + repr(sorted(declared ^ expected)))
    return compiled, dex_facts(dex, 'core-search-source'), {
        'owners': ['L' + owner[:-6] + ';' for owner in SEARCH_OWNERS], 'sourceOwnerCount': len(SEARCH_OWNERS),
        'migratedMethods': sorted(SEARCH_MIGRATED),
        'migratedMethodsByOwner': {('L' + owner[:-6] + ';'): sorted(targets)
                                   for owner, targets in SEARCH_OWNERS.items()},
        'compileOnlyMembers': sorted(SEARCH_COMPILE_ONLY),
        'delayedMigrationMembers': sorted(PLAYABLEDETAIL_METHODS),
        'sourceDexSha256': digest(dex), 'sourceJarSha256': digest(source_jar.read_bytes()),
        'compileStubJarSha256': digest(stub_jar.read_bytes()), 'jointStubJarSha256': digest(joint_jar.read_bytes()),
        'ownerShapeSha256': digest((shim / 'com/github/tvbox/osc/viewmodel/SourceViewModel.class').read_bytes()),
        'ownerShapeDexed': False,
        'classSha256': {owner[:-6] + '.class': digest((joint / (owner[:-6] + '.class')).read_bytes())
                        for owner in SEARCH_OWNERS},
        'compileOnlyStubsExcluded': True,
    }


def stage_search(baseline, compiled):
    """Splice only the migrated search/parse members into the frozen reference owners."""
    require(set(compiled) == set(SEARCH_OWNERS) and set(SEARCH_OWNERS) <= baseline.keys(),
            'Search owner set differs')
    staged, preserved, migrated, frozen_extras = dict(baseline), {}, {}, {}
    synthetic_restored = {}

    def shell(text):
        # javac drops the SourceFile name that the frozen class carries, so the
        # comparison starts at .class/.super; .source itself is kept from the
        # reference text because only method bodies are spliced.
        text = re.sub(r'^\.source [^\n]*\n?', '', text, flags=re.M)
        # Fields compare as (name, descriptor, modifier set) because the compiled
        # class cannot carry ACC_SYNTHETIC; the flag is checked in field_flags.
        fields = []
        for modifiers, name, descriptor in FIELD.findall(text):
            fields.append((name, descriptor, frozenset(modifiers.split())))
        return (re.findall(r'^\.class [^\n]+$', text, re.M), re.findall(r'^\.super [^\n]+$', text, re.M),
                fields)

    def field_flags(owner, reference_fields, compiled_fields):
        """Every compiled field must exist in the reference, in reference order.

        The reference class keeps fields the reviewed members never touch; those
        are not declared in the Java source and must not appear in the compiled
        class. Only the ACC_SYNTHETIC of a captured value may differ.
        """
        restored, order = [], [name for name, _, _ in reference_fields]
        wanted_by_name = {name: (descriptor, modifiers) for name, descriptor, modifiers in reference_fields}
        positions = []
        for name, descriptor, compiled in compiled_fields:
            require(name in wanted_by_name,
                    'Compiled search field is absent from the reference class: ' + owner + ' ' + name)
            wanted_descriptor, wanted = wanted_by_name[name]
            require(descriptor == wanted_descriptor,
                    'Compiled search field type differs from the reference class: ' + owner + ' ' + name)
            require(compiled <= wanted, 'Compiled search field gained a modifier: ' + owner + ' ' + name)
            missing = wanted - compiled
            allowance = {'synthetic', 'public'} if CAPTURED_FIELD.match(name) else {'synthetic'}
            require(missing <= allowance,
                    'Compiled search field lost a modifier the reference does not own: ' + owner + ' ' + name)
            if missing:
                restored.append(name + ':+' + '+'.join(sorted(missing)))
            positions.append(order.index(name))
        require(len(set(positions)) == len(positions) and positions == sorted(positions),
                'Compiled search field order differs from the reference class: ' + owner)
        return restored

    for owner, targets in SEARCH_OWNERS.items():
        original, source = baseline[owner], compiled[owner]
        original_shell, source_shell = shell(original), shell(source)
        require(original_shell[:2] == source_shell[:2], 'Search class shell differs: ' + owner)
        synthetic_restored['L' + owner[:-6] + ';'] = field_flags(owner, original_shell[2], source_shell[2])
        old, new = methods(original), methods(source)
        require(targets <= old.keys(), 'Reference search method missing: ' + owner)
        require(targets <= new.keys(), 'Compiled search method is missing: ' + owner)
        require(set(new) <= set(old), 'Compiled search method is absent from the reference class: ' + owner)
        for identity in sorted(targets):
            require(old[identity].group().splitlines()[0] == new[identity].group().splitlines()[0],
                    'Search method declaration differs: ' + owner + ' ' + identity)
        staged_owner = METHOD.sub(
            lambda match: new[match.group().splitlines()[0].split()[-1]].group()
            if match.group().splitlines()[0].split()[-1] in targets else match.group(), original)
        require(METHOD.sub('', staged_owner) == METHOD.sub('', original),
                'Search splice changed the class shell or metadata: ' + owner)
        require(all(methods(staged_owner)[name].group() == body.group() for name, body in old.items()
                    if name not in targets), 'Search splice changed a non-target method: ' + owner)
        staged[owner] = staged_owner
        migrated['L' + owner[:-6] + ';'] = sorted(targets)
        frozen_extras['L' + owner[:-6] + ';'] = sorted(old.keys() - targets)
        preserved[owner] = {name: text_sha(body.group()) for name, body in old.items() if name not in targets}
    require(all(text == staged[name] for name, text in baseline.items() if name not in SEARCH_OWNERS),
            'Search staging changed a non-target owner')
    callbacks = ['L' + owner[:-6] + ';' for owner in SEARCH_CALLBACK_METHODS]
    return staged, {'completeSourceOwners': callbacks,
                    'partialSourceOwner': True, 'partialSourceOwners': ['L' + SEARCH_OWNER[:-6] + ';'],
                    'migratedMethods': sorted(SEARCH_MIGRATED),
                    'migratedMethodsByOwner': migrated,
                    'preservedMethodCount': sum(len(rows) for rows in preserved.values()),
                    'preservedMethodsByOwner': {('L' + owner[:-6] + ';'): len(rows)
                                                for owner, rows in preserved.items()},
                    'preservedMethodSha256': {('L' + owner[:-6] + ';'): rows
                                              for owner, rows in preserved.items()},
                    'frozenMethodsByOwner': frozen_extras,
                    'syntheticFieldFlagsRestored': {k: v for k, v in synthetic_restored.items() if v},
                    'classShellAndMetadataPreserved': True, 'nonTargetOwnerPreserved': True}


def compile_appdata(ctx, work):
    """Compile the database facade owners; the shape stub is compiled but never dexed."""
    root, java = Path(ctx.root), work / 'java-appdata'
    classes, stubs = java / 'classes', java / 'stub-classes'
    classes.mkdir(parents=True)
    stubs.mkdir()
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    android = ctx.tools['android']
    ctx.run([*common, '-bootclasspath', android, '-d', stubs, *[root / name for name in APPDATA_STUBS]],
            'core13-javac-appdata-stubs')
    stub_owners = {p.relative_to(stubs).as_posix()[:-6] for p in stubs.rglob('*.class')}
    require(stub_owners == APPDATA_STUB_CLASSES,
            'AppData compile stub class set differs: ' + repr(sorted(stub_owners ^ APPDATA_STUB_CLASSES)))
    ctx.run([*common, '-bootclasspath', android, '-classpath', str(stubs), '-d', classes,
             *[root / name for name in APPDATA_JAVA_SOURCES.values()]], 'core13-javac-appdata-owners')
    files = sorted(classes.rglob('*.class'))
    expected_owners = {name.removeprefix('core-src/java/')[:-5] + '.class'
                       for name in APPDATA_JAVA_SOURCES.values()}
    require({p.relative_to(classes).as_posix() for p in files} == expected_owners,
            'AppData javac emitted an extra, nested or unrelated owner')
    source_jar = java / 'appdata-source.jar'
    stub_jar = java / 'appdata-stubs.jar'
    for folder, path in ((classes, source_jar), (stubs, stub_jar)):
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for item in sorted(folder.rglob('*.class')):
                info = zipfile.ZipInfo(item.relative_to(folder).as_posix(), (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, item.read_bytes())
    dex_dir = java / 'appdata-source-dex'
    dex_dir.mkdir()
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android,
             '--classpath', str(stub_jar), '--output', dex_dir, source_jar], 'core13-d8-appdata-sources')
    require({p.name for p in dex_dir.iterdir()} == {'classes.dex'}, 'AppData D8 emitted unexpected files')
    dex = (dex_dir / 'classes.dex').read_bytes()
    tree = java / 'appdata-source-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree, dex_dir / 'classes.dex'],
            'core13-disassemble-appdata-sources')
    compiled = read_tree(tree)
    require(set(compiled) == set(APPDATA_OWNERS), 'AppData D8 contains a stub, nested or unrelated owner')
    for owner, targets in APPDATA_OWNERS.items():
        require(set(methods(compiled[owner])) == targets | APPDATA_FROZEN_METHODS[owner],
                'AppData compiled method set differs: ' + owner)
    return compiled, dex_facts(dex, 'core-appdata-source'), {
        'owners': sorted('L' + owner[:-6] + ';' for owner in APPDATA_OWNERS),
        'sourceOwnerCount': len(APPDATA_OWNERS),
        'migratedMethods': sorted('L' + owner[:-6] + ';->' + name
                                  for owner, names in APPDATA_OWNERS.items() for name in names),
        'frozenMethods': sorted('L' + owner[:-6] + ';->' + name
                                for owner, names in APPDATA_FROZEN_METHODS.items() for name in names),
        'sourceDexSha256': digest(dex), 'sourceJarSha256': digest(source_jar.read_bytes()),
        'compileStubJarSha256': digest(stub_jar.read_bytes()),
        'shapeStubDexed': False,
        'compileStubClassCount': len(stub_owners),
        'classSha256': {p.relative_to(classes).as_posix(): digest(p.read_bytes()) for p in files},
        'compileOnlyStubsExcluded': True,
    }


def stage_appdata(baseline, compiled):
    """Splice only the reviewed database-lifecycle members into the frozen owners."""
    require(set(compiled) == set(APPDATA_OWNERS) and set(APPDATA_OWNERS) <= baseline.keys(),
            'AppData owner set differs')
    staged, migrated, preserved = dict(baseline), {}, {}
    reference = re.compile(r'L[^\s{},;]+;->[^\s,;)]+')
    for owner, targets in APPDATA_OWNERS.items():
        original, source = baseline[owner], compiled[owner]
        require(re.findall(r'^\.class [^\n]+$', original, re.M) == re.findall(r'^\.class [^\n]+$', source, re.M)
                and re.findall(r'^\.super [^\n]+$', original, re.M) ==
                re.findall(r'^\.super [^\n]+$', source, re.M)
                and re.findall(r'^\.implements [^\n]+$', original, re.M) ==
                re.findall(r'^\.implements [^\n]+$', source, re.M),
                'AppData class shell differs: ' + owner)
        require(re.findall(r'^\.field [^\n]+$', original, re.M) ==
                re.findall(r'^\.field [^\n]+$', source, re.M),
                'AppData field ABI or order differs: ' + owner)
        old, new = methods(original), methods(source)
        require(set(new) == targets | APPDATA_FROZEN_METHODS[owner] == set(old),
                'AppData method set differs: ' + owner)
        for identity in sorted(old):
            require(old[identity].group().splitlines()[0] == new[identity].group().splitlines()[0],
                    'AppData method declaration differs: ' + owner + ' ' + identity)
        require({token for body in old.values() for token in reference.findall(body.group())} ==
                {token for body in new.values() for token in reference.findall(body.group())},
                'AppData reviewed members changed a resolved reference: ' + owner)
        staged_owner = METHOD.sub(
            lambda match: new[match.group().splitlines()[0].split()[-1]].group()
            if match.group().splitlines()[0].split()[-1] in targets else match.group(), original)
        require(METHOD.sub('', staged_owner) == METHOD.sub('', original),
                'AppData splice changed the class shell or metadata: ' + owner)
        require(all(methods(staged_owner)[name].group() == body.group() for name, body in old.items()
                    if name not in targets), 'AppData splice changed a frozen method: ' + owner)
        staged[owner] = staged_owner
        migrated['L' + owner[:-6] + ';'] = sorted(targets)
        preserved['L' + owner[:-6] + ';'] = sorted(APPDATA_FROZEN_METHODS[owner])
    require(all(text == staged[name] for name, text in baseline.items() if name not in APPDATA_OWNERS),
            'AppData staging changed a non-target owner')
    smali_names = {('L' + owner[:-6] + ';'): owner for owner in APPDATA_OWNERS}
    return staged, {'migratedMethodsByOwner': migrated, 'frozenMethodsByOwner': preserved,
                    'migratedMethodCount': sum(len(names) for names in migrated.values()),
                    'frozenMethodCount': sum(len(names) for names in preserved.values()),
                    'frozenMethodSha256': {owner: {name: text_sha(methods(baseline[smali_names[owner]])[name].group())
                                                   for name in names}
                                           for owner, names in preserved.items()},
                    'classShellAndFieldMetadataPreserved': True, 'referenceSetUnchanged': True,
                    'nonTargetOwnerPreserved': True, 'clinitFrozen': True}


def verify_appdata_reference(ctx, work, rebuilt_tree):
    """Prove the frozen AppData reference is the canonical pre-AppData core build."""
    path = Path(ctx.root) / S1_APPDATA_BASELINE_PATH
    require(path.is_file(), 'Frozen AppData reference is missing: ' + S1_APPDATA_BASELINE_PATH)
    require(digest(path.read_bytes()) == S1_APPDATA_BASELINE_SHA,
            'Frozen AppData reference identity differs from the pinned bytes')
    out = work / 'appdata-baseline-readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', out, path],
            'core13-readback-appdata-baseline', expected=0)
    frozen = read_tree(out)
    require(len(frozen) == len(rebuilt_tree),
            'Frozen AppData reference class count differs: %d != %d' % (len(frozen), len(rebuilt_tree)))
    require(frozen == rebuilt_tree, 'Frozen AppData reference differs from the pre-AppData rebuild')
    return path, {'status': 'PASS', 'path': S1_APPDATA_BASELINE_PATH, 'sha256': S1_APPDATA_BASELINE_SHA,
                  'classCount': len(frozen), 'canonicalTreeEquality': True,
                  'rebuiltClassCount': len(rebuilt_tree)}


def compile_historyhelper(ctx, work):
    """Compile the HistoryHelper owner against the compile-only Hawk declaration."""
    root, java = Path(ctx.root), work / 'java-historyhelper'
    classes, stubs = java / 'classes', java / 'stub-classes'
    classes.mkdir(parents=True)
    stubs.mkdir()
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    android = ctx.tools['android']
    ctx.run([*common, '-bootclasspath', android, '-d', stubs, root / HISTORYHELPER_STUB],
            'core13-javac-historyhelper-stub')
    stub_owners = {p.relative_to(stubs).as_posix()[:-6] for p in stubs.rglob('*.class')}
    require(stub_owners == {'com/orhanobut/hawk/Hawk'},
            'HistoryHelper compile stub class set differs: ' + repr(sorted(stub_owners)))
    ctx.run([*common, '-bootclasspath', android, '-classpath', str(stubs), '-d', classes,
             root / HISTORYHELPER_JAVA_SOURCE], 'core13-javac-historyhelper-owner')
    files = sorted(classes.rglob('*.class'))
    require([p.relative_to(classes).as_posix() for p in files] == [HISTORYHELPER_OWNER[:-6] + '.class'],
            'HistoryHelper javac emitted a nested, stub or unrelated owner')
    source_jar = java / 'historyhelper-source.jar'
    stub_jar = java / 'historyhelper-stubs.jar'
    for folder, path in ((classes, source_jar), (stubs, stub_jar)):
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for item in sorted(folder.rglob('*.class')):
                info = zipfile.ZipInfo(item.relative_to(folder).as_posix(), (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, item.read_bytes())
    dex_dir = java / 'historyhelper-source-dex'
    dex_dir.mkdir()
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android,
             '--classpath', str(stub_jar), '--output', dex_dir, source_jar],
            'core13-d8-historyhelper-source')
    require({p.name for p in dex_dir.iterdir()} == {'classes.dex'},
            'HistoryHelper D8 emitted unexpected files')
    dex = (dex_dir / 'classes.dex').read_bytes()
    tree = java / 'historyhelper-source-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree,
             dex_dir / 'classes.dex'], 'core13-disassemble-historyhelper-source')
    compiled = read_tree(tree)
    require(set(compiled) == {HISTORYHELPER_OWNER},
            'HistoryHelper D8 contains a stub, nested or unrelated owner')
    require(set(methods(compiled[HISTORYHELPER_OWNER])) == HISTORYHELPER_METHODS | {'<init>()V'},
            'HistoryHelper compiled method set differs')
    return compiled, dex_facts(dex, 'core-historyhelper-source'), {
        'owners': ['L' + HISTORYHELPER_OWNER[:-6] + ';'],
        'sourceOwnerCount': 1,
        'migratedMethods': sorted('L' + HISTORYHELPER_OWNER[:-6] + ';->' + name
                                  for name in HISTORYHELPER_METHODS),
        'discardedCompileMembers': ['L' + HISTORYHELPER_OWNER[:-6] + ';-><init>()V'],
        'discardedCompileMemberReason': 'Reference has no constructor; javac private constructor is compile scaffolding',
        'sourceDexSha256': digest(dex), 'sourceJarSha256': digest(source_jar.read_bytes()),
        'compileStubJarSha256': digest(stub_jar.read_bytes()),
        'compileStubClassCount': len(stub_owners),
        'classSha256': {p.relative_to(classes).as_posix(): digest(p.read_bytes()) for p in files},
        'compileOnlyStubsExcluded': True,
    }


def stage_historyhelper(baseline, compiled):
    """Splice every reference HistoryHelper member (including <clinit>) from source."""
    require(set(compiled) == {HISTORYHELPER_OWNER} and HISTORYHELPER_OWNER in baseline,
            'HistoryHelper owner set differs')
    original, source = baseline[HISTORYHELPER_OWNER], compiled[HISTORYHELPER_OWNER]
    require(re.findall(r'^\.class [^\n]+$', original, re.M) ==
            re.findall(r'^\.class [^\n]+$', source, re.M)
            and re.findall(r'^\.super [^\n]+$', original, re.M) ==
            re.findall(r'^\.super [^\n]+$', source, re.M)
            and re.findall(r'^\.implements [^\n]+$', original, re.M) ==
            re.findall(r'^\.implements [^\n]+$', source, re.M)
            and re.findall(r'^\.field [^\n]+$', original, re.M) ==
            re.findall(r'^\.field [^\n]+$', source, re.M),
            'HistoryHelper class shell, field ABI or order differs')
    old, new = methods(original), methods(source)
    require(set(old) == HISTORYHELPER_METHODS,
            'HistoryHelper reference method set differs from the reviewed target')
    require(set(new) == HISTORYHELPER_METHODS | {'<init>()V'},
            'HistoryHelper compiled method set differs')
    for identity in sorted(old):
        require(old[identity].group().splitlines()[0] == new[identity].group().splitlines()[0],
                'HistoryHelper method declaration differs: ' + identity)
    reference = re.compile(r'L[^\s{},;]+;->[^\s,;)]+')
    require({token for body in old.values() for token in reference.findall(body.group())} ==
            {token for identity, body in new.items() if identity != '<init>()V'
             for token in reference.findall(body.group())},
            'HistoryHelper reviewed members changed a resolved reference')
    staged_owner = METHOD.sub(
        lambda match: new[match.group().splitlines()[0].split()[-1]].group(), original)
    require(METHOD.sub('', staged_owner) == METHOD.sub('', original),
            'HistoryHelper splice changed the class shell or metadata')
    require(set(methods(staged_owner)) == HISTORYHELPER_METHODS,
            'HistoryHelper splice changed the owner method set')
    staged = dict(baseline, **{HISTORYHELPER_OWNER: staged_owner})
    require(all(text == staged[name] for name, text in baseline.items()
                if name != HISTORYHELPER_OWNER),
            'HistoryHelper staging changed a non-target owner')
    return staged, {
        'completeSourceOwners': ['L' + HISTORYHELPER_OWNER[:-6] + ';'],
        'migratedMethodsByOwner': {'L' + HISTORYHELPER_OWNER[:-6] + ';': sorted(HISTORYHELPER_METHODS)},
        'migratedMethodCount': len(HISTORYHELPER_METHODS),
        'frozenMethodsByOwner': {'L' + HISTORYHELPER_OWNER[:-6] + ';': []},
        'frozenMethodCount': 0,
        'classShellAndFieldMetadataPreserved': True, 'referenceSetUnchanged': True,
        'nonTargetOwnerPreserved': True, 'clinitMigratedFromSource': True,
    }


def verify_historyhelper_reference(ctx, work, rebuilt_tree):
    """Prove the frozen HistoryHelper reference is the canonical pre-splice core build."""
    path = Path(ctx.root) / S1_HISTORYHELPER_BASELINE_PATH
    require(path.is_file(), 'Frozen HistoryHelper reference is missing: ' + S1_HISTORYHELPER_BASELINE_PATH)
    require(digest(path.read_bytes()) == S1_HISTORYHELPER_BASELINE_SHA,
            'Frozen HistoryHelper reference identity differs from the pinned bytes')
    out = work / 'historyhelper-baseline-readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', out, path],
            'core13-readback-historyhelper-baseline', expected=0)
    frozen = read_tree(out)
    require(len(frozen) == len(rebuilt_tree),
            'Frozen HistoryHelper reference class count differs: %d != %d' % (len(frozen), len(rebuilt_tree)))
    require(frozen == rebuilt_tree,
            'Frozen HistoryHelper reference differs from the pre-HistoryHelper rebuild')
    return path, {'status': 'PASS', 'path': S1_HISTORYHELPER_BASELINE_PATH,
                  'sha256': S1_HISTORYHELPER_BASELINE_SHA,
                  'classCount': len(frozen), 'canonicalTreeEquality': True,
                  'rebuiltClassCount': len(rebuilt_tree)}


def compile_roomdata(ctx, work):
    """Compile every RoomDataManger business method from Java against compile-only stubs."""
    return compile_business_owner(ctx, work, 'roomdata', ROOMDATA_OWNER, ROOMDATA_SOURCE_METHODS,
                                  ROOMDATA_STUBS, ROOMDATA_STUB_CLASSES, ROOMDATA_MODEL_SOURCES)


def compile_vodinfo(ctx, work):
    return compile_business_owner(ctx, work, 'vodinfo', VODINFO_OWNER, VODINFO_METHODS,
                                  VODINFO_STUBS, VODINFO_STUB_CLASSES)


def compile_business_owner(ctx, work, label, owner, targets, stub_files, stub_owners, model_sources=()):
    """Compile one owner with an isolated classpath and keep stubs out of D8 input."""
    root, java = Path(ctx.root), work / ('java-' + label)
    models, classes, stubs = java / 'model-classes', java / 'classes', java / 'stub-classes'
    for folder in (models, classes, stubs):
        folder.mkdir(parents=True)
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    android = ctx.tools['android']
    if model_sources:
        ctx.run([*common, '-bootclasspath', android, '-d', models,
                 *(root / source for source in model_sources)],
                'core13-javac-' + label + '-model-classpath')
    ctx.run([*common, '-bootclasspath', android, '-classpath', str(models), '-d', stubs,
             *(root / stub for stub in stub_files)], 'core13-javac-' + label + '-stubs')
    stub_classes = {p.relative_to(stubs).as_posix()[:-6] for p in stubs.rglob('*.class')}
    require(stub_classes == stub_owners, label + ' compile stub class set differs: ' +
            repr(sorted(stub_classes ^ stub_owners)))
    ctx.run([*common, '-bootclasspath', android, '-classpath', str(stubs), '-d', classes,
             root / JAVA_SOURCES[owner]], 'core13-javac-' + label + '-owner')
    files = sorted(classes.rglob('*.class'))
    require([p.relative_to(classes).as_posix() for p in files] == [owner[:-6] + '.class'],
            label + ' javac emitted a nested, stub or unrelated owner')
    source_jar = java / (label + '-source.jar')
    stub_jar = java / (label + '-stubs.jar')
    for folder, path in ((classes, source_jar), (stubs, stub_jar)):
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for item in sorted(folder.rglob('*.class')):
                info = zipfile.ZipInfo(item.relative_to(folder).as_posix(), (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, item.read_bytes())
    dex_dir = java / (label + '-source-dex')
    dex_dir.mkdir()
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android,
             '--classpath', str(stub_jar), '--output', dex_dir, source_jar],
            'core13-d8-' + label + '-source')
    require({p.name for p in dex_dir.iterdir()} == {'classes.dex'},
            label + ' D8 emitted unexpected files')
    dex = (dex_dir / 'classes.dex').read_bytes()
    tree = java / (label + '-source-smali')
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree,
             dex_dir / 'classes.dex'], 'core13-disassemble-' + label + '-source')
    compiled = read_tree(tree)
    require(set(compiled) == {owner}, label + ' D8 contains a stub, nested or unrelated owner')
    require(set(methods(compiled[owner])) == targets | {'<init>()V'}, label + ' compiled method set differs')
    descriptor = 'L' + owner[:-6] + ';'
    return compiled, dex_facts(dex, 'core-' + label + '-source'), {
        'owners': [descriptor],
        'sourceOwnerCount': 1,
        'migratedMethods': sorted(descriptor + '->' + name for name in targets),
        'discardedCompileMembers': [descriptor + '-><init>()V'],
        'discardedCompileMemberReason': 'The javac constructor is outside the reviewed method set',
        'sourceDexSha256': digest(dex), 'sourceJarSha256': digest(source_jar.read_bytes()),
        'compileStubJarSha256': digest(stub_jar.read_bytes()),
        'compileStubClassCount': len(stub_classes),
        'compileModelSources': list(model_sources),
        'classSha256': {p.relative_to(classes).as_posix(): digest(p.read_bytes()) for p in files},
        'compileOnlyStubsExcluded': True,
    }


def stage_roomdata(baseline, compiled):
    """Splice every RoomDataManger business method and <clinit> from Java source."""
    require(set(compiled) == {ROOMDATA_OWNER} and ROOMDATA_OWNER in baseline,
            'RoomDataManger owner set differs')
    original, source = baseline[ROOMDATA_OWNER], compiled[ROOMDATA_OWNER]
    require(re.findall(r'^\.class [^\n]+$', original, re.M) ==
            re.findall(r'^\.class [^\n]+$', source, re.M)
            and re.findall(r'^\.super [^\n]+$', original, re.M) ==
            re.findall(r'^\.super [^\n]+$', source, re.M)
            and re.findall(r'^\.implements [^\n]+$', original, re.M) ==
            re.findall(r'^\.implements [^\n]+$', source, re.M)
            and re.findall(r'^\.field [^\n]+$', original, re.M) ==
            re.findall(r'^\.field [^\n]+$', source, re.M),
            'RoomDataManger class shell, field ABI or order differs')
    old, new = methods(original), methods(source)
    require(set(old) == ROOMDATA_SOURCE_METHODS | ROOMDATA_FROZEN_METHODS,
            'RoomDataManger reference method set differs from the reviewed target')
    require(set(new) == ROOMDATA_SOURCE_METHODS | {'<init>()V'},
            'RoomDataManger compiled method set differs')
    for identity in sorted(ROOMDATA_SOURCE_METHODS):
        require(old[identity].group().splitlines()[0] == new[identity].group().splitlines()[0],
                'RoomDataManger method declaration differs: ' + identity)
    for identity in sorted(ROOMDATA_FROZEN_METHODS):
        require(identity.split(' ', 1)[0].startswith('$r8$lambda$'),
                'RoomDataManger frozen method is not a synthetic lambda bridge: ' + identity)
    reference = re.compile(r'L[^\s{},;]+;->[^\s,;)]+')
    old_source_refs = {token for identity in ROOMDATA_SOURCE_METHODS
                       for token in reference.findall(old[identity].group())}
    new_refs = {token for identity, body in new.items() if identity != '<init>()V'
                for token in reference.findall(body.group())}
    require(old_source_refs == new_refs,
            'RoomDataManger reviewed members changed a resolved reference')
    staged_owner = METHOD.sub(
        lambda match: new[match.group().splitlines()[0].split()[-1]].group()
        if match.group().splitlines()[0].split()[-1] in ROOMDATA_SOURCE_METHODS else match.group(),
        original)
    require(METHOD.sub('', staged_owner) == METHOD.sub('', original),
            'RoomDataManger splice changed the class shell or metadata')
    staged_methods = methods(staged_owner)
    require(set(staged_methods) == set(old) ==
            ROOMDATA_SOURCE_METHODS | ROOMDATA_FROZEN_METHODS,
            'RoomDataManger splice changed the owner method set')
    require(all(staged_methods[identity].group() == old[identity].group()
                for identity in ROOMDATA_FROZEN_METHODS),
            'RoomDataManger splice changed a frozen synthetic lambda bridge')
    staged = dict(baseline, **{ROOMDATA_OWNER: staged_owner})
    require(all(text == staged[name] for name, text in baseline.items()
                if name != ROOMDATA_OWNER),
            'RoomDataManger staging changed a non-target owner')
    return staged, {
        'completeSourceOwners': ['L' + ROOMDATA_OWNER[:-6] + ';'],
        'migratedMethodsByOwner': {'L' + ROOMDATA_OWNER[:-6] + ';': sorted(ROOMDATA_SOURCE_METHODS)},
        'migratedMethodCount': len(ROOMDATA_SOURCE_METHODS),
        'frozenMethodsByOwner': {'L' + ROOMDATA_OWNER[:-6] + ';': sorted(ROOMDATA_FROZEN_METHODS)},
        'frozenMethodCount': len(ROOMDATA_FROZEN_METHODS),
        'frozenMethodsAreSyntheticLambdas': True,
        'classShellAndFieldMetadataPreserved': True, 'referenceSetUnchanged': True,
        'nonTargetOwnerPreserved': True, 'clinitMigratedFromSource': True,
        'wholeBusinessClassSourceRestored': True,
    }


def stage_vodinfo(baseline, compiled):
    """Only the four episode methods come from javac. Keep the serialized class layout."""
    require(set(compiled) == {VODINFO_OWNER} and VODINFO_OWNER in baseline, 'VodInfo owner set differs')
    original, source = baseline[VODINFO_OWNER], compiled[VODINFO_OWNER]
    for directive in ('.class', '.super', '.implements'):
        pattern = '^' + re.escape(directive) + r' [^\n]+$'
        require(re.findall(pattern, original, re.M) == re.findall(pattern, source, re.M),
                'VodInfo type differs: ' + directive)
    fields = [item for item in FIELD.findall(original) if item[1] != '$assertionsDisabled']
    require(FIELD.findall(source) == fields, 'VodInfo instance field ABI differs')
    old, new = methods(original), methods(source)
    require(set(old) == VODINFO_METHODS | VODINFO_FROZEN and set(new) == VODINFO_METHODS | {'<init>()V'},
            'VodInfo method set differs')
    refs = re.compile(r'L[^\s{},;]+;->[^\s,]+')
    for name in VODINFO_METHODS:
        before, after = old[name].group(), new[name].group()
        require(before.splitlines()[0] == after.splitlines()[0] and '.annotation ' not in after,
                'VodInfo method declaration differs: ' + name)
        require(set(refs.findall(before)) == set(refs.findall(after)), 'VodInfo member references differ: ' + name)

    def replace(match):
        name = match.group().splitlines()[0].split()[-1]
        return new[name].group() if name in VODINFO_METHODS else match.group()

    owner = METHOD.sub(replace, original)
    bodies = methods(owner)
    require(METHOD.sub('', owner) == METHOD.sub('', original)
            and all(bodies[name].group() == old[name].group() for name in VODINFO_FROZEN),
            'VodInfo fields, annotations or initializers changed')
    require(all(bodies[name].group() == new[name].group() for name in VODINFO_METHODS),
            'VodInfo staged method differs from the compiled source')
    return {**baseline, VODINFO_OWNER: owner}, {
        'owner': 'L' + VODINFO_OWNER[:-6] + ';', 'migratedMethods': sorted(VODINFO_METHODS),
        'frozenMethods': sorted(VODINFO_FROZEN), 'classShellAndFieldMetadataPreserved': True,
        'memberReferencesPreserved': True,
        'methodSha256': {name: text_sha(bodies[name].group()) for name in sorted(bodies)},
        'changedMethods': sorted(name for name in bodies if old[name].group() != bodies[name].group()),
    }


def verify_vodinfo_reference(ctx, work, staged):
    reference = Path(ctx.root) / S1_VODINFO_BASELINE_PATH
    require(reference.is_file() and digest(reference.read_bytes()) == S1_VODINFO_BASELINE_SHA,
            'Missing or changed frozen S1-12 core reference: ' + str(reference))
    tree = work / 'vodinfo-reference-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree, reference],
            'core13-readback-vodinfo-baseline')
    require(len(staged) == 512, 'Pre-VodInfo class count differs')
    verify_readback(staged, read_tree(tree))
    return reference


def stage_playabledetail(baseline, compiled):
    """Splice only hasPlayableDetail into the final pre-playable SourceViewModel tree."""
    require(set(compiled) == {SEARCH_OWNER} and SEARCH_OWNER in baseline,
            'PlayableDetail owner set differs')
    original, source = baseline[SEARCH_OWNER], compiled[SEARCH_OWNER]
    for directive in ('.class', '.super', '.implements'):
        pattern = '^' + re.escape(directive) + r' [^\n]+$'
        require(re.findall(pattern, original, re.M) == re.findall(pattern, source, re.M),
                'SourceViewModel type differs: ' + directive)
    old, new = methods(original), methods(source)
    targets = set(PLAYABLEDETAIL_METHODS)
    require(targets <= old.keys(), 'Reference playableDetail method missing: ' + SEARCH_OWNER)
    require(targets <= new.keys(), 'Compiled playableDetail method is missing: ' + SEARCH_OWNER)
    require(set(new) <= set(old), 'Compiled playableDetail method is absent from the reference class: ' +
            SEARCH_OWNER)
    refs = re.compile(r'L[^\s{},;]+;->[^\s,]+')
    for name in sorted(targets):
        before, after = old[name].group(), new[name].group()
        require(before.splitlines()[0] == after.splitlines()[0] and '.annotation ' not in after,
                'PlayableDetail method declaration differs: ' + name)
        require(set(refs.findall(before)) == set(refs.findall(after)),
                'PlayableDetail member references differ: ' + name)

    def replace(match):
        name = match.group().splitlines()[0].split()[-1]
        return new[name].group() if name in targets else match.group()

    owner = METHOD.sub(replace, original)
    bodies = methods(owner)
    require(METHOD.sub('', owner) == METHOD.sub('', original)
            and all(bodies[name].group() == old[name].group()
                    for name in old if name not in targets),
            'PlayableDetail splice changed the class shell, fields, annotations or another method')
    require(all(bodies[name].group() == new[name].group() for name in targets)
            and set(bodies) == set(old),
            'PlayableDetail staged method differs from the compiled source')
    staged = {**baseline, SEARCH_OWNER: owner}
    require(all(text == staged[name] for name, text in baseline.items() if name != SEARCH_OWNER),
            'PlayableDetail staging changed a non-target owner')
    return staged, {
        'owner': 'L' + SEARCH_OWNER[:-6] + ';',
        'migratedMethods': sorted(targets),
        'preservedMethodCount': len(old) - len(targets),
        'classShellAndFieldMetadataPreserved': True,
        'memberReferencesPreserved': True,
        'methodSha256': {name: text_sha(bodies[name].group()) for name in sorted(bodies)},
        'changedMethods': sorted(name for name in bodies if old[name].group() != bodies[name].group()),
    }


def verify_playabledetail_reference(ctx, work, staged):
    """Prove the fresh pre-playable core is text-identical to the frozen S1-13 core."""
    reference = Path(ctx.root) / S1_PLAYABLEDETAIL_BASELINE_PATH
    require(reference.is_file() and digest(reference.read_bytes()) == S1_PLAYABLEDETAIL_BASELINE_SHA,
            'Missing or changed frozen S1-13 core reference: ' + str(reference))
    tree = work / 'playabledetail-reference-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree, reference],
            'core13-readback-playabledetail-baseline')
    frozen = read_tree(tree)
    require(len(staged) == len(frozen) == 512, 'Pre-PlayableDetail class count differs')
    verify_readback(staged, frozen)
    return reference, {'status': 'PASS', 'path': S1_PLAYABLEDETAIL_BASELINE_PATH,
                       'sha256': S1_PLAYABLEDETAIL_BASELINE_SHA,
                       'classCount': len(frozen), 'rebuiltClassCount': len(staged),
                       'ownerSetEqual': True, 'smaliTextEquality': True}


def verify_roomdata_reference(ctx, work, rebuilt_tree):
    """Prove the frozen RoomDataManger reference is the canonical pre-splice core build."""
    path = Path(ctx.root) / S1_ROOMDATA_BASELINE_PATH
    require(path.is_file(), 'Frozen RoomDataManger reference is missing: ' + S1_ROOMDATA_BASELINE_PATH)
    require(digest(path.read_bytes()) == S1_ROOMDATA_BASELINE_SHA,
            'Frozen RoomDataManger reference identity differs from the pinned bytes')
    out = work / 'roomdata-baseline-readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', out, path],
            'core13-readback-roomdata-baseline', expected=0)
    frozen = read_tree(out)
    require(len(frozen) == len(rebuilt_tree),
            'Frozen RoomDataManger reference class count differs: %d != %d' % (len(frozen), len(rebuilt_tree)))
    require(frozen == rebuilt_tree,
            'Frozen RoomDataManger reference differs from the pre-RoomDataManger rebuild')
    return path, {'status': 'PASS', 'path': S1_ROOMDATA_BASELINE_PATH,
                  'sha256': S1_ROOMDATA_BASELINE_SHA,
                  'classCount': len(frozen), 'canonicalTreeEquality': True,
                  'rebuiltClassCount': len(rebuilt_tree)}


def stage_collect(baseline, compiled):
    require(STORE not in baseline and {MODEL, FACADE} <= baseline.keys(), 'Collection owner set changed')
    model = compiled[MODEL]
    require('.annotation ' not in model and '.annotation ' not in baseline[MODEL],
            'Unexpected model annotation requires a reviewed metadata contract')
    old_source = re.findall(r'^\.source .*$', baseline[MODEL], re.M)
    require(old_source == ['.source "SourceFile"'], 'Original model SourceFile contract changed')
    model = re.sub(r'^\.source .*\n', '', model, flags=re.M)
    model = model.replace('.super Ljava/lang/Object;\n', '.super Ljava/lang/Object;\n' + old_source[0] + '\n', 1)
    require(re.findall(r'^\.source .*$', model, re.M) == old_source, 'Model SourceFile restoration failed')
    store = compiled[STORE]
    expected = set(COLLECT_METHODS) | {'<init>()V'}
    require(methods(store).keys() == expected, 'Collection Store method set differs')
    require(re.findall(r'^\.class (.*)$', store, re.M) == ['public final L' + STORE[:-6] + ';']
            and not re.search(r'^\.field |^\.annotation ', store, re.M), 'Store class shell differs')
    require(methods(store)['<init>()V'].group().splitlines()[0] == '.method private constructor <init>()V',
            'Store constructor differs')
    for identity in COLLECT_METHODS:
        require(methods(store)[identity].group().splitlines()[0] == '.method public static ' + identity,
                'Store public static method differs: ' + identity)
    before = methods(baseline[FACADE])
    require(set(COLLECT_METHODS) <= before.keys() and len(before) == 15, 'Collection facade declaration set changed')
    wrappers = {}
    for identity, count in COLLECT_METHODS.items():
        header = before[identity].group().splitlines()[0]
        require(header == '.method public static ' + identity, 'Collection wrapper declaration differs')
        registers = ', '.join('p' + str(i) for i in range(count))
        wrappers[identity] = (header + '\n    .registers ' + str(count) + '\n\n'
                              '    invoke-static {' + registers + '}, L' + STORE[:-6] + ';->' + identity +
                              '\n\n    return-void\n.end method')
    facade = METHOD.sub(lambda m: wrappers.get(m.group().splitlines()[0].split()[-1], m.group()), baseline[FACADE])
    require(METHOD.sub('', facade) == METHOD.sub('', baseline[FACADE]), 'Facade shell/metadata changed')
    require(all(methods(facade)[name].group() == body.group() for name, body in before.items()
                if name not in COLLECT_METHODS), 'Facade history, transaction or synthetic body changed')
    staged = dict(baseline, **{MODEL: model, STORE: store, FACADE: facade})
    return staged, {'completeSourceOwners': sorted('L' + n[:-6] + ';' for n in COLLECTION_JAVA_SOURCES),
                    'facadeOwner': 'L' + FACADE[:-6] + ';', 'wrapperMethods': sorted(COLLECT_METHODS),
                    'facadeUnchangedMethodCount': len(before) - len(COLLECT_METHODS),
                    'facadeDeclarationsAndMetadataPreserved': True,
                    'modelSourceFileRestored': old_source[0], 'wholeFacadeSourceRestored': False}


def stage_history(prehistory, compiled):
    require(HISTORY_MODEL in prehistory and FACADE in prehistory and HISTORY_STORE not in prehistory,
            'History owner set differs')
    original, model_source = prehistory[HISTORY_MODEL], compiled[HISTORY_MODEL]
    def class_shell(text):
        return (re.findall(r'^\.class [^\n]+$', text, re.M),
                re.findall(r'^\.super [^\n]+$', text, re.M),
                sorted(re.findall(r'^\.implements [^\n]+$', text, re.M)))
    require(class_shell(original) == class_shell(model_source), 'VodRecord class ABI differs')
    require(sorted(re.findall(r'^\.field [^\n]+$', original, re.M)) ==
            sorted(re.findall(r'^\.field [^\n]+$', model_source, re.M)), 'VodRecord field ABI differs')
    old_methods, source_methods = methods(original), methods(model_source)
    require(old_methods.keys() == source_methods.keys() and len(old_methods) == 3,
            'VodRecord method ABI differs')
    require(all(old_methods[name].group().splitlines()[0] == source_methods[name].group().splitlines()[0]
                for name in old_methods), 'VodRecord method declarations differ')
    # Keep the frozen class/field annotations and SourceFile metadata; replace only compiled method bodies.
    model = METHOD.sub(lambda match: source_methods[match.group().splitlines()[0].split()[-1]].group(), original)
    require(methods(model).keys() == old_methods.keys(), 'VodRecord source overlay changed declarations')

    store = compiled[HISTORY_STORE]
    expected = set(HISTORY_METHODS) | {'<init>()V'}
    require(re.findall(r'^\.class (.*)$', store, re.M) == ['public final L' + HISTORY_STORE[:-6] + ';']
            and not re.search(r'^\.field |^\.annotation ', store, re.M), 'History Store class shell differs')
    store_methods = methods(store)
    require(store_methods.keys() == expected, 'History Store method set differs')
    require(store_methods['<init>()V'].group().splitlines()[0] == '.method private constructor <init>()V',
            'History Store constructor differs')
    for identity in HISTORY_METHODS:
        require(store_methods[identity].group().splitlines()[0] == '.method public static ' + identity,
                'History Store public method differs: ' + identity)

    facade = prehistory[FACADE]
    before = methods(facade)
    require(set(HISTORY_METHODS) <= before.keys() and len(before) == 15,
            'History facade declaration set differs')
    wrappers = {}
    for identity, count in HISTORY_METHODS.items():
        header = before[identity].group().splitlines()[0]
        require(header == '.method public static ' + identity, 'History wrapper declaration differs: ' + identity)
        registers = ', '.join('p' + str(index) for index in range(count))
        if identity.startswith('getVodInfo('):
            wrappers[identity] = (header + '\n    .registers ' + str(count) + '\n\n'
                                  '    invoke-static {' + registers + '}, L' + HISTORY_STORE[:-6] + ';->' + identity +
                                  '\n\n    move-result-object p0\n\n    return-object p0\n.end method')
        else:
            wrappers[identity] = (header + '\n    .registers ' + str(count) + '\n\n'
                                  '    invoke-static {' + registers + '}, L' + HISTORY_STORE[:-6] + ';->' + identity +
                                  '\n\n    return-void\n.end method')
    facade = METHOD.sub(lambda match: wrappers.get(match.group().splitlines()[0].split()[-1], match.group()), facade)
    require(METHOD.sub('', facade) == METHOD.sub('', prehistory[FACADE]),
            'History facade shell/metadata changed')
    require(all(methods(facade)[name].group() == body.group() for name, body in before.items()
                if name not in HISTORY_METHODS), 'Non-history facade body changed')
    staged = dict(prehistory, **{HISTORY_MODEL: model, HISTORY_STORE: store, FACADE: facade})
    return staged, {'completeSourceOwners': sorted('L' + name[:-6] + ';' for name in HISTORY_JAVA_SOURCES),
                    'facadeOwner': 'L' + FACADE[:-6] + ';', 'wrapperMethods': sorted(HISTORY_METHODS),
                    'facadeUnchangedMethodCount': len(before) - len(HISTORY_METHODS),
                    'facadeDeclarationsAndMetadataPreserved': True, 'modelAbiPreserved': True,
                    'wholeFacadeSourceRestored': False}


def classfile_declarations(data):
    """Read only JVM declaration IDs for the few referenced Android boot classes."""
    require(data[:4] == b'\xca\xfe\xba\xbe', 'Boot class file magic differs')
    position = 8
    def take(fmt):
        nonlocal position
        values = struct.unpack_from('>' + fmt, data, position)
        position += struct.calcsize('>' + fmt)
        return values
    count, = take('H')
    pool, index = [None] * count, 1
    while index < count:
        tag, = take('B')
        if tag == 1:
            length, = take('H')
            pool[index] = data[position:position + length].decode('utf-8', errors='replace')
            position += length
        elif tag in (7, 8, 16, 19, 20):
            pool[index], = take('H')
        elif tag in (3, 4, 9, 10, 11, 12, 17, 18):
            take('I')
        elif tag in (5, 6):
            take('Q'); index += 1
        elif tag == 15:
            take('BH')
        else:
            raise ValueError('Unexpected boot class constant tag: ' + str(tag))
        index += 1
    _, this, parent = take('HHH')
    owner = 'L' + pool[pool[this]] + ';'
    parents = ['L' + pool[pool[parent]] + ';'] if parent else []
    interfaces, = take('H')
    parents += ['L' + pool[pool[take('H')[0]]] + ';' for _ in range(interfaces)]
    members = set()
    for kind in ('F', 'M'):
        size, = take('H')
        for _ in range(size):
            _, name, descriptor, attributes = take('HHHH')
            members.add(kind + '|' + owner + '->' + pool[name] + (':' if kind == 'F' else '') + pool[descriptor])
            for _ in range(attributes):
                _, length = take('HI')
                position += length
    require(position <= len(data), 'Boot class declaration bounds differ')
    return owner, parents, members


def verify_source_references(references, facts, android_jar, host_dex, baseline_facts=None):
    """Resolve source dependencies without joining same-name classes across DEXes.

    A class defined by more than one provider is only accepted when the frozen
    S1-0 baseline already carried that duplicate and every copy declares the
    same parents and members; the split-dex order then decides, unchanged.
    """
    require(host_dex is not None and set(host_dex) == {'primary', 'secondary'},
            'Both current host DEX providers are required')
    inventories = {'candidate-core': facts}
    providers = {}
    for name, path in sorted(host_dex.items()):
        path = Path(path).resolve()
        require(path.is_file(), 'Current host DEX provider is missing: ' + name)
        blob = path.read_bytes()
        inventories[name] = dex_facts(blob, 'host-provider-' + name)
        providers[name] = {'path': str(path), 'sha256': digest(blob),
                          'classCount': sum(row.startswith('C|') for row in inventories[name]['symbols'])}

    definitions = {}
    for provider, inventory in inventories.items():
        for row in inventory['symbols']:
            pieces = row.split('|')
            if pieces[0] == 'C':
                definitions.setdefault(pieces[1], []).append({
                    'provider': provider, 'parents': list(filter(None, [pieces[3], *pieces[4].split(',')])),
                    'members': set()})
        for row in inventory['symbols']:
            pieces = row.split('|')
            if pieces[0] in ('M', 'F'):
                owner = pieces[1].split('->', 1)[0]
                matches = [entry for entry in definitions.get(owner, []) if entry['provider'] == provider]
                require(len(matches) == 1, 'Invalid source-reference member declaration: ' + row)
                matches[0]['members'].add('|'.join(pieces[:2]))

    duplicates = {owner: sorted(entry['provider'] for entry in entries)
                  for owner, entries in sorted(definitions.items()) if len(entries) > 1}

    def declared_classes(inventory):
        rows = {}
        for row in inventory['symbols']:
            pieces = row.split('|')
            if pieces[0] == 'C':
                rows.setdefault(pieces[1], []).append((pieces[3], pieces[4]))
        return rows

    baseline_owners = {owner: len(rows) for owner, rows in declared_classes(baseline_facts).items()} \
        if baseline_facts is not None else {}
    for name in host_dex:
        for owner, rows in declared_classes(inventories[name]).items():
            baseline_owners[owner] = baseline_owners.get(owner, 0) + len(rows)
    preexisting_duplicates = {owner for owner, count in baseline_owners.items() if count > 1}
    accepted_duplicates = {}
    boot, checked = set(), []
    with zipfile.ZipFile(android_jar) as archive:
        def ensure(owner):
            if owner not in definitions:
                require(owner.startswith(('Ljava/', 'Ljavax/', 'Landroid/', 'Ldalvik/')),
                        'New core reference owner is not defined by candidate/host/android provider: ' + owner)
                path = owner[1:-1] + '.class'
                require(path in archive.namelist(),
                        'New core boot class absent from configured android.jar: ' + owner)
                actual, bases, declared = classfile_declarations(archive.read(path))
                require(actual == owner, 'Boot declaration owner differs')
                definitions[owner] = [{'provider': 'android.jar', 'parents': bases, 'members': declared}]
                boot.add(owner)
            entries = definitions[owner]
            if len(entries) > 1:
                require(owner in preexisting_duplicates,
                        'Ambiguous touched class provider: ' + owner + ' (' +
                        ','.join(sorted(entry['provider'] for entry in entries)) + ')')
                shapes = {(tuple(entry['parents']), frozenset(entry['members'])) for entry in entries}
                require(len(shapes) == 1,
                        'Duplicate class definitions differ between providers: ' + owner)
                accepted_duplicates[owner] = sorted(entry['provider'] for entry in entries)
            return entries[0]

        for reference in sorted(references):
            kind, target = reference.split('|', 1)
            if kind == 'C':
                if target in {'V', 'Z', 'B', 'S', 'C', 'I', 'J', 'F', 'D'}:
                    checked.append({'reference': reference, 'resolvedBy': 'primitive'})
                    continue
                declaration = ensure(target)
                checked.append({'reference': reference, 'resolvedBy': target,
                                'provider': declaration['provider']})
                continue
            require(kind in ('M', 'F'), 'Unexpected source reference kind: ' + kind)
            owner, member = target.split('->', 1)
            pending, seen, resolved = [owner], set(), None
            while pending:
                current = pending.pop()
                if current in seen:
                    continue
                seen.add(current)
                declaration = ensure(current)
                if kind + '|' + current + '->' + member in declaration['members']:
                    resolved = current
                    break
                if not member.startswith('<init>('):
                    pending.extend(declaration['parents'])
            require(resolved is not None, 'Unresolved new core member reference: ' + reference)
            checked.append({'reference': reference, 'resolvedBy': resolved,
                            'provider': declaration['provider']})
    return {'status': 'PASS', 'checkedReferenceCount': len(checked), 'references': checked,
            'bootDeclarationsRead': sorted(boot), 'providers': providers,
            'preexistingDuplicateProviders': accepted_duplicates,
            'unreachedDuplicateProviders': {owner: names for owner, names in duplicates.items()
                                            if owner not in accepted_duplicates},
            'missingReferences': []}


def compare_route_baseline(ctx, rebuilt_blob, rebuilt_tree, work):
    reference_path = Path(ctx.root) / S1_BASELINE_PATH
    require(reference_path.is_file() and digest(reference_path.read_bytes()) == S1_BASELINE_SHA,
            'Frozen S1-0 core reference path or SHA differs')
    reference_blob = reference_path.read_bytes()
    reference_tree_path = work / 'frozen-s1-reference-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', reference_tree_path,
             reference_path], 'core13-disassemble-frozen-s1-reference')
    reference_tree = read_tree(reference_tree_path)
    from build_host13 import canonical_smali

    def canonical_tree(tree):
        canonical = {owner: canonical_smali(text) for owner, text in tree.items()}
        rows = {owner: text_sha(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
                for owner, value in sorted(canonical.items())}
        aggregate = text_sha(json.dumps(rows, sort_keys=True, separators=(',', ':')))
        return canonical, rows, aggregate

    reference_canonical, reference_rows, reference_aggregate = canonical_tree(reference_tree)
    rebuilt_canonical, rebuilt_rows, rebuilt_aggregate = canonical_tree(rebuilt_tree)
    owner_set_equal = reference_tree.keys() == rebuilt_tree.keys()
    mismatches, changed = [], []
    if owner_set_equal:
        for owner in sorted(reference_tree):
            if reference_canonical[owner] == rebuilt_canonical[owner]:
                continue
            changed.append(owner)
            left, right = reference_canonical[owner], rebuilt_canonical[owner]
            left_methods, right_methods = {row[0]: row for row in left['methods']}, {row[0]: row for row in right['methods']}
            method_differences = []
            for identity in sorted(left_methods.keys() | right_methods.keys()):
                old, new = left_methods.get(identity), right_methods.get(identity)
                if old != new:
                    method_differences.append({'declaration': identity,
                        'referenceCanonical': old, 'rebuiltCanonical': new})
            mismatches.append({'owner': owner, 'referenceSha256': reference_rows[owner],
                               'rebuiltSha256': rebuilt_rows[owner],
                               'classRowsEqual': left['class'] == right['class'],
                               'classAnnotationsEqual': left['annotations'] == right['annotations'],
                               'fieldDeclarationsAndAnnotationsEqual': left['fields'] == right['fields'],
                               'methodDifferences': method_differences})
    reference_facts = dex_facts(reference_blob, 'frozen-s1-core')
    rebuilt_facts = dex_facts(rebuilt_blob, 'reassembled-route-only-core')
    budget_at = {'types': 64, 'protos': 72, 'fields': 80, 'methods': 88, 'classes': 96}
    budgets = lambda data: {name: struct.unpack_from('<I', data, offset)[0]
                            for name, offset in budget_at.items()}
    symbol_added = sorted(rebuilt_facts['symbols'] - reference_facts['symbols'])
    symbol_removed = sorted(reference_facts['symbols'] - rebuilt_facts['symbols'])
    reference_added = sorted(rebuilt_facts['references'] - reference_facts['references'])
    reference_removed = sorted(reference_facts['references'] - rebuilt_facts['references'])
    result = {
        'status': 'PASS' if owner_set_equal and not changed and not symbol_added and not symbol_removed
                  and not reference_added and not reference_removed and budgets(reference_blob) == budgets(rebuilt_blob) else 'FAIL',
        'frozenReference': {'path': str(reference_path), 'sha256': digest(reference_blob),
                            'classCount': len(reference_tree)},
        'routeOnlyRebuild': {'sha256': digest(rebuilt_blob), 'classCount': len(rebuilt_tree)},
        'canonicalizer': {'source': 'tools/build_host13.py:canonical_smali',
                          'excluded': ['comments', 'whitespace-only layout', '.line', '.local', '.end local',
                                       '.restart local', '.source', '.prologue', '.epilogue',
                                       'unannotated .param debug names/register-only records'],
                          'preserved': ['class/member declarations and flags', 'annotations and annotated parameter registers',
                                        'labels, registers, instructions, strings, catches and executable directives'],
                          'referenceOwnerAggregateSha256': reference_aggregate,
                          'rebuiltOwnerAggregateSha256': rebuilt_aggregate,
                          'perOwnerSha256': {'reference': reference_rows, 'rebuilt': rebuilt_rows}},
        'ownerSetEqual': owner_set_equal, 'referenceOnlyOwners': sorted(reference_tree.keys() - rebuilt_tree.keys()),
        'rebuiltOnlyOwners': sorted(rebuilt_tree.keys() - reference_tree.keys()),
        'canonicalChangedOwners': changed, 'canonicalDifferences': mismatches,
        'dexFacts': {'symbolsEqual': not symbol_added and not symbol_removed,
                     'symbolAdded': symbol_added, 'symbolRemoved': symbol_removed,
                     'referencesEqual': not reference_added and not reference_removed,
                     'referencesAdded': reference_added, 'referencesRemoved': reference_removed,
                     'budgetEqual': budgets(reference_blob) == budgets(rebuilt_blob),
                     'referenceBudget': budgets(reference_blob), 'rebuiltBudget': budgets(rebuilt_blob)},
    }
    return reference_blob, result


def compare_model_baseline(ctx, rebuilt_blob, rebuilt_tree, work, reference_path, reference_sha, label, rebuild_key):
    require(reference_path.is_file() and digest(reference_path.read_bytes()) == reference_sha,
            'Frozen ' + label + ' reference path or SHA differs')
    reference_blob = reference_path.read_bytes()
    reference_tree_path = work / ('frozen-s1-' + label + '-reference-smali')
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', reference_tree_path,
             reference_path], 'core13-disassemble-frozen-s1-' + label + '-reference')
    reference_tree = read_tree(reference_tree_path)
    from build_host13 import canonical_smali

    def canonical_tree(tree):
        canonical = {owner: canonical_smali(text) for owner, text in tree.items()}
        rows = {owner: text_sha(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')))
                for owner, value in sorted(canonical.items())}
        aggregate = text_sha(json.dumps(rows, sort_keys=True, separators=(',', ':')))
        return canonical, rows, aggregate

    reference_canonical, reference_rows, reference_aggregate = canonical_tree(reference_tree)
    rebuilt_canonical, rebuilt_rows, rebuilt_aggregate = canonical_tree(rebuilt_tree)
    owner_set_equal = reference_tree.keys() == rebuilt_tree.keys()
    changed = sorted(owner for owner in reference_tree.keys() & rebuilt_tree.keys()
                     if reference_canonical[owner] != rebuilt_canonical[owner])
    reference_facts = dex_facts(reference_blob, 'frozen-s1-' + label + '-core')
    rebuilt_facts = dex_facts(rebuilt_blob, 'reassembled-pre-' + label + '-core')
    budget_at = {'types': 64, 'protos': 72, 'fields': 80, 'methods': 88, 'classes': 96}
    budgets = lambda data: {name: struct.unpack_from('<I', data, offset)[0] for name, offset in budget_at.items()}
    symbol_added = sorted(rebuilt_facts['symbols'] - reference_facts['symbols'])
    symbol_removed = sorted(reference_facts['symbols'] - rebuilt_facts['symbols'])
    reference_added = sorted(rebuilt_facts['references'] - reference_facts['references'])
    reference_removed = sorted(reference_facts['references'] - rebuilt_facts['references'])
    budget_equal = budgets(reference_blob) == budgets(rebuilt_blob)
    result = {
        'status': 'PASS' if owner_set_equal and not changed and not symbol_added and not symbol_removed
                  and not reference_added and not reference_removed and budget_equal else 'FAIL',
        'frozenReference': {'path': str(reference_path), 'sha256': digest(reference_blob),
                            'classCount': len(reference_tree)},
        rebuild_key: {'sha256': digest(rebuilt_blob), 'classCount': len(rebuilt_tree)},
        'canonicalizer': {'source': 'tools/build_host13.py:canonical_smali',
                          'referenceOwnerAggregateSha256': reference_aggregate,
                          'rebuiltOwnerAggregateSha256': rebuilt_aggregate,
                          'perOwnerSha256': {'reference': reference_rows, 'rebuilt': rebuilt_rows}},
        'ownerSetEqual': owner_set_equal, 'canonicalChangedOwners': changed,
        'dexFacts': {'symbolsEqual': not symbol_added and not symbol_removed,
                     'symbolAdded': symbol_added, 'symbolRemoved': symbol_removed,
                     'referencesEqual': not reference_added and not reference_removed,
                     'referencesAdded': reference_added, 'referencesRemoved': reference_removed,
                     'budgetEqual': budget_equal,
                     'referenceBudget': budgets(reference_blob), 'rebuiltBudget': budgets(rebuilt_blob)},
    }
    report_path = Path(ctx.out) / (label + '-baseline.json')
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    require(result['status'] == 'PASS', 'Pre-' + label + ' canonical/DEX baseline differs; see ' + str(report_path))
    return reference_path, result


def compare_history_baseline(ctx, rebuilt_blob, rebuilt_tree, work):
    reference = Path(ctx.root) / S1_HISTORY_BASELINE_PATH
    reference_path, result = compare_model_baseline(ctx, rebuilt_blob, rebuilt_tree, work, reference,
                                                    S1_HISTORY_BASELINE_SHA, 'history', 'preHistoryRebuild')
    baseline_path = Path(ctx.root) / S1_HISTORY_CANONICAL_PATH
    require(baseline_path.is_file() and digest(baseline_path.read_bytes()) == S1_HISTORY_CANONICAL_SHA,
            'Frozen S1-1 canonical history baseline changed or is missing')
    baseline = json.loads(baseline_path.read_text(encoding='utf-8'))
    frozen_rows = baseline.get('perOwnerSha256') or {}
    require(baseline.get('canonicalizer') == 'tools/build_host13.py:canonical_smali'
            and baseline.get('classCount') == S1_HISTORY_CANONICAL_CLASS_COUNT
            and len(frozen_rows) == S1_HISTORY_CANONICAL_CLASS_COUNT,
            'Frozen S1-1 canonical history baseline is incomplete')
    require(baseline['frozenArtifact']['sha256']
            == 'bfcceff1e375e4bb59495a303718ba5df75ef09613ab1a3fa34af5d70fff3e4b',
            'Frozen S1-1 canonical history baseline records another original artifact')
    canonicalizer = result['canonicalizer']
    require(canonicalizer['perOwnerSha256']['reference'] == frozen_rows
            and canonicalizer['referenceOwnerAggregateSha256'] == baseline['aggregateSha256'],
            'Restored history reference differs from the frozen S1-1 canonical rows')
    result['frozenCanonicalBaseline'] = {
        'path': str(baseline_path), 'sha256': S1_HISTORY_CANONICAL_SHA,
        'classCount': baseline['classCount'], 'aggregateSha256': baseline['aggregateSha256'],
        'originalArtifact': baseline['frozenArtifact']}
    report_path = Path(ctx.out) / 'history-baseline.json'
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return reference_path, result


def compare_sourcebean_baseline(ctx, rebuilt_blob, rebuilt_tree, work):
    reference = Path(ctx.root) / S1_SOURCE_BEAN_BASELINE_PATH
    result = compare_model_baseline(ctx, rebuilt_blob, rebuilt_tree, work, reference, S1_SOURCE_BEAN_BASELINE_SHA,
                                    'sourcebean', 'preSourceBeanRebuild')
    return result


def compare_search_baseline(ctx, rebuilt_blob, rebuilt_tree, work, reference_tree, reference_blob):
    """Require the search stage to change only the migrated members of the searched owners."""
    from build_host13 import canonical_smali
    canonical = lambda tree: {owner: canonical_smali(text) for owner, text in tree.items()}
    reference_canonical, rebuilt_canonical = canonical(reference_tree), canonical(rebuilt_tree)
    require(reference_tree.keys() == rebuilt_tree.keys(), 'Search stage changed the owner set')
    changed = sorted(owner for owner in reference_tree if reference_canonical[owner] != rebuilt_canonical[owner])
    require(set(changed) <= set(SEARCH_OWNERS),
            'Search stage changed owners other than the targets: ' + repr(changed))

    def by_identity(rows):
        result = {}
        for header, annotations, body in rows:
            match = re.match(r'^\.method\b[^\n]*?([\w$<>-]+)\(([^)]*)\)(\S+)$', header)
            require(match is not None, 'Malformed canonical method header: ' + header)
            result[match.group(1) + '(' + match.group(2) + ')' + match.group(3)] = (header, annotations, body)
        return result

    differences, preserved_count, changed_by_owner = {}, 0, {}
    for owner in SEARCH_OWNERS:
        left, right = reference_canonical[owner], rebuilt_canonical[owner]
        require(left['class'] == right['class'] and left['annotations'] == right['annotations']
                and left['fields'] == right['fields'],
                'Search stage changed the class shell, annotations or fields: ' + owner)
        left_methods, right_methods = by_identity(left['methods']), by_identity(right['methods'])
        require(left_methods.keys() == right_methods.keys(),
                'Search stage changed the declared method set: ' + owner)
        owner_differences = sorted(identity for identity in left_methods
                                   if left_methods[identity] != right_methods[identity])
        require(set(owner_differences) <= SEARCH_OWNERS[owner],
                'Search stage changed unexpected methods in ' + owner + ': ' + repr(owner_differences))
        differences.update({owner + '|' + identity: identity for identity in owner_differences})
        changed_by_owner['L' + owner[:-6] + ';'] = owner_differences
        preserved_count += len(left_methods) - len(owner_differences)
    reference_facts = dex_facts(reference_blob, 'pre-search-core')
    rebuilt_facts = dex_facts(rebuilt_blob, 'search-core')
    require(reference_facts['symbols'] == rebuilt_facts['symbols'],
            'Search stage changed the DEX symbol table: ' + repr(sorted(
                reference_facts['symbols'] ^ rebuilt_facts['symbols'])[:8]))
    require(reference_facts['references'] == rebuilt_facts['references'],
            'Search stage changed the DEX reference table: ' + repr(sorted(
                reference_facts['references'] ^ rebuilt_facts['references'])[:8]))
    budgets = lambda data: {name: struct.unpack_from('<I', data, offset)[0]
                            for name, offset in (('types', 64), ('protos', 72), ('fields', 80),
                                                 ('methods', 88), ('classes', 96))}
    require(budgets(reference_blob) == budgets(rebuilt_blob), 'Search stage changed the DEX identifier budget')
    changed_methods = sorted('L' + key.split('|', 1)[0][:-6] + ';->' + key.split('|', 1)[1]
                             for key in differences)
    result = {
        'status': 'PASS', 'comparedExistingClassCount': len(reference_tree),
        'changedOwners': changed, 'changedMethods': sorted(differences.values()),
        'changedMembers': changed_methods, 'changedMethodsByOwner': changed_by_owner,
        'migratedMethods': sorted(SEARCH_MIGRATED),
        'migratedMethodsIdenticalToReference': sorted(set(SEARCH_MIGRATED) - set(changed_methods)),
        'preservedMethodCount': preserved_count,
        'classShellAnnotationsAndFieldsPreserved': True, 'ownerSetEqual': True,
        'dexFacts': {'symbolsEqual': True, 'referencesEqual': True, 'budgetEqual': True,
                     'budget': budgets(rebuilt_blob)},
    }
    report_path = Path(ctx.out) / 'search-baseline.json'
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return result, report_path


def build_dex(ctx, inputs_dir, *, host_dex=None):
    """Return (DEX bytes, report); ctx.work is this component's exclusive directory."""
    inputs_dir, work = Path(inputs_dir).resolve(), Path(ctx.work).resolve()
    inputs, preparation = checked_inputs(inputs_dir)
    require(not (inputs_dir == work or inputs_dir.is_relative_to(work)), 'Work overlaps authenticated inputs')
    destinations = [work / (name + '-smali') for name in (*INPUT_SHA, 'merged', 'readback')]
    output = work / 'classes.dex'
    require(not output.exists() and all(not p.exists() for p in destinations), 'Core output paths must be fresh')
    signer_path = Path(ctx.archive) / 'signer-public.json'
    signer = json.loads(signer_path.read_text(encoding='utf-8'))['certificate_sha256']
    patch_smali('', signer)
    source_hashes = source_snapshot(Path(ctx.root))
    tools = {}
    for group, names in (('tools', ('java', 'javac', 'd8', 'android', 'smali', 'baksmali')),
                         ('libraries', ('d8', 'smali', 'baksmali', 'dexlib2'))):
        for name in names:
            path = Path(getattr(ctx, group)[name])
            value = digest(path.read_bytes())
            require(value == ctx.manifest[group][name]['sha256'], 'Pinned core dependency changed: ' + group + '/' + name)
            tools[group + '/' + name] = {'path': str(path), 'sha256': value}
    manifest_sha = text_sha(json.dumps(ctx.manifest, sort_keys=True))
    work.mkdir(parents=True, exist_ok=True)
    start_command = len(ctx.commands)
    trees, identity_counts = {}, {}
    for branch, dex in inputs.items():
        tree = work / (branch + '-smali')
        ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree, dex],
                'core13-disassemble-' + branch, expected=0)
        trees[branch], identity_counts[branch] = normalize_tree(read_tree(tree), signer)
    original, own, upstream = (trees[name] for name in INPUT_SHA)
    baseline, changed = merge_trees(original, own, upstream)
    routing_tree = work / 'routing-smali'
    for name, text in baseline.items():
        path = routing_tree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    baseline_dex = work / 'routing-baseline.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', baseline_dex, routing_tree],
            'core13-verify-s1-reference')
    baseline_blob = baseline_dex.read_bytes()
    reference_blob, route_comparison = compare_route_baseline(ctx, baseline_blob, baseline, work)
    route_report_path = Path(ctx.out) / 'route-only-baseline.json'
    route_report_path.write_text(json.dumps(route_comparison, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    require(route_comparison['status'] == 'PASS',
            'Route-only baseline differs from frozen S1-0 core; see ' + str(route_report_path))
    collection_compiled, collection_module_facts, collection_compilation = compile_collect(ctx, work)
    prehistory, collection = stage_collect(baseline, collection_compiled)
    prehistory_stage = work / 'prehistory-smali'
    for name, text in prehistory.items():
        path = prehistory_stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    prehistory_dex = work / 'prehistory.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', prehistory_dex, prehistory_stage],
            'core13-assemble-pre-history', expected=0)
    prehistory_readback = work / 'prehistory-readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', prehistory_readback, prehistory_dex],
            'core13-readback-pre-history', expected=0)
    prehistory_actual = read_tree(prehistory_readback)
    verify_readback(prehistory, prehistory_actual)
    history_reference, history_baseline = compare_history_baseline(ctx, prehistory_dex.read_bytes(),
                                                                    prehistory_actual, work)
    history_compiled, history_module_facts, history_compilation = compile_history(ctx, work)
    merged, history = stage_history(prehistory, history_compiled)
    pre_sourcebean_stage = work / 'pre-sourcebean-smali'
    for name, text in merged.items():
        path = pre_sourcebean_stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    pre_sourcebean_dex = work / 'pre-sourcebean.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', pre_sourcebean_dex,
             pre_sourcebean_stage], 'core13-assemble-pre-sourcebean', expected=0)
    pre_sourcebean_readback = work / 'pre-sourcebean-readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', pre_sourcebean_readback,
             pre_sourcebean_dex], 'core13-readback-pre-sourcebean', expected=0)
    pre_sourcebean_actual = read_tree(pre_sourcebean_readback)
    verify_readback(merged, pre_sourcebean_actual)
    sourcebean_reference, sourcebean_baseline = compare_sourcebean_baseline(
        ctx, pre_sourcebean_dex.read_bytes(), pre_sourcebean_actual, work)
    sourcebean_compiled, sourcebean_module_facts, sourcebean_compilation = compile_sourcebean(ctx, work)
    merged, sourcebean = stage_sourcebean(merged, sourcebean_compiled)
    presearch_stage = work / 'pre-search-smali'
    for name, text in merged.items():
        path = presearch_stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    presearch_dex = work / 'pre-search.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', presearch_dex, presearch_stage],
            'core13-assemble-pre-search', expected=0)
    presearch_readback = work / 'pre-search-readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', presearch_readback, presearch_dex],
            'core13-readback-pre-search', expected=0)
    presearch_actual = read_tree(presearch_readback)
    verify_readback(merged, presearch_actual)
    search_compiled, search_module_facts, search_compilation = compile_search(ctx, work)
    staged, search = stage_search(merged, search_compiled)
    pre_appdata_stage = work / 'pre-appdata-smali'
    for name, text in staged.items():
        path = pre_appdata_stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    pre_appdata_dex = work / 'pre-appdata.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', pre_appdata_dex,
             pre_appdata_stage], 'core13-assemble-pre-appdata', expected=0)
    pre_appdata_readback = work / 'pre-appdata-readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', pre_appdata_readback,
             pre_appdata_dex], 'core13-readback-pre-appdata', expected=0)
    pre_appdata_actual = read_tree(pre_appdata_readback)
    verify_readback(staged, pre_appdata_actual)
    appdata_reference, appdata_reference_report = verify_appdata_reference(ctx, work, pre_appdata_actual)
    appdata_compiled, appdata_module_facts, appdata_compilation = compile_appdata(ctx, work)
    appdata_baseline = {
        'status': 'PASS', 'comparedExistingClassCount': len(pre_appdata_actual),
        'nonTargetOwnerCount': len(pre_appdata_actual) - len(APPDATA_OWNERS),
        'allowedChangedExistingOwners': sorted('L' + owner[:-6] + ';' for owner in APPDATA_OWNERS),
        'referencePath': S1_APPDATA_BASELINE_PATH, 'referenceSha256': S1_APPDATA_BASELINE_SHA,
        'referenceMatchesPreAppDataRebuild': appdata_reference_report['canonicalTreeEquality'],
    }
    staged, appdata = stage_appdata(staged, appdata_compiled)
    pre_historyhelper_stage = work / 'pre-historyhelper-smali'
    for name, text in staged.items():
        path = pre_historyhelper_stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    pre_historyhelper_dex = work / 'pre-historyhelper.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', pre_historyhelper_dex,
             pre_historyhelper_stage], 'core13-assemble-pre-historyhelper', expected=0)
    pre_historyhelper_readback = work / 'pre-historyhelper-readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o',
             pre_historyhelper_readback, pre_historyhelper_dex],
            'core13-readback-pre-historyhelper', expected=0)
    pre_historyhelper_actual = read_tree(pre_historyhelper_readback)
    verify_readback(staged, pre_historyhelper_actual)
    historyhelper_reference, historyhelper_reference_report = verify_historyhelper_reference(
        ctx, work, pre_historyhelper_actual)
    historyhelper_compiled, historyhelper_module_facts, historyhelper_compilation = compile_historyhelper(
        ctx, work)
    historyhelper_baseline = {
        'status': 'PASS', 'comparedExistingClassCount': len(pre_historyhelper_actual),
        'nonTargetOwnerCount': len(pre_historyhelper_actual) - 1,
        'allowedChangedExistingOwners': ['L' + HISTORYHELPER_OWNER[:-6] + ';'],
        'referencePath': S1_HISTORYHELPER_BASELINE_PATH,
        'referenceSha256': S1_HISTORYHELPER_BASELINE_SHA,
        'referenceMatchesPreHistoryHelperRebuild': historyhelper_reference_report['canonicalTreeEquality'],
    }
    staged, historyhelper = stage_historyhelper(staged, historyhelper_compiled)
    pre_roomdata_stage = work / 'pre-roomdata-smali'
    for name, text in staged.items():
        path = pre_roomdata_stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    pre_roomdata_dex = work / 'pre-roomdata.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', pre_roomdata_dex,
             pre_roomdata_stage], 'core13-assemble-pre-roomdata', expected=0)
    pre_roomdata_readback = work / 'pre-roomdata-readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o',
             pre_roomdata_readback, pre_roomdata_dex],
            'core13-readback-pre-roomdata', expected=0)
    pre_roomdata_actual = read_tree(pre_roomdata_readback)
    verify_readback(staged, pre_roomdata_actual)
    roomdata_reference, roomdata_reference_report = verify_roomdata_reference(
        ctx, work, pre_roomdata_actual)
    roomdata_compiled, roomdata_module_facts, roomdata_compilation = compile_roomdata(ctx, work)
    roomdata_baseline = {
        'status': 'PASS', 'comparedExistingClassCount': len(pre_roomdata_actual),
        'nonTargetOwnerCount': len(pre_roomdata_actual) - 1,
        'allowedChangedExistingOwners': ['L' + ROOMDATA_OWNER[:-6] + ';'],
        'referencePath': S1_ROOMDATA_BASELINE_PATH,
        'referenceSha256': S1_ROOMDATA_BASELINE_SHA,
        'referenceMatchesPreRoomDataRebuild': roomdata_reference_report['canonicalTreeEquality'],
    }
    pre_vodinfo, roomdata = stage_roomdata(staged, roomdata_compiled)
    vodinfo_reference = verify_vodinfo_reference(ctx, work, pre_vodinfo)
    vodinfo_compiled, vodinfo_facts, vodinfo_compilation = compile_vodinfo(ctx, work)
    staged, vodinfo = stage_vodinfo(pre_vodinfo, vodinfo_compiled)
    pre_playabledetail_stage = work / 'pre-playabledetail-smali'
    for name, text in staged.items():
        path = pre_playabledetail_stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    pre_playabledetail_dex = work / 'pre-playabledetail.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', pre_playabledetail_dex,
             pre_playabledetail_stage], 'core13-assemble-pre-playabledetail', expected=0)
    pre_playabledetail_readback = work / 'pre-playabledetail-readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o',
             pre_playabledetail_readback, pre_playabledetail_dex],
            'core13-readback-pre-playabledetail', expected=0)
    pre_playabledetail_actual = read_tree(pre_playabledetail_readback)
    verify_readback(staged, pre_playabledetail_actual)
    playable_reference, playable_reference_report = verify_playabledetail_reference(
        ctx, work, pre_playabledetail_actual)
    pre_playabledetail_blob = pre_playabledetail_dex.read_bytes()
    staged, playable = stage_playabledetail(pre_playabledetail_actual,
                                            {SEARCH_OWNER: search_compiled[SEARCH_OWNER]})
    staged_path = work / 'merged-playabledetail-smali'
    for name, text in staged.items():
        path = staged_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', output, staged_path],
            'core13-assemble', expected=0)
    blob = output.read_bytes()
    before, after = dex_facts(inputs['upstream'].read_bytes(), 'upstream-core'), dex_facts(blob, 'own-core13')
    collect_store_owner, history_store_owner = 'L' + STORE[:-6] + ';', 'L' + HISTORY_STORE[:-6] + ';'
    store_symbols = set()
    for owner, signatures in ((collect_store_owner, COLLECT_METHODS), (history_store_owner, HISTORY_METHODS)):
        store_symbols.update({'C|' + owner + '|17|Ljava/lang/Object;|',
                              'M|' + owner + '-><init>()V|65538',
                              *('M|' + owner + '->' + name + '|9' for name in signatures)})
    require(after['symbols'] == before['symbols'] | store_symbols,
            'Core13 changed an upstream declaration or emitted an unreviewed Store member')
    baseline_facts = dex_facts(baseline_blob, 'pre-S1-core')
    source_references = verify_source_references(collection_module_facts['references'] |
                                                history_module_facts['references'] |
                                                sourcebean_module_facts['references'] |
                                                 search_module_facts['references'] |
                                                 appdata_module_facts['references'] |
                                                (historyhelper_module_facts['references'] - {
                                                    'M|L' + HISTORYHELPER_OWNER[:-6] + ';-><init>()V'}) |
                                                 (roomdata_module_facts['references'] - {
                                                     'M|L' + ROOMDATA_OWNER[:-6] + ';-><init>()V'}) |
                                                 # javac emits generic Signature metadata for the frozen
                                                 # VodInfo fields. It is a DEX annotation type, not a
                                                 # runtime provider; the final class shell keeps it.
                                                 (vodinfo_facts['references'] - {
                                                     'C|Ldalvik/annotation/Signature;'}) |
                                                (after['references'] - baseline_facts['references']),
                                                after, ctx.tools['android'], host_dex, baseline_facts)
    budget = {name: struct.unpack_from('<I', blob, offset)[0] for name, offset in
              (('types', 64), ('protos', 72), ('fields', 80), ('methods', 88), ('classes', 96))}
    require(all(count <= 65536 for count in budget.values()), 'Core13 exceeds DEX identifier budget')
    pre_playabledetail_facts = dex_facts(pre_playabledetail_blob, 'pre-playable-core')
    pre_playabledetail_budget = {
        name: struct.unpack_from('<I', pre_playabledetail_blob, offset)[0] for name, offset in
        (('types', 64), ('protos', 72), ('fields', 80), ('methods', 88), ('classes', 96))}
    require(pre_playabledetail_facts['symbols'] == after['symbols'],
            'PlayableDetail changed the DEX symbol table')
    require(pre_playabledetail_facts['references'] == after['references'],
            'PlayableDetail changed the DEX reference table')
    require(pre_playabledetail_budget == budget,
            'PlayableDetail changed the DEX identifier budget')
    readback = work / 'readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', readback, output],
            'core13-readback', expected=0)
    actual = read_tree(readback)
    verify_readback(staged, actual)
    require(source_snapshot(Path(ctx.root)) == source_hashes, 'Core build source/stub input changed during compilation')
    require(text_sha(json.dumps(ctx.manifest, sort_keys=True)) == manifest_sha, 'Core build manifest changed')
    for row in tools.values():
        require(digest(Path(row['path']).read_bytes()) == row['sha256'], 'Core compiler dependency changed during build')
    checked_inputs(inputs_dir)
    all_stores = {STORE, HISTORY_STORE}
    fixed = baseline.keys() - {MODEL, HISTORY_MODEL, FACADE, SOURCE_BEAN, *SEARCH_OWNERS,
                               *APPDATA_OWNERS, HISTORYHELPER_OWNER, VODINFO_OWNER}
    require(actual.keys() == baseline.keys() | all_stores, 'Core source overlay changed the owner set')
    require(all(actual[name] == baseline[name] for name in fixed), 'Core source overlay changed a fixed owner')
    require(actual[SOURCE_BEAN] != pre_sourcebean_actual[SOURCE_BEAN], 'SourceBean model owner was not rebuilt')
    rebuilt_search = {owner: actual[owner] != merged[owner] for owner in SEARCH_OWNERS}
    require(rebuilt_search[SEARCH_OWNER], 'Search owner was not rebuilt from source')
    rebuilt_appdata = {owner: pre_historyhelper_actual[owner] != pre_appdata_actual[owner]
                       for owner in APPDATA_OWNERS}
    require(all(rebuilt_appdata.values()), 'An AppData owner was not rebuilt from source')
    require(actual[HISTORYHELPER_OWNER] != pre_historyhelper_actual[HISTORYHELPER_OWNER],
            'HistoryHelper owner was not rebuilt from source')
    require(actual[ROOMDATA_OWNER] != pre_roomdata_actual[ROOMDATA_OWNER],
            'RoomDataManger owner was not rebuilt from source')
    require({name for name in pre_playabledetail_actual
             if pre_playabledetail_actual[name] != pre_vodinfo[name]} == {VODINFO_OWNER},
            'VodInfo migration changed an unrelated owner or failed to replace VodInfo')
    require({name for name in actual if actual[name] != pre_playabledetail_actual[name]} == {SEARCH_OWNER},
            'PlayableDetail migration changed an unrelated owner or failed to replace SourceViewModel')
    vodinfo.update(status='PASS', compilation=vodinfo_compilation,
                   referenceArtifact=str(vodinfo_reference), referenceSha256=S1_VODINFO_BASELINE_SHA,
                   preSpliceTreeMatchesReference=True, preservedOwnerCount=len(actual) - 1,
                   finalOwnerSha256=text_sha(actual[VODINFO_OWNER]), candidateCoreSha256=digest(blob))
    playable_before_methods = methods(pre_playabledetail_actual[SEARCH_OWNER])
    playable_final_methods = methods(actual[SEARCH_OWNER])
    playable_changed_methods = sorted(
        name for name in playable_before_methods
        if playable_before_methods[name].group() != playable_final_methods[name].group())
    require(playable_changed_methods == sorted(PLAYABLEDETAIL_METHODS),
            'PlayableDetail changed-method set differs from the reviewed member')
    require(playable.get('changedMethods') == playable_changed_methods,
            'PlayableDetail staged changed-method set differs from the final output')
    playable.update(
        status='PASS', referenceArtifact=str(playable_reference),
        referenceSha256=S1_PLAYABLEDETAIL_BASELINE_SHA,
        preSpliceTreeMatchesReference=True, preservedOwnerCount=len(actual) - 1,
        finalOwnerSha256=text_sha(actual[SEARCH_OWNER]), candidateCoreSha256=digest(blob),
        changedMethods=playable_changed_methods,
        methodSha256={name: text_sha(body.group()) for name, body in playable_final_methods.items()},
        dexSymbolsPreserved=True, dexReferencesPreserved=True, dexBudgetPreserved=True,
        dexBudget=budget, ownerSetEqual=True, referenceSetUnchanged=True,
        finalClassCount=len(actual))
    roomdata_baseline.update(
        finalClassCount=len(pre_vodinfo),
        actualChangedExistingOwners=sorted('L' + name[:-6] + ';' for name in pre_roomdata_actual
                                           if pre_vodinfo.get(name) != pre_roomdata_actual[name]),
        allowedAddedOwners=[], actualAddedOwners=sorted('L' + name[:-6] + ';'
                                                       for name in pre_vodinfo.keys() - pre_roomdata_actual.keys()),
        referenceSetUnchanged=True, clinitMigratedFromSource=True,
        changedMethodsByOwner={('L' + ROOMDATA_OWNER[:-6] + ';'): sorted(
            name for name in methods(pre_roomdata_actual[ROOMDATA_OWNER])
            if methods(actual[ROOMDATA_OWNER])[name].group() !=
            methods(pre_roomdata_actual[ROOMDATA_OWNER])[name].group())},
        byteIdenticalSourceMethods=sorted(
            name for name in ROOMDATA_SOURCE_METHODS
            if methods(actual[ROOMDATA_OWNER])[name].group() ==
            methods(pre_roomdata_actual[ROOMDATA_OWNER])[name].group()),
        frozenMethodsByteIdentical={
            name: methods(actual[ROOMDATA_OWNER])[name].group() ==
                  methods(pre_roomdata_actual[ROOMDATA_OWNER])[name].group()
            for name in sorted(ROOMDATA_FROZEN_METHODS)},
    )
    require(roomdata_baseline['actualChangedExistingOwners'] ==
            roomdata_baseline['allowedChangedExistingOwners'],
            'RoomDataManger changed-owner set differs from the frozen contract: ' +
            repr(roomdata_baseline['actualChangedExistingOwners']))
    require(roomdata_baseline['actualAddedOwners'] == [],
            'RoomDataManger source build added or removed an owner')
    require(set(roomdata_baseline['changedMethodsByOwner']['L' + ROOMDATA_OWNER[:-6] + ';']) <=
            ROOMDATA_SOURCE_METHODS,
            'RoomDataManger changed a frozen synthetic lambda bridge')
    require(set(roomdata_baseline['changedMethodsByOwner']['L' + ROOMDATA_OWNER[:-6] + ';']) |
            set(roomdata_baseline['byteIdenticalSourceMethods']) == ROOMDATA_SOURCE_METHODS,
            'RoomDataManger source-method provenance inventory differs')
    require(all(roomdata_baseline['frozenMethodsByteIdentical'].values()),
            'RoomDataManger synthetic lambda bridge changed byte-for-byte')
    historyhelper_baseline.update(
        finalClassCount=len(actual),
        actualChangedExistingOwners=sorted('L' + name[:-6] + ';' for name in pre_historyhelper_actual
                                           if pre_roomdata_actual.get(name) != pre_historyhelper_actual[name]),
        allowedAddedOwners=[], actualAddedOwners=sorted('L' + name[:-6] + ';'
                                                       for name in pre_roomdata_actual.keys() - pre_historyhelper_actual.keys()),
        referenceSetUnchanged=True,
        changedMethodsByOwner={('L' + HISTORYHELPER_OWNER[:-6] + ';'): sorted(
            name for name in methods(pre_historyhelper_actual[HISTORYHELPER_OWNER])
            if methods(pre_roomdata_actual[HISTORYHELPER_OWNER])[name].group() !=
            methods(pre_historyhelper_actual[HISTORYHELPER_OWNER])[name].group())})
    require(historyhelper_baseline['actualChangedExistingOwners'] ==
            historyhelper_baseline['allowedChangedExistingOwners'],
            'HistoryHelper changed-owner set differs from the frozen contract: ' +
            repr(historyhelper_baseline['actualChangedExistingOwners']))
    require(historyhelper_baseline['actualAddedOwners'] == [],
            'HistoryHelper source build added or removed an owner')
    require(set(historyhelper_baseline['changedMethodsByOwner']['L' + HISTORYHELPER_OWNER[:-6] + ';']) ==
            HISTORYHELPER_METHODS,
            'HistoryHelper changed-method set differs from the reviewed members')
    appdata_baseline.update(
        finalClassCount=len(actual),
        actualChangedExistingOwners=sorted('L' + name[:-6] + ';' for name in pre_appdata_actual
                                           if pre_historyhelper_actual.get(name) != pre_appdata_actual[name]),
        allowedAddedOwners=[], actualAddedOwners=sorted('L' + name[:-6] + ';'
                                                       for name in pre_historyhelper_actual.keys() -
                                                       pre_appdata_actual.keys()),
        referenceSetUnchanged=True, clinitFrozen=True,
        changedMethodsByOwner={('L' + owner[:-6] + ';'): sorted(
            name for name in methods(pre_appdata_actual[owner])
            if methods(pre_historyhelper_actual[owner])[name].group() !=
            methods(pre_appdata_actual[owner])[name].group())
            for owner in APPDATA_OWNERS})
    require(appdata_baseline['actualChangedExistingOwners'] == appdata_baseline['allowedChangedExistingOwners'],
            'AppData changed-owner set differs from the frozen contract')
    require(appdata_baseline['actualAddedOwners'] == [], 'AppData source build added or removed an owner')
    require(all(set(appdata_baseline['changedMethodsByOwner']['L' + owner[:-6] + ';']) == targets
                for owner, targets in APPDATA_OWNERS.items()),
            'AppData changed-method set differs from the reviewed members')
    
    # The search delta is measured on the pre-AppData stage so a later module cannot
    # leak into it.
    search_baseline, search_baseline_path = compare_search_baseline(
        ctx, pre_appdata_dex.read_bytes(), pre_appdata_actual, work,
        presearch_actual, presearch_dex.read_bytes())
    upstream_changed = sorted(name for name in original.keys() & upstream.keys() if original[name] != upstream[name])
    upstream_added = sorted(upstream.keys() - original.keys())
    preserved = [name for name in upstream_changed + upstream_added
                 if name not in {MODEL, HISTORY_MODEL, FACADE, SOURCE_BEAN, *SEARCH_OWNERS,
                                 *APPDATA_OWNERS, HISTORYHELPER_OWNER, VODINFO_OWNER}]
    require(all(actual[name] == upstream[name] for name in preserved), 'Core lost an upstream change outside reviewed targets')
    sourcebean_baseline.update(
        status='PASS', comparedExistingClassCount=len(pre_sourcebean_actual),
        nonTargetOwnerCount=len(pre_sourcebean_actual) - 1, finalClassCount=len(merged),
        allowedChangedExistingOwners=['L' + SOURCE_BEAN[:-6] + ';'],
        actualChangedExistingOwners=sorted('L' + name[:-6] + ';' for name in pre_sourcebean_actual
                                           if merged.get(name) != pre_sourcebean_actual[name]),
        allowedAddedOwners=[], actualAddedOwners=sorted('L' + name[:-6] + ';'
                                                        for name in merged.keys() - pre_sourcebean_actual.keys()),
        modelAbiPreserved=sourcebean['modelAbiPreserved'], fieldCount=sourcebean['fieldCount'],
        methodCount=sourcebean['methodCount'], classAndFieldMetadataPreserved=sourcebean['classAndFieldMetadataPreserved'],
        fieldOrderPreserved=sourcebean['fieldOrderPreserved'], allFixedOwnersPreserved=sourcebean['allFixedOwnersPreserved'])
    require(sourcebean_baseline['actualChangedExistingOwners'] == ['L' + SOURCE_BEAN[:-6] + ';'],
            'SourceBean changed-owner set differs from the frozen contract')
    require(sourcebean_baseline['actualAddedOwners'] == [], 'SourceBean model-only build added an owner')
    collection.update(status='PASS', compilation=collection_compilation,
                      referenceDexSha256=digest(baseline_blob), sourceReferences=source_references,
                      modelAbiPreserved=True, fixedOwnerCount=len(fixed), allFixedOwnersPreserved=True,
                      wrapperMethodSha256={name: text_sha(methods(actual[FACADE])[name].group())
                                           for name in COLLECT_METHODS},
                      preservedFacadeMethodSha256={name: text_sha(body.group()) for name, body in methods(actual[FACADE]).items()
                                                   if name not in COLLECT_METHODS | HISTORY_METHODS},
                      completeSourceClassSha256={name: text_sha(actual[name]) for name in COLLECTION_JAVA_SOURCES})
    history.update(status='PASS', compilation=history_compilation,
                   sourceReferences=source_references, modelAbiPreserved=True,
                   fixedOwnerCount=len(fixed), allFixedOwnersPreserved=True,
                   wrapperMethodSha256={name: text_sha(methods(actual[FACADE])[name].group())
                                        for name in HISTORY_METHODS},
                   completeSourceClassSha256={name: text_sha(actual[name]) for name in HISTORY_JAVA_SOURCES})
    roomdata.update(status='PASS', compilation=roomdata_compilation, sourceReferences=source_references,
                    fixedOwnerCount=len(fixed), allFixedOwnersPreserved=True,
                    completeSourceClassSha256={ROOMDATA_OWNER: text_sha(actual[ROOMDATA_OWNER])})
    search.update(status='PASS', compilation=search_compilation, sourceReferences=source_references,
                  referenceDexSha256=digest(presearch_dex.read_bytes()),
                  rebuiltFromSource={('L' + owner[:-6] + ';'): value for owner, value in rebuilt_search.items()},
                  completeSourceClassSha256={name: text_sha(actual[name]) for name in SEARCH_JAVA_SOURCES})
    sourcebean.update(status='PASS', compilation=sourcebean_compilation, sourceReferences=source_references,
                      modelAbiPreserved=True, fixedOwnerCount=len(fixed), allFixedOwnersPreserved=True,
                      ownerChangedOnly=True, sourceBeanReferenceArtifact=str(sourcebean_reference),
                      sourceBeanReferenceDexSha256=S1_SOURCE_BEAN_BASELINE_SHA,
                      completeSourceClassSha256={name: text_sha(actual[name]) for name in SOURCE_BEAN_JAVA_SOURCES})
    required = {
        PREFIX + 'cache/VodCollectDao.smali': ['observeAll()Landroidx/lifecycle/LiveData;',
            'observeSaved(Ljava/lang/String;Ljava/lang/String;)Landroidx/lifecycle/LiveData;'],
        PREFIX + 'cache/RoomDataManger.smali': ['setVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;Z)V'],
        PREFIX + 'mobile/ui/theme/SystemBarIconsKt.smali': [
            'SystemBarIconApplier(ZLkotlin/jvm/functions/Function2;Landroidx/compose/runtime/Composer;I)V',
            'SystemBarIconClaim(ZZLcom/github/tvbox/osc/mobile/ui/theme/SystemBarIconPriority;Landroidx/compose/runtime/Composer;II)V'],
        PREFIX + 'mobile/ui/theme/SystemBarVisibilityKt.smali': ['HideSystemBars(Landroidx/compose/runtime/Composer;I)V'],
    }
    for name, signatures in required.items():
        require(set(signatures) <= methods(actual[name]).keys(), 'Required upstream interface missing: ' + name)
    changes = []
    for name, identities in changed.items():
        versions = {branch: methods(trees[branch][name]) for branch in INPUT_SHA}
        current = methods(actual[name])
        for identity in sorted(identities):
            changes.append({'class': 'L' + name[:-6] + ';', 'method': identity,
                            **{branch + 'MethodSha256': text_sha(rows[identity].group()) for branch, rows in versions.items()},
                            'candidateMethodSha256': text_sha(current[identity].group()),
                            'bodyMatchesOwn': current[identity].group() == versions['own'][identity].group(),
                            'upstreamMethodWasUnchanged': versions['original'][identity].group() == versions['upstream'][identity].group()})
    reference_output = Path(ctx.out) / 'reference-core.dex'
    require(not reference_output.exists(), 'Frozen S1-0 core reference output exists')
    reference_output.parent.mkdir(parents=True, exist_ok=True)
    reference_output.write_bytes(reference_blob)
    report = {
        'status': 'PASS', 'artifact': str(output), 'dexSha256': digest(blob), 'bytes': len(blob),
        'referenceArtifact': str(reference_output), 'referenceDexSha256': digest(reference_blob),
        'historyReferenceArtifact': str(history_reference),
        'historyReferenceDexSha256': S1_HISTORY_BASELINE_SHA,
        'sourceBeanReferenceArtifact': str(sourcebean_reference),
        'sourceBeanReferenceDexSha256': S1_SOURCE_BEAN_BASELINE_SHA,
        'appDataReferenceArtifact': str(appdata_reference),
        'appDataReferenceDexSha256': S1_APPDATA_BASELINE_SHA,
        'appDataReference': appdata_reference_report,
        'routeOnlyBaseline': route_comparison, 'routeOnlyBaselineReport': str(route_report_path),
        'historyBaseline': {**history_baseline,
            'preHistoryRebuild': history_baseline['preHistoryRebuild'],
            'comparedExistingClassCount': len(prehistory_actual),
            'nonTargetOwnerCount': len(prehistory_actual) - 2,
            'finalClassCount': len(actual),
            'allowedChangedExistingOwners': sorted(('L' + HISTORY_MODEL[:-6] + ';', 'L' + FACADE[:-6] + ';')),
            'actualChangedExistingOwners': sorted('L' + name[:-6] + ';' for name in prehistory_actual
                                                  if pre_sourcebean_actual.get(name) != prehistory_actual[name]),
            'allowedAddedOwners': ['L' + HISTORY_STORE[:-6] + ';'],
            'actualAddedOwners': sorted('L' + name[:-6] + ';' for name in pre_sourcebean_actual.keys() - prehistory_actual.keys()),
            'facadeDeclarationsAndMetadataPreserved': history['facadeDeclarationsAndMetadataPreserved'],
            'facadeUnchangedMethodCount': history['facadeUnchangedMethodCount'],
            'modelAbiPreserved': history['modelAbiPreserved'],
            'allFixedOwnersPreserved': history['allFixedOwnersPreserved']},
        'historySource': history,
        'sourceBeanBaseline': sourcebean_baseline,
        'sourceBeanSource': sourcebean,
        'searchBaseline': search_baseline, 'searchBaselineReport': str(search_baseline_path),
        'searchSource': search,
        'appdataBaseline': appdata_baseline, 'appdataSource': appdata,
        'appdataCompilation': appdata_compilation,
        'historyHelperReferenceArtifact': str(historyhelper_reference),
        'historyHelperReferenceDexSha256': S1_HISTORYHELPER_BASELINE_SHA,
        'historyHelperBaseline': historyhelper_baseline,
        'historyHelperReference': historyhelper_reference_report,
        'historyHelperSource': historyhelper,
        'historyHelperCompilation': historyhelper_compilation,
        'roomDataReferenceArtifact': str(roomdata_reference),
        'roomDataReferenceDexSha256': S1_ROOMDATA_BASELINE_SHA,
        'roomDataReference': roomdata_reference_report,
        'roomDataBaseline': roomdata_baseline,
        'roomDataSource': roomdata,
        'roomDataCompilation': roomdata_compilation,
        'playableDetailReferenceArtifact': str(playable_reference),
        'playableDetailReferenceDexSha256': S1_PLAYABLEDETAIL_BASELINE_SHA,
        'playableDetailReference': playable_reference_report,
        'playableDetailSource': playable,
        'vodInfoSource': vodinfo,
        'inputDexSha256': INPUT_SHA, 'preparation': preparation, 'signerSha256': signer,
        'sourceSha256': source_hashes, 'manifestCanonicalSha256': manifest_sha,
        'tools': tools, 'identityLiteralChanges': identity_counts, 'collectionSource': collection,
        'methodMigrations': changes, 'migratedMethodCount': len(changes),
        'changedClassCount': sum(actual[name] != upstream[name] for name in upstream),
        'ownOnlyClasses': [collect_store_owner, history_store_owner],
        'classCounts': {**{name: len(tree) for name, tree in trees.items()}, 'candidate': len(actual)},
        'upstreamAddedClasses': upstream_added, 'upstreamRemovedClasses': sorted(original.keys() - upstream.keys()),
        'upstreamChangedClasses': upstream_changed,
        'preservedUpstreamClassSha256': {name: text_sha(actual[name]) for name in preserved},
        'trackClasses': {name: {'sha256': text_sha(actual[name]), 'allThreeInputsAndCandidateEqual': True} for name in TRACK_CLASSES},
        'requiredUpstreamInterfaces': required,
        'budget': budget, 'allUpstreamDeclarationsPreserved': True,
        'allowedNewDeclarations': sorted(store_symbols),
        'allUpstreamBodiesOutsideReviewedTargetsPreserved': True, 'fullSmaliReadbackMatches': True,
        'introducedReferences': sorted(after['references'] - before['references']),
        'removedReferences': sorted(before['references'] - after['references']),
        'commands': [dict(row) for row in ctx.commands[start_command:]],
        'deviceTestsExecuted': False, 'privateSigningKeysRead': False, 'coreBehaviorTestsExecuted': False,
        'limitations': ['Compilation, ABI/reference and full Smali readback gates only; independent core behavior/SQLite tests are separate.',
            'VodInfo episode methods come from Java. Its initializers, fields and nested classes stay frozen.',
            'VodCollect, VodCollectStore, VodRecord and VodHistoryStore are complete Java source owners; four collection and three history facade methods forward to Stores.',
            'SourceViewModel is a partial source owner: the search entry and the json(...)/xml(...)/post... parse chain compile from Java; '
            'SourceViewModel$17, $18 and $18$1 keep their frozen shell, fields and constructor, and only their convertResponse/onSuccess/onError/run bodies compile from Java.',
            'SourceViewModel hasPlayableDetail also compiles from Java with the search owner, but is spliced only after the pre-playable core '
            'matches the frozen S1-13 core; its class shell, fields, annotations and every other SourceViewModel method stay frozen.',
            'RoomDataManger business methods and <clinit> are a complete Java source owner; '
            'the two D8 synthetic lambda bridges stay frozen and the class shell/field metadata come from the reference. '
            'Collection/history wrappers forward to the Java Stores; Room/DAO/Gson/Hawk and all UI code stay fixed.',
            'Both sourceReferences fields describe the same union of source and introduced references, not disjoint per-module totals.',
            'Helper forwarding adds an exception stack frame; exception types and propagation require differential checks.',
            'AppDataManager is a partial source owner: init/get/dbPath/backup/restore and the two nested callback bodies compile from Java; '
            '<clinit>, the private constructor and both nested constructors keep their frozen bodies and metadata. '
            'Room, Context, FileUtils and the log bridge are compile-only stubs; the source-derived members resolve every reference at the same owner as the frozen class.',
            'HistoryHelper is a complete source owner: all nine static methods and <clinit> compile from Java; '
            'the frozen class shell, the single field declaration and the <source> metadata stay from the reference. '
            'The javac-generated private constructor is compile scaffolding and is not spliced because the reference class has no constructor. '
            'Hawk is a compile-only stub; the real Hawk storage is outside this replay.',
            'Core Room observers return LiveData; UI Flow adapters are outside this module.',
            'TrackInfo and TrackInfoBean are unchanged in all three inputs; UI track selection is a separate migration.',
            'Manifest exports/imports and external MPV/OpenPlayers provider closure are integrated by the packaging stage.'],
    }
    return blob, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, default=Path('/tmp/rev-kore-build13-inputs'))
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--host-primary', type=Path, required=True)
    parser.add_argument('--host-secondary', type=Path, required=True)
    args = parser.parse_args(argv)
    work, report_path = args.work.resolve(), args.report.resolve()
    require(work.parent == Path('/tmp').resolve() and work.name.startswith('rev-kore-core13-'),
            'CLI work must be a fresh /tmp/rev-kore-core13-* directory')
    require(not work.exists() and not report_path.exists(), 'Work/report already exists')
    require(report_path == ROOT / 'out/upstream-build13-20261207/core13' / report_path.name,
            'CLI report belongs in out/upstream-build13-20261207/core13/')
    import build as driver
    settings = driver.load_settings(args.config)
    ctx = driver.Context(settings, work, work / 'unused-output')
    ctx.out.mkdir(parents=True, exist_ok=True)
    _, report = build_dex(ctx, args.inputs,
                           host_dex={'primary': args.host_primary.resolve(),
                                     'secondary': args.host_secondary.resolve()})
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key: report[key] for key in ('status', 'artifact', 'dexSha256', 'migratedMethodCount', 'budget')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
