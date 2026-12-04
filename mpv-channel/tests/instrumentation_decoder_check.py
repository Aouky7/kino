#!/usr/bin/env python3
"""Static/self-contained checks for the optional decoder instrumentation path."""
from pathlib import Path
import importlib.util
import re

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = Path('/root/workspace/kore-mpv-p0/build/assets/sample.mp4')
FIXTURE_SHA = 'f6863173c19ebc6dba5c427f611056455b24720d26e1aa10840f02d6ebda062e'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    builder = load('decoder_instrumentation_builder', ROOT/'build_instrumentation.py')
    runner = load('decoder_instrumentation_runner', ROOT/'run_integration.py')
    source = (ROOT/'instrumentation/src/com/koreplay/mpvcheck/PlayerInstrumentation.java').read_text()

    assert FIXTURE.is_file()
    import hashlib
    assert hashlib.sha256(FIXTURE.read_bytes()).hexdigest() == FIXTURE_SHA

    default_build, default_report, default_native = builder.build_paths(False)
    candidate_build, candidate_report, candidate_native = builder.build_paths(True)
    assert default_build == Path('/tmp/rev-kore-mpv-channel/build/instrumentation')
    assert default_report == ROOT/'reports/instrumentation-build.json'
    assert default_native == ROOT/'reports/native-aliases.json'
    assert candidate_build == Path('/tmp/rev-kore-mpv-channel/decoder/build/instrumentation')
    assert candidate_report == ROOT/'reports/decoder/instrumentation-build.json'
    assert candidate_native == ROOT/'reports/decoder/native-aliases.json'
    assert candidate_build != default_build

    adb = ['adb', '-s', 'SERIAL']
    base = runner.instrumentation_command(adb, 'check-1', 1, 2, 'true', False)
    candidate = runner.instrumentation_command(adb, 'check-1', 1, 2, 'true', True)
    assert base == adb + ['shell', 'am', 'instrument', '-w', '-r', '-e', 'run_id', 'check-1',
                          '-e', 'rounds', '1', '-e', 'cycles', '2', '-e', 'controls', 'true',
                          runner.COMPONENT]
    assert candidate[:-1] == base[:-1] + ['-e', 'decoder_modes', 'true']
    assert candidate[-1] == runner.COMPONENT

    for token in [
        'arguments.getString("decoder_modes", "false")',
        'getVideoDecodeMode', 'setVideoDecodeMode', 'getDecoderInfo',
        'getHwdecCurrent', 'getVideoDecoder', 'getVideoOutput',
        'for (int mode = 0; mode <= 2; mode++)',
        '"no".equalsIgnoreCase(normalized)',
        '"unconfirmed"', '"default_engine_captured"',
        '"preference_restored"', 'restoreDecoderPreferences()',
        'if (decoderModes) runDecoderModes();',
    ]:
        assert token in source, token
    on_start = re.search(r'@Override public void onStart\(\) \{(.*?)\n    \}', source, re.S).group(1)
    assert on_start.index('runDecoderModes();') < on_start.index('restoreDecoderPreferences()')
    assert 'if (decoderModes) prepareDecoderPreferences();' in source
    assert 'Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK' in source
    assert 'am start -W -n ' in source
    assert '"Status: ok"' in source
    assert 'main_start_shell_return' in source
    assert 'private static String classifyHwdecCurrent(String current)' in source

    mode_body = re.search(r'private static String classifyHwdecCurrent\(String current\) \{(.*?)\n    \}', source, re.S).group(1)
    assert 'current == null ? "" : current.trim()' in mode_body
    assert 'normalized.isEmpty() ? "unconfirmed"' in mode_body
    assert '"no".equalsIgnoreCase(normalized) ? "software" : "hardware"' in mode_body

    # Every requested mode uses a fresh VideoView and releases it even when assertions throw.
    loop = re.search(r'private void runDecoderModes\(\) throws Exception \{(.*?)\n    \}', source, re.S).group(1)
    assert loop.index('setDecoderMode(mode, label)') < loop.index('try {')
    assert 'open(3, fixture)' in loop and 'decoderControls(label)' in loop
    assert 'finally {\n                releaseView();\n            }' in loop

    restore = re.search(r'private boolean restoreDecoderPreferences\(\) \{(.*?)\n    \}', source, re.S).group(1)
    assert restore.index('videoDecodeMode') < restore.index('defaultEngine')
    assert 'restored = false' in restore
    assert restore.count('catch (Throwable problem)') == 2
    assert 'getEngineMethod.invoke(playbackPrefs)' in restore
    assert 'setEngineMethod.invoke(playbackPrefs, original)' in restore

    print('INSTRUMENTATION_DECODER_CHECK_PASS fixture_sha256=verified')
    print('INSTRUMENTATION_DECODER_CHECK_PASS base_paths_and_default_command=preserved')
    print('INSTRUMENTATION_DECODER_CHECK_PASS candidate_paths_and_decoder_extra=isolated')
    print('INSTRUMENTATION_DECODER_CHECK_PASS three_modes_controls_observation_and_independent_restore=present')


if __name__ == '__main__':
    main()
