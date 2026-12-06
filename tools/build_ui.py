"""Rebuild the issued UI progress fix with isolated work, reports and output."""
import hashlib
import json
import shutil
import sys


def compare_reference_dex(ctx, reference, candidate):
    result = {'referenceDexSha256': hashlib.sha256(reference).hexdigest(),
              'rebuiltDexSha256': hashlib.sha256(candidate).hexdigest(),
              'dexByteIdentical': reference == candidate,
              'canonicalSmaliEqual': True, 'canonicalComparisonExecuted': False}
    if reference == candidate:
        return result
    directory = ctx.work / 'reference-dex'
    directory.mkdir()
    inventories = []
    for label, data in (('reference', reference), ('rebuilt', candidate)):
        dex = directory / (label + '.dex')
        dex.write_bytes(data)
        tree = directory / label
        ctx.run([ctx.tools['baksmali'], 'd', '--jobs', '2', dex, '-o', tree],
                'ui-reference-' + label)
        inventories.append({path.relative_to(tree).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                            for path in tree.rglob('*.smali')})
    before, after = inventories
    if not before or before != after:
        changed = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
        raise ValueError('UI reference canonical DEX differs: ' + repr(changed[:8]))
    result.update(canonicalComparisonExecuted=True, canonicalSmaliFiles=len(before))
    return result


def build(ctx):
    project = ctx.root / 'mpv-channel'
    scripts = project / 'progress-controls'
    work = ctx.work / 'progress'
    reports = ctx.work / 'reports'
    env = {
        'KORE_PROGRESS_WORK': str(work),
        'KORE_PROGRESS_BASE': str(ctx.inputs['ui_base']),
        'KORE_PROGRESS_ARCHIVE': str(ctx.archive),
        'KORE_PROGRESS_REPORTS': str(reports),
        'KORE_PROGRESS_OUT': str(ctx.out),
        'KORE_PROGRESS_DEX2JAR': str(ctx.tools['dex2jar']),
        'KORE_PROGRESS_NO_DELIVERY': '1',
    }
    phases = [
        ('prepare', 'prepare.py', ['--disassemble'], 0),
        ('red', 'path_check.py', ['--label', 'red'], 1),
        ('patch', 'patch.py', [], 0),
        ('isolation', 'verify.py', [], 0),
        ('green', 'path_check.py', ['--tree', str(work / 'build/ui-smali'), '--label', 'green'], 0),
        ('package', 'package.py', [], 0),
    ]
    for label, script, arguments, expected in phases:
        ctx.run([sys.executable, '-B', scripts / script, *arguments], 'ui-' + label,
                expected=expected, env=env)

    sys.path[:0] = [str(project / 'open-plugins'), str(project)]
    from package_split import verify_plugin
    root_key = (ctx.archive / 'payload-root.key').read_bytes()
    signer = json.loads((ctx.archive / 'signer-public.json').read_text())['certificate_sha256']
    reference, reference_members = verify_plugin(ctx.inputs['ui'].read_bytes(), root_key, signer)
    output = ctx.out / 'ui-arm64-v8a-own-1.0.26.koreplugin'
    raw = output.read_bytes()
    metadata, members = verify_plugin(raw, root_key, signer)
    if (metadata['pluginId'], metadata['pluginVersion']) != ('ui', '1.0.26'):
        raise ValueError('Rebuilt UI identity differs from 1.0.26')
    unchanged = lambda values: {name: data for name, data in values.items() if name != 'classes.dex'}
    stable_metadata = lambda values: {name: value for name, value in values.items()
                                     if name not in {'contentSha256', 'files', 'payload'}}
    if (unchanged(members) != unchanged(reference_members) or
            stable_metadata(metadata) != stable_metadata(reference)):
        raise ValueError('Rebuilt UI resources or metadata differ from the issued 1.0.26')
    reference_check = compare_reference_dex(ctx, reference_members['classes.dex'], members['classes.dex'])
    (reports / 'reference-dex.json').write_text(json.dumps(reference_check, indent=2) + '\n')
    records = {path.stem: json.loads(path.read_text()) for path in reports.glob('*.json')}
    required = {'inputs', 'patch', 'isolation', 'path-red', 'path-green', 'path-sealed', 'build-record'}
    if not required <= records.keys():
        raise ValueError('UI verification records are incomplete')
    package = records['build-record']
    if package['deliveryPath'] is not None or package['changedMethodCount'] != 2:
        raise ValueError('UI engineering build performed an unexpected delivery or edit')
    for label, expected, marker in (
            ('red', 1, 'checks=84 failures=2'),
            ('green', 0, 'VISIBILITY_PASS checks=84 failures=0'),
            ('sealed', 0, 'VISIBILITY_PASS checks=84 failures=0')):
        record = records['path-' + label]
        if record['exitCode'] != expected or marker not in record['output']:
            raise ValueError('UI branch replay did not match: ' + label)
    shutil.copytree(reports, ctx.out / 'reports')
    sha = lambda data: hashlib.sha256(data).hexdigest()
    return {
        'artifacts': [{'path': str(output), 'sha256': sha(raw), 'bytes': len(raw),
                       'plugin': 'ui', 'version': '1.0.26', 'dexSha256': sha(members['classes.dex'])}],
        'checks': {'branchAssertionsPerReplay': 84, 'expectedBaselineFailures': 2,
                   'candidateReplayPassed': True, 'sealedPayloadReplayPassed': True,
                   'changedMethodCount': 2,
                   'unchangedMethodCount': records['isolation']['unchangedMethods'],
                   'referenceDexByteIdentical': reference_check['dexByteIdentical'],
                   'referenceDexCanonicalIdentical': reference_check['canonicalSmaliEqual'],
                   'referenceNonDexMembersIdentical': True, 'compatibilityUnchanged': True,
                   'independentOutputOnly': True},
        'compatibility': metadata['compatibility'],
        'sourceModule': 'mpv-channel/progress-controls',
        'fixedBinaryDependency': 'Authenticated UI 1.0.25 baseline; issued 1.0.26 verification reference',
        'verificationReports': str(ctx.out / 'reports'),
        'deviceTestsExecuted': False,
    }
