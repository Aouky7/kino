"""Independent fixture oracle and bounded static/negative gates for history replay."""
import copy
import json
import re

import core_collect_check as collect
import core_history_sqlite as sql

P = 'com/github/tvbox/osc/cache/'
FACADE, MODEL, STORE = (P + n for n in ('RoomDataManger', 'VodRecord', 'VodHistoryStore'))
SOURCE_BEAN = collect.SOURCE_BEAN
NOW = '<observed-save-clock>'
INJECTED = 'core.history.fixture.HistoryBridge$InjectedFailure'
VIEW = ('id', 'name', 'playPosition', 'totalDuration', 'playFlag', 'playIndex',
        'watchedEpisodeName', 'watchedEpisodeIndex', 'watchedEpisodeCount', 'playNote')
DEFAULTS = dict(playFlag=None, playIndex=0, playNote='', watchedEpisodeName='',
                watchedEpisodeIndex=-1, watchedEpisodeCount=0, playPosition=0,
                totalDuration=0, playerCfg='', reverseSort=False, tid=0, year=0)


def require(ok, text):
    if not ok:
        raise ValueError(text)


def static_gate(before, after, calibration=False):
    # build.13 pre-history tree: 511 owners. build.20 phase-2 chain prefix-01 (after S1-1): 524.
    require(len(before) in (511, 524), 'History reference must be a recorded pre-history tree')
    if calibration:
        require(before == after, 'Calibration input trees differ')
        return dict(status='PASS', comparedClassCount=len(before), changedExistingOwners=[],
                    candidateAddedOwners=[], nonTargetOwnerCount=len(before) - 2)
    require(set(after) == set(before) | {STORE}, 'History owner set differs')
    search_owner = collect.SEARCH_VIEW_MODEL
    callbacks = {owner: collect.search_owner_delta(before[owner], after[owner], allowed)
                 for owner, allowed in collect.SEARCH_CALLBACKS.items() if owner in before}
    appdata = {owner: collect.search_owner_delta(before[owner], after[owner], allowed)
               for owner, allowed in collect.APPDATA_MIGRATED.items() if owner in before}
    historyhelper = {owner: collect.search_owner_delta(before[owner], after[owner], allowed)
                     for owner, allowed in collect.HISTORYHELPER_MIGRATED.items() if owner in before}
    vodinfo = (collect.search_owner_delta(before[collect.VODINFO], after[collect.VODINFO],
                                          collect.VODINFO_METHODS, 'VodInfo')
               if collect.VODINFO in before else [])
    fixed = set(before) - {FACADE, MODEL, SOURCE_BEAN, search_owner, *collect.SEARCH_CALLBACKS,
                           *collect.APPDATA_MIGRATED, *collect.HISTORYHELPER_MIGRATED}
    require(all(before[n] == after[n] for n in fixed if n != collect.VODINFO),
            'History fixed owner changed')
    search_changed_methods = (collect.search_owner_delta(before[search_owner], after[search_owner])
                              if search_owner in before else [])
    require(collect.sourcebean_abi(before[SOURCE_BEAN]) == collect.sourcebean_abi(after[SOURCE_BEAN]),
            'SourceBean ABI/metadata changed')
    for owner in (FACADE, MODEL):
        require(collect.history_declarations(before[owner]) == collect.history_declarations(after[owner]),
                'History owner declarations/metadata changed: ' + owner)
    old, new = collect.checked_blocks(before[FACADE]), collect.checked_blocks(after[FACADE])
    require(len(old) == len(new) == 15 and old.keys() == new.keys(), 'History facade methods differ')
    roomdata = collect.ROOMDATA_MIGRATED[FACADE]
    frozen_present = set(collect.ROOMDATA_FROZEN) <= set(old)
    if frozen_present:
        require(set(old) == set(collect.HISTORY_WRAPPERS) | roomdata | collect.ROOMDATA_FROZEN,
                'History facade method set differs from the reviewed contract')
        require(all(old[signature] == new[signature] for signature in collect.ROOMDATA_FROZEN),
                'RoomDataManger frozen synthetic lambda bridge changed')
    roomdata_changed = sorted(signature for signature, block in old.items()
                              if signature in roomdata and collect.no_debug(block) != collect.no_debug(new[signature]))
    require(set(roomdata_changed) <= roomdata, 'RoomDataManger changed outside its migrated methods')
    for signature, block in old.items():
        if signature in collect.ROOMDATA_FROZEN:
            require(block == new[signature], 'History non-target facade method changed: ' + signature)
            continue
        if signature in roomdata and signature not in collect.HISTORY_WRAPPERS:
            continue
        if signature not in collect.HISTORY_WRAPPERS:
            require(block == new[signature], 'History non-target facade method changed: ' + signature)
            continue
        count = collect.HISTORY_WRAPPERS[signature]
        code = [re.sub(r'\s+', '', line) for line in collect.no_debug(new[signature]).splitlines()[1:-1]
                if line.strip() and not line.lstrip().startswith(('#', '.registers', '.locals'))]
        invoke = ('invoke-static{' + ','.join('p' + str(i) for i in range(count)) +
                  '},L' + STORE + ';->' + signature)
        require(code[0] == invoke, 'History wrapper target differs')
        if signature.endswith(')V'):
            require(code == [invoke, 'return-void'], 'History void wrapper differs')
        else:
            require(len(code) == 3 and code[1] == 'move-result-objectp0' and code[2] == 'return-objectp0',
                    'History object wrapper differs')
    helper = collect.checked_blocks(after[STORE])
    require(set(helper) == set(collect.HISTORY_WRAPPERS) | {'<init>()V'}, 'History Store methods differ')
    require(helper['<init>()V'].splitlines()[0] == '.method private constructor <init>()V',
            'History Store constructor differs')
    require(re.findall(r'^\.class .*$', after[STORE], re.M) == ['.class public final L' + STORE + ';']
            and not re.search(r'^\.(field|annotation|implements)\b', after[STORE], re.M),
            'History Store class shell differs')
    require(all(helper[s].splitlines()[0] == '.method public static ' + s for s in collect.HISTORY_WRAPPERS),
            'History Store access differs')
    changed = sorted(n for n in before if before[n] != after[n])
    history_changed = [owner for owner in changed
                       if owner not in (SOURCE_BEAN, collect.VODINFO, search_owner, *collect.SEARCH_CALLBACKS,
                                        *collect.APPDATA_MIGRATED, *collect.HISTORYHELPER_MIGRATED)]
    require(set(history_changed) <= {FACADE, MODEL}, 'Unexpected history changed owner')
    return dict(status='PASS', comparedClassCount=len(before), nonTargetOwnerCount=len(fixed),
                changedExistingOwners=history_changed, sourceBeanOwnerChanged=SOURCE_BEAN in changed,
                sourceBeanAbiPreserved=True, sourceBeanOwner=SOURCE_BEAN,
                vodInfoOwner=collect.VODINFO, vodInfoOwnerChanged=collect.VODINFO in changed,
                vodInfoChangedMethods=vodinfo,
                vodInfoChangedMethodsWithinContract=set(vodinfo) <= collect.VODINFO_METHODS,
                searchOwner=search_owner, searchOwnerChanged=search_owner in changed,
                searchChangedMethods=search_changed_methods,
                searchCallbackChangedMethods=callbacks,
                appDataChangedMethods=appdata,
                historyHelperChangedMethods=historyhelper,
                roomDataChangedMethods={FACADE: roomdata_changed},
                roomDataWithinContract=set(roomdata_changed) <= roomdata,
                roomDataFrozenMethodsPreserved=frozen_present,
                roomDataSourceRestored=frozen_present,
                candidateAddedOwners=sorted(set(after) - set(before)),
                facadeUnchangedMethodCount=sum(1 for signature, block in old.items() if block == new[signature]),
                modelAbiPreserved=True)


def storage_contract(tree, expected_ddl):
    owner = 'com/github/tvbox/osc/data/AppDataBase_Impl$1'
    statements = [s for s in collect.smali_strings(tree[owner]) if s.startswith(('CREATE ', 'INSERT '))]
    require(statements == expected_ddl, 'History fixture DDL differs from actual Room v2 declarations')
    strings = set()
    for name, text in tree.items():
        if name.startswith(P + 'VodRecordDao_Impl'):
            strings.update(collect.smali_strings(text))
    queries = dict(get=sql.GET, all=sql.ALL, insert=sql.INSERT, deleteId=sql.DELETE_ID,
                   deleteKey=sql.DELETE_KEY, deleteAll=sql.DELETE_ALL)
    require(set(queries.values()) <= strings, 'History SQL absent from actual DAO declarations')
    return dict(ddl=statements, queries=queries, userVersion=2, identity=sql.IDENTITY,
                actualDaoImplExecuted=False)


def normalize(observations):
    normalized = []
    for raw in observations:
        step = copy.deepcopy(raw)
        step.pop('stack', None)
        step.pop('message', None)
        origins = step.pop('origins')
        require(origins and all(o.get('isolatedPlatformParent') is True for o in origins),
                'Target class loader isolation missing')
        start, end = step.pop('window')
        clock = []
        for event in step['events']:
            if event['kind'] == 'dao.insert':
                value = event['fields']['updateTime']
                require(start <= value <= end, 'History save clock outside invocation window')
                clock.append(value)
        def visit(value):
            if isinstance(value, dict):
                out = {k: visit(v) for k, v in value.items()}
                if 'updateTime' in out and out['updateTime'] in clock:
                    out['updateTime'] = NOW
                if isinstance(out.get('dataJson'), str):
                    try:
                        out['dataJson'] = json.loads(out['dataJson'])
                    except (ValueError, TypeError):
                        pass
                if out.get('sql') == sql.INSERT and len(out.get('binds', [])) == 6:
                    require(out['binds'][2] in clock, 'SQL insert clock differs from actual entity')
                    out['binds'][2] = NOW
                    if isinstance(out['binds'][4], str):
                        out['binds'][4] = json.loads(out['binds'][4])
                return out
            if isinstance(value, list):
                return [visit(x) for x in value]
            return value
        normalized.append(visit(step))
    return normalized


def trim(name):
    return (name or '').strip(''.join(chr(i) for i in range(33)))


def parsed(data):
    try:
        obj = json.loads(data)
        return obj if isinstance(obj, dict) else None
    except (ValueError, TypeError):
        return None


def oracle(case):
    """Pure fixture model: no production code or runtime observations are consulted."""
    rows = copy.deepcopy(case['initial'])
    original = copy.deepcopy(rows)
    info = None if case.get('nullInfo') else case['info']
    events, exception, result, seen = [], None, None, 0
    stage, fail_at = case.get('failStage', ''), case.get('failAt', 1)
    class Fault(Exception):
        pass
    def emit(name):
        nonlocal seen
        events.append(name)
        if name == stage:
            seen += 1
            if seen == fail_at:
                raise Fault()
    api, source, vod = case['apiUrl'], case['sourceKey'], case['vodId']
    def match(row):
        return all(v is not None for v in (api, source, vod)) and (
            row['apiUrl'], row['sourceKey'], row['vodId']) == (api, source, vod)
    def merge_rows():
        if not trim(info.get('name') if info else None):
            return
        emit('dao.getAll')
        selected = sorted([r for r in rows if api is not None and r['apiUrl'] == api],
                          key=lambda r: (r['updateTime'], r['id']), reverse=True)
        for row in selected:
            if row['sourceKey'] == source and row['vodId'] == info['id']:
                continue
            obj = parsed(row['dataJson'])
            if obj is not None and trim(obj.get('name')) == trim(info['name']):
                try:
                    emit('dao.delete.entity')
                except Fault:
                    continue  # One row's DAO/JSON exception is caught by the original seam.
                rows.remove(row)
    transaction = False
    try:
        if case['entry'] == 'save':
            emit('getDB'); emit('tx.enter'); transaction = True; emit('getDAO'); emit('hawk.get')
            if case['merge']:
                merge_rows()
            if info is None:
                exception = 'java.lang.NullPointerException'
            else:
                vod = info['id']
                emit('dao.get')
                current = next((r for r in rows if match(r)), None)
                seq = max([0] + [r['id'] for r in original])
                inserted = dict(current) if current else dict(id=seq + 1, apiUrl=api)
                serialized = dict(DEFAULTS, **info)
                serialized = {k: v for k, v in serialized.items() if v is not None}
                inserted.update(sourceKey=source, vodId=vod, updateTime=NOW, dataJson=serialized)
                emit('dao.insert')
                rows[:] = [r for r in rows if r['id'] != inserted['id']]
                rows.append(inserted)
            if exception:
                rows = original
                events += ['tx.rollback', 'tx.end']
            else:
                events += ['tx.commit', 'tx.end']
        elif case['entry'] == 'get':
            emit('getDB'); emit('getDAO'); emit('dao.get')
            current = next((r for r in rows if match(r)), None)
            obj = parsed(current['dataJson']) if current else None
            if obj is not None and obj.get('name') is not None:
                values = dict(DEFAULTS, **obj)
                result = {k: values.get(k) for k in VIEW}
        else:
            merge_rows()
    except Fault:
        exception = INJECTED
        if transaction:
            rows = original
            events += ['tx.rollback', 'tx.end']
    for row in rows:
        if isinstance(row['dataJson'], str):
            try:
                row['dataJson'] = json.loads(row['dataJson'])
            except ValueError:
                pass
    return dict(events=events, exception=exception, result=result,
                history=sorted(rows, key=lambda r: r['id']))


def evaluate(cases, observations):
    require(len(cases) == len(observations), 'History observation count differs')
    failures, assertions = [], 0
    for case, step in zip(cases, observations):
        require(case['name'] == step['name'], 'History scenario order differs')
        expected = oracle(case)
        actual = dict(events=[e['kind'] for e in step['events']], exception=step['exception'],
                      result=None if step['result'] is None else {k: step['result'].get(k) for k in VIEW},
                      history=step['snapshot']['history'])
        for field in expected:
            assertions += 1
            if actual[field] != expected[field]:
                failures.append(dict(case=case['name'], field=field,
                                     actual=actual[field], expected=expected[field]))
        for field in ('cache', 'collection', 'schema', 'identity', 'userVersion'):
            assertions += 1
            if step['snapshot'][field] != case['baseline'][field]:
                failures.append(dict(case=case['name'], field=field,
                                     actual=step['snapshot'][field], expected=case['baseline'][field]))
        for event in step['events']:
            fields = event['fields'] or {}
            if event['kind'] == 'dao.get':
                assertions += 1
                wanted = dict(apiUrl=case['apiUrl'], sourceKey=case['sourceKey'],
                              vodId=case['info']['id'] if case['entry'] == 'save' else case['vodId'])
                if fields != wanted:
                    failures.append(dict(case=case['name'], field='dao.get.binds', actual=fields, expected=wanted))
    return failures, assertions


def mutation(tree, kind):
    changed = dict(tree)
    text = tree[FACADE]
    methods = collect.checked_blocks(text)
    save = next(s for s in methods if s.startswith('saveHistory('))
    get = next(s for s in methods if s.startswith('getVodInfo('))
    remove = next(s for s in methods if s.startswith('removeSameNameVodRecords('))
    signature = get if kind == 'history-propagate-caught-json-error' else remove if kind == 'history-delete-same-name-across-source' else save
    body = methods[signature]
    if kind == 'history-drop-playback-json-field':
        anchor = '    .registers 6'
        replacement = anchor + '\n    const-wide/16 v0, 0x0\n    iput-wide v0, p3, Lcom/github/tvbox/osc/bean/VodInfo;->playPosition:J'
    elif kind == 'history-ignore-history-merge':
        anchor, replacement = '    if-eqz v0, :cond_13', '    goto :cond_13'
    elif kind == 'history-collapse-api-source-vod-key':
        anchor = 'invoke-interface {p0, p1, p2, v0}, L' + P + 'VodRecordDao;->getVodRecord'
        replacement = anchor.replace('p1, p2, v0', 'p1, p1, v0')
    elif kind == 'history-delete-same-name-across-source':
        anchor = '    invoke-static {v0, v2}, Landroid/text/TextUtils;->equals(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Z\n\n    move-result v2'
        replacement = '    const/4 v2, 0x1'
    elif kind == 'history-propagate-caught-json-error':
        anchor = '    invoke-virtual {p0}, Ljava/lang/Throwable;->printStackTrace()V'
        replacement = '    throw p0'
    elif kind == 'history-null-to-empty':
        anchor = '    .registers 6'
        replacement = anchor + '\n    if-nez p1, :mut_api\n    const-string p1, ""\n    :mut_api\n    if-nez p2, :mut_source\n    const-string p2, ""\n    :mut_source'
    else:
        raise ValueError('Unknown history mutation: ' + kind)
    require(body.count(anchor) == 1, 'History mutation anchor differs: ' + kind)
    changed[FACADE] = text.replace(body, body.replace(anchor, replacement))
    require(changed[FACADE] != text, 'History mutation did not land')
    return changed
