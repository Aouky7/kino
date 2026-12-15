#!/usr/bin/env python3
"""Focused release gate tests; fixtures are byte identities, never claimed as DEX execution."""
import copy
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

import build_release13 as release
from package_build13 import sha


class HistoryReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='rev-kore-history-release-test-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.core = b'final candidate core fixture'
        self.candidate = self.file('out/final/classes.dex', self.core)
        self.reference = self.file('out/reference.dex', b'route reference fixture')
        self.history_reference = self.file('out/history-reference.dex', b'history reference fixture')
        self.sourcebean_reference = self.file('out/sourcebean-reference.dex', b'sourcebean reference fixture')
        self.appdata_reference = self.file('out/appdata-reference.dex', b'appdata reference fixture')
        self.historyhelper_reference = self.file('out/historyhelper-reference.dex',
                                                  b'historyhelper reference fixture')
        self.roomdata_reference = self.file('out/roomdata-reference.dex',
                                            b'roomdata reference fixture')
        self.vodinfo_reference = self.file(release.patch_core13.S1_VODINFO_BASELINE_PATH,
                                           b'vodinfo reference fixture')
        self.playabledetail_reference = self.file(
            release.patch_core13.S1_PLAYABLEDETAIL_BASELINE_PATH,
            b'playabledetail reference fixture')
        self.addCleanup(patch.stopall)
        patch.object(release.patch_core13, 'S1_BASELINE_SHA', sha(self.reference.read_bytes())).start()
        patch.object(release, 'HISTORY_BASELINE_SHA', sha(self.history_reference.read_bytes())).start()
        patch.object(release, 'SOURCE_BEAN_BASELINE_SHA', sha(self.sourcebean_reference.read_bytes())).start()
        patch.object(release, 'APPDATA_BASELINE_SHA', sha(self.appdata_reference.read_bytes())).start()
        patch.object(release, 'HISTORYHELPER_BASELINE_SHA',
                     sha(self.historyhelper_reference.read_bytes())).start()
        patch.object(release, 'ROOMDATA_BASELINE_SHA',
                     sha(self.roomdata_reference.read_bytes())).start()
        patch.object(release.patch_core13, 'S1_VODINFO_BASELINE_SHA',
                     sha(self.vodinfo_reference.read_bytes())).start()
        patch.object(release, 'PLAYABLEDETAIL_BASELINE_SHA',
                     sha(self.playabledetail_reference.read_bytes())).start()
        self.runner = self.file('host/tests/core_history_check.py', b'# frozen fixture runner\n')
        self.file('host/tests/core_collect_check.py', b'# collection fixture runner\n')
        self.tool = self.file('external/tool', b'pinned tool fixture')
        self.library_dir = self.root / 'external/jars'
        self.file('external/jars/asm.jar', b'library fixture')
        self.host_dex = {name: self.file('out/host/' + name + '.dex', name.encode())
                         for name in ('primary', 'secondary')}
        self.sources = {'host/tests/core_history_check.py': release.driver.sha(self.runner)}
        patch.object(release.patch_core13, 'source_snapshot', return_value=self.sources).start()
        self.core_report = self.source_report()
        self.behavior = self.behavior_report()

    def file(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def canonical_baseline(self, reference_sha, count):
        return dict(status='PASS', frozenReference=dict(sha256=reference_sha, classCount=count),
                    ownerSetEqual=True, canonicalChangedOwners=[],
                    canonicalizer=dict(referenceOwnerAggregateSha256='canonical-identity',
                                       rebuiltOwnerAggregateSha256='canonical-identity'),
                    dexFacts=dict(symbolsEqual=True, referencesEqual=True, budgetEqual=True))

    def source_stage(self, owners, wrappers, unchanged):
        return dict(status='PASS', completeSourceOwners=sorted(owners),
                    facadeOwner=release.CACHE + 'RoomDataManger;', wrapperMethods=sorted(wrappers),
                    allFixedOwnersPreserved=True, facadeDeclarationsAndMetadataPreserved=True,
                    facadeUnchangedMethodCount=unchanged, modelAbiPreserved=True,
                    compilation=dict(owners=sorted(owners), sourceOwnerCount=2, compileOnlyStubsExcluded=True),
                    sourceReferences=dict(status='PASS', missingReferences=[]))

    def source_report(self):
        report = dict(status='PASS', artifact=str(self.candidate), dexSha256=sha(self.core),
                      referenceArtifact=str(self.reference), referenceDexSha256=release.patch_core13.S1_BASELINE_SHA,
                      historyReferenceArtifact=str(self.history_reference),
                      historyReferenceDexSha256=release.HISTORY_BASELINE_SHA,
                      fullSmaliReadbackMatches=True, sourceSha256=self.sources,
                      tools={'java': dict(path=str(self.tool), sha256=release.driver.sha(self.tool))},
                      collectionSource=self.source_stage(release.COLLECTION_OWNERS, release.COLLECTION_WRAPPERS, 11),
                      historySource=self.source_stage(release.HISTORY_OWNERS, release.HISTORY_WRAPPERS, 12),
                      routeOnlyBaseline=self.canonical_baseline(release.patch_core13.S1_BASELINE_SHA, 510))
        report['historySource']['sourceReferences']['providers'] = {
            name: dict(path=str(path), sha256=release.driver.sha(path)) for name, path in self.host_dex.items()}
        baseline = self.canonical_baseline(release.HISTORY_BASELINE_SHA, 511)
        baseline.update(preHistoryRebuild=dict(classCount=511, sha256='layout-may-differ'),
                        comparedExistingClassCount=511, nonTargetOwnerCount=509, finalClassCount=512,
                        allowedChangedExistingOwners=[release.CACHE + 'VodRecord;', release.CACHE + 'RoomDataManger;'],
                        actualChangedExistingOwners=[release.CACHE + 'RoomDataManger;'],
                        allowedAddedOwners=[release.CACHE + 'VodHistoryStore;'],
                        actualAddedOwners=[release.CACHE + 'VodHistoryStore;'],
                        facadeDeclarationsAndMetadataPreserved=True, facadeUnchangedMethodCount=12,
                        modelAbiPreserved=True, allFixedOwnersPreserved=True)
        report['historyBaseline'] = baseline
        sourcebean_baseline = self.canonical_baseline(release.SOURCE_BEAN_BASELINE_SHA, 512)
        sourcebean_baseline.update(preSourceBeanRebuild=dict(classCount=512, sha256='layout-may-differ'),
                                   comparedExistingClassCount=512, nonTargetOwnerCount=511, finalClassCount=512,
                                   allowedChangedExistingOwners=sorted(release.SOURCE_BEAN_OWNERS),
                                   actualChangedExistingOwners=sorted(release.SOURCE_BEAN_OWNERS),
                                   allowedAddedOwners=[], actualAddedOwners=[], modelAbiPreserved=True,
                                   fieldCount=22, methodCount=42, classAndFieldMetadataPreserved=True,
                                   fieldOrderPreserved=True, allFixedOwnersPreserved=True)
        sourcebean_source = dict(status='PASS', completeSourceOwners=sorted(release.SOURCE_BEAN_OWNERS),
                                  ownerChangedOnly=True, modelAbiPreserved=True,
                                  compilation=dict(owners=sorted(release.SOURCE_BEAN_OWNERS), sourceOwnerCount=1,
                                                   compileOnlyStubsExcluded=True),
                                  sourceReferences=dict(status='PASS', missingReferences=[]),
                                  sourceBeanReferenceArtifact=str(self.sourcebean_reference),
                                  sourceBeanReferenceDexSha256=release.SOURCE_BEAN_BASELINE_SHA)
        report.update(sourceBeanReferenceArtifact=str(self.sourcebean_reference),
                      sourceBeanReferenceDexSha256=release.SOURCE_BEAN_BASELINE_SHA,
                      appDataReferenceArtifact=str(self.appdata_reference),
                      appDataReferenceDexSha256=release.APPDATA_BASELINE_SHA,
                      appDataReference=dict(status='PASS', classCount=512, rebuiltClassCount=512,
                                            canonicalTreeEquality=True),
                      historyHelperReferenceArtifact=str(self.historyhelper_reference),
                      historyHelperReferenceDexSha256=release.HISTORYHELPER_BASELINE_SHA,
                      historyHelperReference=dict(status='PASS', classCount=512,
                                                  rebuiltClassCount=512,
                                                  canonicalTreeEquality=True),
                      roomDataReferenceArtifact=str(self.roomdata_reference),
                      roomDataReferenceDexSha256=release.ROOMDATA_BASELINE_SHA,
                      roomDataReference=dict(status='PASS', classCount=512,
                                             rebuiltClassCount=512,
                                             canonicalTreeEquality=True),
                      sourceBeanBaseline=sourcebean_baseline, sourceBeanSource=sourcebean_source)
        roomdata_source = dict(
            status='PASS', completeSourceOwners=[release.CACHE + 'RoomDataManger;'],
            wholeBusinessClassSourceRestored=True,
            classShellAndFieldMetadataPreserved=True, referenceSetUnchanged=True,
            nonTargetOwnerPreserved=True, clinitMigratedFromSource=True,
            frozenMethodsAreSyntheticLambdas=True,
            migratedMethodCount=len(release.ROOMDATA_SOURCE_METHODS),
            migratedMethodsByOwner={release.CACHE + 'RoomDataManger;':
                                    sorted(release.ROOMDATA_SOURCE_METHODS)},
            frozenMethodsByOwner={release.CACHE + 'RoomDataManger;':
                                  sorted(release.ROOMDATA_FROZEN_METHODS)},
            frozenMethodCount=len(release.ROOMDATA_FROZEN_METHODS),
            compilation=dict(owners=[release.CACHE + 'RoomDataManger;'], sourceOwnerCount=1,
                             compileOnlyStubsExcluded=True,
                             migratedMethods=['Lcom/github/tvbox/osc/cache/RoomDataManger;->' + name
                                              for name in sorted(release.ROOMDATA_SOURCE_METHODS)]),
            sourceReferences=dict(status='PASS', missingReferences=[]))
        roomdata_baseline = self.canonical_baseline(release.ROOMDATA_BASELINE_SHA, 512)
        changed = sorted({'<clinit>()V', 'currentHistoryApi()Ljava/lang/String;',
                          'getVodInfoGson()Lcom/google/gson/Gson;',
                          'getVodRecordName(Lcom/github/tvbox/osc/bean/VodInfo;)Ljava/lang/String;',
                          'insertVodRecord(Ljava/lang/String;Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;)V',
                          'setVodCollect(Ljava/lang/String;Lcom/github/tvbox/osc/bean/VodInfo;Z)V'})
        identical = sorted(release.ROOMDATA_SOURCE_METHODS - set(changed))
        roomdata_baseline.update(
            comparedExistingClassCount=512, nonTargetOwnerCount=511, finalClassCount=512,
            allowedChangedExistingOwners=[release.CACHE + 'RoomDataManger;'],
            actualChangedExistingOwners=[release.CACHE + 'RoomDataManger;'],
            allowedAddedOwners=[], actualAddedOwners=[], referenceSetUnchanged=True,
            clinitMigratedFromSource=True,
            changedMethodsByOwner={release.CACHE + 'RoomDataManger;': changed},
            byteIdenticalSourceMethods=identical,
            frozenMethodsByteIdentical={name: True
                                        for name in sorted(release.ROOMDATA_FROZEN_METHODS)})
        report.update(roomDataBaseline=roomdata_baseline, roomDataSource=roomdata_source)
        vodinfo = 'L' + release.VODINFO + ';'
        methods = sorted(release.patch_core13.VODINFO_METHODS)
        report['vodInfoSource'] = dict(
            status='PASS', owner=vodinfo, migratedMethods=methods, changedMethods=methods,
            frozenMethods=sorted(release.patch_core13.VODINFO_FROZEN),
            classShellAndFieldMetadataPreserved=True, memberReferencesPreserved=True,
            preSpliceTreeMatchesReference=True, preservedOwnerCount=511, candidateCoreSha256=sha(self.core),
            referenceArtifact=str(self.vodinfo_reference), referenceSha256=release.patch_core13.S1_VODINFO_BASELINE_SHA,
            compilation=dict(owners=[vodinfo], sourceOwnerCount=1, compileStubClassCount=7,
                             compileOnlyStubsExcluded=True, migratedMethods=[vodinfo + '->' + m for m in methods]))
        playable = 'L' + release.patch_core13.SEARCH_OWNER[:-6] + ';'
        playable_methods = sorted(release.patch_core13.PLAYABLEDETAIL_METHODS)
        report['playableDetailSource'] = dict(
            status='PASS', owner=playable,
            migratedMethods=playable_methods, changedMethods=playable_methods,
            classShellAndFieldMetadataPreserved=True, memberReferencesPreserved=True,
            preSpliceTreeMatchesReference=True, preservedOwnerCount=511,
            finalClassCount=512, ownerSetEqual=True, referenceSetUnchanged=True,
            dexSymbolsPreserved=True, dexReferencesPreserved=True, dexBudgetPreserved=True,
            candidateCoreSha256=sha(self.core),
            referenceArtifact=str(self.playabledetail_reference),
            referenceSha256=release.PLAYABLEDETAIL_BASELINE_SHA)
        report.update(
            playableDetailReferenceArtifact=str(self.playabledetail_reference),
            playableDetailReferenceDexSha256=release.PLAYABLEDETAIL_BASELINE_SHA,
            playableDetailReference=dict(status='PASS', classCount=512, rebuiltClassCount=512,
                                         smaliTextEquality=True))
        migrated = sorted(release.SEARCH_MIGRATED)
        owners = sorted(release.SEARCH_OWNERS)
        search_baseline = self.canonical_baseline(release.patch_core13.S1_BASELINE_SHA, 513)
        search_baseline.update(changedOwners=[release.SEARCH_SMALI_OWNER],
                               changedMethods=[migrated[0].split('->', 1)[1]],
                               changedMembers=[migrated[0]],
                               migratedMethods=migrated, migratedMethodsIdenticalToReference=migrated[1:],
                               preservedMethodCount=release.SEARCH_PRESERVED_METHOD_COUNT,
                               classShellAnnotationsAndFieldsPreserved=True,
                               dexFacts=dict(symbolsEqual=True, referencesEqual=True, budgetEqual=True))
        report.update(searchBaseline=search_baseline, searchSource=dict(
            status='PASS', completeSourceOwners=sorted(release.SEARCH_CALLBACK_OWNERS),
            partialSourceOwner=True, partialSourceOwners=[release.SEARCH_OWNER],
            migratedMethods=migrated, classShellAndMetadataPreserved=True, nonTargetOwnerPreserved=True,
            rebuiltFromSource={owner: True for owner in owners},
            compilation=dict(owners=owners, sourceOwnerCount=len(owners), compileOnlyStubsExcluded=True,
                             migratedMethods=migrated,
                             migratedMethodsByOwner={('L' + name[:-6] + ';'): sorted(targets)
                                                     for name, targets in release.patch_core13.SEARCH_OWNERS.items()}),
            sourceReferences=dict(status='PASS', missingReferences=[])))
        return report

    def origins(self, owners, side):
        jar = self.root / 'runtime' / (side + '.jar')
        jar.parent.mkdir(parents=True, exist_ok=True)
        origin = {}
        with zipfile.ZipFile(jar, 'w') as archive:
            for owner in sorted(owners):
                data = b'class-identity:' + owner.encode()
                archive.writestr(owner + '.class', data)
                smali = self.file('runtime/' + side + '/' + owner + '.smali',
                                  ('.class public L' + owner + ';\n.super Ljava/lang/Object;\n' +
                                   ('' if owner.endswith('RoomDataManger$3') else
                                    '.method public <init>()V\n    .registers 1\n.end method\n')).encode())
                declarations = [match.group().splitlines()[0]
                                for match in release.patch_core13.methods(smali.read_text()).values()]
                origin[owner] = dict(fullClassUntrimmed=True, methodDeclarations=declarations,
                                     smaliPath=str(smali), smaliSha256=release.driver.sha(smali),
                                     classBytecodeSha256=sha(data))
        return dict(jar=str(jar), owners=sorted(owners), origin=origin, actualJarSha256=release.driver.sha(jar),
                    selectedDexSha256='selected-fixture-identity')

    def behavior_report(self):
        targets = {release.CACHE[1:] + name for name in ('RoomDataManger', 'VodRecord', 'VodRecordDao')}
        return dict(status='PASS', calibrationOnly=False,
                    referenceCore=dict(path=str(self.history_reference), sha256=release.HISTORY_BASELINE_SHA),
                    candidateCore=dict(path=str(self.candidate), sha256=sha(self.core)), caseCount=8, stepCount=12,
                    independentExpected=dict(status='PASS'), differential=dict(status='PASS'),
                    nonTargetPreservation=dict(status='PASS', comparedClassCount=511,
                        changedExistingOwners=[release.CACHE[1:] + 'RoomDataManger'],
                        candidateAddedOwners=[release.CACHE[1:] + 'VodHistoryStore']),
                    sqliteProbes=dict(status='PASS', evidenceType='SQLite SQL-contract probe', actualDaoImplExecuted=False),
                    negativeControls=dict(status='PASS', count=6, allDetected=True, names=sorted(release.HISTORY_NEGATIVES)),
                    negativeControlResults=[dict(name=name, detected=True) for name in sorted(release.HISTORY_NEGATIVES)],
                    actualCoreOrigins=dict(reference=self.origins(targets, 'reference'),
                        candidate=self.origins(targets | {release.CACHE[1:] + 'VodHistoryStore'}, 'candidate')),
                    sourceHashes=self.sources,
                    inputsAndTools={'tools/java': dict(path=str(self.tool), sha256=release.driver.sha(self.tool))},
                    historySource=dict(dynamicCandidateDexSha256=sha(self.core), dynamicCandidateUnmodified=True),
                    historyBaseline=dict(status='PASS'), boundaries=['Fixture gate unit test; no actual DEX replay'])

    def sourcebean_behavior_report(self):
        owner = release.SOURCE_BEAN_INTERNAL
        reference_origin = self.origins({owner}, 'sourcebean-reference')
        candidate_origin = self.origins({owner}, 'sourcebean-candidate')
        reference_origin.update(fullDexSha256=release.SOURCE_BEAN_BASELINE_SHA, completeDexReplay=True)
        candidate_origin.update(fullDexSha256=sha(self.core), completeDexReplay=True)
        gson = self.file('runtime/sourcebean-gson.jar', b'gson fixture')
        case_count = 3
        observations = {}
        for side, origin in (('reference', reference_origin), ('candidate', candidate_origin)):
            output = self.file('runtime/sourcebean-' + side + '-observations.json', b'[]\n')
            observations[side] = dict(observations=str(output), observationsSha256=sha(output.read_bytes()),
                normalized=[dict(name='case-' + str(index)) for index in range(case_count)],
                targetCodeSource=str(Path(origin['jar']).resolve()), gsonCodeSource=str(gson.resolve()),
                isolatedPlatformParent=True)
        source_hashes = {}
        for name in release.SOURCE_BEAN_RUNNER_SOURCES:
            path = self.file(name, ('fixture source: ' + name + '\n').encode())
            source_hashes[name] = release.driver.sha(path)
        command_log = self.file('runtime/sourcebean-command.log', b'fixture command\n')
        return dict(status='PASS', calibrationOnly=False,
            referenceCore=dict(path=str(self.sourcebean_reference.resolve()), sha256=release.SOURCE_BEAN_BASELINE_SHA),
            candidateCore=dict(path=str(self.candidate.resolve()), sha256=sha(self.core)),
            sourceBeanBaseline=dict(status='PASS', owner=owner, referenceClassCount=512, candidateClassCount=512,
                comparedClassCount=512, nonTargetOwnerCount=511,
                changedExistingOwners=sorted([owner, release.SEARCH_SMALI_OWNER[:-6]]
                                             + sorted(release.SEARCH_CALLBACK_OWNERS_INTERNAL)),
                searchOwner=release.SEARCH_SMALI_OWNER[:-6], searchOwnerChanged=True,
                searchChangedMethods=sorted(release.SEARCH_METHODS),
                searchCallbackChangedMethods={name: sorted(methods) for name, methods
                                              in release.SEARCH_CALLBACK_METHODS_INTERNAL.items()},
                candidateAddedOwners=[], modelAbiPreserved=True, fieldCount=22, methodCount=42),
            independentExpected=dict(status='PASS', failures=[]), differential=dict(status='PASS', differences=[]),
            caseCount=case_count, stepCount=case_count,
            negativeControls=dict(status='PASS', count=6, allDetected=True,
                names=sorted(release.SOURCE_BEAN_NEGATIVES)),
            negativeControlResults=[dict(name=name, detected=True, candidateDexMutated=False,
                sourceCoreSha256=release.SOURCE_BEAN_BASELINE_SHA) for name in sorted(release.SOURCE_BEAN_NEGATIVES)],
            sourceBeanSource=dict(dynamicCandidateDexSha256=sha(self.core), dynamicCandidateUnmodified=True,
                completeDexReplay=True, staticProjectionOnly=False),
            deviceTestsExecuted=False, networkExecuted=False, androidArtExecuted=False,
            sourceHashes=source_hashes,
            actualCoreOrigins=dict(reference=reference_origin, candidate=candidate_origin),
            actualGson=dict(path=str(gson), sha256=sha(gson.read_bytes())), behaviorObservations=observations,
            inputsAndTools={'tools/java': dict(path=str(self.tool), sha256=release.driver.sha(self.tool))},
            commands=[dict(exitCode=0, timedOut=False, log=str(command_log))])

    def verify_source(self, report=None):
        return release.verify_core_source(report or self.core_report, self.core, self.root, self.host_dex)

    def verify_behavior(self, report=None):
        return release.verify_history_regression(report or self.behavior, self.core_report, self.core, self.root)

    def test_vodinfo_source_rejects_unbound_stage_and_unreviewed_members(self):
        self.assertEqual(self.verify_source()['vodInfoSource']['changedMethods'], sorted(release.patch_core13.VODINFO_METHODS))
        for key, value in (('owner', 'other'), ('migratedMethods', []), ('changedMethods', ['<init>()V']),
                           ('frozenMethods', []), ('preservedOwnerCount', 510), ('compilation', {}),
                           ('candidateCoreSha256', 'wrong'), ('preSpliceTreeMatchesReference', False),
                           ('memberReferencesPreserved', False), ('classShellAndFieldMetadataPreserved', False)):
            report = copy.deepcopy(self.core_report)
            report['vodInfoSource'][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'VodInfo'):
                self.verify_source(report)
        self.vodinfo_reference.write_bytes(b'unexpected replacement')
        with self.assertRaisesRegex(ValueError, 'VodInfo frozen'):
            self.verify_source()

    def test_playabledetail_source_rejects_unbound_stage_and_unreviewed_members(self):
        self.assertEqual(self.verify_source()['playableDetailSource']['changedMethods'],
                         sorted(release.patch_core13.PLAYABLEDETAIL_METHODS))
        for key, value in (('owner', 'other'), ('migratedMethods', []),
                           ('changedMethods', ['<init>()V']),
                           ('preservedOwnerCount', 510), ('finalClassCount', 511),
                           ('candidateCoreSha256', 'wrong'),
                           ('preSpliceTreeMatchesReference', False),
                           ('memberReferencesPreserved', False),
                           ('classShellAndFieldMetadataPreserved', False),
                           ('dexSymbolsPreserved', False),
                           ('dexBudgetPreserved', False),
                           ('ownerSetEqual', False)):
            report = copy.deepcopy(self.core_report)
            report['playableDetailSource'][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'PlayableDetail'):
                self.verify_source(report)
        self.playabledetail_reference.write_bytes(b'unexpected replacement')
        with self.assertRaisesRegex(ValueError, 'PlayableDetail'):
            self.verify_source()

    def test_vodinfo_replay_rejects_calibration_old_candidate_and_incomplete_static_gate(self):
        report = dict(status='PASS', calibrationOnly=False, candidateCoreSha256=sha(self.core),
                      referenceCoreSha256=release.patch_core13.S1_VODINFO_BASELINE_SHA)
        for change in ({'calibrationOnly': True}, {'candidateCoreSha256': 'wrong'},
                       {'referenceCoreSha256': 'wrong'}, {'staticGate': {'status': 'PASS'}}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'VodInfo'):
                release.verify_vodinfo_regression({**report, **change}, self.core_report, self.core, self.root, self.root)

    def verify_sourcebean_behavior(self, report=None):
        return release.verify_sourcebean_regression(
            report or self.sourcebean_behavior_report(), self.core_report, self.core, self.root)

    def appdata_behavior_report(self):
        owners = set(release.APPDATA_OWNERS_INTERNAL)
        origins = {}
        for side, digest in (('reference', release.APPDATA_BASELINE_SHA),
                             ('candidate', sha(self.core))):
            origins[side] = dict(self.origins(owners, 'appdata-' + side), dexSha256=digest)
        observations = {}
        for side in ('reference', 'candidate'):
            output = self.file('runtime/appdata-' + side + '-observations.json', b'[]\n')
            observations[side] = dict(observations=str(output), observationsSha256=sha(output.read_bytes()),
                                      caseCount=release.APPDATA_CASES)
        source_hashes = {}
        for name in release.APPDATA_RUNNER_SOURCES:
            path = self.file(name, ('fixture source: ' + name + '\n').encode())
            source_hashes[name] = release.driver.sha(path)
        command_log = self.file('runtime/appdata-command.log', b'fixture command\n')
        return dict(status='PASS', calibrationOnly=False,
                    referenceCore=dict(path=str(self.appdata_reference), sha256=release.APPDATA_BASELINE_SHA),
                    candidateCore=dict(path=str(self.candidate), sha256=sha(self.core)),
                    caseCount=release.APPDATA_CASES, stepCount=release.APPDATA_CASES,
                    assertionCount=release.APPDATA_ASSERTIONS,
                    independentExpected=dict(status='PASS', failures=[]),
                    differential=dict(status='PASS', differences=[]),
                    sourceOwned={owner: True for owner in owners},
                    negativeControls=dict(status='PASS', count=len(release.APPDATA_NEGATIVES), allDetected=True,
                                          names=sorted(release.APPDATA_NEGATIVES)),
                    negativeControlResults=[dict(name=name, detected=True, candidateDexMutated=False,
                                                 sourceCoreSha256=release.APPDATA_BASELINE_SHA)
                                            for name in sorted(release.APPDATA_NEGATIVES)],
                    appDataSource=dict(dynamicCandidateDexSha256=sha(self.core), dynamicCandidateUnmodified=True,
                                       completeDexReplay=True, staticProjectionOnly=False),
                    deviceTestsExecuted=False, networkExecuted=False, androidArtExecuted=False,
                    sourceHashes=source_hashes, actualCoreOrigins=origins,
                    behaviorObservations=observations,
                    commands=[dict(exitCode=0, timedOut=False, log=str(command_log))])

    def verify_appdata_behavior(self, report=None):
        return release.verify_appdata_regression(
            report or self.appdata_behavior_report(), self.core_report, self.core, self.root)

    def historyhelper_behavior_report(self):
        owners = set(release.HISTORYHELPER_OWNERS_INTERNAL)
        origins = {}
        for side, digest in (('reference', release.HISTORYHELPER_BASELINE_SHA),
                             ('candidate', sha(self.core))):
            origins[side] = dict(self.origins(owners, 'historyhelper-' + side), dexSha256=digest)
        observations = {}
        for side in ('reference', 'candidate'):
            output = self.file('runtime/historyhelper-' + side + '-observations.json', b'[]\n')
            observations[side] = dict(observations=str(output), observationsSha256=sha(output.read_bytes()),
                                      caseCount=release.HISTORYHELPER_CASES)
        source_hashes = {}
        for name in release.HISTORYHELPER_RUNNER_SOURCES:
            path = self.file(name, ('fixture source: ' + name + '\n').encode())
            source_hashes[name] = release.driver.sha(path)
        command_log = self.file('runtime/historyhelper-command.log', b'fixture command\n')
        return dict(status='PASS', calibrationOnly=False,
                    referenceCore=dict(path=str(self.historyhelper_reference),
                                       sha256=release.HISTORYHELPER_BASELINE_SHA),
                    candidateCore=dict(path=str(self.candidate), sha256=sha(self.core)),
                    caseCount=release.HISTORYHELPER_CASES,
                    stepCount=release.HISTORYHELPER_CASES,
                    assertionCount=release.HISTORYHELPER_ASSERTIONS,
                    independentExpected=dict(status='PASS', failures=[]),
                    differential=dict(status='PASS', differences=[]),
                    sourceOwned={owner: True for owner in owners},
                    negativeControls=dict(status='PASS', count=len(release.HISTORYHELPER_NEGATIVES),
                                          allDetected=True,
                                          names=sorted(release.HISTORYHELPER_NEGATIVES)),
                    negativeControlResults=[dict(name=name, detected=True, candidateDexMutated=False,
                                                 sourceCoreSha256=release.HISTORYHELPER_BASELINE_SHA)
                                            for name in sorted(release.HISTORYHELPER_NEGATIVES)],
                    historyHelperSource=dict(dynamicCandidateDexSha256=sha(self.core),
                                             dynamicCandidateUnmodified=True,
                                             completeDexReplay=True, staticProjectionOnly=False),
                    deviceTestsExecuted=False, networkExecuted=False, androidArtExecuted=False,
                    sourceHashes=source_hashes, actualCoreOrigins=origins,
                    behaviorObservations=observations,
                    commands=[dict(exitCode=0, timedOut=False, log=str(command_log))])

    def verify_historyhelper_behavior(self, report=None):
        return release.verify_historyhelper_regression(
            report or self.historyhelper_behavior_report(), self.core_report, self.core, self.root)

    def roomdata_behavior_report(self):
        owners = set(release.ROOMDATA_OWNERS_INTERNAL)
        origins = {}
        for side, digest in (('reference', release.ROOMDATA_BASELINE_SHA),
                             ('candidate', sha(self.core))):
            origins[side] = dict(self.origins(owners, 'roomdata-' + side), dexSha256=digest)
        observations = {}
        for side in ('reference', 'candidate'):
            output = self.file('runtime/roomdata-' + side + '-observations.json', b'[]\n')
            observations[side] = dict(observations=str(output), observationsSha256=sha(output.read_bytes()),
                                      caseCount=release.ROOMDATA_CASES)
        source_hashes = {}
        for name in release.ROOMDATA_RUNNER_SOURCES:
            path = self.file(name, ('fixture source: ' + name + '\n').encode())
            source_hashes[name] = release.driver.sha(path)
        command_log = self.file('runtime/roomdata-command.log', b'fixture command\n')
        return dict(status='PASS', calibrationOnly=False,
                    referenceCore=dict(path=str(self.roomdata_reference),
                                       sha256=release.ROOMDATA_BASELINE_SHA),
                    candidateCore=dict(path=str(self.candidate), sha256=sha(self.core)),
                    caseCount=release.ROOMDATA_CASES,
                    stepCount=release.ROOMDATA_CASES,
                    assertionCount=release.ROOMDATA_ASSERTIONS,
                    independentExpected=dict(status='PASS', failures=[]),
                    differential=dict(status='PASS', differences=[]),
                    sourceOwned={owner: True for owner in owners},
                    negativeControls=dict(status='PASS', count=len(release.ROOMDATA_NEGATIVES),
                                          allDetected=True,
                                          names=sorted(release.ROOMDATA_NEGATIVES)),
                    negativeControlResults=[dict(name=name, detected=True, candidateDexMutated=False,
                                                 sourceCoreSha256=release.ROOMDATA_BASELINE_SHA)
                                            for name in sorted(release.ROOMDATA_NEGATIVES)],
                    roomDataSource=dict(dynamicCandidateDexSha256=sha(self.core),
                                        dynamicCandidateUnmodified=True,
                                        completeDexReplay=True, staticProjectionOnly=False),
                    deviceTestsExecuted=False, networkExecuted=False, androidArtExecuted=False,
                    sourceHashes=source_hashes, actualCoreOrigins=origins,
                    behaviorObservations=observations,
                    commands=[dict(exitCode=0, timedOut=False, log=str(command_log))])

    def verify_roomdata_behavior(self, report=None):
        return release.verify_roomdata_regression(
            report or self.roomdata_behavior_report(), self.core_report, self.core, self.root)

    def test_roomdata_behavior_report_requires_fresh_exact_dex_and_all_controls(self):
        report = self.roomdata_behavior_report()
        result = self.verify_roomdata_behavior(report)
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(result['candidateCoreSha256'], sha(self.core))
        self.assertEqual(result['negativeControlsDetected'], len(release.ROOMDATA_NEGATIVES))
        self.assertEqual(result['assertionCount'], release.ROOMDATA_ASSERTIONS)
        for change in ('calibration', 'candidate-sha', 'reference-sha', 'case-count', 'assertion-count',
                       'differential', 'negative-control', 'source-owner', 'projection-only',
                       'source-hash', 'origin', 'device'):
            broken = copy.deepcopy(report)
            if change == 'calibration':
                broken['calibrationOnly'] = True
                broken['status'] = 'CALIBRATION'
            elif change == 'candidate-sha':
                broken['candidateCore']['sha256'] = 'wrong'
            elif change == 'reference-sha':
                broken['referenceCore']['sha256'] = 'wrong'
            elif change == 'case-count':
                broken['caseCount'] = 16
            elif change == 'assertion-count':
                broken['assertionCount'] = 66
            elif change == 'differential':
                broken['differential']['status'] = 'FAIL'
            elif change == 'negative-control':
                broken['negativeControlResults'][0]['detected'] = False
            elif change == 'source-owner':
                broken['sourceOwned'][sorted(release.ROOMDATA_OWNERS_INTERNAL)[0]] = False
            elif change == 'projection-only':
                broken['roomDataSource']['staticProjectionOnly'] = True
            elif change == 'source-hash':
                broken['sourceHashes'][release.ROOMDATA_RUNNER_SOURCES[0]] = 'wrong'
            elif change == 'origin':
                broken['actualCoreOrigins']['candidate']['dexSha256'] = 'wrong'
            else:
                broken['deviceTestsExecuted'] = True
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.verify_roomdata_behavior(broken)

    def test_sourcebean_behavior_report_requires_fresh_exact_dex_and_all_controls(self):
        report = self.sourcebean_behavior_report()
        result = self.verify_sourcebean_behavior(report)
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(result['candidateCoreSha256'], sha(self.core))
        self.assertEqual(result['negativeControlsDetected'], 6)
        for change in ('calibration', 'candidate-sha', 'owner-delta', 'differential',
                       'negative-control', 'projection-only', 'source-hash', 'origin', 'device'):
            broken = copy.deepcopy(report)
            if change == 'calibration':
                broken['calibrationOnly'] = True
                broken['status'] = 'CALIBRATION'
            elif change == 'candidate-sha':
                broken['candidateCore']['sha256'] = 'wrong'
            elif change == 'owner-delta':
                broken['sourceBeanBaseline']['changedExistingOwners'] = []
            elif change == 'differential':
                broken['differential']['status'] = 'FAIL'
            elif change == 'negative-control':
                broken['negativeControlResults'][0]['detected'] = False
            elif change == 'projection-only':
                broken['sourceBeanSource']['staticProjectionOnly'] = True
            elif change == 'source-hash':
                broken['sourceHashes'][release.SOURCE_BEAN_RUNNER_SOURCES[0]] = 'wrong'
            elif change == 'origin':
                broken['actualCoreOrigins']['candidate']['fullDexSha256'] = 'wrong'
            else:
                broken['deviceTestsExecuted'] = True
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.verify_sourcebean_behavior(broken)

    def test_appdata_behavior_report_requires_fresh_exact_dex_and_all_controls(self):
        report = self.appdata_behavior_report()
        result = self.verify_appdata_behavior(report)
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(result['candidateCoreSha256'], sha(self.core))
        self.assertEqual(result['negativeControlsDetected'], len(release.APPDATA_NEGATIVES))
        self.assertEqual(result['assertionCount'], release.APPDATA_ASSERTIONS)
        for change in ('calibration', 'candidate-sha', 'reference-sha', 'case-count', 'assertion-count',
                       'differential', 'negative-control', 'source-owner', 'projection-only',
                       'source-hash', 'origin', 'device'):
            broken = copy.deepcopy(report)
            if change == 'calibration':
                broken['calibrationOnly'] = True
                broken['status'] = 'CALIBRATION'
            elif change == 'candidate-sha':
                broken['candidateCore']['sha256'] = 'wrong'
            elif change == 'reference-sha':
                broken['referenceCore']['sha256'] = 'wrong'
            elif change == 'case-count':
                broken['caseCount'] = 11
            elif change == 'assertion-count':
                broken['assertionCount'] = 76
            elif change == 'differential':
                broken['differential']['status'] = 'FAIL'
            elif change == 'negative-control':
                broken['negativeControlResults'][0]['detected'] = False
            elif change == 'source-owner':
                broken['sourceOwned'][sorted(release.APPDATA_OWNERS_INTERNAL)[0]] = False
            elif change == 'projection-only':
                broken['appDataSource']['staticProjectionOnly'] = True
            elif change == 'source-hash':
                broken['sourceHashes'][release.APPDATA_RUNNER_SOURCES[0]] = 'wrong'
            elif change == 'origin':
                broken['actualCoreOrigins']['candidate']['dexSha256'] = 'wrong'
            else:
                broken['deviceTestsExecuted'] = True
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.verify_appdata_behavior(broken)

    def test_historyhelper_behavior_report_requires_fresh_exact_dex_and_all_controls(self):
        report = self.historyhelper_behavior_report()
        result = self.verify_historyhelper_behavior(report)
        self.assertEqual(result['status'], 'PASS')
        self.assertEqual(result['candidateCoreSha256'], sha(self.core))
        self.assertEqual(result['negativeControlsDetected'], len(release.HISTORYHELPER_NEGATIVES))
        self.assertEqual(result['assertionCount'], release.HISTORYHELPER_ASSERTIONS)
        for change in ('calibration', 'candidate-sha', 'reference-sha', 'case-count', 'assertion-count',
                       'differential', 'negative-control', 'source-owner', 'projection-only',
                       'source-hash', 'origin', 'device'):
            broken = copy.deepcopy(report)
            if change == 'calibration':
                broken['calibrationOnly'] = True
                broken['status'] = 'CALIBRATION'
            elif change == 'candidate-sha':
                broken['candidateCore']['sha256'] = 'wrong'
            elif change == 'reference-sha':
                broken['referenceCore']['sha256'] = 'wrong'
            elif change == 'case-count':
                broken['caseCount'] = 15
            elif change == 'assertion-count':
                broken['assertionCount'] = 174
            elif change == 'differential':
                broken['differential']['status'] = 'FAIL'
            elif change == 'negative-control':
                broken['negativeControlResults'][0]['detected'] = False
            elif change == 'source-owner':
                broken['sourceOwned'][sorted(release.HISTORYHELPER_OWNERS_INTERNAL)[0]] = False
            elif change == 'projection-only':
                broken['historyHelperSource']['staticProjectionOnly'] = True
            elif change == 'source-hash':
                broken['sourceHashes'][release.HISTORYHELPER_RUNNER_SOURCES[0]] = 'wrong'
            elif change == 'origin':
                broken['actualCoreOrigins']['candidate']['dexSha256'] = 'wrong'
            else:
                broken['deviceTestsExecuted'] = True
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.verify_historyhelper_behavior(broken)

    def test_exact_sources_both_baselines_and_current_host_providers_pass(self):
        result = self.verify_source()
        self.assertEqual(set(result['completeSourceOwners']),
                         release.COLLECTION_OWNERS | release.HISTORY_OWNERS | release.SOURCE_BEAN_OWNERS)
        self.assertEqual(len(result['historyWrappers']), 3)
        self.assertEqual(set(result['wrapperMethods']), release.COLLECTION_WRAPPERS)
        self.assertFalse(result['coreBehaviorTestsExecuted'])

    def test_sourcebean_baseline_reference_abi_and_owner_gate_passes_and_rejects_drift(self):
        result = self.verify_source()
        self.assertEqual(result['sourceBeanOwners'], sorted(release.SOURCE_BEAN_OWNERS))
        self.assertEqual(result['sourceBeanReferenceDexSha256'], release.SOURCE_BEAN_BASELINE_SHA)
        for change in ('reference-sha', 'reference-artifact', 'field-count', 'method-count',
                       'changed-owner', 'added-owner', 'source-owner', 'source-count'):
            report = copy.deepcopy(self.core_report)
            if change == 'reference-sha':
                report['sourceBeanReferenceDexSha256'] = 'wrong'
            elif change == 'reference-artifact':
                report['sourceBeanReferenceArtifact'] = str(self.history_reference)
            elif change == 'field-count':
                report['sourceBeanBaseline']['fieldCount'] = 21
            elif change == 'method-count':
                report['sourceBeanBaseline']['methodCount'] = 41
            elif change == 'changed-owner':
                report['sourceBeanBaseline']['actualChangedExistingOwners'] = []
            elif change == 'added-owner':
                report['sourceBeanBaseline']['actualAddedOwners'] = ['Lstub;']
            elif change == 'source-owner':
                report['sourceBeanSource']['completeSourceOwners'] = []
            else:
                report['sourceBeanSource']['compilation']['sourceOwnerCount'] = 2
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.verify_source(report)

        for change in ('sha', 'canonical', 'symbols', 'owners', 'fixed-count', 'extra-owner'):
            report = copy.deepcopy(self.core_report)
            baseline = report['historyBaseline']
            if change == 'sha':
                baseline['frozenReference']['sha256'] = 'wrong'
            elif change == 'canonical':
                baseline['canonicalizer']['rebuiltOwnerAggregateSha256'] = 'changed'
            elif change == 'symbols':
                baseline['dexFacts']['symbolsEqual'] = False
            elif change == 'owners':
                baseline['ownerSetEqual'] = False
            elif change == 'fixed-count':
                baseline['nonTargetOwnerCount'] = 508
            else:
                baseline['actualChangedExistingOwners'].append(release.CACHE + 'VodCollectStore;')
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.verify_source(report)

    def test_search_baseline_and_source_owner_form_drift_fail(self):
        result = self.verify_source()
        self.assertEqual(result['searchOwners'], sorted(release.SEARCH_OWNERS))
        self.assertEqual(set(result['searchMethods']), release.SEARCH_MIGRATED)
        self.assertEqual(result['searchBaseline']['preservedMethodCount'],
                         release.SEARCH_PRESERVED_METHOD_COUNT)

        changes = ('descriptor-owner', 'no-owner', 'extra-method', 'dropped-method',
                   'preserved-count', 'symbols', 'source-owner-form')
        for change in changes:
            report = copy.deepcopy(self.core_report)
            baseline, source = report['searchBaseline'], report['searchSource']
            if change == 'descriptor-owner':
                baseline['changedOwners'] = [release.SEARCH_OWNER]
            elif change == 'no-owner':
                baseline['changedOwners'] = []
            elif change == 'extra-method':
                baseline['changedMethods'].append('L' + release.SEARCH_SMALI_OWNER[1:-1] + ';->getSearch(')
            elif change == 'dropped-method':
                baseline['migratedMethodsIdenticalToReference'] = []
            elif change == 'preserved-count':
                baseline['preservedMethodCount'] = 97
            elif change == 'symbols':
                baseline['dexFacts']['symbolsEqual'] = False
            else:
                source['completeSourceOwners'] = [release.SEARCH_SMALI_OWNER]
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.verify_source(report)

    def test_source_owner_stub_wrapper_and_declaration_drift_fail(self):
        changes = [(['historySource', 'compilation', 'compileOnlyStubsExcluded'], False),
                   (['historySource', 'compilation', 'owners'], sorted(release.HISTORY_OWNERS) + ['Lstub;']),
                   (['historySource', 'wrapperMethods'], sorted(release.HISTORY_WRAPPERS)[:-1]),
                   (['historySource', 'facadeUnchangedMethodCount'], 11),
                   (['historySource', 'modelAbiPreserved'], False),
                   (['sourceBeanSource', 'sourceReferences', 'missingReferences'], ['Lstub;->missing()V']),
                   (['collectionSource', 'wrapperMethods'], []),
                   (['fullSmaliReadbackMatches'], False)]
        for keys, value in changes:
            report = copy.deepcopy(self.core_report)
            row = report
            for key in keys[:-1]:
                row = row[key]
            row[keys[-1]] = value
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                self.verify_source(report)

    def test_changed_reference_tool_source_and_host_provider_fail(self):
        for key in ('reference', 'history-reference', 'tool', 'provider', 'source'):
            with self.subTest(key=key):
                report = copy.deepcopy(self.core_report)
                if key == 'reference':
                    report['referenceDexSha256'] = 'wrong'
                elif key == 'history-reference':
                    report['historyReferenceDexSha256'] = 'wrong'
                elif key == 'tool':
                    report['tools']['java']['sha256'] = 'wrong'
                elif key == 'provider':
                    report['historySource']['sourceReferences']['providers']['secondary']['sha256'] = 'wrong'
                else:
                    report['sourceSha256'] = {}
                with self.assertRaises(ValueError):
                    self.verify_source(report)

    def test_final_history_behavior_report_passes(self):
        result = self.verify_behavior()
        self.assertEqual(result['candidateCoreSha256'], sha(self.core))
        self.assertEqual(result['negativeControlsDetected'], 6)
        self.assertFalse(result['deviceTestsExecuted'])

    def test_history_status_candidate_projection_and_negative_controls_fail(self):
        changes = [(['status'], 'CALIBRATION'), (['calibrationOnly'], True),
                   (['candidateCore', 'sha256'], 'prehistory-sha'),
                   (['historySource', 'dynamicCandidateUnmodified'], False),
                   (['negativeControls', 'allDetected'], False),
                   (['negativeControlResults'], []),
                   (['sqliteProbes', 'actualDaoImplExecuted'], True)]
        for keys, value in changes:
            report = copy.deepcopy(self.behavior)
            row = report
            for key in keys[:-1]:
                row = row[key]
            row[keys[-1]] = value
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                self.verify_behavior(report)

    def test_trimmed_or_missing_target_and_changed_class_identity_fail(self):
        for change in ('trimmed', 'missing', 'class-sha', 'smali-sha'):
            report = copy.deepcopy(self.behavior)
            origin = report['actualCoreOrigins']['candidate']
            owner = release.CACHE[1:] + 'VodHistoryStore'
            if change == 'trimmed':
                origin['origin'][owner]['fullClassUntrimmed'] = False
            elif change == 'missing':
                origin['owners'].remove(owner)
                del origin['origin'][owner]
            elif change == 'class-sha':
                origin['origin'][owner]['classBytecodeSha256'] = 'wrong'
            else:
                origin['origin'][owner]['smaliSha256'] = 'wrong'
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.verify_behavior(report)

    def test_zero_method_origin_is_valid_but_declarations_must_match_smali(self):
        owner = release.CACHE[1:] + 'RoomDataManger$3'
        report = {'actualCoreOrigins': {side: self.origins({owner}, 'empty-' + side)
                                       for side in ('reference', 'candidate')}}
        required = {side: {owner} for side in ('reference', 'candidate')}
        release.verify_target_origins(report, required)
        report['actualCoreOrigins']['candidate']['origin'][owner]['methodDeclarations'] = ['.method public fake()V']
        with self.assertRaisesRegex(ValueError, 'method declarations differ'):
            release.verify_target_origins(report, required)
        report['actualCoreOrigins']['candidate']['origin'][owner]['methodDeclarations'] = None
        with self.assertRaisesRegex(ValueError, 'full-class evidence differs'):
            release.verify_target_origins(report, required)

    def test_history_harness_and_tool_hashes_are_checked(self):
        report = copy.deepcopy(self.behavior)
        report['sourceHashes'] = {'host/tests/core_history_check.py': 'changed'}
        with self.assertRaisesRegex(ValueError, 'harness source changed'):
            self.verify_behavior(report)
        report = copy.deepcopy(self.behavior)
        report['inputsAndTools']['tools/java']['sha256'] = 'changed'
        with self.assertRaisesRegex(ValueError, 'tool identity changed'):
            self.verify_behavior(report)

    def test_history_cli_uses_final_candidate_config_and_preserves_failure_evidence(self):
        out, work = self.root / 'out/release', self.root / 'build/release'
        config = self.file('out/release/reports/regression-paths.json', b'{}')
        commands = []

        def run(args, label):
            commands.append((args, label))
            self.assertEqual(Path(args[args.index('--candidate-core') + 1]), self.candidate)
            self.assertEqual(Path(args[args.index('--reference-core') + 1]), self.history_reference)
            self.assertEqual(args[args.index('--config') + 1], config.resolve())
            target_work = Path(args[args.index('--work') + 1])
            target_work.mkdir(parents=True)
            (target_work / 'diagnostic.log').write_text('actual runner failure evidence')
            raise RuntimeError('fixture runner failed')

        ctx = SimpleNamespace(root=self.root, out=out, work=work, run=run)
        with self.assertRaisesRegex(RuntimeError, 'fixture runner failed'):
            release.run_history_regression(ctx, self.core_report, self.core)
        self.assertEqual(commands[0][1], 'release13-history-regression')
        self.assertEqual((out / 'history-regression-evidence/diagnostic.log').read_text(),
                         'actual runner failure evidence')

    def collection_report(self):
        report = copy.deepcopy(self.behavior)
        report['referenceCore'] = dict(path=str(self.reference), sha256=release.patch_core13.S1_BASELINE_SHA)
        report['historyReferenceDexSha256'] = release.HISTORY_BASELINE_SHA
        report['historySource']['staticProjectionOnly'] = True
        report['negativeControls'] = [dict(name=name, detected=True) for name in (
            'duplicate-refresh-time', 'false-key-wide-delete', 'false-clear-all',
            'null-coalesced-to-empty', 'name-pic-swapped')]
        common = {release.CACHE[1:] + name for name in ('RoomDataManger', 'VodCollect', 'VodCollectDao')}
        common |= {release.CACHE[1:] + 'RoomDataManger$' + str(index) for index in range(1, 5)}
        common |= {release.CACHE[1:] + '$$ExternalSynthetic$kp$' + name for name in (
            '113ec91f8c0326b50903821e102e6c9f', 'c63fa0ff873f0af69e07720813413a61')}
        report['actualCoreOrigins'] = dict(reference=self.origins(common, 'collect-reference'),
            candidate=self.origins(common | {release.CACHE[1:] + 'VodCollectStore'}, 'collect-candidate'))
        return report

    def test_collection_cli_uses_history_reference_but_executes_final_candidate(self):
        report = self.collection_report()
        out, work = self.root / 'out/collect-release', self.root / 'build/collect-release'
        config = self.file('out/collect-release/reports/regression-paths.json', b'{}')
        commands = []

        def run(args, label):
            commands.append((args, label))
            self.assertEqual(Path(args[args.index('--reference-core') + 1]), self.reference)
            self.assertEqual(Path(args[args.index('--history-reference') + 1]), self.history_reference)
            self.assertEqual(Path(args[args.index('--candidate-core') + 1]), self.candidate)
            self.assertEqual(Path(args[args.index('--config') + 1]), config)
            target = Path(args[args.index('--report') + 1])
            target.write_text(json.dumps(report))

        ctx = SimpleNamespace(root=self.root, out=out, work=work, run=run)
        bound = release.run_core_regression(ctx, self.core_report, self.core)
        self.assertEqual(commands[0][1], 'release13-core-regression')
        self.assertEqual(bound['candidateCoreSha256'], sha(self.core))
        self.assertEqual(bound['negativeControlsDetected'], 5)
        report['historySource']['staticProjectionOnly'] = False
        with self.assertRaisesRegex(ValueError, 'unmodified final candidate'):
            release.run_core_regression(ctx, self.core_report, self.core)

    def test_history_cli_accepts_bound_report_after_successful_runner(self):
        out, work = self.root / 'out/history-success', self.root / 'build/history-success'
        self.file('out/history-success/reports/regression-paths.json', b'{}')

        def run(args, label):
            self.assertEqual(label, 'release13-history-regression')
            Path(args[args.index('--report') + 1]).write_text(json.dumps(self.behavior))

        bound = release.run_history_regression(SimpleNamespace(root=self.root, out=out, work=work, run=run),
                                                self.core_report, self.core)
        self.assertEqual(bound['candidateCoreSha256'], sha(self.core))
        self.assertTrue(Path(bound['report']).is_file())

    def test_sourcebean_cli_replays_bound_candidate_and_preserves_evidence(self):
        out = self.root / 'out/sourcebean-success'
        config = self.file('out/sourcebean-success/reports/regression-paths.json', b'{}')
        report = self.sourcebean_behavior_report()
        seen = []

        def run(args, label):
            args = list(map(str, args))
            seen.append((args, label))
            self.assertEqual(label, 'release13-sourcebean-regression')
            self.assertEqual(Path(args[args.index('--reference-core') + 1]), self.sourcebean_reference)
            self.assertEqual(Path(args[args.index('--candidate-core') + 1]), self.candidate)
            self.assertEqual(Path(args[args.index('--config') + 1]), config)
            work = Path(args[args.index('--work') + 1])
            work.mkdir()
            (work / 'replay-marker').write_text('retained')
            Path(args[args.index('--report') + 1]).write_text(json.dumps(report))

        ctx = SimpleNamespace(root=self.root, out=out, run=run)
        result = release.run_sourcebean_regression(ctx, self.core_report, self.core)
        self.assertEqual(len(seen), 1)
        self.assertEqual(result['candidateCoreSha256'], sha(self.core))
        self.assertTrue(Path(result['report']).is_file())
        self.assertTrue((Path(result['evidenceDirectory']) / 'replay-marker').is_file())
        saved = json.loads(Path(result['report']).read_text())
        self.assertTrue(saved['evidenceCopyPreservesOriginalRuntimePaths'])

    def test_build_passes_actual_host_dex_to_core_and_binds_both_final_regressions(self):
        out, work = self.root / 'out/mock-release', self.root / 'build/mock-release'
        work.mkdir(parents=True)
        events = []

        def context(settings, component_work, component_out):
            return SimpleNamespace(root=self.root, work=component_work, out=component_out,
                                   commands=[], run=lambda *args, **kwargs: None)

        def host(ctx, prepared):
            events.append('host')
            (ctx.out / 'classes.dex').write_bytes(b'primary')
            (ctx.out / 'classes2.dex').write_bytes(b'secondary')
            return {'commands': []}

        def core(ctx, prepared, *, host_dex):
            events.append('core')
            self.assertEqual(host_dex, {'primary': out / 'dex/host13/classes.dex',
                                       'secondary': out / 'dex/host13/classes2.dex'})
            self.assertEqual(host_dex['secondary'].read_bytes(), b'secondary')
            return self.core, copy.deepcopy(self.core_report)

        def source(report, blob, root, host_dex):
            self.assertEqual(blob, self.core)
            self.assertEqual(report['artifact'], str(out / 'dex/core13/classes.dex'))
            self.assertEqual(root, self.root)
            self.assertEqual(host_dex['primary'], out / 'dex/host13/classes.dex')
            return {'coreDexSha256': sha(blob)}

        def regression(ctx, report, blob):
            self.assertEqual(Path(report['artifact']).read_bytes(), self.core)
            self.assertEqual(blob, self.core)
            return {'candidateCoreSha256': sha(blob)}

        ctx = SimpleNamespace(root=self.root, work=work, out=out, tools={'java': self.tool}, libraries={},
                              inputs={}, archive=self.root / 'archive', dex2jarLibraries=self.library_dir,
                              manifest={}, commands=[])
        ui_sha = {'candidateUiSha256': sha(b'ui')}
        with ExitStack() as stack:
            for target, value in (
                    ((release.driver, 'Context'), patch.object(release.driver, 'Context', side_effect=context)),
                    ((release.prepare_build13, 'prepare'), patch.object(release.prepare_build13, 'prepare',
                                                                      return_value={})),
                    ((release.build_host13, 'build_dex'), patch.object(release.build_host13, 'build_dex',
                                                                      side_effect=host)),
                    ((release.patch_core13, 'build_dex'), patch.object(release.patch_core13, 'build_dex',
                                                                      side_effect=core)),
                    ((release.patch_ui13, 'build_dex'), patch.object(release.patch_ui13, 'build_dex',
                                                                    return_value=(b'ui', {'commands': []}))),
                    ((release, 'verify_core_source'), patch.object(release, 'verify_core_source', side_effect=source)),
                    ((release, 'verify_ui_source'), patch.object(release, 'verify_ui_source',
                                                                return_value={'uiDexSha256': sha(b'ui')})),
                    ((release, 'run_regression'), patch.object(release, 'run_regression',
                                                              return_value=({}, {'suiteCount': 9}))),
                    ((release, 'run_core_regression'), patch.object(release, 'run_core_regression',
                                                                   side_effect=regression)),
                    ((release, 'run_history_regression'), patch.object(release, 'run_history_regression',
                                                                      side_effect=regression)),
                    ((release, 'run_sourcebean_regression'), patch.object(release, 'run_sourcebean_regression',
                                                                         side_effect=regression)),
                    ((release, 'run_appdata_regression'), patch.object(release, 'run_appdata_regression',
                                                                      side_effect=regression)),
                    ((release, 'run_historyhelper_regression'), patch.object(release, 'run_historyhelper_regression',
                                                                            side_effect=regression)),
                    ((release, 'run_roomdata_regression'), patch.object(release, 'run_roomdata_regression',
                                                                        side_effect=regression)),
                    ((release, 'run_vodinfo_regression'), patch.object(release, 'run_vodinfo_regression',
                                                                       side_effect=regression)),
                    ((release, 'run_playabledetail_regression'),
                     patch.object(release, 'run_playabledetail_regression', side_effect=regression)),
                    ((release, 'run_search_regression'), patch.object(release, 'run_search_regression',
                                                                     side_effect=regression)),
                    ((release, 'run_sourceline_regression'), patch.object(release, 'run_sourceline_regression',
                                                                         return_value=ui_sha)),
                    ((release, 'run_visibility_regression'), patch.object(release, 'run_visibility_regression',
                                                                         return_value=ui_sha)),
                    ((release, 'run_search_scheduler_regression'),
                     patch.object(release, 'run_search_scheduler_regression', return_value=ui_sha)),
                    ((release, 'run_search_history_regression'),
                     patch.object(release, 'run_search_history_regression', return_value=ui_sha)),
                    ((release, 'run_search_aggregate_regression'),
                     patch.object(release, 'run_search_aggregate_regression', return_value=ui_sha)),
                    ((release, 'run_search_prefs_regression'),
                     patch.object(release, 'run_search_prefs_regression', return_value=ui_sha)),
                    ((release, 'run_search_state_regression'),
                     patch.object(release, 'run_search_state_regression', return_value=ui_sha)),
                    ((release.package_build13, 'package_release'),
                     patch.object(release.package_build13, 'package_release', return_value={
                         'dexSha256': {'core': sha(self.core), 'ui': sha(b'ui')},
                         'authentication': {'finalHostAndCore': True, 'finalUiAndMedia3': True}})),
            ):
                stack.enter_context(value)
            result = release.build(ctx)
        self.assertEqual(events, ['host', 'core'])
        self.assertEqual(result['sourceCoreClasses'], 9)
        self.assertEqual(result['coreVodInfoMigratedMethods'], 4)
        self.assertEqual(result['coreVodInfoBehaviorCases'], 48)
        self.assertEqual(result['coreVodInfoNegativeControls'], 7)
        self.assertEqual(result['vodInfoRegression']['candidateCoreSha256'], sha(self.core))
        self.assertTrue(result['coreSource']['coreVodInfoBehaviorTestsExecuted'])
        self.assertEqual(result['corePlayableDetailMigratedMethods'], 1)
        self.assertEqual(result['corePlayableDetailBehaviorCases'], release.PLAYABLEDETAIL_CASES)
        self.assertEqual(result['corePlayableDetailNegativeControls'],
                         len(release.PLAYABLEDETAIL_NEGATIVES))
        self.assertEqual(result['playableDetailRegression']['candidateCoreSha256'], sha(self.core))
        self.assertTrue(result['coreSource']['corePlayableDetailBehaviorTestsExecuted'])
        self.assertEqual(result['coreCollectionWrapperMethods'], 4)
        self.assertEqual(result['coreHistoryWrapperMethods'], 3)
        self.assertEqual(result['historyRegression']['candidateCoreSha256'], sha(self.core))
        self.assertEqual(result['coreRegression']['candidateCoreSha256'], sha(self.core))
        self.assertEqual(result['sourceBeanRegression']['candidateCoreSha256'], sha(self.core))
        self.assertEqual(result['appDataRegression']['candidateCoreSha256'], sha(self.core))
        self.assertEqual(result['historyHelperRegression']['candidateCoreSha256'], sha(self.core))
        self.assertEqual(result['roomDataRegression']['candidateCoreSha256'], sha(self.core))
        self.assertEqual(result['searchRegression']['candidateCoreSha256'], sha(self.core))
        self.assertEqual(result['searchSchedulerRegression']['candidateUiSha256'], sha(b'ui'))
        self.assertEqual(result['searchHistoryRegression']['candidateUiSha256'], sha(b'ui'))
        self.assertEqual(result['searchAggregateRegression']['candidateUiSha256'], sha(b'ui'))
        self.assertEqual(result['searchPrefsRegression']['candidateUiSha256'], sha(b'ui'))
        self.assertEqual(result['searchUiStateRegression']['candidateUiSha256'], sha(b'ui'))
        self.assertEqual(result['uiSourceStateBehaviorCases'], release.UI_STATE_CASES)
        self.assertTrue(result['coreSource']['coreSearchBehaviorTestsExecuted'])
        self.assertTrue(result['coreSource']['authenticatedContainerReadback'])
        self.assertTrue(result['coreSource']['coreSourceBeanBehaviorTestsExecuted'])
        self.assertTrue(result['coreSource']['coreHistoryHelperBehaviorTestsExecuted'])
        self.assertTrue(result['coreSource']['coreRoomDataBehaviorTestsExecuted'])
        self.assertTrue(result['wholeRoomDataMangerSourceRestored'])
        self.assertEqual(result['coreRoomDataMigratedMethods'], len(release.ROOMDATA_SOURCE_METHODS))
        self.assertEqual(result['coreRoomDataFrozenSynthetics'], len(release.ROOMDATA_FROZEN_METHODS))
        self.assertEqual(result['coreRoomDataBehaviorCases'], release.ROOMDATA_CASES)
        self.assertEqual(result['coreRoomDataNegativeControls'], len(release.ROOMDATA_NEGATIVES))

    def test_source_tool_snapshot_detects_mutation_and_library_addition(self):
        ctx = SimpleNamespace(root=self.root, tools={'java': self.tool}, libraries={}, dex2jarLibraries=self.library_dir)
        snapshot = release.regression_snapshot(ctx)
        release.verify_regression_snapshot(snapshot, self.root)
        self.file('external/jars/extra.jar', b'extra')
        with self.assertRaisesRegex(ValueError, 'inventory changed'):
            release.verify_regression_snapshot(snapshot, self.root)
        snapshot = release.regression_snapshot(ctx)
        self.tool.write_bytes(b'changed tool')
        with self.assertRaisesRegex(ValueError, 'tool identity changed'):
            release.verify_regression_snapshot(snapshot, self.root)
        snapshot = release.regression_snapshot(ctx)
        self.runner.write_text('# changed source\n')
        with self.assertRaisesRegex(ValueError, 'source snapshot changed'):
            release.verify_regression_snapshot(snapshot, self.root)

    def test_collection_history_sourcebean_and_authenticated_package_must_share_core_sha(self):
        result = dict(dexSha256={'core': sha(self.core)}, authentication={'finalHostAndCore': True})
        source = dict(coreDexSha256=sha(self.core))
        collection, history, sourcebean, appdata, historyhelper, roomdata, search, vodinfo, playable = (
            dict(candidateCoreSha256=sha(self.core)) for _ in range(9))
        release.verify_packaged_core(result, source, collection, history, sourcebean, appdata,
                                     historyhelper, roomdata, search, vodinfo, playable)
        for row, key in ((collection, 'candidateCoreSha256'), (history, 'candidateCoreSha256'),
                         (sourcebean, 'candidateCoreSha256'), (appdata, 'candidateCoreSha256'),
                         (historyhelper, 'candidateCoreSha256'),
                         (roomdata, 'candidateCoreSha256'),
                         (vodinfo, 'candidateCoreSha256'),
                         (playable, 'candidateCoreSha256'),
                         (search, 'candidateCoreSha256'), (source, 'coreDexSha256')):
            old = row[key]
            row[key] = 'prehistory-sha'
            with self.assertRaisesRegex(ValueError, 'independently behavior-tested bytes'):
                release.verify_packaged_core(result, source, collection, history, sourcebean, appdata,
                                             historyhelper, roomdata, search, vodinfo, playable)
            row[key] = old
        result['authentication']['finalHostAndCore'] = False
        with self.assertRaises(ValueError):
            release.verify_packaged_core(result, source, collection, history, sourcebean, appdata,
                                         historyhelper, roomdata, search, vodinfo, playable)


if __name__ == '__main__':
    unittest.main()
