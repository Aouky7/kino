#!/usr/bin/env python3
"""Independent SourceBean model replay against actual reference/candidate DEX."""
from __future__ import annotations
import argparse, hashlib, importlib.util, json, os, re, signal, subprocess, sys, zipfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compatibility_check as compat
import core_collect_check as collect

require, sha = compat.require, compat.sha
OWNER = 'com/github/tvbox/osc/bean/SourceBean'
REFERENCE_SHA = 'a6e1c2d6877cf711adcc4374e8600cffe4ef737a42f7881c53fb31c817eb2051'
FIELDS = ('api','categories','category','changeable','clickSelector','ext','filterable','genre','header','hide','indexs','jar','key','name','playerType','playerUrl','push','quickSearch','searchable','style','timeout','type')
STRING_FIELDS = ('api','category','clickSelector','ext','genre','header','jar','key','name','playerUrl','style')
INT_FIELDS = ('changeable','filterable','hide','indexs','playerType','push','quickSearch','searchable','timeout','type')
GETTERS = ('getApi','getCategories','getCategory','getClickSelector','getExt','getGenre','getHeader','getHide','getIndexs','getJar','getKey','getName','getPlayTimeoutSeconds','getPlayerUrl','getStyle','getType','isPush','isSearchable')
SETTERS = ('setApi','setCategories','setCategory','setChangeable','setClickSelector','setExt','setFilterable','setGenre','setHeader','setHide','setIndexs','setJar','setKey','setName','setPlayerType','setPlayerUrl','setPush','setQuickSearch','setSearchable','setStyle','setTimeout','setType')
NEGATIVE_CASES = (
    ('sourcebean-null-string-not-safe', ('null-strings', 'setter-null')),
    ('sourcebean-timeout-no-lower-clamp', ('timeout-1', 'timeout-4')),
    ('sourcebean-timeout-no-upper-clamp', ('timeout-61', 'timeout-2147483647')),
    ('sourcebean-timeout-zero-default', ('timeout-0', 'timeout-neg1')),
    ('sourcebean-push-agent-fallback', ('push-2-push_agent',)),
    ('sourcebean-searchable-nonzero', ('search-2', 'search-neg1')),
)
NEGATIVES = tuple(name for name, _ in NEGATIVE_CASES)
# Only these observed empty synthetic owners are renamed; SourceBean is unchanged.
DEX2JAR_MARKERS = tuple('com/github/tvbox/osc/'+name+'-IA' for name in (
    'player/danmu/DanmuEffect', 'player/danmu/FrameLanes', 'util/AppManager',
    'util/LocalConfigSources', 'util/WebSniffRules', 'viewmodel/SourceViewModel'))
GSON_PACKAGE_MARKERS = tuple('com/google/gson/'+suffix+'package-info' for suffix in (
    '', 'annotations/', 'internal/', 'reflect/', 'stream/'))


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module); return module


def blocks(text):
    return {x.splitlines()[0].rsplit(' ', 1)[-1]: x for x in compat.METHODS.findall(text)}


def decls(text): return [x.splitlines()[0] for x in compat.METHODS.findall(text)]


def read_tree(tree):
    return {p.relative_to(tree).with_suffix('').as_posix(): p.read_text() for p in tree.rglob('*.smali')}


def jar_classes(path):
    with zipfile.ZipFile(path) as archive:
        names = [name[:-6] for name in archive.namelist() if name.endswith('.class')]
    require(len(names) == len(set(names)), 'Duplicate converted class entry: '+str(path))
    return set(names)


def check_jar_classes(path, expected):
    require(jar_classes(path) == set(expected), 'Converted class set differs: '+str(path))


def converted_inventory(tree):
    mapping = {}
    for owner in DEX2JAR_MARKERS + GSON_PACKAGE_MARKERS:
        if owner not in tree: continue
        lines = [line.strip() for line in tree[owner].splitlines()
                 if line.strip() and not line.lstrip().startswith(('#', '.source'))]
        flags = 'interface abstract synthetic' if owner in GSON_PACKAGE_MARKERS else 'public abstract synthetic'
        require(lines == ['.class '+flags+' L'+owner+';',
                          '.super Ljava/lang/Object;'], 'Nonempty dex2jar marker: '+owner)
        renamed = owner.replace('-', '_')
        require(renamed not in tree, 'dex2jar marker name collision: '+owner)
        mapping[owner] = renamed
    return {mapping.get(owner, owner) for owner in tree}, mapping


def check_no_shadows(classes, gson, json_jar):
    require(not (classes/(OWNER+'.class')).exists()
            and not (classes/'com/google/gson/Gson.class').exists(), 'Target shadow in harness')
    require(OWNER not in jar_classes(gson) and OWNER not in jar_classes(json_jar)
            and 'com/google/gson/Gson' not in jar_classes(json_jar), 'Target shadow in dependency')


def copy_owner(tree, owner, out):
    require(owner in tree, 'Missing actual owner: ' + owner)
    path = out / (owner + '.smali'); path.parent.mkdir(parents=True, exist_ok=True); path.write_text(tree[owner])


def fixtures(root):
    root.mkdir(parents=True, exist_ok=False)
    full = {'api':'https://fixture.invalid/api','categories':['电影','剧集','🧩'],'category':'影视','changeable':1,
            'clickSelector':'.card a','ext':'ext-fixture','filterable':1,'genre':'movie','header':'{"X-Test":"fixture"}',
            'hide':0,'indexs':2,'jar':'jar-fixture','key':'fixture-source','name':'Fixture Source','playerType':1,
            'playerUrl':'https://fixture.invalid/player','push':0,'quickSearch':1,'searchable':1,'style':'compact','timeout':30,'type':0}
    cases = []
    def add(name, obj, operation='parse'):
        path = root / (name + '.json'); raw = json.dumps(obj, ensure_ascii=False, separators=(',', ':')); path.write_text(raw + '\n')
        cases.append(dict(name=name, raw=raw, operation=operation, path=str(path)))
    add('constructor-defaults', {}, operation='construct')
    add('full', full)
    add('setter-values', dict(full, changeable=0, filterable=2, hide=3, indexs=4,
        playerType=-1, push=2, quickSearch=-1, searchable=-1, timeout=61, type=3), operation='set-values')
    add('primitive-null-defaults', {key:None for key in INT_FIELDS})
    add('minimal-old', {'key':'old','name':'Old','api':'https://old.invalid/api','ext':'legacy'})
    add('unknown-fields', dict(full, legacyType='old', sort='unused', unused={'x':1}))
    add('null-strings', {k:(None if k in STRING_FIELDS else full.get(k, 0)) for k in FIELDS})
    add('empty-strings', {k:('' if k in STRING_FIELDS else full.get(k, 0)) for k in FIELDS})
    add('missing-fields', {'key':'missing','name':'Missing','api':'https://missing.invalid'})
    add('categories-null', dict(full, categories=None))
    add('categories-empty', dict(full, categories=[]))
    add('categories-one', dict(full, categories=['one']))
    add('categories-many', dict(full, categories=['a','b','c','🧩']))
    add('quoted-numeric-coercion', dict(full, timeout='17', searchable='2', push='1'))
    add('boolean-string-coercion', dict(full, api=True, key=False))
    add('boolean-int-rejected', dict(full, timeout=True))
    for timeout in (-2147483648,-1,0,1,4,5,6,30,59,60,61,2147483647):
        add('timeout-' + str(timeout).replace('-','neg'), dict(full, timeout=timeout))
    for push in (0,1,2,-1):
        for key in ('','push_agent','fixture-source'):
            add('push-' + str(push).replace('-','neg') + '-' + (key or 'empty'), dict(full, push=push, key=key))
    for searchable in (0,1,2,-1):
        add('search-' + str(searchable).replace('-','neg'), dict(full, searchable=searchable))
    add('setter-null', {}, operation='set-null')
    add('setter-null-categories', {}, operation='set-null-categories')
    for mask in range(1,17):
        obj = dict(full)
        for i,k in enumerate(STRING_FIELDS):
            if mask & (1 << (i % 4)): obj[k] = None
        add('string-mask-' + str(mask), obj)
    require(len({x['name'] for x in cases}) == len(cases), 'Duplicate SourceBean fixture')
    return cases


class Runner:
    def __init__(self, settings, work):
        self.settings, self.work, self.commands = settings, work, []
        self.tools, self.env = settings['tools'], dict(os.environ)
        java = Path(self.tools['java']).resolve(); home = java.parent.parent
        self.java = java
        self.env.update(JAVA_HOME=str(home), PATH=str(java.parent)+os.pathsep+os.environ.get('PATH',''),
            TMPDIR=str(work/'tmp'), PYTHONDONTWRITEBYTECODE='1',
            JAVA_TOOL_OPTIONS='-Djava.io.tmpdir="'+str(work/'tmp')+'"',
            LD_LIBRARY_PATH=str(home/'lib')+os.pathsep+str(home/'lib/server')+os.pathsep+os.environ.get('LD_LIBRARY_PATH',''))
        self.env.pop('_JAVA_OPTIONS',None); self.env.pop('JDK_JAVA_OPTIONS',None)
    def run(self,args,label,expected=0):
        require(bool(re.fullmatch(r'[A-Za-z0-9_-]+', label)), 'Invalid log label')
        args=list(map(str,args))
        if args[0] == str(self.tools['java']): args[0] = str(self.java)
        process=subprocess.Popen(args,cwd=ROOT,env=self.env,text=True,stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=compat.cpu_limit)
        timed_out=False
        try:
            output,_=process.communicate(timeout=compat.COMMAND_SECONDS)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid,signal.SIGKILL)
            output,_=process.communicate(); timed_out=True
        log=self.work/'logs'/(str(len(self.commands))+'-'+label+'.log')
        log.write_text('$ '+repr(args)+'\n'+output+'\n[exit code: '+str(process.returncode)+']\n')
        self.commands.append(dict(label=label,exitCode=process.returncode,log=str(log),timedOut=timed_out))
        require(not timed_out,'Command timeout; process group terminated: '+label+'; see '+str(log))
        require(process.returncode==expected,'Command failed: '+label+'; see '+str(log))
        require('There is already a label' not in output and not re.search(r'\[\d+,\d+\]', output),
                'Assembler diagnostic: '+label+'; see '+str(log))
        return output
    def disassemble(self,dex,out,label):
        self.run([self.tools['baksmali'],'disassemble',dex,'-o',out,'-j','2'],label)
        return read_tree(Path(out))
    def convert(self,tree,out,label):
        dex=out/'selected.dex'; self.run([self.tools['smali'],'assemble',tree,'-o',dex,'-j','2'],label+'-smali')
        converted=out/'converted.jar'; self.run([self.tools['bash'],self.tools['dex2jar'],'--force','-o',converted,dex],label+'-dex2jar')
        expected, _ = converted_inventory(read_tree(Path(tree)))
        require(not list(out.glob('*error*.zip')), 'dex2jar error archive: '+label)
        check_jar_classes(converted, expected)
        jar = self.run_frame(converted,out/'actual.jar')
        check_jar_classes(jar, expected)
        return jar
    def run_frame(self,converted,out):
        self.run([self.java,'-cp',self.frame_cp,'FrameFix',converted,out],'frames')
        return out


def extract_gson(runner, apk, out):
    out.mkdir(parents=True, exist_ok=False); dex=out/'classes2.dex'
    with zipfile.ZipFile(apk) as z: dex.write_bytes(z.read('classes2.dex'))
    classes=[x.strip().rstrip(';').lstrip('L') for x in runner.run([runner.tools['baksmali'],'list','classes',str(dex)],'list-gson').splitlines() if x.startswith('Lcom/google/gson/')]
    require(classes,'No actual Gson classes found')
    tree=out/'smali'; tree.mkdir()
    runner.run([runner.tools['baksmali'],'disassemble',dex,'--classes',
                ','.join('L'+owner+';' for owner in classes),'-o',tree,'-j','2'],'gson-select')
    all_classes=read_tree(tree)
    require(set(all_classes)==set(classes),'Gson selected owner set differs')
    selected=out/'selected-smali'; selected.mkdir()
    for c in classes: copy_owner(all_classes,c,selected)
    return runner.convert(selected,out,'gson')


def actual(runner, dex, out, mutated_tree=None):
    out.mkdir(parents=True, exist_ok=False)
    if mutated_tree is not None:
        all_classes = mutated_tree
    else:
        all_tree=out/'all-smali'; all_classes=runner.disassemble(dex,all_tree,'core-all')
    require(OWNER in all_classes, 'Missing SourceBean owner')
    target_dex = out/'selected.dex'
    if mutated_tree is None:
        target_dex.write_bytes(Path(dex).read_bytes())
        source_tree = out/'all-smali'
        source_text = all_classes[OWNER]
    else:
        source_tree=out/'mutated-smali'; source_tree.mkdir(); copy_owner(mutated_tree,OWNER,source_tree)
        source_text=mutated_tree[OWNER]
        runner.run([runner.tools['smali'],'assemble',source_tree,'-o',target_dex,'-j','2'],'mutant-smali')
    converted=out/'converted.jar'
    runner.run([runner.tools['bash'],runner.tools['dex2jar'],'--force','-o',converted,target_dex],'full-dex2jar')
    expected, renamed = converted_inventory(all_classes) if mutated_tree is None else ({OWNER}, {})
    require(not list(out.glob('*error*.zip')), 'dex2jar error archive')
    check_jar_classes(converted, expected)
    jar=runner.run_frame(converted,out/'actual.jar')
    check_jar_classes(jar, expected)
    with zipfile.ZipFile(jar) as z:
        class_sha=hashlib.sha256(z.read(OWNER+'.class')).hexdigest()
    return dict(jar=jar,owners=[OWNER],origin={OWNER:dict(smaliPath=str(source_tree/(OWNER+'.smali')),
        smaliSha256=sha(source_tree/(OWNER+'.smali')),methodDeclarations=decls(source_text),
        fullClassUntrimmed=True,classBytecodeSha256=class_sha)},actualJarSha256=sha(jar),
        selectedDexSha256=sha(target_dex),fullDexSha256=sha(dex) if mutated_tree is None else None,
        allClasses=all_classes,completeDexReplay=mutated_tree is None,
        convertedOwners=sorted(expected),convertedClassCount=len(expected),
        renamedEmptyMarkers=renamed)


def abi(text):
    return collect.sourcebean_abi(text)


def static_gate(reference, candidate, calibration=False):
    # build.13 final tree: 512 owners. build.20 phase-2 chain prefix-02: 525 owners.
    require(len(reference) == len(candidate) and len(reference) in (512, 525)
            and set(reference) == set(candidate),
            'SourceBean core owner set/count differs')
    require(OWNER in reference, 'Frozen SourceBean owner is missing')
    search_owner = collect.SEARCH_VIEW_MODEL
    callbacks = {owner: collect.search_owner_delta(reference[owner], candidate[owner], allowed)
                 for owner, allowed in collect.SEARCH_CALLBACKS.items() if owner in reference}
    appdata = {owner: collect.search_owner_delta(reference[owner], candidate[owner], allowed)
               for owner, allowed in collect.APPDATA_MIGRATED.items() if owner in reference}
    historyhelper = {owner: collect.search_owner_delta(reference[owner], candidate[owner], allowed)
                     for owner, allowed in collect.HISTORYHELPER_MIGRATED.items() if owner in reference}
    roomdata = {owner: collect.search_owner_delta(reference[owner], candidate[owner], allowed)
                for owner, allowed in collect.ROOMDATA_MIGRATED.items() if owner in reference}
    vodinfo = (collect.search_owner_delta(reference[collect.VODINFO], candidate[collect.VODINFO],
                                          collect.VODINFO_METHODS, 'VodInfo')
               if collect.VODINFO in reference else [])
    changed = sorted(owner for owner in reference if reference[owner] != candidate[owner]
                     and owner not in collect.APPDATA_MIGRATED
                     and owner not in collect.HISTORYHELPER_MIGRATED
                     and owner not in collect.ROOMDATA_MIGRATED
                     and owner != collect.VODINFO)
    require(all(reference[owner] == candidate[owner] for owner in reference
                if owner not in (OWNER, search_owner, *collect.SEARCH_CALLBACKS,
                                 *collect.APPDATA_MIGRATED, *collect.HISTORYHELPER_MIGRATED,
                                 *collect.ROOMDATA_MIGRATED, collect.VODINFO)),
            'A non-SourceBean core owner changed')
    search_changed = (collect.search_owner_delta(reference[search_owner], candidate[search_owner])
                      if search_owner in reference else [])
    require(abi(reference[OWNER]) == abi(candidate[OWNER]), 'SourceBean ABI changed')
    require((changed == [] if calibration else OWNER in changed
             and set(changed) <= {OWNER, search_owner, *collect.SEARCH_CALLBACKS}),
            'SourceBean changed-owner set differs')
    return dict(status='PASS', referenceClassCount=len(reference), candidateClassCount=len(candidate),
                comparedClassCount=len(reference), nonTargetOwnerCount=len(reference)-1,
                changedExistingOwners=changed, candidateAddedOwners=[], owner=OWNER,
                vodInfoOwner=collect.VODINFO,
                vodInfoOwnerChanged=collect.VODINFO in reference
                and reference[collect.VODINFO] != candidate[collect.VODINFO],
                vodInfoChangedMethods=vodinfo,
                vodInfoChangedMethodsWithinContract=set(vodinfo) <= collect.VODINFO_METHODS,
                searchOwner=search_owner, searchOwnerChanged=search_owner in changed,
                searchChangedMethods=search_changed,
                searchCallbackChangedMethods=callbacks,
                appDataChangedMethods=appdata,
                historyHelperChangedMethods=historyhelper,
                roomDataChangedMethods=roomdata,
                modelAbiPreserved=True, fieldCount=22, methodCount=42)


def mutate(tree, kind):
    changed=dict(tree); text=tree[OWNER]; methods=blocks(text)
    if kind=='sourcebean-null-string-not-safe':
        body=methods['safeString(Ljava/lang/String;)Ljava/lang/String;']; old='    const-string p0, ""'; new='    const/4 p0, 0x0'; require(body.count(old)==1,'safeString anchor missing'); body=body.replace(old,new)
    elif kind=='sourcebean-timeout-no-lower-clamp':
        body=methods['getPlayTimeoutSeconds()I']; old='    invoke-static {v0, p0}, Ljava/lang/Math;->max(II)I'; new='    invoke-static {v0, p0}, Ljava/lang/Math;->min(II)I'; require(body.count(old)==1,'timeout lower anchor missing'); body=body.replace(old,new)
    elif kind=='sourcebean-timeout-no-upper-clamp':
        body=methods['getPlayTimeoutSeconds()I']; old='    invoke-static {v0, p0}, Ljava/lang/Math;->min(II)I'; new='    invoke-static {v0, p0}, Ljava/lang/Math;->max(II)I'; require(body.count(old)==1,'timeout upper anchor missing'); body=body.replace(old,new)
    elif kind=='sourcebean-timeout-zero-default':
        body=methods['getPlayTimeoutSeconds()I']; old='    const/16 p0, 0xf'; new='    const/4 p0, 0x0'; require(body.count(old)==1,'timeout default anchor missing'); body=body.replace(old,new)
    elif kind=='sourcebean-push-agent-fallback':
        body=methods['isPush()Z']; old='    const-string v0, "push_agent"'; new='    const-string v0, "not_push_agent"'; require(body.count(old)==1,'push anchor missing'); body=body.replace(old,new)
    elif kind=='sourcebean-searchable-nonzero':
        body=methods['isSearchable()Z']; old='    if-eqz p0, :cond_6'; new='    if-nez p0, :cond_6'; require(body.count(old)==1,'search anchor missing'); body=body.replace(old,new)
    else: raise ValueError('Unknown mutation '+kind)
    target = {'sourcebean-null-string-not-safe':'safeString(Ljava/lang/String;)Ljava/lang/String;',
              'sourcebean-timeout-no-lower-clamp':'getPlayTimeoutSeconds()I',
              'sourcebean-timeout-no-upper-clamp':'getPlayTimeoutSeconds()I',
              'sourcebean-timeout-zero-default':'getPlayTimeoutSeconds()I',
              'sourcebean-push-agent-fallback':'isPush()Z',
              'sourcebean-searchable-nonzero':'isSearchable()Z'}[kind]
    changed[OWNER]=text.replace(methods[target],body)
    return changed


def oracle(case):
    obj=json.loads(case['raw']); fields={}
    for k in FIELDS:
        if k in obj and not (k in INT_FIELDS and obj[k] is None): fields[k]=obj[k]
        elif k=='changeable': fields[k]=1
        else: fields[k]=None if k in STRING_FIELDS or k=='categories' else 0
    if case['operation'].startswith('set-null'):
        for key in STRING_FIELDS: fields[key]=''
    for key in STRING_FIELDS:
        value=fields[key]
        if isinstance(value,bool): fields[key]=str(value).lower()
        elif isinstance(value,(int,float)): fields[key]=str(value)
    for key in INT_FIELDS:
        value=fields[key]
        if isinstance(value,bool): return dict(exception='com.google.gson.JsonSyntaxException')
        if isinstance(value,str): fields[key]=int(value)
    getter_fields={'getApi':'api','getCategory':'category','getClickSelector':'clickSelector',
        'getExt':'ext','getGenre':'genre','getHeader':'header','getHide':'hide',
        'getIndexs':'indexs','getJar':'jar','getKey':'key','getName':'name',
        'getPlayerUrl':'playerUrl','getStyle':'style','getType':'type'}
    getter={name: ('' if fields[key] is None else fields[key]) for name,key in getter_fields.items()}
    timeout=fields['timeout'] or 0
    getter['getPlayTimeoutSeconds']=15 if timeout<=0 else max(5,min(60,timeout))
    getter['isSearchable']=fields['searchable']!=0
    getter['isPush']=fields['push']==1 or getter['getKey']=='push_agent'
    getter['getCategories']=fields['categories']
    serialized={key:value for key,value in fields.items() if value is not None}
    return dict(fields=fields,getter=getter,serialized=serialized)


def behavior_view(observation):
    if observation.get('exception'):
        return dict(name=observation['name'],exception=observation['exception'])
    return dict(name=observation['name'],fields=observation['fields'],getter=observation['getter'],
                roundTripFields=observation['roundTripFields'],roundTripGetter=observation['roundTripGetter'],
                serialized=json.loads(observation['serialized']))


def check_provenance(side, observations, gson):
    target=str(Path(side['jar']).resolve()); gson=str(Path(gson).resolve())
    require(observations and all(row.get('targetCodeSource')==target
        and row.get('gsonCodeSource')==gson and row.get('isolatedPlatformParent') is True
        for row in observations),'SourceBean/Gson classloader origin differs')


def run_side(runner,side,gson,json_jar,cases,work):
    work.mkdir(parents=True,exist_ok=False)
    fixture_path=work/'fixtures.json'
    fixture_path.write_text(json.dumps(cases,ensure_ascii=False)+'\n')
    output=work/'observations.json'
    classpath=os.pathsep.join([str(runner.work/'harness-classes'),str(json_jar)])
    runner.run([runner.java,'-ea','-Xmx512m','-cp',classpath,'SourceBeanHarness',
                side['jar'],gson,json_jar,fixture_path,output],'sourcebean-jvm')
    return json.loads(output.read_text()),output


def check_observations(cases, obs):
    require(len(cases)==len(obs),'Observation count differs'); failures=[]
    for case,actual in zip(cases,obs):
        expected=oracle(case); name=case['name']
        require(actual.get('name') == name, 'Observation order/name differs: '+name)
        if 'exception' in expected:
            if actual.get('exception')!=expected['exception']:
                failures.append(dict(case=name,field='exception',actual=actual.get('exception'),expected=expected['exception']))
            continue
        if actual.get('exception'):
            failures.append(dict(case=name,field='exception',actual=actual['exception'],expected=None))
            continue
        for field,wanted in (('fields',expected['fields']),('getter',expected['getter']),
                             ('roundTripFields',expected['fields']),('roundTripGetter',expected['getter'])):
            got=actual.get(field)
            if not isinstance(got,dict) or set(got)!=set(wanted):
                failures.append(dict(case=name,field=field+'.keys',actual=sorted(got) if isinstance(got,dict) else None,expected=sorted(wanted)))
                continue
            for key,value in wanted.items():
                if got[key]!=value or type(got[key]) is not type(value):
                    failures.append(dict(case=name,field=field+'.'+key,actual=got[key],expected=value))
        try: serialized=json.loads(actual.get('serialized','null'))
        except (TypeError,ValueError): serialized=None
        if serialized!=expected['serialized']:
            failures.append(dict(case=name,field='serialized',actual=serialized,expected=expected['serialized']))
    return failures


def main(argv=None):
    parser=argparse.ArgumentParser()
    parser.add_argument('--reference-core',required=True,type=Path)
    parser.add_argument('--candidate-core',required=True,type=Path)
    parser.add_argument('--work',required=True,type=Path)
    parser.add_argument('--report',required=True,type=Path)
    parser.add_argument('--config',type=Path)
    parser.add_argument('--expected-reference-sha256',
                        help='Expected reference core SHA-256; overrides the frozen constant for phase-2 replay')
    args=parser.parse_args(argv)
    ref,can,work,report=(getattr(args,name).resolve() for name in
                         ('reference_core','candidate_core','work','report'))
    require(work.parent==Path('/tmp') and work.name.startswith('rev-kore-sourcebean-'),
            'Runner work belongs in a new /tmp/rev-kore-sourcebean-* directory')
    require(ROOT/'out' in report.parents,'Runner report belongs under out/')
    require(work!=report and work not in report.parents and report not in work.parents,
            'Work and report must be disjoint')
    require(ref!=report and can!=report and all(work!=path and work not in path.parents for path in (ref,can)),
            'Outputs must not overlap either core input')
    require(not work.exists() and not report.exists(),'Work/report must be new')
    result=dict(status='FAIL',calibrationOnly=False,
        referenceCore=dict(path=str(ref)),candidateCore=dict(path=str(can)),
        deviceTestsExecuted=False,networkExecuted=False,androidArtExecuted=False,
        boundaries=['Reference and candidate behavior execute from complete actual core DEX conversions.',
                    'The target SourceBean class and pinned Gson are checked by CodeSource on isolated JVM loaders.',
                    'Six negative controls assemble separate SourceBean-only mutants from the frozen reference.',
                    'No SourceViewModel, ApiConfig, LocalConfigSources, network, SAF or device execution.'])
    runner=None
    try:
        require(ref.is_file() and can.is_file(),'Core inputs missing: '+str(ref)+' / '+str(can))
        ref_sha,can_sha=sha(ref),sha(can)
        result['referenceCore']['sha256']=ref_sha
        result['candidateCore']['sha256']=can_sha
        require(ref_sha==(args.expected_reference_sha256 or REFERENCE_SHA),'Reference identity differs')
        calibration=ref_sha==can_sha
        result['calibrationOnly']=calibration
        work.mkdir(parents=True); (work/'logs').mkdir(); (work/'tmp').mkdir()
        settings=load(ROOT/'tools/build.py','sourcebean_build').load_settings(args.config)
        runner=Runner(settings,work)
        runner.inputsAndTools=collect.check_tools(settings)
        host=settings['inputs']['host']
        host_sha=sha(host)
        require(host_sha==settings['manifest']['inputs']['host']['sha256'],'Pinned host input changed')
        runner.inputsAndTools['inputs/host']=dict(path=str(host),sha256=host_sha)
        source_names=['host/tests/core_sourcebean_check.py','host/tests/core_sourcebean_jvm/SourceBeanHarness.java',
                      'host/tests/jvm/FrameFix.java','host/tests/compatibility_check.py',
                      'host/tests/core_collect_check.py','tools/build.py']
        source_hashes={name:sha(ROOT/name) for name in source_names}
        asm=settings['dex2jarLibraries']/'asm-9.5.jar'
        frame=work/'frame'; frame.mkdir()
        runner.run([runner.tools['javac'],'--release','8','-cp',asm,'-d',frame,HERE/'jvm/FrameFix.java'],'frame')
        runner.frame_cp=os.pathsep.join([str(frame),str(asm)])
        ref_side=actual(runner,ref,work/'reference')
        can_side=actual(runner,can,work/'candidate')
        require(ref_side['completeDexReplay'] and can_side['completeDexReplay']
                and ref_side['fullDexSha256']==ref_sha and can_side['fullDexSha256']==can_sha,
                'Reference/candidate replay did not consume the exact complete DEX bytes')
        result['actualCoreOrigins']={name:{key:str(value) if isinstance(value,Path) else value
            for key,value in side.items() if key!='allClasses'}
            for name,side in [('reference',ref_side),('candidate',can_side)]}
        result['sourceBeanBaseline']=static_gate(ref_side['allClasses'],can_side['allClasses'],calibration)
        result['inputsAndTools']=runner.inputsAndTools
        gson=extract_gson(runner,host,work/'gson')
        json_jar=settings['libraries']['json']
        gson_tree=read_tree(work/'gson/selected-smali')
        gson_expected,gson_renamed=converted_inventory(gson_tree)
        result['actualGson']=dict(path=str(gson),sha256=sha(gson),
            sourceDexSha256=sha(work/'gson/classes2.dex'),sourceClassCount=len(gson_tree),
            convertedClassCount=len(gson_expected),convertedOwners=sorted(gson_expected),
            renamedEmptyMarkers=gson_renamed)
        source=work/'harness-src'; source.mkdir()
        harness=source/'SourceBeanHarness.java'
        harness.write_text((HERE/'core_sourcebean_jvm/SourceBeanHarness.java').read_text())
        harness_classes=work/'harness-classes'; harness_classes.mkdir()
        runner.run([runner.tools['javac'],'--release','8','-encoding','UTF-8','-cp',json_jar,
                    '-d',harness_classes,harness],'harness')
        check_no_shadows(harness_classes,gson,json_jar)
        result['noTargetShadows']=True
        cases=fixtures(work/'fixtures')
        result.update(caseCount=len(cases),stepCount=len(cases),fixtureInventory=[
            dict(name=case['name'],path=case['path'],sha256=sha(case['path'])) for case in cases])
        normalized={}; failures=[]; result['behaviorObservations']={}
        for name,side in [('reference',ref_side),('candidate',can_side)]:
            observations,path=run_side(runner,side,gson,json_jar,cases,work/('replay-'+name))
            check_provenance(side,observations,gson)
            failures.extend(dict(row,side=name) for row in check_observations(cases,observations))
            normalized[name]=[behavior_view(row) for row in observations]
            result['behaviorObservations'][name]=dict(observations=str(path),observationsSha256=sha(path),
                normalized=normalized[name],targetCodeSource=str(Path(side['jar']).resolve()),
                gsonCodeSource=str(Path(gson).resolve()),isolatedPlatformParent=True)
        differences=[dict(case=left['name'],reference=left,candidate=right)
                     for left,right in zip(normalized['reference'],normalized['candidate']) if left!=right]
        result['independentExpected']=dict(status='PASS' if not failures else 'FAIL',failures=failures)
        result['differential']=dict(status='PASS' if not differences else 'FAIL',differences=differences)
        require(not failures and not differences,'SourceBean oracle/differential failed')
        selections=NEGATIVE_CASES
        result['negativeControlResults']=[]
        for kind,selected in selections:
            mutant=actual(runner,ref,work/('mutant-'+kind),mutate(ref_side['allClasses'],kind))
            chosen=[case for case in cases if case['name'] in selected]
            require({case['name'] for case in chosen}==set(selected),'Negative-control fixtures missing: '+kind)
            observations,path=run_side(runner,mutant,gson,json_jar,chosen,work/('replay-'+kind))
            check_provenance(mutant,observations,gson)
            errors=check_observations(chosen,observations)
            row=dict(name=kind,detected=bool(errors),failures=errors,observations=str(path),
                observationsSha256=sha(path),selectedDexSha256=mutant['selectedDexSha256'],
                actualJarSha256=mutant['actualJarSha256'],sourceCoreSha256=ref_sha,
                evidenceType='actual-bytecode behavior',candidateDexMutated=False)
            result['negativeControlResults'].append(row)
            require(row['detected'],'SourceBean mutation escaped: '+kind)
        result['negativeControls']=dict(status='PASS',count=len(selections),
            names=[name for name,_ in selections],allDetected=all(row['detected'] for row in result['negativeControlResults']))
        result['sourceBeanSource']=dict(dynamicCandidateDexSha256=can_sha,dynamicCandidateUnmodified=True,
                                        completeDexReplay=True,staticProjectionOnly=False)
        result['sourceHashes']=source_hashes
        require({name:sha(ROOT/name) for name in source_names}==source_hashes,
                'SourceBean harness source changed during replay')
        for row in runner.inputsAndTools.values():
            path=Path(row['path'])
            if path.is_file():
                require(sha(path)==row['sha256'],'Runner input/tool identity changed: '+str(path))
            else:
                jars=sorted(path.glob('*.jar'))
                digest=hashlib.sha256(b''.join(p.name.encode()+b'\0'+bytes.fromhex(sha(p)) for p in jars)).hexdigest()
                require(len(jars)==row['jarCount'] and digest==row['sha256'],
                        'Runner library inventory changed: '+str(path))
        require(sha(ref)==ref_sha and sha(can)==can_sha,'Core input changed during replay')
        result['status']='CALIBRATION' if calibration else 'PASS'
    except Exception as error:
        result['error']=type(error).__name__+': '+str(error)
        raise
    finally:
        result['commands']=runner.commands if runner else []
        report.parent.mkdir(parents=True,exist_ok=True)
        report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({key:result.get(key) for key in ('status','caseCount','stepCount')},ensure_ascii=False))
    return 0

if __name__=='__main__':
    try: raise SystemExit(main())
    except (ValueError,RuntimeError,OSError) as e: print('CORE_SOURCEBEAN_CHECK_FAILED: '+str(e),file=sys.stderr); raise SystemExit(1)
