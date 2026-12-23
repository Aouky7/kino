#!/usr/bin/env python3
"""Pure-stdlib contract check for core open-player routing (OpenPlayers, PlayerHelper, LivePlayerManager).

Run from repo root: python3 -B tools/kino/open-player-contract-check.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / 'core/src/main/java/com/github/tvbox/osc'
OPEN = ROOT / 'core/src/main/java/com/koreplay/plugins/open/OpenPlayers.java'
HELPER = CORE / 'util/PlayerHelper.java'
LIVE = CORE / 'bean/LivePlayerManager.java'


def norm(text):
    return re.sub(r'\s+', ' ', text).strip()


def method_body(source, name):
    m = re.search(r'\b' + re.escape(name) + r'\s*\([^)]*\)\s*\{', source)
    assert m, f'method {name} not found'
    start = m.start()
    depth, i = 0, m.end() - 1
    for pos in range(i, len(source)):
        if source[pos] == '{':
            depth += 1
        elif source[pos] == '}':
            depth -= 1
            if depth == 0:
                return source[start:pos + 1]
    raise AssertionError(f'unbalanced braces in {name}')


def check_open():
    s = OPEN.read_text(encoding='utf-8')
    n = norm(s)
    assert 'package com.koreplay.plugins.open;' in s, 'OpenPlayers package mismatch'
    assert 'public final class OpenPlayers' in s, 'OpenPlayers class declaration mismatch'
    assert 'import kotlin.Pair;' in s, 'kotlin.Pair import missing'

    # Exact public API signatures used by parallel UI code (Kotlin/Java direct calls).
    signatures = [
        r'public static HashMap<Integer,\s*String> playersInfo\(\)',
        r'public static List<(kotlin\.)?Pair<Integer,\s*String>> choices\(\)',
        r'public static boolean isAvailable\(int \w+\)',
        r'public static boolean hasInstalledPlayer\(\)',
        r'public static String name\(int \w+\)',
        r'public static PlayerFactory createFactory\(int \w+\)',
        r'public static void validateRegistration\(JSONObject \w+\)',
        r'public static void validatePair\(JSONObject \w+,\s*JSONObject \w+\)',
        r'public static Map<String,\s*String> getFailures\(\)',
    ]
    for sig in signatures:
        assert re.search(sig, s), f'missing signature: {sig}'

    # core must not compile-time depend on app-mobile classes or host internals.
    forbidden = [
        r'import\s+com\.github\.tvbox\.osc\.mobile\.',
        r'import\s+com\.koreplay\.player\.mpv\.',
        r'\bOpenPluginLoader\s*\.',
        r'\bCapabilityBootstrap\s*\.',
        r'PluginCompatibility\.INSTANCE',
        r'new\s+PluginCompatibility\b',
        r'MpvPlayerFactory\s*\.create\s*\(',
    ]
    for pat in forbidden:
        assert not re.search(pat, s), f'forbidden compile-time reference: {pat}'

    # Legacy mapping and MPV default factory class (resolved reflectively by class name).
    assert '"ijk".equals(id)) return 1;' in n
    assert '"media3".equals(id)) return 2;' in n
    assert '"mpv".equals(id)) return 3;' in n
    for label in ('IJK', 'EXO', 'MPV'):
        assert f'"{label}"' in s, f'missing legacy label {label}'
    assert '"com.koreplay.player.mpv.MpvPlayerFactory"' in s, 'MPV default factoryClass missing'
    assert re.search(r'"mpv"\.equals\(id\).*?configuredFactory\s*=\s*MPV_DEFAULT_FACTORY', s, re.S), \
        'MPV default factory only applied for pluginId=mpv without factoryClass'

    # External player entries 10..14 retained.
    for key, title in [(10, 'MX播放器'), (11, 'Reex播放器'), (12, 'Kodi播放器'),
                       (13, '附近Koreplay'), (14, 'VLC播放器')]:
        assert f'result.put(Integer.valueOf({key}), "{title}")' in n, f'missing external player {key}'

    # EngineId rules: new plugins >=100, legacy fixed, conflicts quarantined.
    assert 'value >= 100 : value == old' in n
    assert 'value <= Integer.MAX_VALUE' in n
    assert 'number instanceof Integer || number instanceof Long' in n
    assert 'conflicts.add' in s and '!conflicts.contains' in s
    assert 'validatePair' in s and 'a.engine != b.engine' in n

    # Self-contained GZIP+Base64 symbol decoding and public class + public static create checks.
    assert 'GZIPInputStream' in s and 'Base64.decode' in s
    assert '"C|" + descriptor + "|"' in s and 'parseFlags(fields[2]) & 1' in s
    assert '"M|" + descriptor + "->create()L"' in s and '& 9) == 9' in s

    # Reflective boundaries and Hotfix2 null-Context guard (never cache before App exists).
    assert '"com.koreplay.plugins.open.OpenPluginLoader"' in s
    assert '"installedManifests", Context.class' in s
    assert '"com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap"' in s
    assert '"hasCapability", String.class' in s
    assert re.search(r'if\s*\(context\s*==\s*null\)\s*return\s+Collections\.emptyList\(\);', s), \
        'Hotfix2 null-Context early return missing'
    guard_idx = s.index('if (context == null) return Collections.emptyList();')
    snapshot_idx = s.index('installedSnapshot = accepted;')
    assert guard_idx < snapshot_idx, 'null-Context guard must precede caching'

    # createFactory validates type before init, never falls back to EXO silently, rethrows fatal errors.
    cf = method_body(s, 'createFactory')
    assert 'Class.forName(selected.factory, false,' in cf
    assert 'PlayerFactory.class.isAssignableFrom(type)' in cf
    assert 'getDeclaredMethod("create")' in cf
    assert 'Modifier.isPublic(type.getModifiers())' in cf
    assert 'Modifier.isStatic(create.getModifiers())' in cf
    assert 'PlayerFactory.class.isAssignableFrom(create.getReturnType())' in cf
    assert 'rethrowFatal' in cf and 'VirtualMachineError' in s and 'ThreadDeath' in s
    assert cf.count('IllegalStateException') >= 2, 'createFactory must throw IllegalStateException on failure'
    assert 'Player plugin unavailable:' in cf


def check_helper():
    s = HELPER.read_text(encoding='utf-8')
    n = norm(s)
    assert 'import com.koreplay.plugins.open.OpenPlayers;' in s
    for sig in [
        r'public static void updateCfg\(VideoView \w+,\s*JSONObject \w+,\s*int \w+\)',
        r'public static void updateCfg\(VideoView \w+,\s*JSONObject \w+\)',
        r'public static void updateCfg\(VideoView \w+\)',
        r'public static HashMap<Integer,\s*String> getPlayersInfo\(\)',
    ]:
        assert re.search(sig, s), f'PlayerHelper missing signature {sig}'

    factory_method = method_body(s, 'createPlayerFactory')
    assert 'playerType == 1' in factory_method
    assert 'ExecutionGuard.require("ijk")' in factory_method
    assert 'playerType == 2' in factory_method
    assert 'ExecutionGuard.require("media3")' in factory_method
    assert 'ExoMediaPlayerFactory.create()' in factory_method
    assert 'OpenPlayers.isAvailable(playerType)' in factory_method
    assert 'OpenPlayers.createFactory(playerType)' in factory_method
    assert 'try {' in factory_method and 'catch' in factory_method
    assert 'IllegalStateException' in factory_method
    assert 'VirtualMachineError' in factory_method and 'ThreadDeath' in factory_method

    assert re.search(r'updateCfg\(VideoView videoView, JSONObject playerCfg,\s*int forcePlayerType\)', n)
    assert 'updateCfg(VideoView videoView)' in n
    assert 'createPlayerFactory(playerType, codec)' in n and 'createPlayerFactory(playType, null)' in n
    assert 'setScreenScaleType(scale)' in s
    assert 'SurfaceRenderViewFactory.create()' in s and 'TextureRenderViewFactory.create()' in s
    assert 'getIJKCodec(ijkCode)' in s

    info = method_body(s, 'getPlayersInfo')
    assert 'OpenPlayers.playersInfo()' in info
    assert 'mPlayersInfo' not in s, 'getPlayersInfo must not serve a stale cached map'


def check_live():
    s = LIVE.read_text(encoding='utf-8')
    assert 'changeLivePlayerType(VideoView videoView, int playerType)' in s
    assert 'public int getLivePlayerType()' in s
    assert 'public boolean switchLivePlayer(VideoView videoView)' in s

    change = method_body(s, 'changeLivePlayerType')
    for idx in (0, 1, 2, 3):
        assert f'case {idx}:' in change, f'missing live menu index {idx}'
    m3 = re.search(r'case 3:\s*(.*?)break;', change, re.S)
    assert m3 and 'put("pl", 3)' in m3.group(1), 'live index 3 must map to engine 3'

    get_t = method_body(s, 'getLivePlayerType')
    assert re.search(r'case 3:\s*playerTypeIndex = 3;', get_t), 'engine 3 must map back to live index 3'
    assert 'case 0:' not in get_t, 'live index space stays 0..3 independent of VOD player ids'

    sw = method_body(s, 'switchLivePlayer')
    assert '(playerType == 1) ? 2 : (playerType == 2) ? 3 : (playerType == 3) ? 1 : playerType' in sw
    assert 'switchPlayerType == playerType' in sw
    assert 'PlayerHelper.updateCfg(videoView, playerConfig)' in sw
    assert 'return true;' in sw and 'return false;' in sw


def main():
    for check in (check_open, check_helper, check_live):
        check()
        print(f'PASS {check.__name__}')
    print('open-player-contract-check: ALL CHECKS PASSED')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except AssertionError as exc:
        print(f'FAIL: {exc}', file=sys.stderr)
        sys.exit(1)
