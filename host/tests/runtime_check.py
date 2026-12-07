#!/usr/bin/env python3
"""Compare actual primary-DEX UI/extension runtime entries with explicit boundaries."""
from __future__ import annotations
import argparse
import importlib.util
import json
import os
from pathlib import Path
import sys
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compatibility_check import ROOT, HOST_SHA, METHODS, Runner, dependencies, require, sha

REFERENCE_SHA = '0108c099252d322f5fc647c92b0bad1e3d9f840dbe3d3fb4754804b730c50d8d'
TARGETS = ('com/github/tvbox/osc/mobile/plugins/MobileUiPlugins',
           'com/github/tvbox/osc/mobile/extension/MobileExtensions')
COMMON = ('com/github/tvbox/osc/mobile/plugins/MobileUiPlugin',
          'com/github/tvbox/osc/mobile/extension/MobileExtension',
          'com/github/tvbox/osc/mobile/extension/$$ExternalSynthetic$kp$10568abc73946900b2c07a1336c60c6f')
STUBS = {
'android/util/Log.java': '''package android.util;
import test.runtime.Trace;
public final class Log {
 public static int e(String tag,String text,Throwable error) {
  Trace.logs.add(error.getClass().getName());
  Trace.events.add("log:"+text);
  Trace.raise(Trace.logError);return 0;
 }
}''',
'com/github/tvbox/osc/mobile/MainActivity.java': '''package com.github.tvbox.osc.mobile;
public final class MainActivity {}''',
'com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap.java': '''package com.github.tvbox.osc.mobile.bootstrap;
import java.util.*;import test.runtime.Trace;
public final class CapabilityBootstrap {
 public static boolean available=true;
 public static Set<String> ids=new LinkedHashSet<>();
 public static Throwable hasError,idsError;
 public static boolean hasCapability(String id) {
  Trace.events.add("has:"+id);Trace.raise(hasError);return available;
 }
 public static Set<String> extensionIds() {
  Trace.events.add("ids");Trace.raise(idsError);return ids;
 }
}''',
'com/github/tvbox/osc/mobile/security/ReleaseIntegrity.java': '''package com.github.tvbox.osc.mobile.security;
import java.util.*;import test.runtime.Trace;
public final class ReleaseIntegrity {
 public static final ReleaseIntegrity INSTANCE=new ReleaseIntegrity();
 public static String entry="RuntimeHarness$UiGood";
 public static Throwable entryError;
 public static final Map<String,Throwable> errors=new LinkedHashMap<>();
 public static final List<String> required=new ArrayList<>();
 public static void requireCapability(String id) {
  Trace.events.add("require:"+id);required.add(id);Trace.raise(errors.get(id));
 }
 public String uiEntry() {Trace.events.add("entry");Trace.raise(entryError);return entry;}
}''',
'com/github/tvbox/osc/mobile/extension/ExtensionRegistry.java': '''package com.github.tvbox.osc.mobile.extension;
import java.util.*;import test.runtime.Trace;
public final class ExtensionRegistry {
 public static final List<ExtensionRegistry> created=new ArrayList<>();
 public static final List<List<String>> merges=new ArrayList<>();
 public static int failConstruction;
 public static Throwable constructorError,mergeError;
 public final List<String> items=new ArrayList<>();
 public ExtensionRegistry() {
  int index=created.size()+1;Trace.events.add("registry:"+index);
  if(index==failConstruction)Trace.raise(constructorError);
  created.add(this);
 }
 public void addAll$app_mobile(ExtensionRegistry value) {
  Trace.events.add("merge:"+String.join(",",value.items));
  merges.add(new ArrayList<>(value.items));Trace.raise(mergeError);items.addAll(value.items);
 }
}''',
 'test/runtime/Trace.java': '''package test.runtime;
import java.util.*;import com.github.tvbox.osc.mobile.extension.ExtensionRegistry;
public final class Trace {
 public static final List<String> events=new ArrayList<>(),logs=new ArrayList<>();
 public static final Map<String,Throwable> constructors=new HashMap<>(),registrations=new HashMap<>(),initializers=new HashMap<>();
 public static Throwable logError;
 public static void init(String id){events.add("init:"+id);raise(initializers.get(id));}
 public static void construct(String id){events.add("ctor:"+id);raise(constructors.get(id));}
 public static void register(String id,ExtensionRegistry registry){
  events.add("register:"+id);registry.items.add(id+":first");
  raise(registrations.get(id));registry.items.add(id+":last");
 }
 public static void raise(Throwable error){if(error!=null)Trace.<RuntimeException>unchecked(error);}
 @SuppressWarnings("unchecked") private static <T extends Throwable> void unchecked(Throwable error)throws T{throw (T)error;}
}''',
}
for _id in ('alpha', 'beta', 'zeta', 'constructor', 'staticfail'):
    STUBS['com/github/tvbox/osc/mobile/ext/' + _id + '/PluginEntry.java'] = '''package com.github.tvbox.osc.mobile.ext.ID;
import test.runtime.Trace;import com.github.tvbox.osc.mobile.extension.*;
public final class PluginEntry implements MobileExtension {
 static {Trace.init("ID");}
 public PluginEntry(){Trace.construct("ID");}
 public void register(ExtensionRegistry registry){Trace.register("ID",registry);}
}'''.replace('ID', _id)
STUBS.update({
'com/github/tvbox/osc/mobile/ext/wrong/PluginEntry.java': '''package com.github.tvbox.osc.mobile.ext.wrong;
public final class PluginEntry {public PluginEntry(){test.runtime.Trace.construct("wrong");}}''',
'com/github/tvbox/osc/mobile/ext/noarg/PluginEntry.java': '''package com.github.tvbox.osc.mobile.ext.noarg;
public final class PluginEntry {public PluginEntry(String ignored){}}''',
'com/github/tvbox/osc/mobile/ext/privatector/PluginEntry.java': '''package com.github.tvbox.osc.mobile.ext.privatector;
public final class PluginEntry {private PluginEntry(){}}''',
})


def class_names(path):
    with zipfile.ZipFile(path) as archive:
        return {name for name in archive.namelist() if name.endswith('.class')}


def compare(before, after):
    require(isinstance(before, list) and before and len(before) == len(after), 'JVM case count differs')
    failures, assertions = [], 0
    for reference, candidate in zip(before, after):
        require(reference['name'] == candidate['name'], 'JVM case order differs')
        require(reference['expected'].keys() == reference['actual'].keys(), 'Incomplete expected observation')
        for field, value in reference['expected'].items():
            assertions += 1
            if reference['actual'][field] != value:
                failures.append(dict(case=reference['name'], kind='reference-expectation', field=field,
                                     expected=value, actual=reference['actual'][field]))
        assertions += 1
        if reference != candidate:
            failures.append(dict(case=reference['name'], kind='differential', reference=reference, candidate=candidate))
    return failures, assertions


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reference-dex', 'candidate-dex', 'work', 'report'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args(argv)
    spec = importlib.util.spec_from_file_location('runtime_build_settings', ROOT / 'tools/build.py')
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    settings = build.load_settings(args.config)
    reference, candidate, work, report_path = (getattr(args, name).resolve() for name in
                                             ('reference_dex', 'candidate_dex', 'work', 'report'))
    require(reference.is_file() and candidate.is_file(), 'Both input DEX files must exist')
    require(sha(reference) == REFERENCE_SHA, 'Reference DEX is not issued Hotfix2 classes.dex')
    require(not work.exists(), 'Work directory must be new: ' + str(work))
    require(not report_path.exists(), 'Report must be new: ' + str(report_path))
    require(report_path not in (reference, candidate), 'Report overlaps an input')
    require(ROOT not in work.parents or ROOT / 'build' in work.parents, 'In-tree intermediates belong in build/')
    checked = dependencies(settings)
    work.mkdir(parents=True)
    (work / 'logs').mkdir()
    (work / 'tmp').mkdir()
    runner = Runner(settings, work)
    report = dict(status='FAIL', referenceDexSha256=sha(reference), candidateDexSha256=sha(candidate),
                  referenceApkSha256=HOST_SHA, inputsAndTools=checked, deviceTestsExecuted=False,
                  boundaries=[
                      'Both complete runtime targets execute each actual input primary DEX; production Java is not compiled by this runner.',
                      'Issued MobileUiPlugin/MobileExtension interfaces and one exact synthetic Function0 are fixed common bytecode, separate from targets.',
                      'Each case uses a fresh parentless URLClassLoader. Every target and common class CodeSource is checked; harness/common/Kotlin/JSON shadowing is rejected.',
                      'Class.forName initialization, declared no-arg constructor lookup/invocation and interface casts execute on the JVM. Kotlin Lazy uses the pinned external stdlib, not APK-extracted Kotlin; only class visibility is opened by the existing FrameFix test copy.',
                      'Bootstrap capability/extension IDs, ReleaseIntegrity entry/require, Registry staging/merge and Android Log/MainActivity are explicit programmable boundaries.',
                      'Registry observations establish runtime entry ordering and merge delegation, not production ExtensionRegistry semantics.',
                      'Direct register VMError is distinguished from Constructor.newInstance InvocationTargetException wrapping, including wrapped VMError.',
                      'Bounded daemon-thread probes check monitor release after errors; this is not concurrency stress or Android execution.',
                      'No real plugin package, authentication, signature, native/JNI execution, decryption, member verification, DEX injection or user data is exercised.',
                      'JVM-generated exception messages are omitted; ordered wrapper/cause class names and controlled fixture events are compared exactly.',
                  ])
    try:
        asm = settings['dex2jarLibraries'] / 'asm-9.5.jar'
        frames = work / 'frame-classes'
        frames.mkdir()
        runner.run([runner.tools['javac'], '--release', '8', '-cp', asm, '-d', frames,
                    HERE / 'jvm/FrameFix.java'], 'javac-frame-fix')
        runner.frame_cp = os.pathsep.join(map(str, (frames, asm)))
        kotlin = work / 'kotlin-public.jar'
        runner.run([runner.tools['java'], '-cp', runner.frame_cp, 'FrameFix', settings['libraries']['kotlin'],
                    kotlin, 'public'], 'kotlin-visibility')
        common = work / 'common'
        common.mkdir()
        runner.disassemble(reference, COMMON, common / 'smali', 'common-select')
        common_files = sorted((common / 'smali').rglob('*.smali'))
        require({p.relative_to(common / 'smali').as_posix() for p in common_files} == {x + '.smali' for x in COMMON},
                'Missing fixed issued common class')
        common_jar = runner.convert(common / 'smali', common, 'common')
        actual, counts = {}, {}
        for label, dex in (('reference', reference), ('candidate', candidate)):
            destination = work / label
            destination.mkdir()
            tree = destination / 'smali'
            runner.disassemble(dex, TARGETS, tree, label + '-select')
            files = sorted(tree.rglob('*.smali'))
            require({p.relative_to(tree).as_posix() for p in files} == {x + '.smali' for x in TARGETS},
                    label + ' DEX lacks exact runtime target classes')
            counts[label] = {p.relative_to(tree).as_posix(): len(METHODS.findall(p.read_text())) for p in files}
            actual[label] = runner.convert(tree, destination, label)
        sources = work / 'boundary-src'
        for name, text in STUBS.items():
            path = sources / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text + '\n')
        classes = work / 'harness-classes'
        classes.mkdir()
        cp = os.pathsep.join(map(str, (actual['reference'], common_jar, kotlin, settings['libraries']['json'])))
        runner.run([runner.tools['javac'], '--release', '8', '-encoding', 'UTF-8', '-cp', cp,
                    '-d', classes, *sorted(sources.rglob('*.java')), HERE / 'jvm/RuntimeHarness.java'], 'javac-harness')
        forbidden = {x + '.class' for x in TARGETS}
        require(not any((classes / x).exists() for x in forbidden), 'Harness shadows a target class')
        require(not any((classes / (x + '.class')).exists() for x in COMMON), 'Harness shadows a fixed common class')
        for path in (common_jar, kotlin, settings['libraries']['json']):
            require(not class_names(path) & forbidden, 'Dependency shadows a target: ' + str(path))
        results, origins, common_origins = {}, {}, {}
        for label in ('reference', 'candidate'):
            output = work / (label + '-results.json')
            runtime_cp = os.pathsep.join(map(str, (classes, actual[label], common_jar, kotlin, settings['libraries']['json'])))
            runner.run([runner.tools['java'], '-ea', '-Xmx192m', '-cp', runtime_cp, 'RuntimeHarness',
                        output, actual[label], common_jar, kotlin], label + '-jvm')
            value = json.loads(output.read_text())
            require(value['targetOriginsVerified'] is True, 'Target origin verification failed')
            results[label] = value['cases']
            origins[label] = value['origins']
            common_origins[label] = value['commonOrigins']
        failures, assertions = compare(results['reference'], results['candidate'])
        report.update(status='FAIL' if failures else 'PASS', caseCount=len(results['reference']), assertionCount=assertions,
                      differentialMatch=results['reference'] == results['candidate'],
                      referenceExpectationsMatch=not any(x['kind'] == 'reference-expectation' for x in failures),
                      targetOriginsVerified=True, targetClassOrigins=origins, commonClassOrigins=common_origins,
                      targetMethodCounts=counts, failures=failures,
                      cases=[dict(row, candidate=results['candidate'][i]['actual']) for i, row in enumerate(results['reference'])])
        require(not failures, 'Runtime entry regression: ' + str(len(failures)) + ' failed comparisons')
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['commands'] = runner.commands
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(status=report['status'], caseCount=report['caseCount'], assertionCount=report['assertionCount'],
                          report=str(report_path)), ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError) as error:
        print('RUNTIME_CHECK_FAILED: ' + str(error), file=sys.stderr)
        raise SystemExit(1)
