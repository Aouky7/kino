#!/usr/bin/env python3
"""Replay complete actual core collection bytecode against a fixed synthetic SQLite DAO.

Business bytecode and SQLite SQL-contract probes are separate evidence scopes.
No target Java, Android app, private database or signing material is consumed.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sqlite3
import sys
import zipfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import core_collect_adapters as adapters
import core_collect_sqlite as sql
import compatibility_check as compat

REFERENCE_SHA = '2241016d0f1f30e6273110ce8f2abb54c1dc541cdef4a79c1961048b8bc8bced'
# The frozen S1-1 artifact (bfcceff1…) was destroyed by the 2026-12-13 out/ cleanup along with its
# build tree; tools/baselines/core-history-s1.dex rebuilds the same canonical rows (511 owners, 511/511
# proven against tools/baselines/history-s1-canonical.json inside patch_core13's history stage before
# this gate runs). See reports/source-s1-8-20261213/frozen-baseline-restore.json.
HISTORY_REFERENCE_SHA_ORIGINAL = 'bfcceff1e375e4bb59495a303718ba5df75ef09613ab1a3fa34af5d70fff3e4b'
HISTORY_REFERENCE_SHA = '6f871f27f1440c89310fd8789a72ada5c55960d527caaf69944058881f8a2524'
P = 'com/github/tvbox/osc/cache/'
HISTORY_MODEL, HISTORY_STORE = (P + name for name in ('VodRecord', 'VodHistoryStore'))
HISTORY_WRAPPERS = {
    'getVodInfo(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)Lcom/github/tvbox/osc/bean/VodInfo;': 3,
    'saveHistory(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V': 4,
    'removeSameNameVodRecords(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V': 4,
}
FACADE, MODEL, STORE = (P + n for n in ('RoomDataManger', 'VodCollect', 'VodCollectStore'))
SOURCE_BEAN = 'com/github/tvbox/osc/bean/SourceBean'
VODINFO = 'com/github/tvbox/osc/bean/VodInfo'
VODINFO_METHODS = {
    'extractNumber(Ljava/lang/String;)I',
    'isReverse(Ljava/util/List;)Z',
    'reverse()V',
    'setVideo(Lcom/github/tvbox/osc/bean/Movie$Video;)V',
}
SEARCH_VIEW_MODEL = 'com/github/tvbox/osc/viewmodel/SourceViewModel'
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
# S1-14: hasPlayableDetail is spliced into the same SourceViewModel owner after
# the search/S1-6 stages, so frozen-baseline deltas see it beside the search
# methods. It is not part of the search contract itself.
PLAYABLEDETAIL_METHODS = {'hasPlayableDetail(Lcom/github/tvbox/osc/bean/AbsXml;)Z'}
SEARCH_VIEW_MODEL_METHODS = SEARCH_METHODS | PLAYABLEDETAIL_METHODS
SEARCH_CALLBACKS = {
    SEARCH_VIEW_MODEL + '$17': {
        'convertResponse(Lokhttp3/Response;)Ljava/lang/String;',
        'onError(Lcom/lzy/okgo/model/Response;)V',
        'onSuccess(Lcom/lzy/okgo/model/Response;)V',
    },
    SEARCH_VIEW_MODEL + '$18': {'run()V'},
    SEARCH_VIEW_MODEL + '$18$1': {
        'convertResponse(Lokhttp3/Response;)Ljava/lang/String;',
        'onError(Lcom/lzy/okgo/model/Response;)V',
        'onSuccess(Lcom/lzy/okgo/model/Response;)V',
    },
}
# S1-10: the application database lifecycle facade and its two nested owners.
APP_DATA = 'com/github/tvbox/osc/data/AppDataManager'
APPDATA_MIGRATED = {
    APP_DATA: {
        'init()V',
        'get()Lcom/github/tvbox/osc/data/AppDataBase;',
        'dbPath()Ljava/lang/String;',
        'backup(Ljava/io/File;)Z',
        'restore(Ljava/io/File;)Z',
    },
    APP_DATA + '$1': {'migrate(Landroidx/sqlite/db/SupportSQLiteDatabase;)V'},
    APP_DATA + '$2': {
        'onCreate(Landroidx/sqlite/db/SupportSQLiteDatabase;)V',
        'onOpen(Landroidx/sqlite/db/SupportSQLiteDatabase;)V',
    },
}
# S1-11: the history/API-line helper; all declared members, including <clinit>,
# compile from source while the class shell, field and metadata stay frozen.
HISTORYHELPER = 'com/github/tvbox/osc/util/HistoryHelper'
HISTORYHELPER_MIGRATED = {
    HISTORYHELPER: {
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
    },
}
# S1-12: the collection/history facade itself. Every declared member except the two
# R8 synthetic bridges compiles from source and is spliced into the frozen class
# shell; the bridges stay bit-frozen and are checked here as the only unchanged
# facade methods.
ROOMDATA_MIGRATED = {
    FACADE: {
        '<clinit>()V',
        'currentHistoryApi()Ljava/lang/String;',
        'deleteVodCollect(I)V',
        'deleteVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
        'deleteVodCollectAll()V',
        'getVodInfo(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)'
        'Lcom/github/tvbox/osc/bean/VodInfo;',
        'getVodInfoGson()Lcom/google/gson/Gson;',
        'getVodRecordName(Lcom/github/tvbox/osc/bean/VodInfo;)Ljava/lang/String;',
        'insertVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
        'insertVodRecord(Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
        'removeSameNameVodRecords(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;'
        'Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
        'saveHistory(Lcom/github/tvbox/osc/cache/VodRecordDao;Ljava/lang/String;'
        'Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
        'setVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;Z)V',
    },
}
ROOMDATA_FROZEN = {
    '$r8$lambda$kdFnrFZuvtm9gAt8hE5269Fujk0(ZLjava/lang/String;'
    'Lcom/github/tvbox/osc/bean/VodInfo;)V',
    '$r8$lambda$oGIzWxFQVFGXnchyW_rIXWwakDA(Lcom/github/tvbox/osc/data/AppDataBase;'
    'Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
}
RUNNABLES = tuple(P + '$$ExternalSynthetic$kp$' + n for n in (
    '113ec91f8c0326b50903821e102e6c9f', 'c63fa0ff873f0af69e07720813413a61'))
COMMON = (FACADE, MODEL, P + 'VodCollectDao', *(FACADE + '$' + str(i) for i in range(1, 5)), *RUNNABLES)
WRAPPERS = {'insertVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
            'deleteVodCollect(I)V', 'deleteVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
            'deleteVodCollectAll()V'}
NOW = '@invocation-clock'
require, sha = compat.require, compat.sha


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def blocks(text):
    rows = compat.METHODS.findall(text)
    return {row.splitlines()[0].rsplit(' ', 1)[-1]: row for row in rows}


def declaration(text):
    return compat.METHODS.sub(lambda m: m.group(0).splitlines()[0] + '\n.end method', text)


def no_debug(text):
    return '\n'.join(line for line in text.splitlines()
                     if not re.match(r'^\s*\.(?:line|source|local|end local|restart local|prologue|epilogue)\b', line))


def sourcebean_abi(text):
    shell = compat.METHODS.sub(lambda match: match.group().splitlines()[0], text)
    declarations = [line.strip() for line in shell.splitlines()
                    if re.match(r'^\s*\.(?:class|super|implements|field)\b', line)]
    methods = [match.group().splitlines()[0] for match in compat.METHODS.finditer(text)]
    require(len(declarations) == 24 and len(re.findall(r'^\.class\b', text, re.M)) == 1
            and len(re.findall(r'^\.super\b', text, re.M)) == 1
            and not re.search(r'^\.implements\b', text, re.M)
            and len(re.findall(r'^\.field\b', text, re.M)) == 22
            and len(methods) == 42 and not re.search(r'^\s*\.annotation\b', text, re.M),
            'SourceBean field/method declaration count or metadata differs')
    return '\n'.join([*declarations, *methods])


def read_tree(tree):
    return {p.relative_to(tree).with_suffix('').as_posix(): p.read_text() for p in tree.rglob('*.smali')}


def static_gate(before, after, calibration=False):
    expected = set(before) | (set() if calibration else {STORE})
    require(set(after) == expected, 'Candidate class set differs from frozen one-owner addition')
    changed = []
    vodinfo_changed = []
    for owner, text in before.items():
        other = after[owner]
        if owner == SOURCE_BEAN:
            require(sourcebean_abi(text) == sourcebean_abi(other), 'SourceBean ABI/metadata drift')
        elif owner == VODINFO:
            vodinfo_changed = search_owner_delta(text, other, VODINFO_METHODS, 'VodInfo')
        elif owner == MODEL:
            old_abi = sorted(line.strip() for line in no_debug(declaration(text)).splitlines()
                             if line.strip() and not line.lstrip().startswith('#'))
            new_abi = sorted(line.strip() for line in no_debug(declaration(other)).splitlines()
                             if line.strip() and not line.lstrip().startswith('#'))
            require(old_abi == new_abi, 'VodCollect ABI/metadata drift')
        elif owner == FACADE:
            require(declaration(text) == declaration(other), 'RoomDataManger declaration/metadata drift')
            old, new = blocks(text), blocks(other)
            for signature, method in old.items():
                if signature not in WRAPPERS:
                    require(method == new[signature], 'Non-wrapper method changed: ' + signature)
        else:
            require(text == other, 'Non-target class changed: ' + owner)
        if text != other:
            changed.append(owner)
    if not calibration:
        helper = after[STORE]
        require(re.search(r'^\.class public final L' + re.escape(STORE) + ';$', helper, re.M), 'Store class flags drift')
        require(not re.search(r'^\.field\b', helper, re.M), 'Store must have no fields')
        helper_blocks = blocks(helper)
        require(set(helper_blocks) == WRAPPERS | {'<init>()V'}, 'Store member set differs')
        require(helper_blocks['<init>()V'].splitlines()[0] == '.method private constructor <init>()V', 'Store constructor must be private')
        require(not any(o.startswith(STORE + '$') for o in after), 'Store nested owner found')
        for signature in WRAPPERS:
            require(helper_blocks[signature].splitlines()[0] == '.method public static ' + signature,
                    'Store method must be public static: ' + signature)
            body = blocks(after[FACADE])[signature]
            code = [re.sub(r'\s+', '', line) for line in no_debug(body).splitlines()[1:-1]
                    if line.strip() and not line.lstrip().startswith(('#', '.registers', '.locals'))]
            count = 0 if signature.startswith('deleteVodCollectAll') else 1 if signature.startswith('deleteVodCollect(I)') else 2
            registers = ','.join('p' + str(i) for i in range(count))
            expected_code = ['invoke-static{' + registers + '},L' + STORE + ';->' + signature, 'return-void']
            require(code == expected_code, 'Wrapper skeleton drift: ' + signature)
    return dict(status='PASS', comparedClassCount=len(before), changedExistingOwners=changed,
                nonWrapperMethodsPreserved=11, candidateAddedOwners=sorted(set(after) - set(before)),
                vodInfoOwner=VODINFO, vodInfoOwnerChanged=VODINFO in changed,
                vodInfoChangedMethods=vodinfo_changed,
                vodInfoChangedMethodsWithinContract=set(vodinfo_changed) <= VODINFO_METHODS)


def checked_blocks(text):
    matches = compat.METHODS.findall(text)
    result = {body.splitlines()[0].rsplit(' ', 1)[-1]: body for body in matches}
    require(len(result) == len(matches) == len(re.findall(r'^\.method\b', text, re.M))
            == len(re.findall(r'^\.end method\b', text, re.M)), 'Duplicate or incomplete history method')
    return result


def history_declarations(text):
    def metadata(match):
        body = match.group()
        annotations = re.findall(r'^\s*\.annotation\b.*?^\s*\.end annotation[^\n]*', body, re.M | re.S)
        parameters = re.findall(r'^\s*\.(?:param|end param)\b[^\n]*', body, re.M)
        return '\n'.join([body.splitlines()[0], *parameters, *annotations, '.end method'])
    return compat.METHODS.sub(metadata, text)


def search_owner_delta(reference, candidate, allowed=SEARCH_VIEW_MODEL_METHODS, label='Search'):
    """Require a search owner's delta to stay inside its migrated method contract."""
    require(declaration(reference) == declaration(candidate),
            label + ' owner shell/field/declaration drift')
    old, new = checked_blocks(reference), checked_blocks(candidate)
    require(old.keys() == new.keys(), label + ' owner declared method set differs')
    require(set(allowed) <= set(old), label + ' migrated method missing from reference')
    for signature, method in old.items():
        if signature in allowed:
            continue
        require(method == new[signature], 'Non-' + label.lower() + ' method changed: ' + signature)
    delta = sorted(name for name in old if old[name] != new[name])
    require(set(delta) <= set(allowed), label + ' owner changed an unexpected method: ' + repr(delta))
    return delta


def history_static_projection(collection_reference, history_reference, candidate, history_sha=HISTORY_REFERENCE_SHA):
    """Validate the complete history delta, then project a separate static-only tree."""
    require(len(history_reference) == 511 and {FACADE, HISTORY_MODEL, STORE} <= history_reference.keys()
            and HISTORY_STORE not in history_reference, 'Frozen history reference owner set differs')
    static_gate(collection_reference, history_reference)
    require(set(candidate) == set(history_reference) | {HISTORY_STORE},
            'History candidate owner set differs from the single Store addition')
    changed, search_delta, callback_delta, appdata_delta, historyhelper_delta = [], [], {}, {}, {}
    roomdata_delta, vodinfo_delta = {}, []
    for owner, text in history_reference.items():
        other = candidate[owner]
        if owner == HISTORY_MODEL:
            old, new = checked_blocks(text), checked_blocks(other)
            require(old.keys() == new.keys() == {'<init>()V', 'getId()I', 'setId(I)V'}
                    and history_declarations(text) == history_declarations(other),
                    'VodRecord ABI/metadata drift')
        elif owner == FACADE:
            old, new = checked_blocks(text), checked_blocks(other)
            require(len(old) == len(new) == 15 and old.keys() == new.keys()
                    and set(HISTORY_WRAPPERS) <= old.keys()
                    and history_declarations(text) == history_declarations(other),
                    'History facade declaration/metadata drift')
            frozen_present = set(ROOMDATA_FROZEN) <= set(old)
            if frozen_present:
                require(set(old) == set(HISTORY_WRAPPERS) | ROOMDATA_MIGRATED[FACADE] | ROOMDATA_FROZEN,
                        'History facade declared method set differs from the reviewed contract')
                roomdata_delta[owner] = sorted(
                    signature for signature, method in old.items()
                    if signature in ROOMDATA_MIGRATED[FACADE]
                    and no_debug(method) != no_debug(new[signature]))
                require(set(roomdata_delta[owner]) <= ROOMDATA_MIGRATED[FACADE],
                        'RoomDataManger changed outside its migrated method contract')
                require(all(old[signature] == new[signature] for signature in ROOMDATA_FROZEN),
                        'RoomDataManger frozen synthetic lambda bridge changed')
            for signature, method in old.items():
                if signature in ROOMDATA_FROZEN:
                    require(method == new[signature], 'Non-history facade method changed: ' + signature)
                    continue
                if signature not in HISTORY_WRAPPERS:
                    continue
                require(method.splitlines()[0] == '.method public static ' + signature,
                        'History wrapper access differs: ' + signature)
                code = [re.sub(r'\s+', '', line) for line in no_debug(new[signature]).splitlines()[1:-1]
                        if line.strip() and not line.lstrip().startswith(('#', '.registers', '.locals'))]
                register_declarations = re.findall(r'^\s*\.(registers|locals)\s+(0x[0-9a-fA-F]+|[0-9]+)\s*$', new[signature], re.M)
                require(len(register_declarations) == 1, 'History wrapper register declaration differs: ' + signature)
                kind, count = register_declarations[0]
                total = int(count, 0) + (HISTORY_WRAPPERS[signature] if kind == 'locals' else 0)
                require(total >= HISTORY_WRAPPERS[signature], 'History wrapper parameter registers are missing: ' + signature)
                registers = ','.join('p' + str(index) for index in range(HISTORY_WRAPPERS[signature]))
                invoke = 'invoke-static{' + registers + '},L' + HISTORY_STORE + ';->' + signature
                if signature.endswith(')V'):
                    require(code == [invoke, 'return-void'], 'History void wrapper skeleton drift: ' + signature)
                else:
                    result = re.fullmatch(r'move-result-object([vp]\d+)', code[1]) if len(code) == 3 else None
                    require(result and code[0] == invoke and code[2] == 'return-object' + result.group(1)
                            and int(result.group(1)[1:]) < (HISTORY_WRAPPERS[signature] if result.group(1)[0] == 'p' else total),
                            'History object wrapper skeleton drift: ' + signature)
        elif owner == SOURCE_BEAN:
            require(sourcebean_abi(text) == sourcebean_abi(other),
                    'SourceBean ABI/metadata drift')
        elif owner == VODINFO:
            vodinfo_delta = search_owner_delta(text, other, VODINFO_METHODS, 'VodInfo')
        elif owner == SEARCH_VIEW_MODEL:
            search_delta = search_owner_delta(text, other)
        elif owner in SEARCH_CALLBACKS:
            callback_delta[owner] = search_owner_delta(text, other, SEARCH_CALLBACKS[owner])
        elif owner in APPDATA_MIGRATED:
            appdata_delta[owner] = search_owner_delta(text, other, APPDATA_MIGRATED[owner])
        elif owner in HISTORYHELPER_MIGRATED:
            historyhelper_delta[owner] = search_owner_delta(text, other, HISTORYHELPER_MIGRATED[owner])
        else:
            require(text == other, 'History non-target class changed: ' + owner)
        if text != other:
            changed.append(owner)
    helper = candidate[HISTORY_STORE]
    require(re.findall(r'^\.class[^\n]*', helper, re.M) == ['.class public final L' + HISTORY_STORE + ';']
            and re.findall(r'^\.super[^\n]*', helper, re.M) == ['.super Ljava/lang/Object;']
            and not re.search(r'^\s*\.(?:field|annotation|implements)\b', helper, re.M),
            'History Store shell/field/annotation drift')
    helper_blocks = checked_blocks(helper)
    require(helper_blocks.keys() == set(HISTORY_WRAPPERS) | {'<init>()V'}
            and helper_blocks['<init>()V'].splitlines()[0] == '.method private constructor <init>()V',
            'History Store constructor/member set differs')
    for signature in HISTORY_WRAPPERS:
        require(helper_blocks[signature].splitlines()[0] == '.method public static ' + signature,
                'History Store method must be public static: ' + signature)
    projected = dict(candidate)
    projected.pop(HISTORY_STORE)
    projected[HISTORY_MODEL] = history_reference[HISTORY_MODEL]
    if SEARCH_VIEW_MODEL in history_reference:
        projected[SEARCH_VIEW_MODEL] = history_reference[SEARCH_VIEW_MODEL]
    for owner in SEARCH_CALLBACKS:
        if owner in history_reference:
            projected[owner] = history_reference[owner]
    for owner in APPDATA_MIGRATED:
        if owner in history_reference:
            projected[owner] = history_reference[owner]
    for owner in HISTORYHELPER_MIGRATED:
        if owner in history_reference:
            projected[owner] = history_reference[owner]
    if VODINFO in history_reference:
        projected[VODINFO] = history_reference[VODINFO]
    original = checked_blocks(history_reference[FACADE])
    restored = set(HISTORY_WRAPPERS) | (ROOMDATA_MIGRATED[FACADE] if frozen_present else set())
    projected[FACADE] = compat.METHODS.sub(
        lambda match: original[match.group().splitlines()[0].rsplit(' ', 1)[-1]]
        if match.group().splitlines()[0].rsplit(' ', 1)[-1] in restored else match.group(), candidate[FACADE])
    comparable = {owner: text for owner, text in projected.items() if owner != SOURCE_BEAN}
    reference_comparable = {owner: text for owner, text in history_reference.items() if owner != SOURCE_BEAN}
    require(comparable == reference_comparable, 'History static projection differs outside reviewed targets')
    return projected, dict(status='PASS', referenceDexSha256=history_sha,
                           comparedExistingClassCount=511, nonTargetOwnerCount=509, finalClassCount=512,
                           changedExistingOwners=[owner for owner in changed if owner != SOURCE_BEAN],
                           sourceBeanOwnerChanged=SOURCE_BEAN in changed, sourceBeanAbiPreserved=True,
                           sourceBeanOwner=SOURCE_BEAN, candidateAddedOwners=[HISTORY_STORE],
                           vodInfoOwner=VODINFO, vodInfoOwnerChanged=VODINFO in changed,
                           vodInfoChangedMethods=vodinfo_delta,
                           vodInfoChangedMethodsWithinContract=set(vodinfo_delta) <= VODINFO_METHODS,
                           searchOwner=SEARCH_VIEW_MODEL, searchOwnerChanged=SEARCH_VIEW_MODEL in changed,
                           searchMigratedMethods=sorted(SEARCH_METHODS),
                           searchChangedMethods=search_delta,
                           searchChangedMethodsWithinContract=set(search_delta) <= SEARCH_VIEW_MODEL_METHODS,
                           playableDetailChangedMethods=sorted(set(search_delta) & PLAYABLEDETAIL_METHODS),
                           searchCallbackOwners=sorted(SEARCH_CALLBACKS),
                           searchCallbackChangedOwners=sorted(callback_delta),
                           searchCallbackChangedMethods=callback_delta,
                           searchCallbackWithinContract=all(
                               set(delta) <= SEARCH_CALLBACKS[owner] for owner, delta in callback_delta.items()),
                           searchShellDeclarationsAndFieldsPreserved=True,
                           appDataOwners=sorted(APPDATA_MIGRATED),
                           appDataChangedMethods=appdata_delta,
                           appDataWithinContract=all(
                               set(delta) <= APPDATA_MIGRATED[owner] for owner, delta in appdata_delta.items()),
                           historyHelperOwners=sorted(HISTORYHELPER_MIGRATED),
                           historyHelperChangedMethods=historyhelper_delta,
                           historyHelperWithinContract=all(
                               set(delta) <= HISTORYHELPER_MIGRATED[owner]
                               for owner, delta in historyhelper_delta.items()),
                           roomDataOwner=FACADE,
                           roomDataMigratedMethods=sorted(ROOMDATA_MIGRATED[FACADE]),
                           roomDataFrozenMethods=sorted(ROOMDATA_FROZEN),
                           roomDataSourceRestored=frozen_present,
                           roomDataChangedMethods=roomdata_delta,
                           roomDataWithinContract=all(
                               set(delta) <= ROOMDATA_MIGRATED[FACADE]
                               for delta in roomdata_delta.values()),
                           roomDataFrozenMethodsPreserved=frozen_present and all(
                               original[signature] ==
                               checked_blocks(candidate[FACADE])[signature]
                               for signature in ROOMDATA_FROZEN),
                           facadeUnchangedMethodCount=sum(
                               1 for signature, method in original.items()
                               if method == checked_blocks(candidate[FACADE])[signature]),
                           facadeDeclarationsAndMetadataPreserved=True,
                           modelAbiPreserved=True, allFixedOwnersPreserved=True)


def smali_strings(text):
    return [json.loads('"' + literal.replace("\\'", "'") + '"')
            for literal in re.findall(r'^\s*const-string(?:/jumbo)?\s+[^,]+,\s*"((?:\\.|[^"\\])*)"', text, re.M)]


def storage_contract(tree):
    ddl_owner = 'com/github/tvbox/osc/data/AppDataBase_Impl$1'
    ddl = [s for s in smali_strings(blocks(tree[ddl_owner])['createAllTables(Landroidx/sqlite/db/SupportSQLiteDatabase;)V'])
           if s.startswith(('CREATE ', 'INSERT '))]
    require(len(ddl) == 6 and sql.IDENTITY in ddl[-1], 'Reference schema/identity differs')
    contract = dict(get=sql.GET, insert=sql.INSERT, delete=sql.DELETE, clear=sql.CLEAR, all=sql.ALL, saved=sql.SAVED)
    dao_strings = set()
    for owner in (P + 'VodCollectDao_Impl', *(P + 'VodCollectDao_Impl$' + str(i) for i in range(1, 7))):
        dao_strings.update(smali_strings(tree[owner]))
    for name, query in contract.items():
        require(query in dao_strings, 'Frozen SQL absent from actual DAO: ' + name)
    return ddl, contract


def row(id=0, source='source', vod='vod', time=NOW, name='name', pic='pic'):
    return dict(id=id, vodId=vod, updateTime=time, sourceKey=source, name=name, pic=pic)


def op(entry='insert', source='source', vod='vod', name='name', pic='pic', **kw):
    return dict(entry=entry, source=source, id=vod, name=name, pic=pic, **kw)


def event_kinds(entry, outcome):
    get = ['getDB', 'getDAO']
    if entry == 'id':
        body = get + ['dao.delete.id']
    elif entry == 'clear':
        body = get + ['dao.clear']
    else:
        body = get + ['dao.get']
        if outcome == 'insert':
            body += get + ['dao.insert', 'dao.insert.return']
        elif outcome == 'delete':
            body += get + ['dao.delete.entity']
        elif outcome == 'null-info':
            body = get
    return (['getDB', 'tx.enter'] + body + ['tx.commit', 'tx.end']) if entry == 'set' else body


def fixtures():
    cases = []
    def add(name, initial, actions, expected, fault=''):
        require(len(actions) == len(expected), 'Fixture step count differs')
        cases.append(dict(name=name, initial=initial, ops=actions, expected=expected, fault=fault))
    def want(action, outcome, rows, exception=None):
        return dict(events=event_kinds(action['entry'], outcome), rows=rows, exception=exception)
    first = row(1)
    for entry in ('insert', 'set'):
        a = op(entry, **({'saved': True} if entry == 'set' else {}))
        add('empty-' + entry, [], [a], [want(a, 'insert', [first])])
    old = row(37, time=123, name='old name', pic='old pic')
    for entry in ('insert', 'set'):
        a = op(entry, **({'saved': True} if entry == 'set' else {}))
        add('duplicate-preserves-' + entry, [old], [a], [want(a, 'duplicate', [old])])
    for label, source, vod in [('different-source', 'other', 'vod'), ('different-id', 'source', 'other'),
                               ('case-sensitive', 'Source', 'Vod'), ('empty', '', ''), ('whitespace', ' ', '\t'),
                               ('unicode-emoji', '源🧩', '影片Ω🪁')]:
        a = op(source=source, vod=vod)
        add(label, [old], [a], [want(a, 'insert', [old, row(38, source=source, vod=vod)])])
    for mask in range(16):
        source, vod, name, pic = [None if mask & (1 << i) else v for i, v in enumerate(('source', 'vod', 'name', 'pic'))]
        a = op('set', source, vod, name, pic, saved=True)
        b = op('set', source, vod, name, pic, saved=False)
        one = row(1, source, vod, NOW, name, pic)
        null_key = source is None or vod is None
        two = [one, row(2, source, vod, NOW, name, pic)] if null_key else [one]
        add('null-mask-' + str(mask), [], [a, a, b], [want(a, 'insert', [one]),
            want(a, 'insert' if null_key else 'duplicate', two), want(b, 'miss' if null_key else 'delete', two if null_key else [])])
    for entry in ('insert', 'delete', 'set'):
        a = op(entry, nullInfo=True, **({'saved': True} if entry == 'set' else {}))
        expected = want(a, 'null-info', [], 'java.lang.NullPointerException')
        if entry == 'set':
            expected['events'] = ['getDB', 'tx.enter', 'getDB', 'getDAO', 'tx.rollback', 'tx.end']
        add('null-info-' + entry, [], [a], [expected])
    for entry in ('delete', 'set'):
        a = op(entry, **({'saved': False} if entry == 'set' else {}))
        add('missing-' + entry, [], [a], [want(a, 'miss', [])])
        add('present-' + entry, [old], [a], [want(a, 'delete', [])])
    a, b = op('set', saved=True), op('set', saved=False)
    add('set-roundtrip', [], [a, b], [want(a, 'insert', [first]), want(b, 'delete', [])])
    duplicates = [row(7, time=10), row(11, time=20), row(21, 'other', 'id', 5)]
    a = op('set', saved=False)
    add('old-duplicates-one-per-false', duplicates, [a, a], [dict(events=event_kinds('set', 'delete'),
        remainingKeyCount=1, rowCount=2, exception=None), dict(events=event_kinds('set', 'delete'), rows=[duplicates[-1]], exception=None)])
    for id in (37, 999):
        a = op('id', rowId=id)
        add('delete-id-' + str(id), [old], [a], [want(a, 'delete', [] if id == 37 else [old])])
    a = op('clear')
    add('clear-keeps-other-tables', duplicates, [a], [want(a, 'clear', [])])
    for entry, saved in [('insert', None), ('set', True), ('delete', None), ('set', False)]:
        outcome = 'insert' if saved is True or entry == 'insert' else 'delete'
        initial = [] if outcome == 'insert' else [old]
        a = op(entry, **({'saved': saved} if saved is not None else {}))
        kinds = event_kinds(entry, outcome)
        for stage in ('getDB', 'getDAO', 'dao.get', 'dao.insert' if outcome == 'insert' else 'dao.delete.entity', 'tx.enter'):
            for at in range(1, kinds.count(stage) + 1):
                indices = [i for i, k in enumerate(kinds) if k == stage]
                end = indices[at - 1]
                events = kinds[:end + 1]
                if entry == 'set' and end > 1:
                    events += ['tx.rollback', 'tx.end']
                failing = dict(a, failStage=stage, failAt=at)
                add('failure-' + entry + '-' + str(saved) + '-' + stage + '-' + str(at), initial, [failing],
                    [dict(events=events, rows=initial, exception='core.collect.fixture.CollectBridge$InjectedFailure')])
    for fault in ('readonly', 'missing-table', 'missing-column', 'constraint'):
        a = op('set', saved=True)
        kinds = ['getDB', 'tx.enter', 'getDB', 'getDAO', 'dao.get']
        if fault != 'missing-table':
            kinds += ['getDB', 'getDAO', 'dao.insert']
        add('sqlite-failure-' + fault, [], [a], [dict(events=kinds + ['tx.rollback', 'tx.end'],
            rows=None if fault == 'missing-table' else [], exception='core.collect.fixture.CollectBridge$SqlFailure')], fault)
    require(len({case['name'] for case in cases}) == len(cases), 'Duplicate fixtures')
    return cases


def normalize(observation):
    result = copy.deepcopy(observation)
    result.pop('origins', None)
    clocks = set()
    for step in result['steps']:
        low, high = step.pop('window')
        for event in step['events']:
            if event['kind'] == 'dao.insert':
                value = event['fields']['updateTime']
                require(low <= value <= high, 'Target insertion clock outside invocation window')
                clocks.add(value)
        step.pop('stack')
        if step['exception'] == 'java.lang.NullPointerException':
            step['message'] = '<JVM NPE detail normalized>'
        def clean(value):
            if isinstance(value, dict):
                return {key: NOW if key == 'updateTime' and item in clocks else clean(item)
                        for key, item in value.items()}
            if isinstance(value, list):
                return [clean(item) for item in value]
            return value
        step.update(clean(step))
        for query in step['sql']:
            if query['sql'] == sql.INSERT and query['binds'][2] in clocks:
                query['binds'][2] = NOW
    return result


def compare(cases, observations):
    failures, normalized = [], []
    defaults = dict(id=0, vodId=None, updateTime=0, sourceKey=None, name=None, pic=None,
                    setGetId=-2147483648, serializable=True)
    for case, raw in zip(cases, observations):
        require(case['name'] == raw['name'], 'Scenario order drift')
        try:
            obs = normalize(raw)
        except ValueError as e:
            failures.append(dict(case=case['name'], field='clock', error=str(e)))
            obs = copy.deepcopy(raw)
        normalized.append(obs)
        if obs['model'] != defaults:
            failures.append(dict(case=case['name'], field='model', expected=defaults, actual=obs['model']))
        seq = max([r['id'] for r in case['initial']] or [0])
        for index, (expected, step) in enumerate(zip(case['expected'], obs['steps'])):
            actual = dict(events=[e['kind'] for e in step['events']], exception=step['exception'])
            wanted = dict(events=expected['events'], exception=expected['exception'])
            if 'rows' in expected:
                actual['rows'], wanted['rows'] = step['snapshot']['rows'], expected['rows']
                if wanted['rows'] is not None:
                    seq = max([seq] + [r['id'] for r in wanted['rows']])
                    actual['collectSequence'] = next((r['seq'] for r in step['snapshot']['sequence'] if r['name'] == 'vodCollect'), 0)
                    wanted['collectSequence'] = seq
            else:
                rows = step['snapshot']['rows']
                actual.update(rowCount=len(rows), remainingKeyCount=sum(r['sourceKey'] == 'source' and r['vodId'] == 'vod' for r in rows))
                wanted.update(rowCount=expected['rowCount'], remainingKeyCount=expected['remainingKeyCount'])
            actual['result'], wanted['result'] = step['result'], None
            operation = case['ops'][index]
            inserted = []
            for event in step['events']:
                kind, fields = event['kind'], event['fields']
                if kind == 'dao.get':
                    expected_fields = dict(sourceKey=operation['source'], vodId=operation['id'])
                elif kind == 'dao.insert':
                    expected_fields = row(0, operation['source'], operation['id'], NOW, operation['name'], operation['pic'])
                    inserted.append(expected_fields)
                elif kind == 'dao.insert.return':
                    expected_fields = dict(returnedId=seq, entityAfter=inserted[-1])
                elif kind == 'dao.delete.id':
                    expected_fields = dict(id=operation['rowId'])
                else:
                    continue
                if fields != expected_fields:
                    failures.append(dict(case=case['name'], step=index, field=kind + '.fields', expected=expected_fields, actual=fields))
            if step.get('retainedInsertEntities', []) != inserted:
                failures.append(dict(case=case['name'], step=index, field='retainedInsertEntities', expected=inserted,
                                     actual=step.get('retainedInsertEntities')))
            if actual != wanted:
                failures.append(dict(case=case['name'], step=index, field='expected', expected=wanted, actual=actual))
            snap = step['snapshot']
            require(snap['userVersion'] == 2 and snap['identity'] == [dict(id=42, identity_hash=sql.IDENTITY)], 'Fixture identity drift')
            if 'baseline' in case:
                for field in ('cache', 'history', 'schema', 'userVersion', 'identity'):
                    if snap[field] != case['baseline'][field]:
                        failures.append(dict(case=case['name'], step=index, field=field, expected=case['baseline'][field], actual=snap[field]))
    require(len(observations) == len(cases), 'Scenario count differs')
    return failures, normalized


class Runner(compat.Runner):
    def __init__(self, settings, work):
        super().__init__(settings, work)
        self.java = self.tools['java'].resolve()
        java_bin = self.java.parent
        self.env['PATH'] = str(java_bin) + os.pathsep + self.env['PATH']

    def run(self, args, label):
        require(bool(re.fullmatch(r'[A-Za-z0-9_-]+', label)), 'Invalid log label')
        args = list(map(str, args))
        if args[0] == str(self.tools['java']):
            args[0] = str(self.java)
        process = subprocess.Popen(args, cwd=ROOT, env=self.env, text=True, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, start_new_session=True,
                                   preexec_fn=compat.cpu_limit)
        timed_out = False
        try:
            output, _ = process.communicate(timeout=compat.COMMAND_SECONDS)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(process.pid, signal.SIGKILL)
            output, _ = process.communicate()
        log = self.work / 'logs' / (label + '.log')
        log.write_text('$ ' + repr(args) + '\n' + output + '\n[exit code: ' + str(process.returncode) + ']\n')
        self.commands.append(dict(label=label, exitCode=process.returncode, log=str(log), timedOut=timed_out))
        require(not timed_out, 'Command timeout; process group terminated: ' + label)
        require(process.returncode == 0, 'Command failed: ' + label + '; see ' + str(log))
        require('There is already a label' not in output and not re.search(r'\[\d+,\d+\]', output), 'Assembler diagnostic: ' + label)
        return output.strip()

    def all(self, dex, output, label):
        self.run([self.tools['baksmali'], 'disassemble', dex, '-o', output, '-j', '2'], label)
        return read_tree(output)

    def actual(self, all_classes, destination, label):
        destination.mkdir()
        tree = destination / 'smali'
        owners = list(COMMON) + ([STORE] if STORE in all_classes else [])
        for owner in owners:
            require(owner in all_classes, 'Missing actual target/dependency: ' + owner)
            path = tree / (owner + '.smali')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(all_classes[owner])
        jar = self.convert(tree, destination, label)
        with zipfile.ZipFile(jar) as archive:
            origin = {owner: dict(smaliPath=str(tree / (owner + '.smali')), smaliSha256=sha(tree / (owner + '.smali')),
                      methodDeclarations=[b.splitlines()[0] for b in blocks(all_classes[owner]).values()],
                      classBytecodeSha256=hashlib.sha256(archive.read(owner + '.class')).hexdigest(),
                      fullClassUntrimmed=True) for owner in owners}
        return dict(jar=jar, owners=owners, origin=origin, actualJarSha256=sha(jar), selectedDexSha256=sha(destination / 'selected.dex'))


def check_tools(settings):
    spec, checked = settings['manifest'], {}
    for group, names in [('tools', ('java', 'javac', 'bash', 'baksmali', 'smali', 'dex2jar')),
                         ('libraries', ('json', 'smali', 'baksmali', 'dexlib2'))]:
        for name in names:
            path = settings[group][name]
            require(path.is_file() and sha(path) == spec[group][name]['sha256'], 'Pinned tool identity differs: ' + group + '/' + name)
            checked[group + '/' + name] = dict(path=str(path), sha256=sha(path))
    directory = settings['dex2jarLibraries']
    jars = sorted(directory.glob('*.jar'))
    digest = hashlib.sha256()
    for path in jars:
        digest.update(path.name.encode() + b'\0' + bytes.fromhex(sha(path)))
    require(len(jars) == spec['dex2jarLibraries']['jarCount'] and digest.hexdigest() == spec['dex2jarLibraries']['sha256'], 'dex2jar library set changed')
    checked['dex2jarLibraries'] = dict(path=str(directory), jarCount=len(jars), sha256=digest.hexdigest())
    return checked


def mutation(tree, kind):
    changed = dict(tree)
    text = tree[FACADE]
    signature = 'deleteVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V' if kind in ('false-key-wide-delete', 'false-clear-all') else 'insertVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V'
    method = blocks(text)[signature]
    if kind == 'duplicate-refresh-time':
        anchor = '    return-void\n\n    .line 175'
        replacement = ('    invoke-static {}, Ljava/lang/System;->currentTimeMillis()J\n'
                       '    move-result-wide v1\n    iput-wide v1, v0, L' + MODEL + ';->updateTime:J\n' + anchor)
        require(method.count(anchor) == 1, 'Duplicate mutation anchor drift')
        method = method.replace(anchor, replacement)
        # The query entity is a copy; persist the refreshed existing entity through the same DAO.
        insertion = ('    invoke-static {}, Lcom/github/tvbox/osc/data/AppDataManager;->get()Lcom/github/tvbox/osc/data/AppDataBase;\n'
                     '    move-result-object p0\n    invoke-virtual {p0}, Lcom/github/tvbox/osc/data/AppDataBase;->getVodCollectDao()Lcom/github/tvbox/osc/cache/VodCollectDao;\n'
                     '    move-result-object p0\n    invoke-interface {p0, v0}, Lcom/github/tvbox/osc/cache/VodCollectDao;->insert(L' + MODEL + ';)J\n')
        method = method.replace('    return-void\n\n    .line 175', insertion + '    return-void\n\n    .line 175')
    elif kind == 'false-key-wide-delete':
        require('.registers 3' in method, 'Deletion mutation register drift')
        method = method.replace('.registers 3', '.registers 5\n    move-object v1, p0\n    move-object v2, p1\n    :mut_again')
        anchor = '    invoke-interface {p1, p0}, Lcom/github/tvbox/osc/cache/VodCollectDao;->delete(L' + MODEL + ';)I'
        require(method.count(anchor) == 1, 'Deletion mutation anchor drift')
        method = method.replace(anchor, anchor + '\n    move-object p0, v1\n    move-object p1, v2\n    goto :mut_again')
    elif kind == 'false-clear-all':
        anchor = '    invoke-interface {p1, p0}, Lcom/github/tvbox/osc/cache/VodCollectDao;->delete(L' + MODEL + ';)I'
        require(method.count(anchor) == 1, 'Clear-all mutation anchor drift')
        method = method.replace(anchor, '    invoke-interface {p1}, Lcom/github/tvbox/osc/cache/VodCollectDao;->deleteAll()V')
    elif kind == 'null-coalesced-to-empty':
        anchor = '    .registers 5'
        require(method.count(anchor) == 1, 'NULL mutation anchor drift')
        method = method.replace(anchor, anchor + '\n    if-nez p0, :mut_source\n    const-string p0, ""\n    :mut_source\n'
            '    iget-object v0, p1, Lcom/github/tvbox/osc/bean/VodInfo;->id:Ljava/lang/String;\n'
            '    if-nez v0, :mut_id\n    const-string v0, ""\n'
            '    iput-object v0, p1, Lcom/github/tvbox/osc/bean/VodInfo;->id:Ljava/lang/String;\n    :mut_id')
    elif kind == 'name-pic-swapped':
        anchor = 'Lcom/github/tvbox/osc/bean/VodInfo;->'
        require(method.count(anchor + 'name:') == method.count(anchor + 'pic:') == 1, 'Field mutation anchor drift')
        method = method.replace(anchor + 'name:', anchor + '__temp:').replace(anchor + 'pic:', anchor + 'name:').replace(anchor + '__temp:', anchor + 'pic:')
    else:
        raise ValueError('Unknown mutation: ' + kind)
    changed[FACADE] = text.replace(blocks(text)[signature], method)
    return changed


def sql_probes(work, ddl, contract):
    path = work / 'sql-contract.sqlite'
    sql.create_fixture(path, ddl)
    db = sqlite3.connect(path, isolation_level=None)
    db.row_factory = sqlite3.Row
    checks = []
    def check(name, actual, expected):
        require(actual == expected, 'SQLite SQL-contract probe failed: ' + name)
        checks.append(dict(name=name, actual=actual, expected=expected))
    try:
        initial = sql.snapshot(db)
        for mask in range(16):
            fields = [None if mask & (1 << i) else value for i, value in enumerate(('vod', 'source', 'name', 'pic'))]
            vod, source, name, pic = fields
            db.execute(contract['insert'], (0, vod, mask, source, name, pic))
        check('nullable-four-string-columns', db.execute('SELECT count(*) FROM vodCollect').fetchone()[0], 16)
        check('NULL-equality-does-not-match', len(db.execute(contract['get'], (None, None)).fetchall()), 0)
        check('NULL-observeSaved-false', db.execute(contract['saved'], (None, None)).fetchone()[0], 0)
        db.execute(contract['insert'], (100, 'explicit', 9223372036854775807, 's', 'n', 'p'))
        db.execute(contract['insert'], (100, 'replacement', -9223372036854775808, 's', None, None))
        check('explicit-primary-key-replace', db.execute('SELECT vodId FROM vodCollect WHERE id=100').fetchone()[0], 'replacement')
        db.execute(contract['insert'], (0, 'next', 8, 's', 'n', 'p'))
        check('nullif-zero-autoincrement', db.execute('SELECT max(id) FROM vodCollect').fetchone()[0], 101)
        for name, time in [('tie-a', 88), ('tie-b', 88), ('empty', -5), ('unicode🧩', 999)]:
            db.execute(contract['insert'], (0, name, time, ' ' if name == 'empty' else '', '', '\t'))
        ordered = [dict(r) for r in db.execute(contract['all'])]
        check('non-tie-time-descending', [r['updateTime'] for r in ordered], sorted([r['updateTime'] for r in ordered], reverse=True))
        check('tie-membership-only', sorted(r['vodId'] for r in ordered if r['updateTime'] == 88), ['tie-a', 'tie-b'])
        db.execute('BEGIN')
        db.execute(contract['clear'])
        db.execute('ROLLBACK')
        check('synthetic-rollback', len(db.execute('SELECT * FROM vodCollect').fetchall()), len(ordered))
        after = sql.snapshot(db)
        for field in ('schema', 'userVersion', 'identity', 'cache', 'history'):
            check('preserved-' + field, after[field], initial[field])
    finally:
        db.close()
    return dict(status='PASS', evidenceType='SQLite SQL-contract probe', actualDaoImplExecuted=False,
                sqliteVersion=sqlite3.sqlite_version, database=str(path), sha256=sha(path), checks=checks)


def prepare_fixtures(cases, ddl, directory):
    directory.mkdir()
    prepared = copy.deepcopy(cases)
    inventory = []
    for case in prepared:
        path = directory / (case['name'] + '.sqlite')
        sql.create_fixture(path, ddl, case['initial'], case['fault'])
        db = sqlite3.connect(path)
        db.row_factory = sqlite3.Row
        try:
            case['baseline'] = sql.snapshot(db)
        finally:
            db.close()
        case['db'] = str(path)
        inventory.append(dict(name=case['name'], path=str(path), sha256=sha(path), fault=case['fault']))
    return prepared, inventory


def execute(runner, actual, adapter_jar, classes, cases, label, contract, fixtures_root):
    directory = runner.work / ('scenarios-' + label)
    directory.mkdir()
    replay = []
    for case in cases:
        dest = directory / (case['name'] + '.sqlite')
        shutil.copyfile(case['db'], dest)
        replay.append(dict(case, db=str(dest)))
    inputs = directory / 'fixtures.json'
    inputs.write_text(json.dumps([{k: v for k, v in c.items() if k not in ('expected', 'baseline', 'initial')}
                                 for c in replay], ensure_ascii=False) + '\n')
    owners_path = directory / 'owners.json'
    owners_path.write_text(json.dumps(actual['owners']))
    output = directory / 'observations.json'
    runner.run([runner.tools['java'], '-ea', '-Xmx256m', '-cp', os.pathsep.join(map(str, (classes, runner.settings['libraries']['json']))),
                'CoreCollectHarness', actual['jar'], adapter_jar, runner.settings['libraries']['json'], inputs, output,
                sys.executable, HERE / 'core_collect_sqlite.py', json.dumps(contract), owners_path], label + '-jvm')
    raw = json.loads(output.read_text())
    failures, normalized = compare(cases, raw)
    return dict(failures=failures, normalized=normalized, observations=str(output), observationsSha256=sha(output))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('reference-core', 'candidate-core', 'work', 'report'):
        parser.add_argument('--' + key, required=True, type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--history-reference', type=Path,
                        help='Frozen S1-1 core; validate history delta for static-only collection projection')
    parser.add_argument('--expected-reference-sha256',
                        help='Expected reference core SHA-256; overrides the frozen S1-0 constant for phase-2 replay')
    args = parser.parse_args(argv)
    history_reference = args.history_reference.resolve() if args.history_reference else None
    reference, candidate, work, report_path = (getattr(args, key).resolve() for key in ('reference_core', 'candidate_core', 'work', 'report'))
    require(not work.exists() and not report_path.exists(), 'Work and report must be new')
    require(work != report_path and work not in report_path.parents and report_path not in work.parents, 'Work/report must be disjoint')
    require(report_path not in (reference, candidate) and all(work != p and work not in p.parents for p in (reference, candidate)), 'Outputs overlap core input')
    if history_reference:
        require(report_path != history_reference and work != history_reference and work not in history_reference.parents,
                'Outputs overlap history reference')
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'In-tree intermediates belong in build/')
    work.mkdir(parents=True)
    (work / 'logs').mkdir()
    (work / 'tmp').mkdir()
    report = dict(status='FAIL', evidenceTypes=['actual-bytecode behavior', 'SQLite SQL-contract probe'],
                  deviceTestsExecuted=False, actualDaoImplExecuted=False, finalContainerReadback=dict(status='NOT_RUN', owner='lead/release13'),
                  AndroidRoomLiveDataFlowCompose=dict(status='NOT_RUN'), v1MigrationBytecode=dict(status='NOT_RUN'),
                  boundaries=['Complete actual target classes selected from each CLI DEX; no target Java is compiled.',
                    'AppDataManager/AppDataBase/RoomDatabase/VodInfo/DAO implementation/Gson/Hawk/TextUtils are named test substitutes.',
                    'Original RoomDataManger/Runnable/lambda/VodCollect/DAO interface and actual candidate Store execute on a verified JVM.',
                    'SQLite is CPython sqlite3 on disposable fixtures; DAO_Impl, Android Room cleanup/invalidation/threading are not executed.',
                    'Unchanged history methods are retained in full; their substitutes throw if called.',
                    'Raw timestamps, full stacks and CodeSource remain in observations; comparison normalizes only insertion clock values and JVM NPE detail.'])
    runner = None
    try:
        require(reference.is_file() and candidate.is_file(), 'Both core inputs must exist')
        report.update(referenceCore=dict(path=str(reference), sha256=sha(reference)), candidateCore=dict(path=str(candidate), sha256=sha(candidate)))
        require(sha(reference) == (args.expected_reference_sha256 or REFERENCE_SHA),
                'Reference core identity differs from frozen S1-0 C')
        if history_reference:
            history_sha = sha(history_reference) if history_reference.is_file() else None
            require(history_sha in (HISTORY_REFERENCE_SHA, HISTORY_REFERENCE_SHA_ORIGINAL),
                    'History reference identity differs from frozen S1-1 core')
            report.update(referenceArtifact=str(reference), referenceDexSha256=sha(reference),
                          historyReferenceArtifact=str(history_reference), historyReferenceDexSha256=history_sha,
                          historyReferenceOrigin=('original-frozen-artifact' if history_sha == HISTORY_REFERENCE_SHA_ORIGINAL
                                                  else 'rebuilt-from-frozen-canonical-rows'),
                          historySource=dict(dynamicCandidateDexSha256=report['candidateCore']['sha256'],
                                             dynamicCandidateUnmodified=False, staticProjectionOnly=True))
            report['boundaries'] = [
                'History facade methods remain complete and untrimmed; collection replay does not exercise history paths.'
                if text.startswith('Unchanged history methods') else text for text in report['boundaries']]
            report['boundaries'].append('History delta is validated and projected only for static checks; dynamic classes use the original final candidate tree.')
        calibration = sha(reference) == sha(candidate)
        report['calibrationOnly'] = calibration
        build = load(ROOT / 'tools/build.py', 'core_collect_build')
        settings = build.load_settings(args.config)
        report['inputsAndTools'] = check_tools(settings)
        runner = Runner(settings, work)
        report['actualJvmExecutable'] = dict(path=str(runner.java), sha256=sha(runner.java),
                                             configuredPath=str(runner.tools['java']))
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        frame = work / 'frame-classes'
        frame.mkdir()
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', frame, HERE / 'jvm/FrameFix.java'], 'compile-frame-fix')
        runner.frame_cp = os.pathsep.join(map(str, (frame, asm)))
        trees = {label: runner.all(dex, work / (label + '-all-smali'), label + '-all')
                 for label, dex in [('reference', reference), ('candidate', candidate)]}
        static_candidate = trees['candidate']
        if history_reference:
            history_tree = runner.all(history_reference, work / 'history-reference-all-smali', 'history-reference-all')
            static_candidate, report['historyBaseline'] = history_static_projection(trees['reference'], history_tree, trees['candidate'], history_sha)
        report['nonTargetPreservation'] = static_gate(trees['reference'], static_candidate, calibration)
        ddl, contract = storage_contract(trees['reference'])
        report['storageContract'] = dict(ddl=ddl, queries=contract, userVersion=2, identity=sql.IDENTITY)
        report['sqliteProbes'] = sql_probes(work, ddl, contract)
        actual = {label: runner.actual(tree, work / ('actual-' + label), label) for label, tree in trees.items()}
        report['actualCoreOrigins'] = {label: {k: str(v) if isinstance(v, Path) else v for k, v in side.items()} for label, side in actual.items()}
        source = work / 'adapter-src'
        source.mkdir()
        for name, text in adapters.SOURCES.items():
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        classes, adapter_classes = work / 'harness-classes', work / 'adapter-classes'
        classes.mkdir()
        adapter_classes.mkdir()
        json_jar = settings['libraries']['json']
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', os.pathsep.join(map(str, (actual['reference']['jar'], json_jar))),
                    '-d', adapter_classes, *sorted(source.rglob('*.java')), HERE / 'core_collect_jvm/CollectBridge.java'], 'compile-adapters-only')
        adapter_jar = work / 'dependency-substitutes.jar'
        with zipfile.ZipFile(adapter_jar, 'w') as archive:
            for path in sorted(adapter_classes.rglob('*.class')):
                name = path.relative_to(adapter_classes).as_posix()
                require(name[:-6] not in set(COMMON) | {STORE}, 'Target shadow in adapter: ' + name)
                archive.writestr(name, path.read_bytes())
        report['dependencySubstitutes'] = dict(jar=str(adapter_jar), sha256=sha(adapter_jar), sources=sorted(adapters.SOURCES),
                                             targetShadows=False, dao='core.collect.fixture.CollectBridge$TestDao')
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', json_jar, '-d', classes,
                    HERE / 'core_collect_jvm/CoreCollectHarness.java'], 'compile-harness-only')
        require(not any((classes / (owner + '.class')).exists() for owner in (*COMMON, STORE)), 'Target shadow in harness')
        cases, inventory = prepare_fixtures(fixtures(), ddl, work / 'fixtures')
        report['fixtureInventory'] = inventory
        observations = {label: execute(runner, side, adapter_jar, classes, cases, label, contract, work / 'fixtures')
                        for label, side in actual.items()}
        failures = []
        for label, result in observations.items():
            failures.extend(dict(failure, side=label) for failure in result['failures'])
        for a, b in zip(observations['reference']['normalized'], observations['candidate']['normalized']):
            if a != b:
                failures.append(dict(case=a['name'], field='differential', reference=a, candidate=b))
        report.update(caseCount=len(cases), stepCount=sum(len(c['ops']) for c in cases), behaviorObservations=observations,
                      independentExpected=dict(status='PASS' if not any(r['field'] != 'differential' for r in failures) else 'FAIL'),
                      differential=dict(status='PASS' if not any(r['field'] == 'differential' for r in failures) else 'FAIL'))
        negatives = []
        for kind, selected in [('duplicate-refresh-time', ['duplicate-preserves-insert']),
                               ('false-key-wide-delete', ['old-duplicates-one-per-false']),
                               ('false-clear-all', ['old-duplicates-one-per-false']),
                               ('null-coalesced-to-empty', ['null-mask-1', 'null-mask-2', 'null-mask-3']),
                               ('name-pic-swapped', ['empty-insert'])]:
            side = runner.actual(mutation(trees['reference'], kind), work / ('mutant-' + kind), 'mutant-' + kind)
            result = execute(runner, side, adapter_jar, classes, [c for c in cases if c['name'] in selected], 'mutant-' + kind, contract, work / 'fixtures')
            negative = dict(name=kind, detected=bool(result['failures']), sourceCoreSha256=sha(reference),
                            selectedDexSha256=side['selectedDexSha256'], actualJarSha256=side['actualJarSha256'],
                            observations=result['observations'], failures=result['failures'], evidenceType='actual-bytecode behavior')
            negatives.append(negative)
            require(negative['detected'], 'Negative bytecode mutation escaped: ' + kind)
        report.update(negativeControls=negatives, failures=failures)
        require(not failures, 'Core collection semantic checks failed: ' + str(len(failures)))
        require(sha(reference) == report['referenceCore']['sha256'] and sha(candidate) == report['candidateCore']['sha256'], 'Core input changed during replay')
        if history_reference:
            require(sha(history_reference) in (HISTORY_REFERENCE_SHA, HISTORY_REFERENCE_SHA_ORIGINAL),
                    'History reference changed during replay')
            report['historySource']['dynamicCandidateUnmodified'] = True
        report['status'] = 'CALIBRATION' if calibration else 'PASS'
    except Exception as error:
        report['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        report['commands'] = runner.commands if runner else []
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(status=report['status'], caseCount=report['caseCount'], stepCount=report['stepCount'], report=str(report_path))))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError) as error:
        print('CORE_COLLECT_CHECK_FAILED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
