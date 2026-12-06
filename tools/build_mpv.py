"""Rebuild the owned MPV Java adapter, retaining authenticated native/resources."""
import copy
import hashlib
import json
from pathlib import Path
import re
import sys


def build(ctx):
    project = ctx.root / 'mpv-channel'
    sys.path[:0] = [str(project / 'open-plugins'), str(project), str(ctx.root)]
    from package_split import verify_plugin, verify_host, validate_metadata
    from package_channel import member_table, raw_json, zip_members, unpacked_symbols
    from package_subtitles import seal, dex_facts
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.serialization import Encoding, pkcs12

    sha = lambda data: hashlib.sha256(data).hexdigest()
    root = (ctx.archive / 'payload-root.key').read_bytes()
    signer = json.loads((ctx.archive / 'signer-public.json').read_text())['certificate_sha256']
    meta, members = verify_plugin(ctx.inputs['mpv'].read_bytes(), root, signer)
    ui, _ = verify_plugin(ctx.inputs['ui'].read_bytes(), root, signer)
    _, host, _ = verify_host(ctx.inputs['host'].read_bytes(), root, signer)
    if (meta['pluginId'], meta['pluginVersion']) != ('mpv', '1.0.9'):
        raise ValueError('Expected the fixed MPV 1.0.9 reference')

    adapter = ctx.work / 'adapter'
    env = {
        'KORE_ADAPTER_WORK': str(adapter),
        'KORE_ANDROID_JAR': str(ctx.tools['android']),
        'KORE_D8': str(ctx.tools['d8']),
        'KORE_TIMING_WORK': str(ctx.work / 'timing'),
        'KORE_VIEWPORT_WORK': str(ctx.work / 'viewport'),
        'KORE_VIEWPORT_REPORT': str(ctx.work / 'reports/viewport.json'),
    }
    suites = [
        ('adapter', 'tests/adapter_check.py'),
        ('subtitles', 'tests/subtitle_adapter_check.py'),
        ('audio', 'tests/audio_adapter_check.py'),
        ('resume', 'local-resume/mpv_timing_check.py'),
        ('viewport', 'portrait-subtitles/mpv_viewport_check.py'),
    ]
    checks = {}
    for label, script in suites:
        output = ctx.run([sys.executable, '-B', project / script], 'mpv-' + label, env=env)
        for name, count in re.findall(r'(\w+_PASS) checks=(\d+)', output):
            checks[name] = int(count)
    required = {'ADAPTER_CHECK_PASS', 'TRACKS_CHECK_PASS', 'DECODER_CHECK_PASS',
                'SUBTITLE_CHECK_PASS', 'AUDIO_CHECK_PASS', 'RESUME_TIMING_PASS',
                'MPV_VIEWPORT_CHECK_PASS'}
    if set(checks) != required:
        raise RuntimeError('MPV suite markers missing or changed: ' + repr(sorted(required - set(checks))))
    dex = (adapter / 'dex/classes.dex').read_bytes()
    # This engineering build freezes behavior; future functional releases need their own review.
    if dex != members['classes.dex']:
        raise ValueError('Recompiled MPV DEX differs from the fixed 1.0.9 reference')
    facts = dex_facts(dex, 'p2d/mpv')
    exports = unpacked_symbols(meta['compatibility']['exports'])
    if not exports <= facts['symbols']:
        raise ValueError('MPV export metadata does not match the recompiled DEX')
    if not unpacked_symbols(meta['compatibility']['imports']['host']) <= unpacked_symbols(host['pluginSystem']['exports']):
        raise ValueError('MPV-to-host contract changed')
    if not unpacked_symbols(ui['compatibility']['imports']['mpv']) <= exports:
        raise ValueError('UI-to-MPV contract changed')

    key, cert, _ = pkcs12.load_key_and_certificates(
        (ctx.archive / 'kore-own.keystore').read_bytes(),
        (ctx.archive / 'keystore-password.txt').read_bytes().strip())
    if sha(cert.public_bytes(Encoding.DER)) != signer:
        raise ValueError('Signing certificate differs from the fixed identity')
    rebuilt = dict(members, **{'classes.dex': dex})
    plain = zip_members(rebuilt)
    info = copy.deepcopy(meta)
    info.update(contentSha256=sha(plain), files=member_table(rebuilt))
    cipher, payload = seal(root, plain, 'mpv', 'arm64-v8a', info['guardSha256'])
    info['payload'].update(payload)
    validate_metadata(info)
    raw_meta = raw_json(info)
    raw = zip_members({'plugin.json': raw_meta,
                      'plugin.sig': key.sign(raw_meta, padding.PKCS1v15(), hashes.SHA256()),
                      'payload.kpg': cipher})
    verified, decoded = verify_plugin(raw, root, signer)
    if verified != info or decoded != members:
        raise ValueError('Sealed MPV does not match the fixed reference payload')
    output = ctx.out / 'mpv-arm64-v8a-own-1.0.9.koreplugin'
    with output.open('xb') as stream:
        stream.write(raw)
    return {
        'artifacts': [{'path': str(output), 'sha256': sha(raw), 'bytes': len(raw),
                       'plugin': 'mpv', 'version': '1.0.9', 'dexSha256': sha(dex)}],
        'checks': {'suites': checks, 'uniqueAssertions': sum(checks.values()),
                   'referencePayloadIdentical': True, 'recompiledDexByteIdentical': True,
                   'nativeAndResourcesUnchanged': True, 'contractsVerified': True},
        'compatibility': info['compatibility'],
        'sourceModule': 'mpv-channel/src',
        'fixedBinaryDependency': 'MPV native libraries/resources from authenticated 1.0.9',
        'deviceTestsExecuted': False,
    }
