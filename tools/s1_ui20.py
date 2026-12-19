#!/usr/bin/env python3
"""build.20 S1 UI replay: stage the build.13 S1 UI source owners onto the build.20 tree.

The build.13 S1 UI sources live in ui-src/ and source-config/ and are unchanged for
build.20: the build.20 UI 1.0.19 upstream diff touches only the ApiConfigViewModel
shell and its own method set, not the two line-store delegates or any search owner
method body. This module reuses patch_ui13's compile helpers and the per-batch
splices, in the build.13 UI batch order.
"""
from __future__ import annotations

import pathlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'tools'), str(ROOT / 'mpv-channel')]
import patch_ui13 as prior
import patch_core13 as core

METHOD = core.METHOD
require = core.require
digest = core.digest
text_sha = core.text_sha
methods = core.methods

# The build.13 replay order.  `build_release20.S1_UI_BATCHES` and the phase-2 reproducer pin it,
# so phase B batches never enter it.
UI_BATCH_ORDER = ('S1-3', 'S1-4a', 'S1-5', 'S1-6b', 'S1-7b', 'S1-8', 'S1-9')
# Phase B UI batches run after the build.13 order on the same owner; this is the order a build
# validates against.
PHASE_B_UI_BATCHES = ('B7a', 'B7b', 'B7c', 'B7d', 'B7e', 'B7f', 'B7g', 'B7h', 'B8', 'B9a',
                      'B9b1', 'B9b2', 'B9b3a', 'B9b3b', 'B9b3c', 'B9b3d')
UI_BATCH_SEQUENCE = UI_BATCH_ORDER + PHASE_B_UI_BATCHES
SEARCH_SCHEDULER_METHODS = (
    'submitTask(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)Z',
    'takeNextTask(Ljava/lang/String;)Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;',
    'startNextTask(Ljava/lang/String;)Z',
    'markFinished(Ljava/lang/String;Ljava/lang/String;)Z',
    'finishIfDone(Ljava/lang/String;)V',
)
SEARCH_HISTORY_METHODS = (
    'searchHistory()Ljava/util/List;',
    'deleteHistoryItem(Ljava/lang/String;)V',
    'clearHistory()V',
)
SEARCH_PUBLISH_METHODS = (
    'publishResult(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;Ljava/util/List;)V',
)
SEARCH_PREF_METHODS = (
    'blockedSources()Ljava/util/Set;',
    'toggleSourceBlocked(Ljava/lang/String;)V',
    'setAllSourcesBlocked(Z)V',
    'setOnlyDefaultSource(Z)V',
    'setTrendingViewMode(I)V',
    'toggleResultViewMode()V',
)
SEARCH_BATCH_METHODS = {
    'S1-5': SEARCH_SCHEDULER_METHODS,
    'S1-6b': SEARCH_HISTORY_METHODS,
    'S1-7b': SEARCH_PUBLISH_METHODS,
    'S1-8': SEARCH_PREF_METHODS,
}


# ---- phase B UI batches -----------------------------------------------------
# The build.13 order above stays untouched; every phase B UI batch is appended after it and
# reuses the same SearchViewModel owner, so the batch order and the per-batch method lists
# remain the only contract.
SEARCH_STATE_METHODS = (
    'trimZeros(D)Ljava/lang/String;',
    'nextToken()Ljava/lang/String;',
    'getState()Lkotlinx/coroutines/flow/StateFlow;',
    'getMainHandler()Landroid/os/Handler;',
    'trendingCategoryLabel(I)Ljava/lang/String;',
    'formatStat(Ljava/lang/String;D)Ljava/lang/String;',
)
SEARCH_BATCH_METHODS['B7a'] = SEARCH_STATE_METHODS

# B7b takes over the `update { }` write-back methods: each one is a compare-and-set retry loop
# around SearchUiState.copy$default, so the mask constant has to match the released body.
SEARCH_STATE_WRITE_METHODS = (
    'hideSuggestions()V',
    'clearInput()V',
    'onSuggestionSelected(Ljava/lang/String;)V',
    'selectTab(I)V',
    'selectTrendingGroup(Ljava/lang/String;)V',
    'selectTrendingCat(I)V',
    'cycleTrendingViewMode()V',
)
SEARCH_BATCH_METHODS['B7b'] = SEARCH_STATE_WRITE_METHODS

# B7c takes the scheduler dispatch over and swaps the R8 synthetic Runnable classes for the named
# nested classes the Java source can declare.
SEARCH_SCHEDULER_DISPATCH_METHODS = (
    'scheduleAdvance(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)V',
    'scheduleTimeout(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)V',
    'scheduleTimeout$lambda$0$0(Lcom/github/tvbox/osc/mobile/data/SearchViewModel;'
    'Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)V',
)
SEARCH_BATCH_METHODS['B7c'] = SEARCH_SCHEDULER_DISPATCH_METHODS

# B7d takes the scheduler/network teardown and the search entry point: no continuation class and
# no synthetic helper is constructed, so it needs nothing beyond three compile stubs.
SEARCH_RUNTIME_METHODS = (
    'stopScheduler()V',
    'stopSearchRuntime()V',
    'cancelNetwork()V',
    'onCleared()V',
    'startBatch(Ljava/lang/String;)V',
    'pauseSearch()V',
    'search(Ljava/lang/String;Ljava/lang/String;)V',
)
SEARCH_BATCH_METHODS['B7d'] = SEARCH_RUNTIME_METHODS

# B7e takes the trending board dispatch over; its three lazy board fetches were R8 synthetic
# Function0 classes, replaced by named ones and retired by the batch.
SEARCH_TRENDING_METHODS = ('fetchTrending(I)Ljava/util/List;',)
SEARCH_BATCH_METHODS['B7e'] = SEARCH_TRENDING_METHODS

# B7f takes the three trending board fetchers over.  The Quark fetcher's query transform was an
# R8 synthetic Function1; the editable body joins the parameters directly, so that class retires
# without a replacement.
SEARCH_BOARD_METHODS = (
    'fetchDoubanTrending(I)Ljava/util/List;',
    'fetchKomectTrending(I)Ljava/util/List;',
    'fetchQuarkTrending(I)Ljava/util/List;',
)
SEARCH_BATCH_METHODS['B7f'] = SEARCH_BOARD_METHODS

# B7g takes the runtime creation, the two timer callbacks and the three suspend entry points over;
# the released bodies used two R8 synthetic ThreadFactory classes, replaced by named ones.
SEARCH_RUNTIME_CALLBACK_METHODS = (
    'ensureSearchRuntime()V',
    'scheduleAdvance$lambda$0$0(Lcom/github/tvbox/osc/mobile/data/SearchViewModel;'
    'Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)V',
    'scheduleTimeout$lambda$0$0$0(Lcom/github/tvbox/osc/mobile/data/SearchViewModel;'
    'Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;)V',
    'request(Landroidx/lifecycle/LiveData;Lkotlin/jvm/functions/Function1;'
    'Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
    'fetchIqiyiSuggestions(Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
    'fetchTencentSuggestions(Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
)
SEARCH_BATCH_METHODS['B7g'] = SEARCH_RUNTIME_CALLBACK_METHODS

# B7h takes the search main chain over: the fan-out, the per-source runner, the pause resume, the
# trending refresh and the input handler, plus the three remaining suspend entry points.  Every
# suspend body keeps the shipped resume state class, so the batch introduces no continuation
# classes of its own and retires none.
SEARCH_MAIN_CHAIN_METHODS = (
    'beginSearch(Ljava/lang/String;Ljava/lang/String;)V',
    'resumeSearch()V',
    'onInput(Ljava/lang/String;)V',
    'loadTrending(Z)V',
    'fetchSuggestions(Ljava/lang/String;Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
    'fetchSourceItems(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;'
    'Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
    'quickSearch(Ljava/lang/String;Ljava/lang/String;Lkotlin/coroutines/Continuation;)'
    'Ljava/lang/Object;',
    'runSource(Lcom/github/tvbox/osc/mobile/data/SearchViewModel$SearchTask;'
    'Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
)
SEARCH_BATCH_METHODS['B7h'] = SEARCH_MAIN_CHAIN_METHODS

# B8 takes the last two named methods of the owner over: the constructor builds the initial state
# and every collection field, and the class initializer builds the companion and picks the worker
# limit from the platform level.  Everything the owner still ships is then R8 synthetic bytecode.
SEARCH_BOOTSTRAP_METHODS = (
    '<init>()V',
    '<clinit>()V',
)
SEARCH_BATCH_METHODS['B8'] = SEARCH_BOOTSTRAP_METHODS

# B9a opens the second phase B owner: the source-configuration view model.  The batch takes its
# class initializer, constructor and the three state accessors plus the status reset; the other
# members still ship released bodies and are declared compile-only in the editable source.
API_CONFIG_VIEW_JAVA = 'ui-src/java/com/github/tvbox/osc/mobile/data/ApiConfigViewModel.java'
API_CONFIG_VIEW = 'com/github/tvbox/osc/mobile/data/ApiConfigViewModel'
API_CONFIG_VIEW_OWNER = API_CONFIG_VIEW + '.smali'
API_CONFIG_VIEW_STUBS = (
    'ui-src/compile-stubs/androidx/lifecycle/ViewModel.java',
    'ui-src/compile-stubs/kotlinx/coroutines/flow/MutableStateFlow.java',
    'ui-src/compile-stubs/kotlinx/coroutines/flow/StateFlow.java',
    'ui-src/compile-stubs/kotlin/collections/CollectionsKt__CollectionsKt.java',
    'ui-src/compile-stubs/kotlinx/coroutines/flow/StateFlowKt.java',
    'ui-src/compile-stubs/kotlinx/coroutines/flow/FlowKt.java',
    'ui-src/compile-stubs/kotlinx/coroutines/sync/Mutex.java',
    'ui-src/compile-stubs/kotlinx/coroutines/sync/MutexKt.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiStatus$Idle.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$Companion.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiLine.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/LocalScriptSourceStore.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/node/NodeJsApiStore.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/util/HistoryHelper.java',
    'ui-src/compile-stubs/com/orhanobut/hawk/Hawk.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/'
    '$$ExternalSynthetic$kp$00bbdb21173f2d6772437880b329e102.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/'
    '$$ExternalSynthetic$kp$fd8bc7ed9f416655406075cbb97b43be.java',
    'ui-src/compile-stubs/androidx/lifecycle/ViewModelKt.java',
    'ui-src/compile-stubs/kotlinx/coroutines/BuildersKt.java',
    'ui-src/compile-stubs/kotlinx/coroutines/CoroutineScope.java',
    'ui-src/compile-stubs/kotlinx/coroutines/CoroutineStart.java',
    'ui-src/compile-stubs/kotlinx/coroutines/Job.java',
    'ui-src/compile-stubs/kotlin/coroutines/CoroutineContext.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/LocalScriptSourceStore$Record.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$addCustomHttpSource$2.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$updateCustomSource$2.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$deleteCustomSource$2.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$importLocalScripts$2.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$syncLocalScriptSources$2.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$removeCustomSources$2.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$reorderCustomSources$2.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$clearNodeCache$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/node/NodePhase.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/node/NodeServiceState.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/node/NodeJsSpiderService.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/api/ApiConfig.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/bean/SourceBean.java',
    'ui-src/compile-stubs/kotlin/collections/CollectionsKt___CollectionsKt.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$activate$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$apply$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$remove$2.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$remove$3.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/'
    '$$ExternalSynthetic$kp$22cacab9c1ee412003a1cb04dcf24912.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/'
    '$$ExternalSynthetic$kp$7618d85c7481e1edf834733ab1246484.java',
    'ui-src/compile-stubs/okio/$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$activateNodeJs$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$deactivateNode$2.java',
    'ui-src/compile-stubs/kotlin/coroutines/intrinsics/IntrinsicsKt__IntrinsicsKt.java',
    'ui-src/compile-stubs/kotlinx/coroutines/Dispatchers.java',
    'ui-src/compile-stubs/kotlinx/coroutines/CoroutineDispatcher.java',
    'ui-src/compile-stubs/kotlinx/coroutines/CancellableContinuation.java',
    'ui-src/compile-stubs/kotlinx/coroutines/CancellableContinuationImpl.java',
    'ui-src/compile-stubs/kotlin/coroutines/intrinsics/IntrinsicsKt__IntrinsicsJvmKt.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/api/ApiConfig$LoadConfigCallback.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/live/LiveConfigStore.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$activateTraditional$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$activateTraditional$ok$1$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$activateTraditional$jarReady$1$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/ApiConfigViewModel$restorePrevious$1.java',
)
API_CONFIG_VIEW_STUB_OWNERS = (
    'androidx/lifecycle/ViewModel.class',
    'kotlinx/coroutines/flow/MutableStateFlow.class',
    'kotlinx/coroutines/flow/StateFlow.class',
    'kotlin/collections/CollectionsKt__CollectionsKt.class',
    'kotlinx/coroutines/flow/StateFlowKt.class',
    'kotlinx/coroutines/flow/FlowKt.class',
    'kotlinx/coroutines/sync/Mutex.class',
    'kotlinx/coroutines/sync/MutexKt.class',
    'com/github/tvbox/osc/mobile/data/ApiStatus$Idle.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$Companion.class',
    'com/github/tvbox/osc/mobile/data/ApiLine.class',
    'com/github/tvbox/osc/mobile/data/LocalScriptSourceStore.class',
    'com/github/tvbox/osc/mobile/node/NodeJsApiStore.class',
    'com/github/tvbox/osc/util/HistoryHelper.class',
    'com/orhanobut/hawk/Hawk.class',
    'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$00bbdb21173f2d6772437880b329e102.class',
    'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$fd8bc7ed9f416655406075cbb97b43be.class',
    'androidx/lifecycle/ViewModelKt.class',
    'kotlinx/coroutines/BuildersKt.class',
    'kotlinx/coroutines/CoroutineScope.class',
    'kotlinx/coroutines/CoroutineStart.class',
    'kotlinx/coroutines/Job.class',
    'kotlin/coroutines/CoroutineContext.class',
    'com/github/tvbox/osc/mobile/data/LocalScriptSourceStore$Record.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$addCustomHttpSource$2.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$updateCustomSource$2.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$deleteCustomSource$2.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$importLocalScripts$2.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$syncLocalScriptSources$2.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$removeCustomSources$2.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$reorderCustomSources$2.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$clearNodeCache$1.class',
    'com/github/tvbox/osc/mobile/node/NodePhase.class',
    'com/github/tvbox/osc/mobile/node/NodeServiceState.class',
    'com/github/tvbox/osc/mobile/node/NodeJsSpiderService.class',
    'com/github/tvbox/osc/api/ApiConfig.class',
    'com/github/tvbox/osc/bean/SourceBean.class',
    'kotlin/collections/CollectionsKt___CollectionsKt.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$activate$1.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$apply$1.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$remove$2.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$remove$3.class',
    'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$22cacab9c1ee412003a1cb04dcf24912.class',
    'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$7618d85c7481e1edf834733ab1246484.class',
    'okio/$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$activateNodeJs$1.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$deactivateNode$2.class',
    'kotlin/coroutines/intrinsics/IntrinsicsKt__IntrinsicsKt.class',
    'kotlinx/coroutines/Dispatchers.class',
    'kotlinx/coroutines/CoroutineDispatcher.class',
    'kotlinx/coroutines/CancellableContinuation.class',
    'kotlinx/coroutines/CancellableContinuationImpl.class',
    'kotlin/coroutines/intrinsics/IntrinsicsKt__IntrinsicsJvmKt.class',
    'com/github/tvbox/osc/api/ApiConfig$LoadConfigCallback.class',
    'com/github/tvbox/osc/mobile/data/live/LiveConfigStore.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$activateTraditional$1.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$activateTraditional$ok$1$1.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$activateTraditional$jarReady$1$1.class',
    'com/github/tvbox/osc/mobile/data/ApiConfigViewModel$restorePrevious$1.class',
)
API_CONFIG_VIEW_BATCHES = ('B9a', 'B9b1', 'B9b2', 'B9b3a', 'B9b3b', 'B9b3c', 'B9b3d')
SEARCH_BATCH_METHODS['B9a'] = (
    '<init>()V',
    '<clinit>()V',
    'getActiveUrl()Lkotlinx/coroutines/flow/StateFlow;',
    'getLines()Lkotlinx/coroutines/flow/StateFlow;',
    'getStatus()Lkotlinx/coroutines/flow/StateFlow;',
    'clearStatus()V',
)
# B9b1 keeps the same owner and seam: the persisted refresh, the row reorder and the local
# script line sync, plus the per-api home memory.
SEARCH_BATCH_METHODS['B9b1'] = (
    'refresh()V',
    'move(II)V',
    'ensureCustomSourceLine(Z)V',
    'rememberHome(Ljava/lang/String;)V',
    'restoreHome(Ljava/lang/String;)V',
)
# B9b2 keeps the seam and only wires the shipped CRUD continuations: each rebuilt member
# resolves the view-model scope and launches the released body with the same captures.
# B9b3a keeps the seam for the activation entry points: `activate` only launches, `apply` and
# `save` decide whether to activate, and `remove` rewrites the rows before it resets or activates.
# B9b3b takes the node half of the activation chain: the suspended activation machine that
# returns an (ok, message) pair and the IO-scoped teardown hop.
# B9b3c takes the traditional activation machine: node teardown, host config load and the
# jar load, each awaited through a cancellable continuation the shipped callbacks resume.
# B9b3d restores a previous source: it validates the target, persists it, restores the home
# memory, refreshes, then either primes the node runtime or re-activates the traditional path.
SEARCH_BATCH_METHODS['B9b3d'] = (
    'restorePrevious(Landroid/app/Activity;Ljava/lang/String;Ljava/lang/String;'
    'Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
)
SEARCH_BATCH_METHODS['B9b3c'] = (
    'activateTraditional(Landroid/app/Activity;Lkotlin/coroutines/Continuation;)'
    'Ljava/lang/Object;',
)
SEARCH_BATCH_METHODS['B9b3b'] = (
    'activateNodeJs(Landroid/app/Activity;Ljava/lang/String;'
    'Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
    'deactivateNode(Lkotlin/coroutines/Continuation;)Ljava/lang/Object;',
)
SEARCH_BATCH_METHODS['B9b3a'] = (
    'activate(Landroid/app/Activity;Ljava/lang/String;Lkotlin/jvm/functions/Function0;)V',
    'apply(Lcom/github/tvbox/osc/mobile/data/ApiLine;Landroid/app/Activity;Z'
    'Lkotlin/jvm/functions/Function0;)V',
    'save(Lcom/github/tvbox/osc/mobile/data/ApiLine;Ljava/lang/String;Ljava/lang/String;'
    'Landroid/app/Activity;Lkotlin/jvm/functions/Function0;)V',
    'remove(Lcom/github/tvbox/osc/mobile/data/ApiLine;Landroid/app/Activity;'
    'Lkotlin/jvm/functions/Function0;)V',
)
SEARCH_BATCH_METHODS['B9b2'] = (
    'addCustomHttpSource(Landroid/app/Activity;Ljava/lang/String;Ljava/lang/String;'
    'Ljava/lang/String;ILjava/lang/String;Ljava/lang/String;'
    'Lkotlin/jvm/functions/Function1;)V',
    'updateCustomSource(Landroid/app/Activity;'
    'Lcom/github/tvbox/osc/mobile/data/LocalScriptSourceStore$Record;'
    'Lkotlin/jvm/functions/Function1;)V',
    'deleteCustomSource(Landroid/app/Activity;Ljava/lang/String;'
    'Lkotlin/jvm/functions/Function1;)V',
    'importLocalScripts(Landroid/app/Activity;Ljava/util/List;'
    'Lkotlin/jvm/functions/Function1;)V',
    'syncLocalScriptSources(Landroid/app/Activity;ZZLkotlin/jvm/functions/Function1;)V',
    'removeCustomSources(Landroid/app/Activity;Lkotlin/jvm/functions/Function0;)V',
    'reorderCustomSources(Ljava/util/List;Lkotlin/jvm/functions/Function1;)V',
    'clearNodeCache(Lcom/github/tvbox/osc/mobile/data/ApiLine;Landroid/app/Activity;'
    'Lkotlin/jvm/functions/Function1;Lkotlin/jvm/functions/Function0;)V',
)

# Stubs the phase B UI batches need on top of the build.13 search-view stub set.  They stay
# here so the build.13 pipeline (`patch_ui13`) keeps its frozen stub list.
UI_EXTRA_STUBS = (
    'ui-src/compile-stubs/kotlinx/coroutines/flow/StateFlow.java',
    'ui-src/compile-stubs/kotlinx/coroutines/ExecutorCoroutineDispatcher.java',
    'ui-src/compile-stubs/com/lzy/okgo/OkGo.java',
    'ui-src/compile-stubs/com/github/catvod/crawler/JsLoader.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/TrendingGroup.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModelKt.java',
    'ui-src/compile-stubs/kotlin/collections/MapsKt__MapsJVMKt.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/TrendingItem.java',
    'ui-src/compile-stubs/androidx/lifecycle/LiveData.java',
    'ui-src/compile-stubs/kotlinx/coroutines/CoroutineDispatcher.java',
    'ui-src/compile-stubs/kotlinx/coroutines/Dispatchers.java',
    'ui-src/compile-stubs/kotlinx/coroutines/TimeoutKt.java',
    'ui-src/compile-stubs/kotlinx/coroutines/ExecutorsKt.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$request$2.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$fetchIqiyiSuggestions$2.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$fetchTencentSuggestions$2.java',
    'ui-src/compile-stubs/androidx/lifecycle/MutableLiveData.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/bean/AbsXml.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/bean/Movie.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/bean/Movie$Video.java',
    'ui-src/compile-stubs/b7h/com/github/tvbox/osc/mobile/data/VodItem.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/VodStyle.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/viewmodel/SourceViewModel.java',
    'ui-src/compile-stubs/kotlin/Unit.java',
    'ui-src/compile-stubs/kotlin/ResultKt.java',
    'ui-src/compile-stubs/kotlin/coroutines/intrinsics/IntrinsicsKt__IntrinsicsKt.java',
    'ui-src/compile-stubs/kotlin/collections/CollectionsKt__IterablesKt.java',
    'ui-src/compile-stubs/kotlin/ranges/RangesKt___RangesKt.java',
    'ui-src/compile-stubs/kotlinx/coroutines/CoroutineScopeKt.java',
    'ui-src/compile-stubs/okio/$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$loadTrending$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$onInput$3.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$fetchSuggestions$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$fetchSuggestions$3.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$fetchSourceItems$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$fetchSourceItems$xml$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$quickSearch$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$quickSearch$xml$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/'
    'SearchViewModel$runSource$1.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/'
    'SearchViewModel$beginSearch$$inlined$sortedByDescending$1.java',
    'ui-src/compile-stubs/kotlinx/coroutines/flow/StateFlowKt.java',
    'ui-src/compile-stubs/kotlinx/coroutines/flow/FlowKt.java',
    'ui-src/compile-stubs/kotlin/LazyKt__LazyJVMKt.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/SearchViewModel$Companion.java',
    'ui-src/compile-stubs/com/github/tvbox/osc/mobile/data/'
    '$$ExternalSynthetic$kp$79bba7b3a48b136c1696c9bfbdaa4018.java',
)
UI_EXTRA_STUB_OWNERS = (
    'kotlinx/coroutines/flow/StateFlow.class',
    'kotlinx/coroutines/ExecutorCoroutineDispatcher.class',
    'com/lzy/okgo/OkGo.class',
    'com/github/catvod/crawler/JsLoader.class',
    'com/github/tvbox/osc/mobile/data/TrendingGroup.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModelKt.class',
    'kotlin/collections/MapsKt__MapsJVMKt.class',
    'com/github/tvbox/osc/mobile/data/TrendingItem.class',
    'androidx/lifecycle/LiveData.class',
    'kotlinx/coroutines/CoroutineDispatcher.class',
    'kotlinx/coroutines/Dispatchers.class',
    'kotlinx/coroutines/TimeoutKt.class',
    'kotlinx/coroutines/ExecutorsKt.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$request$2.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$fetchIqiyiSuggestions$2.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$fetchTencentSuggestions$2.class',
    'androidx/lifecycle/MutableLiveData.class',
    'com/github/tvbox/osc/bean/AbsXml.class',
    'com/github/tvbox/osc/bean/Movie.class',
    'com/github/tvbox/osc/bean/Movie$Video.class',
    'com/github/tvbox/osc/mobile/data/VodItem.class',
    'com/github/tvbox/osc/mobile/data/VodStyle.class',
    'com/github/tvbox/osc/viewmodel/SourceViewModel.class',
    'kotlin/Unit.class',
    'kotlin/ResultKt.class',
    'kotlin/coroutines/intrinsics/IntrinsicsKt__IntrinsicsKt.class',
    'kotlin/collections/CollectionsKt__IterablesKt.class',
    'kotlin/ranges/RangesKt___RangesKt.class',
    'kotlinx/coroutines/CoroutineScopeKt.class',
    'okio/$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$loadTrending$1.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$onInput$3.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$fetchSuggestions$1.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$fetchSuggestions$3.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$fetchSourceItems$1.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$fetchSourceItems$xml$1.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$quickSearch$1.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$quickSearch$xml$1.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$runSource$1.class',
    'com/github/tvbox/osc/mobile/data/'
    'SearchViewModel$beginSearch$$inlined$sortedByDescending$1.class',
    'kotlinx/coroutines/flow/StateFlowKt.class',
    'kotlinx/coroutines/flow/FlowKt.class',
    'kotlin/LazyKt__LazyJVMKt.class',
    'com/github/tvbox/osc/mobile/data/SearchViewModel$Companion.class',
    'com/github/tvbox/osc/mobile/data/'
    '$$ExternalSynthetic$kp$79bba7b3a48b136c1696c9bfbdaa4018.class',
)

# A phase B UI batch may need helper types that R8 had emitted as synthetic classes: a Java
# source cannot name `$$ExternalSynthetic$kp$...`, so the batch declares a named inner class
# instead, retires the synthetic one and records the alias.  `UI_ADDED` holds fully
# qualified owner names (class-file form, no extension) and `UI_RETIRED` the same for the
# classes the batch removes from the reference tree.
UI_ADDED = {
    'B7c': (
        'com/github/tvbox/osc/mobile/data/SearchViewModel$AdvanceRunnable',
        'com/github/tvbox/osc/mobile/data/SearchViewModel$TimeoutRunnable',
        'com/github/tvbox/osc/mobile/data/SearchViewModel$TimeoutDispatch',
    ),
    'B7e': (
        'com/github/tvbox/osc/mobile/data/SearchViewModel$KomectBoard',
        'com/github/tvbox/osc/mobile/data/SearchViewModel$DoubanBoard',
        'com/github/tvbox/osc/mobile/data/SearchViewModel$QuarkBoard',
    ),
    'B7f': ('com/github/tvbox/osc/mobile/data/SearchViewModel$JsonErrors',),
    'B7g': (
        'com/github/tvbox/osc/mobile/data/SearchViewModel$SearchWorkerFactory',
        'com/github/tvbox/osc/mobile/data/SearchViewModel$SearchTimerFactory',
    ),
}
UI_RETIRED = {
    'B7c': (
        'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$8d52c23d3fe8407334e8d3738e536788',
        'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$fc82335ca2f766847841fb6db3fc2284',
        'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$a960c1e2432bbfad9b7b9ca5fcfc48de',
    ),
    'B7e': (
        'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$a4e9450cf01adf8b90e05bcd98705f4a',
        'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$1046e7442fd7f950b5ce73883be35f61',
        'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$e0778ea8400a1ce5a010e946c909582a',
    ),
    'B7f': (
        'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$dba9f0db8c1329f7d351a3970779177d',
    ),
    'B7g': (
        'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$90cbe277f5e6d198b9bc690c19d3fd42',
        'com/github/tvbox/osc/mobile/data/$$ExternalSynthetic$kp$6010ddd60d50bf4c3c49b492e15da1c0',
    ),
}


def added_owners(batches):
    """Every owner a set of phase B UI batches introduces, in class-file form."""
    names = set()
    for batch in batches:
        names |= set(UI_ADDED.get(batch, ()))
    return names


def retired_owners(batches):
    names = set()
    for batch in batches:
        names |= set(UI_RETIRED.get(batch, ()))
    return names


def declared_added_owners():
    """Every nested owner some phase B batch declares, in class-file form.

    javac always emits the nested classes the editable source declares, even for a build whose
    batch list does not use them, so the compile step tolerates exactly these extras and stages
    only the ones the requested batch declares.
    """
    names = set()
    for values in UI_ADDED.values():
        names |= set(values)
    return names


def compile_search_view_with_added(ctx, work, added):
    """Compile SearchViewModel together with the batch's declared inner classes.

    `patch_ui13.compile_search_view` dexes the owner alone, which drops any nested class the
    source declares.  A phase B batch needs those nested classes in the DEX so the staged
    method bodies can instantiate them, so this variant keeps them in the seam JAR and
    requires the emitted owner set to match exactly.
    """
    import shutil
    import zipfile
    java = work / 'java-search-view'
    sources, stubs, seam = java / 'classes', java / 'stub-classes', java / 'seam'
    for path in (sources, stubs, seam):
        path.mkdir(parents=True, exist_ok=False)
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    android, kotlin = ctx.tools['android'], str(ctx.libraries['kotlin'])
    ctx.run([*common, '-bootclasspath', android, '-classpath', kotlin, '-d', sources,
             ROOT / prior.SEARCH_VIEW_JAVA,
             *[ROOT / name for name in (*prior.SEARCH_VIEW_STUBS, *UI_EXTRA_STUBS)]],
            'ui20-javac-search-view')
    emitted = sorted(path.relative_to(sources).as_posix() for path in sources.rglob('*.class'))
    wanted = {prior.SEARCH_VIEW + '.class'} | {name + '.class' for name in added}
    expected = sorted(set(prior.SEARCH_VIEW_STUB_OWNERS) | set(UI_EXTRA_STUB_OWNERS) | wanted)
    extra = set(emitted) - set(expected)
    require(not (extra - {name + '.class' for name in declared_added_owners()}),
            'SearchViewModel javac emitted an undeclared owner: ' + repr(sorted(extra)))
    require(set(expected) <= set(emitted),
            'SearchViewModel javac owner set is incomplete: '
            + repr(sorted(set(expected) - set(emitted))))
    staged = {}
    for name in sorted(wanted):
        target = seam / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(sources / name, target)
        staged[name] = target
    stub_jar, seam_jar = java / 'search-view-stubs.jar', java / 'search-view-seam.jar'

    def pack(folder, items, path):
        with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for item in sorted(items):
                rel = item.relative_to(folder).as_posix()
                info = zipfile.ZipInfo(rel, (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, item.read_bytes())
        return path

    pack(sources, [path for path in sources.rglob('*.class')
                   if path.relative_to(sources).as_posix() not in wanted], stub_jar)
    pack(seam, list(staged.values()), seam_jar)
    dex_dir = java / 'search-view-dex'
    dex_dir.mkdir()
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android, '--classpath', str(stub_jar),
             '--classpath', kotlin, '--output', dex_dir, seam_jar], 'ui20-d8-search-view')
    require({p.name for p in dex_dir.iterdir()} == {'classes.dex'},
            'SearchViewModel D8 emitted unexpected files')
    tree = java / 'search-view-smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree,
             dex_dir / 'classes.dex'], 'ui20-disassemble-search-view')
    compiled = prior.read_tree(tree)
    require(set(compiled) == {prior.SEARCH_VIEW_OWNER} | {name + '.smali' for name in added},
            'SearchViewModel compiled owner set differs: ' + repr(sorted(compiled)))
    return compiled, {'owner': prior.SEARCH_VIEW_OWNER,
                      'javaSource': prior.SEARCH_VIEW_JAVA,
                      'addedOwners': sorted(added),
                      'compileOnlyStubs': list(prior.SEARCH_VIEW_STUBS) + list(UI_EXTRA_STUBS)}


def _pack(folder, items, path):
    """Zip class files with a fixed timestamp so the archive bytes are stable."""
    import zipfile
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for item in sorted(items):
            rel = pathlib.Path(item).relative_to(folder).as_posix()
            info = zipfile.ZipInfo(rel, (1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, pathlib.Path(item).read_bytes())
    return path


def compile_api_config_view(ctx, work):
    """Compile the source-configuration view model from editable Java.

    The owner is the second phase B source owner, so this mirrors the SearchViewModel seam for a
    single owner that declares no nested classes of its own.
    """
    import shutil
    java = work / 'java-api-config-view'
    sources, stubs, seam = java / 'classes', java / 'stub-classes', java / 'seam'
    for path in (sources, stubs, seam):
        path.mkdir(parents=True, exist_ok=False)
    common = [ctx.tools['javac'], '-source', '8', '-target', '8', '-g:none', '-encoding', 'UTF-8']
    android, kotlin = ctx.tools['android'], str(ctx.libraries['kotlin'])
    ctx.run([*common, '-bootclasspath', android, '-classpath', kotlin, '-d', sources,
             ROOT / API_CONFIG_VIEW_JAVA,
             *[ROOT / name for name in API_CONFIG_VIEW_STUBS]],
            'ui20-javac-api-config-view')
    emitted = sorted(path.relative_to(sources).as_posix() for path in sources.rglob('*.class'))
    expected = sorted(set(API_CONFIG_VIEW_STUB_OWNERS) | {API_CONFIG_VIEW + '.class'})
    require(set(emitted) == set(expected),
            'ApiConfigViewModel javac owner set differs: ' + repr(sorted(set(emitted) ^ set(expected))))
    owner_class = API_CONFIG_VIEW + '.class'
    target = seam / owner_class
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(sources / owner_class, target)
    stub_jar, seam_jar = java / 'api-config-view-stubs.jar', java / 'api-config-view-seam.jar'
    _pack(sources, [path for path in sources.rglob('*.class')
                    if path.relative_to(sources).as_posix() != owner_class], stub_jar)
    _pack(seam, [target], seam_jar)
    dex_dir = java / 'dex'
    dex_dir.mkdir()
    ctx.run([ctx.tools['d8'], '--min-api', '26', '--lib', android, '--classpath', str(stub_jar),
             '--classpath', kotlin, '--output', dex_dir, seam_jar], 'ui20-d8-api-config-view')
    require({path.name for path in dex_dir.iterdir()} == {'classes.dex'},
            'ApiConfigViewModel D8 emitted unexpected files')
    tree = java / 'smali'
    ctx.run([ctx.tools['baksmali'], 'disassemble', '-a', '26', '-j', '2', '-o', tree,
             dex_dir / 'classes.dex'], 'ui20-disassemble-api-config-view')
    compiled = prior.read_tree(tree)
    require(set(compiled) == {API_CONFIG_VIEW_OWNER},
            'ApiConfigViewModel compiled owner set differs: ' + repr(sorted(compiled)))
    return compiled, {'owner': API_CONFIG_VIEW_OWNER, 'javaSource': API_CONFIG_VIEW_JAVA,
                      'compileOnlyStubs': list(API_CONFIG_VIEW_STUBS)}


def stage_api_config_view(merged, compiled, targets):
    """Splice only the requested ApiConfigViewModel methods from compiled Java."""
    require(API_CONFIG_VIEW_OWNER in merged, 'ApiConfigViewModel owner missing before staging')
    require(set(compiled) == {API_CONFIG_VIEW_OWNER},
            'Compiled ApiConfigViewModel owner set differs: ' + repr(sorted(compiled)))
    original, source = merged[API_CONFIG_VIEW_OWNER], compiled[API_CONFIG_VIEW_OWNER]
    old, new = methods(original), methods(source)
    rows = []
    for identity in targets:
        require(identity in old, 'ApiConfigViewModel target method missing: ' + identity)
        require(identity in new, 'Compiled ApiConfigViewModel method missing: ' + identity)
        require(old[identity].group().splitlines()[0] == new[identity].group().splitlines()[0],
                'ApiConfigViewModel method declaration differs: ' + identity)
        rows.append({'class': API_CONFIG_VIEW_OWNER, 'method': identity,
                     'resolution': 'editable-java-method-rebuild',
                     'originalCanonicalSha256': text_sha(prior.canonical_method(old[identity].group())),
                     'compiledMethodSha256': text_sha(new[identity].group()),
                     'mergedCanonicalSha256': text_sha(prior.canonical_method(new[identity].group()))})
    staged_owner = METHOD.sub(
        lambda match: new[match.group().splitlines()[0].split()[-1]].group()
        if match.group().splitlines()[0].split()[-1] in targets else match.group(), original)
    require(METHOD.sub('', staged_owner) == METHOD.sub('', original),
            'ApiConfigViewModel splice changed the class shell or metadata')
    require(all(methods(staged_owner)[name].group() == body.group() for name, body in old.items()
                if name not in targets), 'ApiConfigViewModel splice changed a non-target method')
    staged = dict(merged, **{API_CONFIG_VIEW_OWNER: staged_owner})
    require(all(text == staged[name] for name, text in merged.items()
                if name != API_CONFIG_VIEW_OWNER),
            'ApiConfigViewModel staging changed a non-target owner')
    return staged, {'partialSourceOwner': True, 'migratedMethods': sorted(targets),
                    'methodMigrations': rows,
                    'preservedMethodCount': len(old) - len(targets),
                    'classShellAndMetadataPreserved': True, 'nonTargetOwnerPreserved': True}


def source_snapshot():
    files = [ROOT / 'tools/patch_ui13.py', ROOT / 'tools/s1_ui20.py']
    for name in (*prior.LINE_STORE_JAVA, prior.HAWK_STUB, prior.SOURCE_VISIBILITY_JAVA,
                 prior.SOURCE_VISIBILITY_STUB, prior.SEARCH_VIEW_JAVA, *prior.SEARCH_VIEW_STUBS,
                 prior.UI_STATE_JAVA, *prior.UI_STATE_STUBS, *UI_EXTRA_STUBS,
                 API_CONFIG_VIEW_JAVA, *API_CONFIG_VIEW_STUBS):
        files.append(ROOT / name)
    return {p.relative_to(ROOT).as_posix(): digest(p.read_bytes()) for p in files}


def stage_search_view_subset(merged, compiled, targets, added=(), retired=()):
    """Splice only the requested SearchViewModel methods from compiled Java.

    A phase B batch may also declare named inner classes (replacing R8 synthetic lambdas) and
    retire the synthetic classes it supersedes: `added` and `retired` carry fully qualified
    owner names and both are checked against the compiled/reference sets before anything is
    staged, so an undeclared class change still fails closed.
    """
    added = set(added)
    retired = set(retired)
    require(prior.SEARCH_VIEW_OWNER in merged, 'SearchViewModel owner missing before staging')
    require(not (added & retired), 'UI batch both adds and retires a class')
    require(set(compiled) == {prior.SEARCH_VIEW_OWNER} | {name + '.smali' for name in added},
            'Compiled SearchViewModel owner set differs: '
            + repr(sorted(set(compiled) ^ ({prior.SEARCH_VIEW_OWNER}
                                           | {name + '.smali' for name in added}))))
    present = {name[:-6] for name in merged if name.endswith('.smali')}
    require(not (added & present), 'UI batch added class shadows a shipped class')
    missing_retired = sorted(retired - present)
    require(not missing_retired, 'UI batch retired class absent from the tree: '
            + repr(missing_retired))
    original, source = merged[prior.SEARCH_VIEW_OWNER], compiled[prior.SEARCH_VIEW_OWNER]
    old, new = methods(original), methods(source)
    rows = []
    for identity in targets:
        require(identity in old, 'SearchViewModel target method missing: ' + identity)
        require(identity in new, 'Compiled SearchViewModel method missing: ' + identity)
        require(old[identity].group().splitlines()[0] == new[identity].group().splitlines()[0],
                'SearchViewModel method declaration differs: ' + identity)
        rows.append({'class': prior.SEARCH_VIEW_OWNER, 'method': identity,
                     'resolution': prior.SEARCH_VIEW_RESOLUTION,
                     'originalCanonicalSha256': text_sha(prior.canonical_method(old[identity].group())),
                     'compiledMethodSha256': text_sha(new[identity].group()),
                     'mergedCanonicalSha256': text_sha(prior.canonical_method(new[identity].group()))})
    staged_owner = METHOD.sub(
        lambda match: new[match.group().splitlines()[0].split()[-1]].group()
        if match.group().splitlines()[0].split()[-1] in targets else match.group(), original)
    require(METHOD.sub('', staged_owner) == METHOD.sub('', original),
            'SearchViewModel splice changed the class shell or metadata')
    require(all(methods(staged_owner)[name].group() == body.group() for name, body in old.items()
                if name not in targets), 'SearchViewModel splice changed a non-target method')
    staged = dict(merged, **{prior.SEARCH_VIEW_OWNER: staged_owner})
    for name in sorted(added):
        staged[name + '.smali'] = compiled[name + '.smali']
    for name in sorted(retired):
        staged.pop(name + '.smali')
    untouched = (set(merged) - {name + '.smali' for name in retired}
                 - {prior.SEARCH_VIEW_OWNER})
    require(all(text == staged[name] for name, text in merged.items() if name in untouched),
            'SearchViewModel staging changed a non-target owner')
    require(set(staged) == (set(merged) - {name + '.smali' for name in retired})
            | {name + '.smali' for name in added},
            'SearchViewModel staging added or dropped an unlisted class')
    return staged, {'partialSourceOwner': True, 'migratedMethods': sorted(targets),
                    'methodMigrations': rows,
                    'preservedMethodCount': len(old) - len(targets),
                    'addedClasses': sorted(added), 'retiredClasses': sorted(retired),
                    'classShellAndMetadataPreserved': True, 'nonTargetOwnerPreserved': True}


def _delta(before, after):
    """Return {owner: sorted changed method names} plus added/removed owners."""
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
    """Stage the requested UI batches (in build.13 order) and return (tree, report)."""
    work = Path(work)
    require(tuple(batches), 'At least one S1 UI batch is required')
    unknown = set(batches) - set(UI_BATCH_SEQUENCE)
    require(not unknown, 'Unknown S1 UI batch: ' + repr(sorted(unknown)))
    require(list(batches) == [name for name in UI_BATCH_SEQUENCE if name in batches],
            'S1 UI batches must follow the build.13 order: ' + ', '.join(UI_BATCH_SEQUENCE))
    snapshot = source_snapshot()
    state, report = dict(tree), {'batches': list(batches), 'stages': {},
                                 'sourceSha256': snapshot, 's1SourcesUsed': True}
    search_compiled = None

    def compiled_search():
        nonlocal search_compiled
        if search_compiled is None:
            search_compiled, info = compile_search_view_with_added(
                ctx, work / 's1-search-view', ())
            report['searchViewCompile'] = info
        return search_compiled

    for batch in batches:
        before = dict(state)
        bwork = work / ('s1-' + batch.lower())
        bwork.mkdir(parents=True, exist_ok=True)
        if batch == 'S1-3':
            compiled, info = prior.compile_line_store(ctx, bwork)
            staged = dict(state)
            rows = prior.stage_line_store(staged, compiled)
            state, detail = staged, {'compile': info, 'methodMigrations': rows}
        elif batch == 'S1-4a':
            compiled, info = prior.compile_source_visibility(ctx, bwork)
            staged = dict(state)
            rows = prior.stage_source_visibility(staged, compiled)
            state, detail = staged, {'compile': info, 'methodMigrations': rows}
        elif batch == 'S1-9':
            compiled, facts, info = prior.compile_search_ui_state(ctx, bwork)
            staged, result = prior.stage_search_ui_state(state, compiled)
            state = staged
            detail = {'compile': dict(info, dexFacts=facts), **result}
        elif batch in API_CONFIG_VIEW_BATCHES:
            compiled, info = compile_api_config_view(ctx, bwork)
            staged, result = stage_api_config_view(state, compiled, SEARCH_BATCH_METHODS[batch])
            state = staged
            detail = dict(result, compile=info)
        elif batch in PHASE_B_UI_BATCHES or batch in UI_ADDED or batch in UI_RETIRED:
            added = UI_ADDED.get(batch, ())
            retired = UI_RETIRED.get(batch, ())
            compiled, info = compile_search_view_with_added(ctx, bwork, added)
            staged, result = stage_search_view_subset(state, compiled,
                                                      SEARCH_BATCH_METHODS[batch],
                                                      added, retired)
            state = staged
            detail = dict(result, compile=info)
        else:
            compiled = compiled_search()
            staged, result = stage_search_view_subset(state, compiled, SEARCH_BATCH_METHODS[batch])
            state = staged
            detail = result
        delta = _delta(before, state)
        report['stages'][batch] = {'status': 'PASS', 'stage': detail, 'delta': delta,
                                   'sourceSha256': snapshot}
        report.setdefault('methodMigrations', []).extend(detail['methodMigrations'])
    report['treeSha256'] = {name: text_sha(text) for name, text in sorted(state.items())}
    return state, report
