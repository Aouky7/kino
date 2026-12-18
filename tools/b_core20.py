#!/usr/bin/env python3
"""build.20 phase B: source takeover batches for the remaining S1 owners.

Sources live in b-src20/core-src (Java owners + compile-only stubs).  Each
batch compiles its owners with javac/D8, then splices only the listed method
bodies into the frozen reference Smali tree; every other owner, method, field
and class shell stays byte-identical.  The batch seam is opt-in from
patch_core20.build_dex(b_batches=...), so the default phase-one and phase-two
builds keep their existing behaviour.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools'), str(ROOT / 'mpv-channel')]
import patch_core13 as prior

METHOD = prior.METHOD
require = prior.require
digest = prior.digest
text_sha = prior.text_sha
methods = prior.methods
read_tree = prior.read_tree

SRC_ROOT = ROOT / 'b-src20'
VM = 'com/github/tvbox/osc/viewmodel/'
OWNER = VM + 'SourceViewModel.smali'

BATCH_ORDER = ('B1a', 'B1b', 'B2', 'B3', 'B10')

# ---- B1a: SourceViewModel list / sort / home-rec main chain -----------------
B1A_MAIN = frozenset({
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
})
OKGO_CALLBACK = frozenset({
    'convertResponse(Lokhttp3/Response;)Ljava/lang/String;',
    'onError(Lcom/lzy/okgo/model/Response;)V',
    'onSuccess(Lcom/lzy/okgo/model/Response;)V',
})
RUN = frozenset({'run()V'})
CALL = frozenset({'call()Ljava/lang/String;'})
DONE = frozenset({'done(Ljava/util/List;)V'})
B1A_INNER = {
    VM + 'SourceViewModel$2.smali': RUN,
    VM + 'SourceViewModel$2$1.smali': CALL,
    VM + 'SourceViewModel$2$2.smali': DONE,
    VM + 'SourceViewModel$3.smali': OKGO_CALLBACK,
    VM + 'SourceViewModel$3$1.smali': DONE,
    VM + 'SourceViewModel$4.smali': OKGO_CALLBACK,
    VM + 'SourceViewModel$5.smali': frozenset({
        'onFailure(Lokhttp3/Call;Ljava/io/IOException;)V',
        'onResponse(Lokhttp3/Call;Lokhttp3/Response;)V'}),
    VM + 'SourceViewModel$6.smali': RUN,
    VM + 'SourceViewModel$6$1.smali': CALL,
    VM + 'SourceViewModel$7.smali': OKGO_CALLBACK,
    VM + 'SourceViewModel$8.smali': OKGO_CALLBACK,
    VM + 'SourceViewModel$9.smali': RUN,
    VM + 'SourceViewModel$9$1.smali': CALL,
    VM + 'SourceViewModel$10.smali': OKGO_CALLBACK,
    VM + 'SourceViewModel$11.smali': OKGO_CALLBACK,
    VM + 'SourceViewModel$12.smali': RUN,
    VM + 'SourceViewModel$12$1.smali': CALL,
    VM + 'SourceViewModel$13.smali': OKGO_CALLBACK,
}
B1A_OWNERS = {OWNER: B1A_MAIN, **B1A_INNER}
# Compiled so javac resolves the ABI, but never spliced: class shell + fields
# are verified and the reference text is kept unchanged.
B1A_VERIFY_ONLY = {
    VM + 'SourceViewModel$25.smali': frozenset(),
    VM + 'SourceViewModel$HomeRecCallback.smali': frozenset(),
}
B1A_SOURCES = {owner: 'core-src/java/' + owner[:-6] + '.java'
               for owner in (*B1A_OWNERS, *B1A_VERIFY_ONLY)}
# Already-taken S1 owners that the B1a owner source still calls; compiled into
# the same javac pass so the ABI resolves, but never dexed into this batch.
B1A_COMPILE_EXTRA = (
    'core-src/java/com/github/tvbox/osc/viewmodel/SourceViewModel$17.java',
    'core-src/java/com/github/tvbox/osc/viewmodel/SourceViewModel$18.java',
    'core-src/java/com/github/tvbox/osc/viewmodel/SourceViewModel$18$1.java',
    'core-src/java/com/github/tvbox/osc/viewmodel/SourceViewModel$1.java',
)

# ---- B1b: SourceViewModel summaries, source judgement and initialisers ------
B1B_MAIN = frozenset({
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
})
B1B_INNER = {
    VM + 'SourceViewModel$1.smali': frozenset({
        '<init>(IFZ)V',
        'removeEldestEntry(Ljava/util/Map$Entry;)Z'}),
}
B1B_OWNERS = {OWNER: B1B_MAIN, **B1B_INNER}
B1B_SOURCES = {owner: 'core-src/java/' + owner[:-6] + '.java' for owner in B1B_OWNERS}
# The owner source file carries every batch's method bodies, so the B1b javac pass
# must also see the B1a inner classes, the shared interface it still implements and
# the already-taken S1 callbacks it still instantiates.
B1B_COMPILE_EXTRA = tuple(path for path in (
    *('core-src/java/' + owner[:-6] + '.java' for owner in (*B1A_OWNERS, *B1A_VERIFY_ONLY)),
    *B1A_COMPILE_EXTRA,
) if path not in B1B_SOURCES.values())

# ---- B2: getDetail / push resolution / Thunder chain ------------------------
B2_MAIN = frozenset({
    'getDetail(Ljava/lang/String;Ljava/lang/String;)V',
    'getDetail(Ljava/lang/String;Ljava/lang/String;Z)V',
    'postDetailResponse(Ljava/lang/String;Lcom/github/tvbox/osc/bean/SourceBean;'
    'Ljava/lang/String;Z)V',
    'postDetailError(Ljava/lang/String;Ljava/lang/String;)V',
    'resolvePushDetail(Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/AbsXml;',
    'checkPush(Lcom/github/tvbox/osc/bean/AbsXml;)Lcom/github/tvbox/osc/bean/AbsXml;',
    'checkThunder(Lcom/github/tvbox/osc/bean/AbsXml;I)V',
})
B2_INNER = {
    VM + 'SourceViewModel$14.smali': frozenset({
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        'Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;Z)V',
        'run()V'}),
    VM + 'SourceViewModel$14$1.smali': frozenset({
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel$14;)V',
        'call()Ljava/lang/String;'}),
    VM + 'SourceViewModel$15.smali': frozenset({
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;I'
        'Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;J)V',
        'convertResponse(Lokhttp3/Response;)Ljava/lang/String;',
        'onError(Lcom/lzy/okgo/model/Response;)V',
        'onSuccess(Lcom/lzy/okgo/model/Response;)V'}),
    VM + 'SourceViewModel$26.smali': frozenset({
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        'Lcom/github/tvbox/osc/bean/Movie$Video;Lcom/github/tvbox/osc/bean/AbsXml;)V',
        'list(Ljava/util/Map;)V',
        'status(ILjava/lang/String;)V'}),
}
B2_OWNERS = {OWNER: B2_MAIN, **B2_INNER}
B2_SOURCES = {owner: 'core-src/java/' + owner[:-6] + '.java' for owner in B2_OWNERS}
# The owner source carries every batch's bodies, so the B2 javac pass also needs
# the B1a/B1b owners and the already-taken S1 callbacks it still instantiates.
B2_COMPILE_EXTRA = tuple(path for path in (
    *('core-src/java/' + owner[:-6] + '.java' for owner in (*B1A_OWNERS, *B1A_VERIFY_ONLY)),
    *('core-src/java/' + owner[:-6] + '.java' for owner in B1B_OWNERS),
    *B1A_COMPILE_EXTRA,
) if path not in B2_SOURCES.values())

# ---- B3: playback result and push URL resolution ----------------------------
B3_MAIN = frozenset({
    'getPlay(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;'
    'Ljava/lang/String;Ljava/lang/String;)V',
    'postPlayResult(ILorg/json/JSONObject;)V',
    'normalizePlayerResult(Lorg/json/JSONObject;)Lorg/json/JSONObject;',
    'mergePushHeaders(Lorg/json/JSONObject;'
    'Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;)V',
    'parseMarkedHeaders(Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;)Z',
    'createDirectPlayResult(Ljava/lang/String;'
    'Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;'
    'Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lorg/json/JSONObject;',
    'createPushPlayResult(Ljava/lang/String;'
    'Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;'
    'Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lorg/json/JSONObject;',
    'createPushDetail(Ljava/lang/String;Ljava/lang/String;)'
    'Lcom/github/tvbox/osc/bean/AbsXml;',
    'createPushUrl(Ljava/lang/String;)Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;',
    'parsePushUrl(Ljava/lang/String;)Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;',
    'decodePushUrl(Ljava/lang/String;)Ljava/lang/String;',
    'getFixUrl(Ljava/lang/String;)Ljava/lang/String;',
    'getFixUrl(Ljava/lang/String;J)Ljava/lang/String;',
    'getFixUrlDirect(Ljava/lang/String;)Ljava/lang/String;',
    'containsHttpPushUrl(Ljava/lang/String;)Z',
    'isHttpPushUrl(Ljava/lang/String;)Z',
    'isCastPushUrl(Ljava/lang/String;)Z',
    'isDirectPushVideo(Ljava/lang/String;)Z',
    'isPushFallback(Ljava/lang/String;Lcom/github/tvbox/osc/bean/SourceBean;)Z',
    'shouldDirectPlay(Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;)Z',
    'shouldSniffPushUrl(Ljava/lang/String;)Z',
})
B3_INNER = {
    VM + 'SourceViewModel$PushUrl.smali': frozenset({'<init>()V'}),
    VM + 'SourceViewModel$21.smali': frozenset({
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        'Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;Ljava/lang/String;'
        'Ljava/lang/String;Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;'
        'Ljava/lang/String;Ljava/lang/String;IJLorg/json/JSONObject;)V',
        'run()V'}),
    VM + 'SourceViewModel$21$1.smali': frozenset({
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel$21;)V',
        'call()Ljava/lang/String;'}),
    VM + 'SourceViewModel$22.smali': frozenset({
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        'Lcom/github/tvbox/osc/bean/SourceBean;Ljava/lang/String;'
        'Lcom/github/tvbox/osc/viewmodel/SourceViewModel$PushUrl;'
        'Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;IJLorg/json/JSONObject;)V',
        'convertResponse(Lokhttp3/Response;)Ljava/lang/String;',
        'onError(Lcom/lzy/okgo/model/Response;)V',
        'onSuccess(Lcom/lzy/okgo/model/Response;)V'}),
    VM + 'SourceViewModel$23.smali': frozenset({
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;ILorg/json/JSONObject;)V',
        'run()V'}),
    VM + 'SourceViewModel$24.smali': frozenset({
        '<init>(Lcom/github/tvbox/osc/viewmodel/SourceViewModel;'
        'Ljava/lang/String;Ljava/lang/String;)V',
        'call()Ljava/lang/String;'}),
}
B3_OWNERS = {OWNER: B3_MAIN, **B3_INNER}
B3_SOURCES = {owner: 'core-src/java/' + owner[:-6] + '.java' for owner in B3_OWNERS}
# The owner source carries every batch's bodies, so the B3 javac pass also needs
# the B1a/B1b/B2 owners and the already-taken S1 callbacks it still instantiates.
B3_COMPILE_EXTRA = tuple(path for path in (
    *('core-src/java/' + owner[:-6] + '.java' for owner in (*B1A_OWNERS, *B1A_VERIFY_ONLY)),
    *('core-src/java/' + owner[:-6] + '.java' for owner in B1B_OWNERS),
    *('core-src/java/' + owner[:-6] + '.java' for owner in B2_OWNERS),
    *B1A_COMPILE_EXTRA,
) if path not in B3_SOURCES.values())

# ---- B10: AbsJson detail payload -> Movie.Video mapping ----------------------
BEAN = 'com/github/tvbox/osc/bean/'
B10_MAIN = frozenset({
    '<init>(Lcom/github/tvbox/osc/bean/AbsJson;)V',
    'applyPlayDetailTargets(Lcom/github/tvbox/osc/bean/Movie$Video;Ljava/lang/Object;)V',
    'applyVodFlagEpisodes(Lcom/github/tvbox/osc/bean/Movie$Video;Ljava/lang/Object;)V',
    'articleJson()Ljava/lang/String;',
    'firstArray(Lcom/google/gson/JsonObject;[Ljava/lang/String;)Lcom/google/gson/JsonArray;',
    'firstNonBlank([Ljava/lang/String;)Ljava/lang/String;',
    'firstPresent([Ljava/lang/Object;)Ljava/lang/Object;',
    'firstString(Lcom/google/gson/JsonObject;[Ljava/lang/String;)Ljava/lang/String;',
    'jsonText(Ljava/lang/Object;)Ljava/lang/String;',
    'nonNumericYearText()Ljava/lang/String;',
    'rawText(Ljava/lang/Object;)Ljava/lang/String;',
    'toXmlVideo()Lcom/github/tvbox/osc/bean/Movie$Video;',
})
B10_OWNERS = {BEAN + 'AbsJson$AbsJsonVod.smali': B10_MAIN}
B10_SOURCES = {owner: 'core-src/java/' + owner[:-6] + '.java' for owner in B10_OWNERS}
# The owner source carries every batch's bodies, so the B10 javac pass also needs
# the B1a/B1b/B2/B3 owners and the already-taken S1 callbacks it still instantiates.
B10_COMPILE_EXTRA = tuple(path for path in (
    *('core-src/java/' + owner[:-6] + '.java' for owner in (*B1A_OWNERS, *B1A_VERIFY_ONLY)),
    *('core-src/java/' + owner[:-6] + '.java' for owner in B1B_OWNERS),
    *('core-src/java/' + owner[:-6] + '.java' for owner in B2_OWNERS),
    *('core-src/java/' + owner[:-6] + '.java' for owner in B3_OWNERS),
    *B1A_COMPILE_EXTRA,
) if path not in B10_SOURCES.values())

BATCHES = {
    'B1a': {'owners': {**B1A_OWNERS, **B1A_VERIFY_ONLY},
            'sources': B1A_SOURCES,
            'compileExtra': B1A_COMPILE_EXTRA,
            'model': ('core-src/java/com/github/tvbox/osc/bean/SourceBean.java',
                      'core-src/java/com/github/tvbox/osc/cache/VodCollect.java',
                      'core-src/java/com/github/tvbox/osc/cache/VodRecord.java')},
    'B1b': {'owners': B1B_OWNERS,
            'sources': B1B_SOURCES,
            'compileExtra': B1B_COMPILE_EXTRA,
            'model': ('core-src/java/com/github/tvbox/osc/bean/SourceBean.java',
                      'core-src/java/com/github/tvbox/osc/cache/VodCollect.java',
                      'core-src/java/com/github/tvbox/osc/cache/VodRecord.java')},
    'B2': {'owners': B2_OWNERS,
           'sources': B2_SOURCES,
           'compileExtra': B2_COMPILE_EXTRA,
           'model': ('core-src/java/com/github/tvbox/osc/bean/SourceBean.java',
                     'core-src/java/com/github/tvbox/osc/cache/VodCollect.java',
                     'core-src/java/com/github/tvbox/osc/cache/VodRecord.java')},
    'B3': {'owners': B3_OWNERS,
           'sources': B3_SOURCES,
           'compileExtra': B3_COMPILE_EXTRA,
           'model': ('core-src/java/com/github/tvbox/osc/bean/SourceBean.java',
                     'core-src/java/com/github/tvbox/osc/cache/VodCollect.java',
                     'core-src/java/com/github/tvbox/osc/cache/VodRecord.java')},
    'B10': {'owners': B10_OWNERS,
            'sources': B10_SOURCES,
            'compileExtra': B10_COMPILE_EXTRA,
            'model': ('core-src/java/com/github/tvbox/osc/bean/SourceBean.java',
                      'core-src/java/com/github/tvbox/osc/cache/VodCollect.java',
                      'core-src/java/com/github/tvbox/osc/cache/VodRecord.java')},
}

# The owner source carries every batch's bodies, so a batch only compiles after
# the later batches' inner classes exist. Each javac pass therefore sees the
# union of all batch sources; only the batch's own owners reach its DEX.
ALL_SOURCES = tuple(sorted({path for name in BATCH_ORDER
                            for path in BATCHES[name]['sources'].values()}))


def source_snapshot(batch):
    spec = BATCHES[batch]
    paths = set(spec['sources'].values())
    paths |= {p.relative_to(SRC_ROOT).as_posix() for p in (SRC_ROOT / 'core-src/compile-stubs').rglob('*.java')}
    paths |= set(spec['model'])
    paths |= set(spec['compileExtra'])
    paths |= set(ALL_SOURCES)
    paths |= {'tools/b_core20.py'}
    return {name: digest((SRC_ROOT / name).read_bytes()) if not name.startswith('tools/')
            else digest((ROOT / name).read_bytes()) for name in sorted(paths)}


def compile_batch(ctx, work, batch):
    """Compile the batch owners from b-src20 with javac/D8 and return the smali tree."""
    spec = BATCHES[batch]
    src = SRC_ROOT
    java = work / ('java-' + batch.lower())
    joint, stubs, model, shim = (java / 'joint', java / 'stubs', java / 'model', java / 'shape')
    for folder in (joint, stubs, model, shim):
        folder.mkdir(parents=True, exist_ok=True)
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    android = ctx.tools['android']
    ctx.run([*common, '-bootclasspath', android, '-d', model,
             *[src / path for path in spec['model']]], 'b-javac-' + batch.lower() + '-model')
    shape = src / 'core-src/compile-stubs/com/github/tvbox/osc/viewmodel/SourceViewModelShape.java'
    ctx.run([*common, '-bootclasspath', android, '-classpath', str(model), '-d', shim, shape],
            'b-javac-' + batch.lower() + '-shape')
    stub_files = sorted(p for p in (src / 'core-src/compile-stubs').rglob('*.java')
                       if p != shape and not p.name.endswith('Shape.java'))
    ctx.run([*common, '-bootclasspath', android, '-classpath', os.pathsep.join((str(model), str(shim))),
             '-d', stubs, *stub_files], 'b-javac-' + batch.lower() + '-stubs')
    owners = sorted(spec['sources'].values())
    joint_sources = sorted(set(ALL_SOURCES) | set(spec['compileExtra']) | set(owners))
    ctx.run([*common, '-bootclasspath', android, '-classpath', os.pathsep.join((str(model), str(stubs))),
             '-d', joint, *[src / path for path in joint_sources]], 'b-javac-' + batch.lower() + '-owners')
    expected = sorted(owner[:-6] + '.class' for owner in spec['sources'])
    expected_joint = sorted(path.removeprefix('core-src/java/')[:-5] + '.class' for path in joint_sources)
    actual = sorted(p.relative_to(joint).as_posix() for p in joint.rglob('*.class'))
    require(actual == expected_joint, 'Phase B javac emitted an unexpected owner set: '
            + repr(sorted(set(actual) ^ set(expected_joint))))
    classes = java / 'classes'
    classes.mkdir()
    for owner in spec['sources']:
        path = classes / (owner[:-6] + '.class')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((joint / (owner[:-6] + '.class')).read_bytes())

    def pack(folder, name):
        path = java / name
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for item in sorted(folder.rglob('*.class')):
                info = zipfile.ZipInfo(item.relative_to(folder).as_posix(), (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, item.read_bytes())
        return path

    jars = [pack(classes, batch.lower() + '-source.jar'), pack(stubs, batch.lower() + '-stubs.jar'),
            pack(model, batch.lower() + '-model.jar'), pack(joint, batch.lower() + '-joint.jar')]
    dex_dir = java / (batch.lower() + '-dex')
    dex_dir.mkdir()
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android,
             '--classpath', str(jars[1]), '--classpath', str(jars[2]), '--classpath', str(jars[3]),
             '--output', dex_dir, jars[0]], 'b-d8-' + batch.lower())
    require({p.name for p in dex_dir.iterdir()} == {'classes.dex'}, 'Phase B D8 emitted unexpected files')
    dex = (dex_dir / 'classes.dex').read_bytes()
    tree = java / (batch.lower() + '-smali')
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree,
             dex_dir / 'classes.dex'], 'b-disassemble-' + batch.lower())
    compiled = read_tree(tree)
    require(set(compiled) == set(spec['sources']),
            'Phase B D8 contains a stub, nested or unrelated owner')
    return compiled, {
        'owners': sorted('L' + name[:-6] + ';' for name in compiled),
        'sourceOwnerCount': len(compiled),
        'sourceDexSha256': digest(dex),
        'sourceJarSha256': digest(jars[0].read_bytes()),
        'compileStubJarSha256': digest(jars[1].read_bytes()),
        'classSha256': {owner[:-6] + '.class': digest((classes / (owner[:-6] + '.class')).read_bytes())
                        for owner in spec['sources']},
        'compileOnlyStubsExcluded': True,
    }


def stage_batch(tree, compiled, batch):
    """Splice the batch's target methods into the frozen reference owners."""
    spec = BATCHES[batch]
    owners = {owner: set(names) for owner, names in spec['owners'].items()}
    require(set(compiled) == set(owners), 'Phase B owner set differs: '
            + repr(sorted(set(compiled) ^ set(owners))))
    require(set(owners) <= set(tree), 'Phase B reference owner missing')
    staged, migrated, frozen_extras, preserved = dict(tree), {}, {}, {}
    synthetic_restored = {}

    def shell(text):
        text = re.sub(r'^\.source [^\n]*\n?', '', text, flags=re.M)
        fields = []
        for modifiers, name, descriptor in prior.FIELD.findall(text):
            fields.append((name, descriptor, frozenset(modifiers.split())))
        return (re.findall(r'^\.class [^\n]+$', text, re.M), re.findall(r'^\.super [^\n]+$', text, re.M),
                fields)

    def field_flags(owner, reference_fields, compiled_fields):
        restored, order = [], [name for name, _, _ in reference_fields]
        wanted_by_name = {name: (descriptor, modifiers) for name, descriptor, modifiers in reference_fields}
        positions = []
        for name, descriptor, compiled_modifiers in compiled_fields:
            require(name in wanted_by_name,
                    'Compiled phase B field is absent from the reference class: ' + owner + ' ' + name)
            wanted_descriptor, wanted = wanted_by_name[name]
            require(descriptor == wanted_descriptor,
                    'Compiled phase B field type differs from the reference class: ' + owner + ' ' + name)
            require(compiled_modifiers <= wanted,
                    'Compiled phase B field gained a modifier: ' + owner + ' ' + name)
            missing = wanted - compiled_modifiers
            allowance = {'synthetic', 'public'} if prior.CAPTURED_FIELD.match(name) else {'synthetic'}
            require(missing <= allowance,
                    'Compiled phase B field lost a modifier the reference does not own: ' + owner + ' ' + name)
            if missing:
                restored.append(name + ':+' + '+'.join(sorted(missing)))
            positions.append(order.index(name))
        require(len(set(positions)) == len(positions) and positions == sorted(positions),
                'Compiled phase B field order differs from the reference class: ' + owner)
        return restored

    for owner in sorted(owners):
        targets = owners[owner]
        original, source = tree[owner], compiled[owner]
        original_shell, source_shell = shell(original), shell(source)
        require(original_shell[:2] == source_shell[:2], 'Phase B class shell differs: ' + owner)
        synthetic_restored['L' + owner[:-6] + ';'] = field_flags(owner, original_shell[2], source_shell[2])
        old, new = methods(original), methods(source)
        require(targets <= old.keys(), 'Reference phase B method missing: ' + owner)
        require(targets <= new.keys(), 'Compiled phase B method is missing: ' + owner)
        require(set(new) <= set(old),
                'Compiled phase B method is absent from the reference class: ' + owner
                + ' ' + repr(sorted(set(new) - set(old))))
        for identity in sorted(targets):
            require(old[identity].group().splitlines()[0] == new[identity].group().splitlines()[0],
                    'Phase B method declaration differs: ' + owner + ' ' + identity)
        staged_owner = METHOD.sub(
            lambda match: new[match.group().splitlines()[0].split()[-1]].group()
            if match.group().splitlines()[0].split()[-1] in targets else match.group(), original)
        require(METHOD.sub('', staged_owner) == METHOD.sub('', original),
                'Phase B splice changed the class shell or metadata: ' + owner)
        require(all(methods(staged_owner)[name].group() == body.group() for name, body in old.items()
                    if name not in targets), 'Phase B splice changed a non-target method: ' + owner)
        staged[owner] = staged_owner
        migrated['L' + owner[:-6] + ';'] = sorted(targets)
        frozen_extras['L' + owner[:-6] + ';'] = sorted(old.keys() - targets)
        preserved[owner] = {name: text_sha(body.group()) for name, body in old.items() if name not in targets}
    require(all(text == staged[name] for name, text in tree.items() if name not in owners),
            'Phase B staging changed a non-target owner')
    return staged, {
        'migratedMethodsByOwner': migrated,
        'migratedMethodCount': sum(len(rows) for rows in migrated.values()),
        'preservedMethodCount': sum(len(rows) for rows in preserved.values()),
        'preservedMethodsByOwner': {('L' + owner[:-6] + ';'): len(rows) for owner, rows in preserved.items()},
        'preservedMethodSha256': {('L' + owner[:-6] + ';'): rows for owner, rows in preserved.items()},
        'frozenExtrasByOwner': frozen_extras,
        'syntheticFieldFlagsRestored': synthetic_restored,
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
    """Stage the requested phase B batches and return (tree, report)."""
    work = Path(work)
    require(tuple(batches), 'At least one phase B batch is required')
    unknown = set(batches) - set(BATCH_ORDER)
    require(not unknown, 'Unknown phase B batch: ' + repr(sorted(unknown)))
    require(list(batches) == [name for name in BATCH_ORDER if name in batches],
            'Phase B batches must follow order: ' + ', '.join(BATCH_ORDER))
    state, report = dict(tree), {'batches': list(batches), 'stages': {}, 'sourceSha256': {}}
    for batch in batches:
        before = dict(state)
        bwork = work / ('b-' + batch.lower())
        compiled, facts = compile_batch(ctx, bwork, batch)
        state, rows = stage_batch(state, compiled, batch)
        report['stages'][batch] = {
            'status': 'PASS', 'stage': rows, 'delta': _delta(before, state), 'compile': facts,
            'sourceSha256': source_snapshot(batch),
        }
    report['treeSha256'] = {name: text_sha(text) for name, text in sorted(state.items())}
    return state, report
