#!/usr/bin/env python3
"""Exercise pinned MPV 1.1.4 inputs and reject changes outside ELF dependency strings."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.dont_write_bytecode = True
PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
import prepare_native as native


def readelf(option, path):
    return subprocess.run(['readelf', option, '-W', str(path)], check=True, capture_output=True).stdout


def expect_value_error(action, message):
    try:
        action()
    except ValueError as error:
        assert message in str(error), str(error)
    else:
        raise AssertionError('Expected validation failure: '+message)


def main():
    checks = []
    baseline_report = (PROJECT/'reports/native-aliases.json').read_bytes()
    baseline_outputs = {name: native.sha((native.OUT/name).read_bytes())
                        for name in native.ALIASES.values() if (native.OUT/name).is_file()}
    baseline_hashes = {name: info['sha256'] for name, info in json.loads(baseline_report)['libraries'].items()}
    with patch.object(native, 'legacy_main') as legacy, patch.object(native, 'prepare_decoder_candidate') as candidate:
        native.main([])
        legacy.assert_called_once_with()
        candidate.assert_not_called()
        native.main(['--decoder-candidate'])
        candidate.assert_called_once_with()
    checks.append('default CLI delegates to unchanged legacy routine; candidate requires explicit flag')

    native.DECODER_WORK.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='check-', dir=native.DECODER_WORK) as temporary:
        root = Path(temporary)
        output = root/'native/arm64-v8a'
        report_path = root/'report/native-aliases.json'
        work = root/'work'
        bad_apk = root/'wrong.apk'
        bad_apk.write_bytes(b'not the pinned archive')

        def rejected(specs, message):
            with patch.object(native, 'DECODER_APKS', specs):
                expect_value_error(native.prepare_decoder_candidate, message)
            assert not output.exists(), 'Invalid inputs created native output'
            assert not report_path.exists(), 'Invalid inputs created a report'
            assert not work.exists(), 'Invalid inputs created staging files'

        with patch.object(native, 'DECODER_OUT', output), patch.object(native, 'DECODER_REPORT', report_path), \
                patch.object(native, 'DECODER_WORK', work), redirect_stdout(StringIO()):
            for kind in ['host', 'runtime']:
                specs = deepcopy(native.DECODER_APKS)
                specs[kind]['path'] = bad_apk
                rejected(specs, 'APK SHA-256 mismatch')
            checks.append('wrong host and runtime APK samples rejected before any output/staging/report')
            for kind, spec in native.DECODER_APKS.items():
                for name, (size, _) in spec['libraries'].items():
                    specs = deepcopy(native.DECODER_APKS)
                    specs[kind]['libraries'][name] = (size, '0'*64)
                    rejected(specs, 'Library SHA-256 mismatch: '+name)
            checks.append('all four member digest mismatches rejected before any output/staging/report')
            result = native.prepare_decoder_candidate()
            assert json.loads(report_path.read_text()) == result
            assert {item.name for item in output.iterdir()} == set(native.ALIASES.values())
            for new_name, info in result['libraries'].items():
                original = work/'original/arm64-v8a'/info['sourceName']
                aliased = output/new_name
                before, after = original.read_bytes(), aliased.read_bytes()
                assert native.sha(before) == info['sourceSha256']
                assert native.sha(after) == info['sha256']
                assert len(before) == len(after) == info['bytes']
                assert before[:64] == after[:64]
                assert readelf('--program-headers', original) == readelf('--program-headers', aliased)
                assert readelf('--dyn-syms', original) == readelf('--dyn-syms', aliased)
                _, code_before, _ = native.elf(before)
                _, code_after, _ = native.elf(after)
                assert code_before and code_before == code_after == info['executableSectionHashes']
                restored = bytearray(after)
                for edit in info['edits']:
                    offset = edit['offset']
                    assert len(edit['value']) == len(edit['replacement'])
                    assert after[offset:offset+len(edit['replacement'])] == edit['replacement'].encode()
                    restored[offset:offset+len(edit['value'])] = edit['value'].encode()
                assert bytes(restored) == before, 'Non-alias bytes changed: '+new_name
            checks.append('four files retain ELF header, readelf program headers/dynsym, executable sections and all non-alias bytes')

            expected_private = {
                'libmpv_cxx_rt.so': set(),
                'libmpvffm.so': {'libmpv_cxx_rt.so'},
                'libmpv.so': {'libmpvffm.so', 'libmpv_cxx_rt.so'},
                'libmpvjni.so': {'libmpvffm.so', 'libmpv.so', 'libmpv_cxx_rt.so'},
            }
            expected_android = {
                'libmpv_cxx_rt.so': {'libc.so', 'libm.so', 'libdl.so'},
                'libmpvffm.so': {'libc.so', 'libm.so', 'libdl.so', 'libz.so', 'libandroid.so', 'libmediandk.so'},
                'libmpv.so': {'libc.so', 'libm.so', 'libdl.so', 'libz.so', 'libvulkan.so', 'libandroid.so',
                              'libEGL.so', 'libGLESv2.so', 'libOpenSLES.so'},
                'libmpvjni.so': {'libc.so', 'libm.so', 'libdl.so', 'liblog.so'},
            }
            for name, graph in result['dependencyClosure'].items():
                assert set(graph['private']) == expected_private[name], (name, graph)
                assert set(graph['android']) == expected_android[name], (name, graph)
            for unresolved in ['libffmpeg.so', 'libc++_shared.so', 'libunknown.so']:
                bad = deepcopy(result['libraries'])
                bad['libmpv.so']['dynamicNames'].append({'tag': 'NEEDED', 'value': unresolved, 'offset': 0})
                expect_value_error(lambda: native.check_closure(bad), 'Unresolved native dependency')
            bad = deepcopy(result['libraries'])
            del bad['libmpvffm.so']
            expect_value_error(lambda: native.check_closure(bad), 'exactly four')
            checks.append('exact private/Android dependency sets; old names, unknown edges and missing closure member rejected')

            original = (work/'original/arm64-v8a/libplayer.so').read_bytes()
            aliased = (output/'libmpvjni.so').read_bytes()
            shoff, = struct.unpack_from('<Q', original, 40)
            shsize, shnum, shstr = struct.unpack_from('<HHH', original, 58)
            sections = [struct.unpack_from('<IIQQQQIIQQ', original, shoff+i*shsize) for i in range(shnum)]
            strings = sections[shstr]
            section_names = original[strings[4]:strings[4]+strings[5]]
            text, = [item for item in sections if section_names[item[0]:].split(b'\0', 1)[0] == b'.text']
            bad = bytearray(aliased)
            bad[text[4]] ^= 1
            expect_value_error(lambda: native.check_alias_bytes(original, bad, 'libplayer.so'), 'Executable sections changed')
            phoff, = struct.unpack_from('<Q', original, 32)
            bad = bytearray(aliased)
            bad[phoff+48] ^= 1
            expect_value_error(lambda: native.check_alias_bytes(original, bad, 'libplayer.so'), 'Program headers changed')
            bad = bytearray(aliased)
            bad[8] ^= 1
            expect_value_error(lambda: native.check_alias_bytes(original, bad, 'libplayer.so'), 'ELF header changed')
            checks.append('text byte, program header and ELF header tampering rejected by preservation checks')

            existing = {path.name: native.sha(path.read_bytes()) for path in output.iterdir()}
            existing_report = report_path.read_bytes()
            specs = deepcopy(native.DECODER_APKS)
            specs['runtime']['path'] = bad_apk
            with patch.object(native, 'DECODER_APKS', specs):
                expect_value_error(native.prepare_decoder_candidate, 'APK SHA-256 mismatch')
            assert existing == {path.name: native.sha(path.read_bytes()) for path in output.iterdir()}
            assert existing_report == report_path.read_bytes()
            checks.append('rejected rerun leaves pre-existing valid candidate/report byte-identical')

        with patch.object(native, 'OUT', root/'legacy/native'), patch.object(native, 'PROJECT', root/'legacy'), \
                redirect_stdout(StringIO()):
            native.legacy_main()
            legacy_report = json.loads((root/'legacy/reports/native-aliases.json').read_text())
            assert legacy_report == json.loads(baseline_report)
            assert {name: native.sha((native.OUT/name).read_bytes()) for name in native.ALIASES.values()} == baseline_hashes
        checks.append('legacy preparation redirected to tmp reproduces the existing report and four output hashes exactly')

    assert (PROJECT/'reports/native-aliases.json').read_bytes() == baseline_report
    assert {name: native.sha((native.OUT/name).read_bytes()) for name in native.ALIASES.values()
            if (native.OUT/name).is_file()} == baseline_outputs
    summary = {'status': 'passed', 'checks': checks, 'nativeLibraries': 4, 'inputDigestNegativeCases': 6,
               'runtimeLoaded': False, 'deviceUsed': False, 'legacyArtifactsUnchanged': True}
    report = PROJECT/'reports/decoder/native-tests.json'
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print('NATIVE_UPDATE_CHECK_PASS')


if __name__ == '__main__':
    main()
