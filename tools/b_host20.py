#!/usr/bin/env python3
"""build.20 phase B host batches: source takeover for host ApiConfig owners.

Sources live in b-src20/host-src (Java owners + compile-only stubs).  Each batch
compiles its owners with javac/D8, then splices only the listed method bodies
into the frozen reference Smali tree; every other owner, method, field and class
shell stays byte-identical.  The seam is opt-in, so the default host20 build
keeps its existing behaviour.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools'), str(ROOT / 'mpv-channel')]
import patch_core13 as prior

METHOD = prior.METHOD
FIELD_WITH_VALUE = re.compile(r'^\.field ([^\n]*?)([A-Za-z$0-9_]+):(\S+?)(?: = [^\n]*)?$', re.M)
require = prior.require
digest = prior.digest
text_sha = prior.text_sha
methods = prior.methods
read_tree = prior.read_tree

SRC_ROOT = ROOT / 'b-src20'
API = 'com/github/tvbox/osc/api/'
OWNER = API + 'ApiConfig.smali'

BATCH_ORDER = ('B4', 'B5a', 'B5b', 'B5c1', 'B5c2', 'B5d', 'B5e', 'B5f', 'B6a', 'B6b')

# ---- B4: ApiConfig source management (16 methods) ---------------------------
B4_METHODS = frozenset({
    '<init>()V',
    '<clinit>()V',
    'get()Lcom/github/tvbox/osc/api/ApiConfig;',
    'getSource(Ljava/lang/String;)Lcom/github/tvbox/osc/bean/SourceBean;',
    'getSourceBeanList()Ljava/util/List;',
    'getHomeSourceBean()Lcom/github/tvbox/osc/bean/SourceBean;',
    'getPushSourceBean()Lcom/github/tvbox/osc/bean/SourceBean;',
    'getPushSourceBeanList()Ljava/util/List;',
    'getSwitchSourceBeanList()Ljava/util/List;',
    'copySources()Ljava/util/List;',
    'clearAllSources()V',
    'removeSource(Ljava/lang/String;)Z',
    'reorderSources(Ljava/util/List;)Z',
    'setSourceBean(Lcom/github/tvbox/osc/bean/SourceBean;)V',
    'getCurrentProxySource(Ljava/util/Map;)Lcom/github/tvbox/osc/bean/SourceBean;',
    'isNodeJsSource(Lcom/github/tvbox/osc/bean/SourceBean;)Z',
})
B4_OWNERS = {OWNER: B4_METHODS}
B4_SOURCES = {OWNER: 'host-src/java/com/github/tvbox/osc/api/ApiConfig.java'}

# ---- B5a: ApiConfig config text parsing and address helpers (13 methods) ----
B5A_METHODS = frozenset({
    'closeQuietly(Ljava/io/Closeable;)V',
    'jarLoadWarning(Lcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;'
    'Ljava/lang/String;)V',
    'clanContentFix(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
    'trimJsonObject(Ljava/lang/String;)Ljava/lang/String;',
    'resetConfigData()V',
    'extractQuotedAttr(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
    'clearApiLinesIfUnmatched(Ljava/lang/String;)V',
    'clanToAddress(Ljava/lang/String;)Ljava/lang/String;',
    'fixContentPath(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
    'switchApiCollectionIfNeeded(Ljava/lang/String;Ljava/lang/String;)Z',
    'configUrl(Ljava/lang/String;)Ljava/lang/String;',
    'parseApiCollection(Ljava/lang/String;)Ljava/util/ArrayList;',
    'FindResult(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;',
})
B5A_OWNERS = {OWNER: B5A_METHODS}
B5A_SOURCES = {OWNER: 'host-src/java/com/github/tvbox/osc/api/ApiConfig.java'}

# ---- B5b: ApiConfig config materialisation (2 methods) ----------------------
B5B_METHODS = frozenset({
    'parseJson(Ljava/lang/String;Ljava/lang/String;)V',
    'loadDefaultConfig()V',
})
B5B_OWNERS = {OWNER: B5B_METHODS}
B5B_SOURCES = {OWNER: 'host-src/java/com/github/tvbox/osc/api/ApiConfig.java'}

# ---- B5c1: ApiConfig jar loader flow and its callbacks (5 methods) ----------
# The shipped flow reached its two callbacks through four anonymous classes.  A Java
# carrier cannot name an anonymous class, so this batch retires ApiConfig$6/$7/$7$1/$7$2
# and ships four named inner classes with the same bodies.  Nothing outside ApiConfig
# references those four, which stage_batch re-checks by refusing an unlisted class delta.
B5C1_METHODS = frozenset({
    'jarLoader()Lcom/github/catvod/crawler/JarLoader;',
    'readConfigFile(Ljava/io/File;)Ljava/lang/String;',
    'replaceCache(Ljava/io/File;Ljava/io/File;)Ljava/io/File;',
    'loadJar(ZLjava/lang/String;Lcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;)V',
    'loadJar(ZLjava/lang/String;Lcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;I)V',
})
B5C1_ADDED = (
    'ApiConfig$JarCacheLoadCallback',
    'ApiConfig$JarDownloadCallbackImpl',
    'ApiConfig$JarDownloadedCallback',
    'ApiConfig$JarCacheFallbackCallback',
)
B5C1_RETIRED = (
    'ApiConfig$6',
    'ApiConfig$7',
    'ApiConfig$7$1',
    'ApiConfig$7$2',
)
# Every class introduced by any phase B host batch.  A batch that does not declare one of
# these compiles it as scaffolding and drops it, so the carriers stay interchangeable.
# D8 tail-duplicates and then merges an identical trailing block: when both arms of an
# if/else end with the same call shape, the compiled body carries one call where the sealed
# body carries two.  Only the exact listed operations may be merged, and only for the listed
# method -- the string keys stay pinned by check_literals and both branches are driven by the
# behavioural replay gate, so a lost branch still fails there.
CALL_DELTAS = {
    (API + 'ApiConfig.smali', 'loadLiveApi(Lcom/google/gson/JsonObject;)V'): {
        ('static', 'put(Ljava/lang/String;Ljava/lang/Object;)Z'): 2,
    },
    (API + 'ApiConfig.smali', 'loadLives(Lcom/google/gson/JsonArray;)V'): {
        ('virtual', 'add(Ljava/lang/Object;)Z'): 1,
    },
}

ADDED_CLASSES = B5C1_ADDED

# The named replacements take over the exact roles of the retired anonymous classes.
B5C1_ALIASES = {
    'ApiConfig$6': 'ApiConfig$JarCacheLoadCallback',
    'ApiConfig$7': 'ApiConfig$JarDownloadCallbackImpl',
    'ApiConfig$7$1': 'ApiConfig$JarDownloadedCallback',
    'ApiConfig$7$2': 'ApiConfig$JarCacheFallbackCallback',
}
B5C1_OWNERS = {OWNER: B5C1_METHODS}

# ---- B5c2: ApiConfig live-config materialisation (12 methods) ---------------
B5C2_METHODS = frozenset({
    'initLiveSettings()V',
    'refreshLiveApiHistoryItems()V',
    'parseLiveSites(Lcom/google/gson/JsonObject;)V',
    'parseLiveJson(Ljava/lang/String;Ljava/lang/String;)V',
    'liveSite(Ljava/lang/String;)Lcom/google/gson/JsonObject;',
    'hasLiveConfigResult()Z',
    'isLiveJsonContent(Ljava/lang/String;)Z',
    'isLiveSpiderApi(Ljava/lang/String;)Z',
    'getLiveConnectTimeoutSeconds()I',
    'getLiveGroupIndexKey()Ljava/lang/String;',
    'getLiveGroupIndex()I',
    'setLiveGroupIndex(I)V',
})
B5C2_OWNERS = {OWNER: B5C2_METHODS}

# ---- B5d: loader/spider accessors, live text and small helpers (31 methods) --
B5D_METHODS = frozenset({
    'pyLoader()Lcom/github/catvod/crawler/python/IPyLoader;',
    'jsLoader()Lcom/github/catvod/crawler/JsLoader;',
    'clearLoader()V',
    'clearSpiderCache()V',
    'addSuperParse()V',
    'setDefaultParse(Lcom/github/tvbox/osc/bean/ParseBean;)V',
    'loadProxyRules(Lcom/google/gson/JsonObject;)V',
    'getDanmaku()Ljava/lang/String;',
    'jsonExt(Ljava/lang/String;Ljava/util/LinkedHashMap;Ljava/lang/String;)Lorg/json/JSONObject;',
    'jsonExtMix(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Ljava/util/LinkedHashMap;'
    'Ljava/lang/String;)Lorg/json/JSONObject;',
    'getIJKCodec(Ljava/lang/String;)Lcom/github/tvbox/osc/bean/IJKCode;',
    'getCurrentIJKCode()Lcom/github/tvbox/osc/bean/IJKCode;',
    'getImgJar(Ljava/lang/String;)[B',
    'getChannelGroupList()Ljava/util/List;',
    'getConfigLives()Lcom/google/gson/JsonArray;',
    'getDefaultParse()Lcom/github/tvbox/osc/bean/ParseBean;',
    'getIjkCodes()Ljava/util/List;',
    'getMyHost()Ljava/util/Map;',
    'getSpider()Ljava/lang/String;',
    'getVipParseFlags()Ljava/util/List;',
    'parseLiveText(Ljava/lang/String;Ljava/lang/String;)V',
    'setLiveJar(Ljava/lang/String;)V',
    'getCurrentPyKey()Ljava/lang/String;',
    'findLiveChannel(Ljava/util/ArrayList;Ljava/lang/String;)'
    'Lcom/github/tvbox/osc/bean/LiveChannelItem;',
    'groupSites(Lcom/google/gson/JsonObject;Ljava/lang/String;)Lcom/google/gson/JsonElement;',
    'mergeLiveChannel(Ljava/util/ArrayList;Lcom/github/tvbox/osc/bean/LiveChannelItem;)Z',
    'mergeLiveChannelUrls(Lcom/github/tvbox/osc/bean/LiveChannelItem;'
    'Lcom/github/tvbox/osc/bean/LiveChannelItem;)V',
    'extractLiveTextEpg(Ljava/lang/String;)Ljava/lang/String;',
    'getPySiteKeys()Ljava/util/List;',
    'parseLiveConfigContent(Ljava/lang/String;Ljava/io/File;)V',
    'parseLiveConfigContent(Ljava/lang/String;Ljava/lang/String;)V',
})
B5D_OWNERS = {OWNER: B5D_METHODS}
B5D_SOURCES = {OWNER: 'host-src/java/com/github/tvbox/osc/api/ApiConfig.java'}

# ---- B5e: ApiConfig config loading flow and spider selection (8 methods) ----
B5E_METHODS = frozenset({
    'loadConfig(ZLcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;'
    'Landroid/app/Activity;)V',
    'loadLiveConfig(ZLcom/github/tvbox/osc/api/ApiConfig$LoadConfigCallback;)V',
    'getCSP(Lcom/github/tvbox/osc/bean/SourceBean;)Lcom/github/catvod/crawler/Spider;',
    'getPyCSP(Ljava/lang/String;)Lcom/github/catvod/crawler/Spider;',
    'getJsCSP(Ljava/lang/String;)Lcom/github/catvod/crawler/Spider;',
    'getLiveCSP(Ljava/lang/String;)Lcom/github/catvod/crawler/Spider;',
    'setNodeSpiderFactory(Lcom/github/tvbox/osc/api/ApiConfig$NodeSpiderFactory;)V',
    'getParseBeanList()Ljava/util/List;',
})
B5E_ADDED = (
    'ApiConfig$ConfigLoadCallbackImpl',
    'ApiConfig$LiveConfigLoadCallbackImpl',
)
B5E_RETIRED = (
    'ApiConfig$1',
    'ApiConfig$2',
)
B5E_ALIASES = {
    'ApiConfig$1': 'ApiConfig$ConfigLoadCallbackImpl',
    'ApiConfig$2': 'ApiConfig$LiveConfigLoadCallbackImpl',
}
ADDED_CLASSES = B5C1_ADDED + B5E_ADDED
B5E_OWNERS = {OWNER: B5E_METHODS}
B5E_SOURCES = {OWNER: 'host-src/java/com/github/tvbox/osc/api/ApiConfig.java'}

# ---- B5f: ApiConfig async fetch and jar download runnables (3 methods) ------
B5F_METHODS = frozenset({
    'fetchConfigAsync(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;'
    'Lcom/github/tvbox/osc/api/ApiConfig$ConfigFetchCallback;)V',
    'loadJarAsync(Ljava/io/File;Lcom/github/tvbox/osc/api/ApiConfig$JarLoadCallback;)V',
    'downloadJarAsync(Ljava/lang/String;ZLjava/io/File;'
    'Lcom/github/tvbox/osc/api/ApiConfig$JarDownloadCallback;)V',
})
B5F_ADDED = (
    'ApiConfig$ConfigFetchRunnable',
    'ApiConfig$ConfigFetchResult',
    'ApiConfig$JarLoadRunnable',
    'ApiConfig$JarLoadResult',
    'ApiConfig$JarDownloadRunnable',
    'ApiConfig$JarDownloadResult',
)
B5F_RETIRED = (
    'ApiConfig$3',
    'ApiConfig$3$1',
    'ApiConfig$4',
    'ApiConfig$4$1',
    'ApiConfig$5',
    'ApiConfig$5$1',
)
B5F_ALIASES = {
    'ApiConfig$3': 'ApiConfig$ConfigFetchRunnable',
    'ApiConfig$3$1': 'ApiConfig$ConfigFetchResult',
    'ApiConfig$4': 'ApiConfig$JarLoadRunnable',
    'ApiConfig$4$1': 'ApiConfig$JarLoadResult',
    'ApiConfig$5': 'ApiConfig$JarDownloadRunnable',
    'ApiConfig$5$1': 'ApiConfig$JarDownloadResult',
}
ADDED_CLASSES = B5C1_ADDED + B5E_ADDED + B5F_ADDED
B5F_OWNERS = {OWNER: B5F_METHODS}
B5F_SOURCES = {OWNER: 'host-src/java/com/github/tvbox/osc/api/ApiConfig.java'}

# ---- B6a: node config, proxy dispatch and node-site cleanup (6 methods) ------
B6A_METHODS = frozenset({
    'clearNodeSites()V',
    'appendNodeSites(Ljava/util/LinkedHashMap;Lcom/google/gson/JsonElement;)V',
    'applyNodeConfig(Ljava/lang/String;)I',
    'proxyDirect(Ljava/util/Map;)[Ljava/lang/Object;',
    'proxyBySiteKey(Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;Ljava/util/Map;)'
    '[Ljava/lang/Object;',
    'proxyLocal(Ljava/util/Map;)[Ljava/lang/Object;',
})
B6A_ADDED = ('ApiConfig$NodeJsSourcePredicate',)
B6A_RETIRED = ('$$ExternalSynthetic$kp$604af0840defbc225761b6628736fb93',)
B6A_ALIASES = {
    '$$ExternalSynthetic$kp$604af0840defbc225761b6628736fb93':
        'ApiConfig$NodeJsSourcePredicate',
}
ADDED_CLASSES = B5C1_ADDED + B5E_ADDED + B5F_ADDED + B6A_ADDED
B6A_OWNERS = {OWNER: B6A_METHODS}
B6A_SOURCES = {OWNER: 'host-src/java/com/github/tvbox/osc/api/ApiConfig.java'}

# ---- B6b: ApiConfig live-api and live-list materialisation (2 methods) ------
B6B_METHODS = frozenset({
    'loadLiveApi(Lcom/google/gson/JsonObject;)V',
    'loadLives(Lcom/google/gson/JsonArray;)V',
})
B6B_OWNERS = {OWNER: B6B_METHODS}
B6B_SOURCES = {OWNER: 'host-src/java/com/github/tvbox/osc/api/ApiConfig.java'}
B5C2_SOURCES = {OWNER: 'host-src/java/com/github/tvbox/osc/api/ApiConfig.java'}
B5C1_SOURCES = {OWNER: 'host-src/java/com/github/tvbox/osc/api/ApiConfig.java'}

# The owner source carries the batch bodies; the other declarations it calls are
# compile-only stubs (never dexed).  SourceBean is the real Core source so the
# compiled bodies see the shipped method signatures.
HOST_STUBS = (
    'core-src/compile-stubs/android/os/Handler.java',
    'core-src/compile-stubs/android/util/Base64.java',
    'core-src/compile-stubs/com/github/tvbox/osc/player/MediaUriResolver.java',
    'core-src/compile-stubs/com/github/tvbox/osc/server/ControlManager.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/AES.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/DefaultConfig.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/HistoryHelper.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/LOG.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/RegexUtils.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/WebSniffRules.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/VideoParseRuler.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/M3u8.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/OkGoHelper.java',
    'core-src/compile-stubs/com/github/tvbox/osc/bean/ParseBean.java',
    'core-src/compile-stubs/com/github/tvbox/osc/bean/IJKCode.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/AdBlocker.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/FileUtils.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/LocalConfigSources.java',
    'core-src/compile-stubs/com/github/catvod/crawler/python/IPyLoader.java',
    'core-src/compile-stubs/com/github/catvod/crawler/pyLoader.java',
    'core-src/compile-stubs/com/github/catvod/crawler/JsLoader.java',
    'core-src/compile-stubs/okhttp3/Request.java',
    'core-src/compile-stubs/okhttp3/OkHttpClient.java',
    'core-src/compile-stubs/okhttp3/Call.java',
    'core-src/compile-stubs/okhttp3/Response.java',
    'core-src/compile-stubs/okhttp3/ResponseBody.java',
    'core-src/compile-stubs/com/github/catvod/net/OkHttp.java',
    'core-src/compile-stubs/com/github/catvod/crawler/Spider.java',
    'core-src/compile-stubs/com/github/tvbox/osc/bean/LiveChannelItem.java',
    'core-src/compile-stubs/com/github/tvbox/osc/bean/LiveChannelGroup.java',
    'core-src/compile-stubs/android/net/Uri.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/live/TxtSubscribe.java',
    'core-src/compile-stubs/org/json/JSONObject.java',
    'core-src/compile-stubs/com/github/tvbox/osc/bean/ProxyRule.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/Proxy.java',
    'core-src/compile-stubs/com/google/gson/JsonParser.java',
    'core-src/compile-stubs/coil3/$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637.java',
    'core-src/compile-stubs/okio/$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.java',
    'core-src/compile-stubs/com/github/tvbox/osc/base/App.java',
    'host-src/compile-stubs/com/github/catvod/crawler/JarLoader.java',
    'host-src/compile-stubs/com/github/tvbox/osc/security/ExecutionGuard.java',
    'core-src/compile-stubs/com/github/tvbox/osc/bean/LiveSettingItem.java',
    'core-src/compile-stubs/com/github/tvbox/osc/bean/LiveSettingGroup.java',
    'core-src/compile-stubs/android/os/Looper.java',
    'core-src/compile-stubs/android/text/TextUtils.java',
    'core-src/compile-stubs/com/github/tvbox/osc/util/MD5.java',
    'core-src/compile-stubs/com/orhanobut/hawk/Hawk.java',
    'core-src/compile-stubs/com/google/gson/Gson.java',
    'core-src/compile-stubs/com/google/gson/JsonElement.java',
    'core-src/compile-stubs/com/google/gson/JsonObject.java',
    'core-src/compile-stubs/com/google/gson/JsonArray.java',
    'host-src/compile-stubs/com/github/tvbox/osc/viewmodel/SourceViewModel.java',
)
HOST_EXTRA = ('core-src/java/com/github/tvbox/osc/bean/SourceBean.java',)

BATCHES = {
    'B4': {'owners': B4_OWNERS, 'sources': B4_SOURCES, 'stubs': HOST_STUBS, 'extra': HOST_EXTRA},
    'B5a': {'owners': B5A_OWNERS, 'sources': B5A_SOURCES, 'stubs': HOST_STUBS, 'extra': HOST_EXTRA},
    'B5b': {'owners': B5B_OWNERS, 'sources': B5B_SOURCES, 'stubs': HOST_STUBS, 'extra': HOST_EXTRA},
    'B5c1': {'owners': B5C1_OWNERS, 'sources': B5C1_SOURCES, 'stubs': HOST_STUBS,
             'extra': HOST_EXTRA, 'added': B5C1_ADDED, 'retired': B5C1_RETIRED,
             'aliases': B5C1_ALIASES},
    'B5c2': {'owners': B5C2_OWNERS, 'sources': B5C2_SOURCES, 'stubs': HOST_STUBS,
             'extra': HOST_EXTRA},
    'B5d': {'owners': B5D_OWNERS, 'sources': B5D_SOURCES, 'stubs': HOST_STUBS,
            'extra': HOST_EXTRA},
    'B5e': {'owners': B5E_OWNERS, 'sources': B5E_SOURCES, 'stubs': HOST_STUBS,
            'extra': HOST_EXTRA, 'added': B5E_ADDED, 'retired': B5E_RETIRED,
            'aliases': B5E_ALIASES},
    'B5f': {'owners': B5F_OWNERS, 'sources': B5F_SOURCES, 'stubs': HOST_STUBS,
            'extra': HOST_EXTRA, 'added': B5F_ADDED, 'retired': B5F_RETIRED,
            'aliases': B5F_ALIASES},
    'B6a': {'owners': B6A_OWNERS, 'sources': B6A_SOURCES, 'stubs': HOST_STUBS,
            'extra': HOST_EXTRA, 'added': B6A_ADDED, 'retired': B6A_RETIRED,
            'aliases': B6A_ALIASES},
    'B6b': {'owners': B6B_OWNERS, 'sources': B6B_SOURCES, 'stubs': HOST_STUBS,
            'extra': HOST_EXTRA},
}

ALL_SOURCES = tuple(sorted({path for name in BATCH_ORDER
                            for path in BATCHES[name]['sources'].values()}))


def source_snapshot(batch):
    spec = BATCHES[batch]
    paths = set(spec['sources'].values())
    paths |= set(spec['stubs'])
    paths |= set(spec['extra'])
    paths |= {'tools/b_host20.py'}
    return {name: digest((SRC_ROOT / name).read_bytes()) if not name.startswith('tools/')
            else digest((ROOT / name).read_bytes()) for name in sorted(paths)}


def compile_batch(ctx, work, batch):
    """Compile the batch owners from b-src20/host-src with javac/D8 and return the smali tree."""
    spec = BATCHES[batch]
    src = SRC_ROOT
    java = work / ('java-' + batch.lower())
    joint, stubs = java / 'joint', java / 'stubs'
    for folder in (joint, stubs):
        folder.mkdir(parents=True, exist_ok=True)
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    android = ctx.tools['android']
    stub_files = sorted(p for p in (src / 'core-src/compile-stubs').rglob('*.java')
                        if p.relative_to(src).as_posix() in set(spec['stubs']))
    stub_files += sorted(p for p in (src / 'host-src/compile-stubs').rglob('*.java')
                         if p.relative_to(src).as_posix() in set(spec['stubs']))
    require(len(stub_files) == len(spec['stubs']), 'Host batch stub set differs: ' + repr(
        sorted(set(spec['stubs']) ^ {p.relative_to(src).as_posix() for p in stub_files})))
    ctx.run([*common, '-bootclasspath', android, '-d', stubs, *stub_files],
            'b-host-javac-' + batch.lower() + '-stubs')
    owners = sorted(spec['sources'].values())
    joint_sources = sorted(set(owners) | set(spec['extra']))
    ctx.run([*common, '-bootclasspath', android, '-classpath', str(stubs),
             '-d', joint, *[src / path for path in joint_sources]],
            'b-host-javac-' + batch.lower() + '-owners')
    expected_joint = sorted(path.removeprefix('host-src/java/')[:-5] + '.class'
                            if path.startswith('host-src/') else
                            path.removeprefix('core-src/java/')[:-5] + '.class'
                            for path in joint_sources)
    actual = sorted(p.relative_to(joint).as_posix() for p in joint.rglob('*.class'))
    # A batch source may declare nested types (the shipped ApiConfig callbacks) so the
    # batch bodies compile against the real declarations.  They are scaffolding only:
    # exactly the listed owners are dexed, and every nested type must already exist in
    # the reference class file, which stage_batch re-checks against the Smali tree.
    owner_bases = {owner[:-6] for owner in spec['sources']}
    declared_added = set(spec.get('added', ()))
    nested = [name for name in actual if name not in expected_joint
              and '$' in name and name.split('$', 1)[0] in owner_bases]
    def simple(name):
        return name.rsplit('/', 1)[-1][:-6]

    # A class any batch introduces compiles in every batch that shares the carrier, so only
    # the batch that declares it dexes and stages it; the others drop it as scaffolding.
    known_added = set(ADDED_CLASSES)
    added = [name for name in nested if simple(name) in declared_added]
    deferred = [name for name in nested
                if simple(name) in known_added and simple(name) not in declared_added]
    nested = [name for name in nested if simple(name) not in known_added]
    missing_added = sorted(declared_added - {simple(name) for name in added})
    require(not missing_added,
            'Host batch did not compile the declared added classes: ' + repr(missing_added))
    unexpected = sorted(set(actual) - set(expected_joint) - set(nested) - set(added)
                        - set(deferred))
    require(not unexpected, 'Host batch javac emitted an unexpected owner set: '
            + repr(unexpected))
    classes = java / 'classes'
    classes.mkdir()
    for owner in spec['sources']:
        path = classes / (owner[:-6] + '.class')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((joint / (owner[:-6] + '.class')).read_bytes())
    # A declared added class is a new inner type the batch introduces (the named
    # replacement for a shipped anonymous callback).  It is dexed with its owner and
    # staged as a whole new class file, so it must not exist in the reference set.
    for name in added:
        path = classes / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((joint / name).read_bytes())

    def pack(folder, name):
        path = java / name
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for item in sorted(folder.rglob('*.class')):
                info = zipfile.ZipInfo(item.relative_to(folder).as_posix(), (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, item.read_bytes())
        return path

    jars = [pack(classes, batch.lower() + '-source.jar'), pack(stubs, batch.lower() + '-stubs.jar'),
            pack(joint, batch.lower() + '-joint.jar')]
    dex_dir = java / (batch.lower() + '-dex')
    dex_dir.mkdir()
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android,
             '--classpath', str(jars[1]), '--classpath', str(jars[2]),
             '--output', dex_dir, jars[0]], 'b-host-d8-' + batch.lower())
    require({p.name for p in dex_dir.iterdir()} == {'classes.dex'},
            'Host batch D8 emitted unexpected files')
    dex = (dex_dir / 'classes.dex').read_bytes()
    tree = java / (batch.lower() + '-smali')
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree,
             dex_dir / 'classes.dex'], 'b-host-disassemble-' + batch.lower())
    compiled = read_tree(tree)
    require(set(compiled) == set(spec['sources']) | {name[:-6] + '.smali' for name in added},
            'Host batch D8 contains a stub, nested or unrelated owner')
    return compiled, {
        'owners': sorted('L' + name[:-6] + ';' for name in compiled),
        'compileOnlyNested': sorted('L' + name[:-6] + ';' for name in nested),
        'addedClasses': sorted('L' + name[:-6] + ';' for name in added),
        'deferredAddedClasses': sorted('L' + name[:-6] + ';' for name in deferred),
        'sourceOwnerCount': len(compiled),
        'sourceDexSha256': digest(dex),
        'sourceJarSha256': digest(jars[0].read_bytes()),
        'compileStubJarSha256': digest(jars[1].read_bytes()),
        'classSha256': {owner[:-6] + '.class': digest((classes / (owner[:-6] + '.class')).read_bytes())
                        for owner in spec['sources']},
        'compileOnlyStubsExcluded': True,
    }


THROWS = re.compile(r'^    \.annotation system Ldalvik/annotation/Throws;\n'
                     r'(?:        value = \{\n(?:            [^\n]*\n)*        \}\n)?'
                     r'    \.end annotation\n', re.M)


class _Body:
    """Minimal stand-in for a method regex match after metadata normalisation."""

    def __init__(self, text):
        self._text = text

    def group(self):
        return self._text


def strip_foreign_metadata(reference_body, compiled_body):
    """Drop compiled method metadata the reference body does not carry.

    A Java carrier must spell checked exceptions the shipped R8 pass erased, so javac emits
    a `Throws` annotation the sealed body has no counterpart for.  The reference body stays
    authoritative: the annotation is dropped and the drop is reported.
    """
    if 'Ldalvik/annotation/Throws;' not in compiled_body:
        return compiled_body
    if 'Ldalvik/annotation/Throws;' in reference_body:
        return compiled_body
    return THROWS.sub('', compiled_body)


INVOKE = re.compile(r'^    invoke-(\w+)(?:/range)? \{[^}]*\}, (L[^;]+;->[^\n(]+\([^\n]*?\)[^ \n]+)$',
                    re.M)
NEW = re.compile(r'^    new-instance [vp]\d+, (L[^;]+;)$', re.M)


# javac and the shipped R8 pass legitimately pick different JDK helpers for one and the same
# Java expression: `new StringBuilder(str)` versus `new StringBuilder()` plus appends, or a
# `LinkedHashMap` view call lowered to `AbstractMap`.  Those carry no behavioural information,
# so the call-graph comparison ignores the JDK language and collection packages and keeps the
# app, framework and I/O calls that express what the method actually does.
# String conversion is one operation with several encodings: `x.toString()` on one side,
# `String.valueOf(x)` on the other.  Both are folded onto one canonical row so a translated
# carrier is compared on what it converts, not on which helper the compiler picked.
TOSTRING = 'L(?);->toString()Ljava/lang/String;'
BUILDERS = ('java/lang/StringBuilder', 'java/lang/StringBuffer')
# Set B_HOST20_COLLECT_CALLS=1 to record call-graph mismatches instead of failing, which is
# how a new batch is surveyed before its translation is finished.
COLLECT = os.environ.get('B_HOST20_COLLECT_CALLS') == '1'


def _identity(member):
    """Split a member reference into (owner, name+descriptor)."""
    owner, rest = member.split(';->', 1)
    return owner.strip('L'), rest


def normalize_call(kind, member):
    """Fold compiler-chosen helpers onto canonical rows; return None to drop a row."""
    owner, rest = _identity(member)
    if owner in BUILDERS:
        return None
    name = rest.split('(', 1)[0]
    if rest == 'toString()Ljava/lang/String;' or (owner == 'java/lang/String' and name == 'valueOf'):
        return ('virtual', TOSTRING)
    if owner == 'java/lang/String' and name == 'concat':
        return None
    if owner == 'java/lang/Object' and name == '<init>':
        return None
    return (kind, member)


def call_sequence(body, alias):
    """Ordered (op, member) calls plus allocations, with the batch's aliases applied."""
    rows, skipped = [], 0
    for match in INVOKE.finditer(body):
        row = normalize_call(match.group(1), alias(match.group(2)))
        if row is None:
            skipped += 1
            continue
        rows.append(row)
    for match in NEW.finditer(body):
        member = alias(match.group(1))
        owner = member.strip('L;')
        if owner in BUILDERS or owner == 'java/lang/Object':
            skipped += 1
            continue
        rows.append(('new-instance', member))
    return rows, skipped


def check_call_sequence(owner, identity, reference_body, staged_body, alias, allow=None):
    """The spliced body must perform the same operations as the sealed body it replaces.

    A hand-written translation cannot reproduce the shipped instruction order: the same Java
    expression allocates a list before or after fetching a document, and R8 names the class
    that declares a method rather than the receiver's static type.  What must not drift is
    which operations the method performs, so this compares the multiset of invoke kinds and
    member signatures and records the order differences instead of failing on them.  A batch
    that replaces an anonymous class passes an alias map, so `ApiConfig$6` and its named
    replacement compare equal.
    """
    before = [canonical(row) for row in call_sequence(reference_body, alias)[0]]
    after = [canonical(row) for row in call_sequence(staged_body, alias)[0]]
    missing = Counter(before) - Counter(after)
    added = Counter(after) - Counter(before)
    order = [index for index, (left, right) in enumerate(zip(before, after)) if left != right]
    record = {'callsCompared': len(after), 'orderDifferences': len(order),
              'orderShiftRecorded': bool(order) and len(before) == len(after),
              'operationsMatched': not missing and not added}
    if (missing or added) and allow and not added and Counter(allow) == missing:
        record['mergedCalls'] = {str(row): count for row, count in missing.items()}
        record['operationsMatched'] = True
        missing, added = Counter(), Counter()
    if missing or added:
        detail = {'missing': sorted(str(row) for row in missing.elements())[:5],
                  'added': sorted(str(row) for row in added.elements())[:5]}
        record['operationDelta'] = detail
        if not COLLECT:
            raise ValueError('Host batch call graph differs: ' + owner + ' ' + identity
                             + ' ' + repr(detail))
    return record


def canonical(row):
    """Reduce a call row to the operation it performs, independent of the receiver class."""
    kind, member = row
    if kind == 'new-instance':
        return row
    return (kind, _identity(member)[1])


LITERAL = re.compile(r'const-string(?:/jumbo)? [vp]\d+, "((?:[^"\\]|\\.)*)"')


def check_literals(owner, identity, reference_body, staged_body):
    """The spliced body must carry exactly the string literals the sealed body carries.

    Keys, log tags and user-facing messages are the part of a hand-written translation that
    a call-graph comparison cannot see: `if (!managed) log("a:" + x)` and
    `if (managed) log("a:" + x)` call the same members and differ only in the condition and
    the branch.  The literals pin the messages and the keys; the branch conditions are
    covered by the behavioural replay gate.
    """
    before, after = Counter(LITERAL.findall(reference_body)), Counter(LITERAL.findall(staged_body))
    if before != after:
        detail = {'missing': sorted((before - after).elements())[:5],
                  'added': sorted((after - before).elements())[:5]}
        raise ValueError('Host batch string literals differ: ' + owner + ' ' + identity
                         + ' ' + repr(detail))
    return {'literalsCompared': sum(after.values())}


def declarations(text):
    """Map identity -> flag set for every .method declaration in a class."""
    rows = {}
    for match in re.finditer(r'^\.method [^\n]*$', text, re.M):
        tokens = match.group().split()[1:]
        require(len(tokens) >= 2, 'Malformed Smali method declaration: ' + match.group())
        rows[tokens[-1]] = frozenset(tokens[:-1])
    return rows


def check_declaration_fidelity(owner, reference, compiled):
    """Every compiled owner method must exist in the reference with the same descriptor and
    the same static/instance kind.

    The Java carrier declares compile-only stubs for the members a batch calls but does not
    take over, and the splice never touches those members.  A stub that declares a static
    member as an instance member (or the reverse) still compiles, but the emitted invoke kind
    is wrong: the spliced body then fails on a device with ICCE/VerifyError while every
    structural comparison still matches.  Descriptor drift matters for the same reason.
    """
    wanted, got = declarations(reference), declarations(compiled)
    extra = sorted(set(got) - set(wanted))
    require(not extra, 'Compiled host batch added methods the reference class lacks: '
            + owner + ' ' + repr(extra[:5]))
    for identity in sorted(got):
        require(('static' in got[identity]) == ('static' in wanted[identity]),
                'Compiled host batch declares a member with the wrong static kind: '
                + owner + ' ' + identity)
    return {'methodsCompared': len(got), 'staticKindsMatched': True}


def stage_batch(tree, compiled, batch, nested=(), added=()):
    """Splice the batch's target methods into the frozen reference owners."""
    spec = BATCHES[batch]
    missing_nested = sorted(owner for owner in nested
                           if owner[1:-1] + '.smali' not in tree)
    require(not missing_nested,
            'Compile-only nested type is absent from the reference class set: '
            + repr(missing_nested))
    added = {owner[1:-1] + '.smali' for owner in added}
    shadowed = sorted(name for name in added if name in tree)
    require(not shadowed, 'Host batch added class shadows a shipped class: ' + repr(shadowed))
    retired, missing_retired = set(), []
    for name in spec.get('retired', ()):
        matches = [key for key in tree if key.rsplit('/', 1)[-1] == name + '.smali']
        if len(matches) != 1:
            missing_retired.append(name + ' (' + str(len(matches)) + ' matches)')
            continue
        retired.add(matches[0])
    require(not missing_retired,
            'Host batch retired class is absent from the reference class set: '
            + repr(missing_retired))
    require(not (retired & added), 'Host batch both adds and retires a class')
    def qualify(name):
        return 'L' + name + ';' if '/' in name else 'L' + API + name + ';'

    alias_pairs = sorted(((qualify(old), qualify(new))
                          for old, new in spec.get('aliases', {}).items()),
                         key=lambda pair: -len(pair[0]))

    def alias(member):
        for old, new in alias_pairs:
            if member.startswith(old):
                return new + member[len(old):]
        return member

    owners = {owner: set(names) for owner, names in spec['owners'].items()}
    require(set(compiled) == set(owners) | added, 'Host batch owner set differs: '
            + repr(sorted(set(compiled) ^ (set(owners) | added))))
    require(set(owners) <= set(tree), 'Host batch reference owner missing')
    staged, migrated, frozen_extras, preserved = dict(tree), {}, {}, {}
    metadata_dropped = {}
    fidelity_rows = {}
    literal_rows = {}
    call_rows = {}
    call_rows_by_owner = {}
    literal_rows_by_owner = {}
    synthetic_restored = {}

    def shell(text):
        text = re.sub(r'^\.source [^\n]*\n?', '', text, flags=re.M)
        fields = []
        # Reference smali may carry a static initialiser suffix (` = null`); the
        # frozen field line stays untouched, so only name/type/flags are compared.
        for modifiers, name, descriptor in FIELD_WITH_VALUE.findall(text):
            fields.append((name, descriptor, frozenset(modifiers.split())))
        return (re.findall(r'^\.class [^\n]+$', text, re.M), re.findall(r'^\.super [^\n]+$', text, re.M),
                fields)

    def field_flags(owner, reference_fields, compiled_fields):
        restored, order = [], [name for name, _, _ in reference_fields]
        wanted_by_name = {name: (descriptor, modifiers) for name, descriptor, modifiers in reference_fields}
        positions = []
        for name, descriptor, compiled_modifiers in compiled_fields:
            require(name in wanted_by_name,
                    'Compiled host batch field is absent from the reference class: ' + owner + ' ' + name)
            wanted_descriptor, wanted = wanted_by_name[name]
            require(descriptor == wanted_descriptor,
                    'Compiled host batch field type differs from the reference class: ' + owner + ' ' + name)
            require(compiled_modifiers <= wanted,
                    'Compiled host batch field gained a modifier: ' + owner + ' ' + name)
            missing = wanted - compiled_modifiers
            require(missing <= {'synthetic'},
                    'Compiled host batch field lost a modifier the reference does not own: '
                    + owner + ' ' + name)
            if missing:
                restored.append(name + ':+' + '+'.join(sorted(missing)))
            positions.append(order.index(name))
        require(len(set(positions)) == len(positions) and positions == sorted(positions),
                'Compiled host batch field order differs from the reference class: ' + owner)
        return restored

    for owner in sorted(owners):
        targets = owners[owner]
        original, source = tree[owner], compiled[owner]
        original_shell, source_shell = shell(original), shell(source)
        require(original_shell[:2] == source_shell[:2], 'Host batch class shell differs: ' + owner)
        synthetic_restored['L' + owner[:-6] + ';'] = field_flags(owner, original_shell[2], source_shell[2])
        old, new = methods(original), methods(source)
        require(targets <= old.keys(), 'Reference host batch method missing: ' + owner)
        require(targets <= new.keys(), 'Compiled host batch method is missing: ' + owner)
        require(set(new) <= set(old),
                'Compiled host batch method is absent from the reference class: ' + owner
                + ' ' + repr(sorted(set(new) - set(old))))
        for identity in sorted(targets):
            stripped = strip_foreign_metadata(old[identity].group(), new[identity].group())
            if stripped != new[identity].group():
                metadata_dropped['L' + owner[:-6] + ';' + '->' + identity] = stripped
            new[identity] = _Body(stripped)
            require(old[identity].group().splitlines()[0] == new[identity].group().splitlines()[0],
                    'Host batch method declaration differs: ' + owner + ' ' + identity)
        fidelity = check_declaration_fidelity(owner, original, source)
        for identity in sorted(targets):
            literal_rows[identity] = check_literals(owner, identity, old[identity].group(),
                                                    new[identity].group())
        for identity in sorted(targets):
            call_rows[identity] = check_call_sequence(
                owner, identity, old[identity].group(), new[identity].group(), alias,
                CALL_DELTAS.get((owner, identity)))
        staged_owner = METHOD.sub(
            lambda match: new[match.group().splitlines()[0].split()[-1]].group()
            if match.group().splitlines()[0].split()[-1] in targets else match.group(), original)
        require(METHOD.sub('', staged_owner) == METHOD.sub('', original),
                'Host batch splice changed the class shell or metadata: ' + owner)
        require(all(methods(staged_owner)[name].group() == body.group() for name, body in old.items()
                    if name not in targets), 'Host batch splice changed a non-target method: ' + owner)
        staged[owner] = staged_owner
        fidelity_rows[owner] = fidelity
        literal_rows_by_owner[owner] = dict(literal_rows)
        call_rows_by_owner[owner] = dict(call_rows)
        migrated['L' + owner[:-6] + ';'] = sorted(targets)
        frozen_extras['L' + owner[:-6] + ';'] = sorted(old.keys() - targets)
        preserved[owner] = {name: text_sha(body.group()) for name, body in old.items() if name not in targets}
    for name in sorted(added):
        staged[name] = compiled[name]
    for name in sorted(retired):
        staged.pop(name)
    untouched = set(tree) - set(owners) - retired
    require(untouched == set(staged) - set(owners) - added,
            'Host batch staging added or dropped an unlisted class')
    require(all(text == staged[name] for name, text in tree.items() if name in untouched),
            'Host batch staging changed a non-target owner')
    return staged, {
        'droppedCompiledMetadata': metadata_dropped,
        'callSequences': {('L' + owner[:-6] + ';'): rows for owner, rows in call_rows_by_owner.items()},
        'stringLiterals': {('L' + owner[:-6] + ';'): rows for owner, rows in literal_rows_by_owner.items()},
        'addedClasses': sorted('L' + name[:-6] + ';' for name in added),
        'retiredClasses': sorted('L' + name[:-6] + ';' for name in retired),
        'migratedMethodsByOwner': migrated,
        'migratedMethodCount': sum(len(rows) for rows in migrated.values()),
        'preservedMethodCount': sum(len(rows) for rows in preserved.values()),
        'preservedMethodsByOwner': {('L' + owner[:-6] + ';'): len(rows) for owner, rows in preserved.items()},
        'preservedMethodSha256': {('L' + owner[:-6] + ';'): rows for owner, rows in preserved.items()},
        'frozenExtrasByOwner': frozen_extras,
        'syntheticFieldFlagsRestored': synthetic_restored,
        'declarationFidelity': {('L' + owner[:-6] + ';'): rows
                                for owner, rows in fidelity_rows.items()},
        'classShellAndFieldMetadataPreserved': True,
        'nonTargetOwnersPreserved': True,
    }


def _delta(before, after):
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    changed = {}
    for owner in sorted(set(before) & set(after)):
        if before[owner] == after[owner]:
            continue
        old, new = methods(before[owner]), methods(after[owner])
        rows = []
        for name in sorted(set(old) | set(new)):
            if name not in old or name not in new or old[name].group() != new[name].group():
                rows.append(name)
        changed[owner] = rows
    return {'addedOwners': added, 'removedOwners': removed, 'changedMethods': changed}


def apply(ctx, work, tree, batches):
    """Stage the requested host batches and return (tree, report)."""
    work = Path(work)
    require(tuple(batches), 'At least one host batch is required')
    unknown = set(batches) - set(BATCH_ORDER)
    require(not unknown, 'Unknown host batch: ' + repr(sorted(unknown)))
    require(list(batches) == [name for name in BATCH_ORDER if name in batches],
            'Host batches must follow order: ' + ', '.join(BATCH_ORDER))
    state, report = dict(tree), {'batches': list(batches), 'stages': {}, 'sourceSha256': {}}
    for batch in batches:
        before = dict(state)
        bwork = work / ('b-host-' + batch.lower())
        compiled, facts = compile_batch(ctx, bwork, batch)
        state, rows = stage_batch(state, compiled, batch,
                                  facts['compileOnlyNested'], facts['addedClasses'])
        report['stages'][batch] = {
            'status': 'PASS', 'stage': rows, 'delta': _delta(before, state), 'compile': facts,
            'sourceSha256': source_snapshot(batch),
        }
    report['treeSha256'] = {name: text_sha(text) for name, text in sorted(state.items())}
    return state, report


def build_candidate(ctx, reference_dex, work, batches=('B4',), label='host'):
    """Disassemble the reference host DEX, apply host batches, assemble and read back."""
    reference_dex, work = Path(reference_dex).resolve(), Path(work).resolve()
    require(reference_dex.is_file(), 'Reference host DEX missing: ' + str(reference_dex))
    require(not (work / 'classes.dex').exists(), 'Host candidate output must be fresh')
    work.mkdir(parents=True, exist_ok=True)
    ref_tree = work / 'reference-smali'
    if not ref_tree.exists():
        ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', ref_tree,
                 reference_dex], 'b-host-disassemble-reference')
    tree = read_tree(ref_tree)
    merged, phase_b = apply(ctx, work, tree, batches)
    stage = work / 'merged-smali'
    for name, text in merged.items():
        path = stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
    output = work / 'classes.dex'
    ctx.run([ctx.tools['smali'], 'assemble', '-a', '26', '-j', '1', '-o', output, stage],
            'b-host-assemble', expected=0)
    readback_tree = work / 'readback-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', readback_tree,
             output], 'b-host-readback', expected=0)
    actual = read_tree(readback_tree)
    require(actual.keys() == merged.keys(), 'Host readback class set changed')
    differing = [name for name in merged if actual[name] != merged[name]]
    require(not differing, 'Host readback body changed: ' + ', '.join(differing[:5]))
    blob = output.read_bytes()
    report = {
        'status': 'PASS',
        'artifact': str(output),
        'referenceDexSha256': digest(reference_dex.read_bytes()),
        'dexSha256': digest(blob),
        'dexBytes': len(blob),
        'classCount': len(merged),
        'bBatches': list(batches),
        'phaseB': phase_b,
        'readbackClasses': len(actual),
        'readbackTextIdentical': True,
        'deviceTestsExecuted': False,
    }
    return blob, report


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference', required=True, type=Path)
    parser.add_argument('--work', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--batches', default='B4')
    args = parser.parse_args(argv)
    import build as driver
    settings = driver.load_settings(manifest=ROOT / 'tools/build-inputs20.json')
    work = args.work.resolve()
    import shutil
    for name in ('logs', 'tmp', 'tool-bin', 'b-host-b4', 'merged-smali', 'readback-smali'):
        stale = work / name
        if stale.is_dir():
            shutil.rmtree(stale)
        elif stale.exists():
            stale.unlink()
    work.mkdir(parents=True, exist_ok=True)
    ctx = driver.Context(settings, work, work.parent / 'unused-out')
    blob, report = build_candidate(ctx, args.reference, work, tuple(args.batches.split(',')))
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'dexSha256': report['dexSha256'],
                      'dexBytes': report['dexBytes']}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
