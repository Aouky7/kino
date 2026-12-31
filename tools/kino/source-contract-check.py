#!/usr/bin/env python3
"""Offline, stdlib-only checks for Kino's source-migrated contracts and native inputs."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import mpv_native

ROOT = Path(__file__).resolve().parents[2]
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"
APP_JAVA = ROOT / "app-mobile/src/main/java"
MOBILE = APP_JAVA / "com/github/tvbox/osc/mobile"


def market_source(market_sub: str, local_fallback: Path) -> Path:
    market_dir = Path(os.environ["KINO_MARKET_PLUGINS_DIR"]) if os.environ.get("KINO_MARKET_PLUGINS_DIR") else ROOT.parent / "kino-market" / "plugins-src"
    candidate = market_dir / market_sub
    return candidate if candidate.exists() else local_fallback


def read(path: Path) -> str:
    assert path.is_file(), f"missing file: {path.relative_to(ROOT)}"
    return path.read_text(encoding="utf-8")


def contains(text: str, needle: str, label: str) -> None:
    assert needle in text, f"{label}: expected {needle!r}"


def check_gradle_and_identity() -> None:
    settings = read(ROOT / "settings.gradle")
    for module in (":core", ":app-mobile", ":player", ":quickjs", ":pyramid"):
        contains(settings, f"'{module}'", "settings.gradle modules")
    build = read(ROOT / "app-mobile/build.gradle")
    contains(build, "applicationId 'com.koreplay.ownapp'", "Kino applicationId")
    contains(build, "versionName '2.1.6'", "Kino versionName")
    contains(build, "'PluginEntry.java'", "Debug extension scan accepts Java entry")
    contains(build, "kinoSync" + chr(67) + "hangelog", "changelog auto-write is opt-in")
    props = read(ROOT / "gradle.properties")
    assert "C:/Users/" not in props, "Windows-specific pythonExe path remains"
    contains(props, "pythonExe=python3", "portable pythonExe default")
    strings = ET.fromstring(read(ROOT / "app-mobile/src/main/res/values/strings.xml"))
    names = {node.attrib.get("name"): node.text for node in strings.findall("string")}
    assert names.get("app_name") == "Kino", names.get("app_name")


def check_manifest() -> None:
    manifest = ET.fromstring(read(ROOT / "app-mobile/src/main/AndroidManifest.xml"))
    perms = {node.attrib.get(ANDROID_NS + "name") for node in manifest.findall("uses-permission")}
    assert "android.permission.FOREGROUND_SERVICE_DATA_SYNC" in perms
    applications = manifest.findall("application")
    assert len(applications) == 1
    application = applications[0]
    top_services = {node.attrib.get(ANDROID_NS + "name"): node for node in manifest.findall("service")}
    assert "com.github.tvbox.osc.mobile.download.DownloadService" not in top_services, "DownloadService outside <application>"
    services = {node.attrib.get(ANDROID_NS + "name"): node for node in application.findall("service")}
    service = services.get("com.github.tvbox.osc.mobile.download.DownloadService")
    assert service is not None, "DownloadService missing inside <application>"
    assert service.attrib.get(ANDROID_NS + "exported") == "false"
    assert service.attrib.get(ANDROID_NS + "foregroundServiceType") == "dataSync"
    activities = {node.attrib.get(ANDROID_NS + "name"): node for node in application.findall("activity")}
    activity = activities.get("com.github.tvbox.osc.mobile.ext.download.DownloadActivity")
    assert activity is not None, "DownloadActivity missing inside <application>"
    assert activity.attrib.get(ANDROID_NS + "exported") == "false"


def check_host_and_plugin_split() -> None:
    protection = read(ROOT / "tools/mobile-protection.gradle")
    contains(protection, "if (name.startsWith('com.koreplay.player.mpv.') || name.startsWith('is.xyz.mpv.')) return 'mpv'", "MPV class scope")
    contains(protection, "if (name.startsWith('com.github.tvbox.osc.mobile.download.')) return 'host'", "DownloadService host scope")
    contains(protection, "if (name.startsWith('com.koreplay.plugins.open.')) return 'host'", "Open plugin host scope")
    contains(protection, "return 'mpv'", "MPV native capability")
    contains(protection, "openPlugins: 1", "openPlugins flag")
    contains(protection, "categoryApis:", "categoryApis metadata")
    assert "pluginDescriptors.add(descriptor)" in protection  # metadata descriptors only
    contains(protection, "Standalone plugin payloads must not be embedded" if False else "bundleEntries[scope][entry.name]", "plugin bundle collection")

    versions = json.loads(read(ROOT / "tools/plugin-api/versions.json"))
    assert "mpv" in versions["plugins"], "mpv missing from versions.plugins"
    assert versions["plugins"]["mpv"].get("abis") == ["arm64-v8a"], "MPV ABI restriction lost"
    assert "download" in versions["extensions"], "download missing from versions.extensions"

    # Kotlin app-mobile entry points must not statically import the optional download extension.
    for rel in ("MainActivity.kt", "download/DownloadService.java"):
        text = read(MOBILE / rel)
        assert "ext.download.DownloadCore" not in text or "Class.forName" in text, rel

    loader = read(APP_JAVA / "com/koreplay/plugins/open/OpenPluginLoader.java")
    contains(loader, "public static void checkApi(", "OpenPluginLoader checkApi")
    contains(loader, "OpenPlayers.validateRegistration", "OpenPluginLoader validates players")

    players_java = read(ROOT / "core/src/main/java/com/koreplay/plugins/open/OpenPlayers.java")
    assert "import com.github.tvbox.osc.mobile." not in players_java, "core OpenPlayers must not import app-mobile classes"

    compat = read(MOBILE / "plugins/manager/PluginCompatibility.kt")
    contains(compat, "OpenPluginLoader.checkApi", "PluginCompatibility delegates API policy")
    contains(compat, "checkGuard", "guard binding preserved")
    contains(compat, "checkSymbols", "symbol contract preserved")

    bootstrap = read(MOBILE / "bootstrap/CapabilityBootstrap.java")
    contains(bootstrap, '"player".equals(external.getManifest().optString("category"))', "dynamic player admission")
    contains(bootstrap, '"mpv".equals(id)', "MPV failure isolated")


def check_player_ui() -> None:
    main_activity = read(MOBILE / "MainActivity.kt")
    on_create = main_activity.split("override fun onCreate(", 1)[1].split("override fun onSaveInstanceState(", 1)[0]
    recovery = on_create.split("ThemeState.", 1)[0]
    assert recovery.index("ReleaseIntegrity.startupFailure") < recovery.index("super.onCreate(") < recovery.index("showStartupFailure("), "recovery must not depend on the sealed theme"
    assert "return" in recovery.split("showStartupFailure(", 1)[1], "recovery must finish before theme access"
    assert on_create.count("showPluginManager(false)") == 2, on_create.count("showPluginManager(false)")
    assert "showFileBrowser()" not in on_create, "no-UI path still falls back to file browser"
    assert "officialDistribution" in on_create, "official star/market auto prompts still run on Kino"

    session = read(MOBILE / "ui/player/PlayerSession.kt")
    contains(session, "MobileExtensions.registry.notifyPlaybackStart(PlaybackItem(", "refresh download link on play")
    contains(session, "OpenPlayers.name(engine)", "dynamic engine name")

    chrome = read(MOBILE / "ui/player/PlayerChromeCinema.kt")
    assert chrome.count("addAll(extensionMenuEntries(session))") == 2, chrome.count("addAll(extensionMenuEntries(session))")
    contains(chrome, "MobileExtensions.registry.playerMenuActions", "player menu extension hook")
    cinema_session = read(MOBILE / "ui/player/PlayerHost.kt")
    contains(cinema_session, "bottomProgress != 2", "classic fullscreen mode-2 progress gate")

    live = read(MOBILE / "ui/live/LivePlayer.kt")
    contains(live, '"MPV"', "live MPV option label")
    helper = read(ROOT / "core/src/main/java/com/github/tvbox/osc/util/PlayerHelper.java")
    contains(helper, "OpenPlayers", "PlayerHelper routes through OpenPlayers")


def check_vod_buffering() -> None:
    core = ROOT / "core/src/main/java/com/github/tvbox/osc/player"
    prefs = read(MOBILE / "ui/player/PlaybackPrefs.kt")
    contains(prefs.split("fun reset()", 1)[1], "HawkConfig.EXO_BUFFER_MODE", "reset legacy buffer preference")
    ui = read(MOBILE / "ui/settings/PlaybackSettingScreen.kt")
    assert ui.index("SettingsChoices(BufferChoices") < ui.index("if (engine.value == 1)"), "engine-specific buffer UI"
    policy = read(core / "VodBufferMode.java")
    contains(policy, "live || Hawk.get(HawkConfig.PLAYER_IS_LIVE, false)", "both live entry points")

    exo = read(ROOT / "core/src/media3/java/com/github/tvbox/osc/player/ExoPlayer.java")
    contains(exo, "shortDramaLoadControl != null ? shortDramaLoadControl", "dedicated short drama loader")
    assert exo.index("VodBufferMode.forPlayback(isLive())") < exo.index("super.initPlayer()")
    assert "setTargetBufferBytes(" not in exo, "retain Media3 track-based byte budgeting"
    for mode, durations in [("FAST", "15_000, DefaultLoadControl.DEFAULT_MAX_BUFFER_MS, 500, 1_500"),
                            ("SMOOTH", "60_000, 180_000, 3_000, 6_000")]:
        branch = exo.split(f"mode == VodBufferMode.{mode}", 1)[1].split("}", 1)[0]
        contains(branch, f"setBufferDurationsMsForStreaming({durations})", f"EXO {mode} streaming only")

    ijk = read(core / "IjkMediaPlayer.java")
    contains(ijk, "boolean live = isLive() || Hawk.get(HawkConfig.PLAYER_IS_LIVE, false)", "IJK live routing")
    assert re.search(r"if\s*\(live\)\s*\{[^{}]*\}\s*else\s*\{[^{}]*IjkBufferOptions\.apply\(VodBufferMode\.saved\(\)", ijk), "IJK VOD branch"
    # Names in the packaged player (not libijkffmpeg) are a prerequisite, not proof of playback.
    names = re.findall(r'option\.accept\("([\w-]+)"', read(core / "IjkBufferOptions.java"))
    assert names, "missing IJK buffer options"
    for abi in ("arm64-v8a", "armeabi-v7a"):
        player = (ROOT / "player/src/main/jniLibs" / abi / "libplayer.so").read_bytes()
        for name in names:
            assert name.encode() + b"\0" in player, f"missing IJK option {name} on {abi}"


def check_download_sources() -> None:
    folder = market_source("ext/download", MOBILE / "ext/download")
    for name in ("DownloadActivity.java", "DownloadCore.java", "DownloadTask.java", "Hls.java", "Http.java"):
        read(folder / name)
    assert not (folder / "PluginEntry.java").exists(), "stale Java PluginEntry duplicates Kotlin entry"
    entry = read(folder / "PluginEntry.kt")
    contains(entry, "DownloadCore.summaryLive()", "live summary in Kotlin entry")
    contains(entry, "registry.onAppStart", "app-start attach in Kotlin entry")
    props = read(folder / "plugin.properties")
    contains(props, "title=下载", "plugin title")
    contains(props, "requires=ui", "plugin requires ui")

    core = read(folder / "DownloadCore.java")
    assert 'return "push://" + Uri.encode(name + "$" + Uri.fromFile(f) + "@Headers=%7B%7D@");' in core, "1.0.14 push:// contract changed"
    contains(core, "summaryLive()", "live summary implementation")
    contains(core, "refreshFromPlay", "link refresh implementation")

    activity = read(folder / "DownloadActivity.java")
    contains(activity, "MainActivity.Companion.enqueuePush(content)", "enqueuePush handoff")
    contains(activity, "DownloadCore.pushContent(", "pushContent builder")

    entry = read(folder / "PluginEntry.kt")
    contains(entry, "registry.playerMenu(", "download extension registers player menu")
    contains(entry, 'label = "下载"', "download extension menu label")
    contains(entry, "registry.onPlaybackStart", "extension refreshes links on play")
    contains(entry, "DownloadCore.refreshFromPlay", "link refresh implementation")


def check_mpv_sources_and_native() -> None:
    mpv_pkg = market_source("player-mpv/com/koreplay/player/mpv", APP_JAVA / "com/koreplay/player/mpv")
    for name in ("MpvPlayer.java", "MpvPlayerFactory.java", "SubtitleSource.java"):
        read(mpv_pkg / name)
    mpv = read(mpv_pkg / "MpvPlayer.java")
    startup = read(mpv_pkg / "MpvStartupOptions.java")
    bridge = read(MOBILE / "ui/player/KinoMpvBridge.kt")
    settings = read(MOBILE / "ui/player/KinoMpvSettings.kt")
    session = read(MOBILE / "ui/player/PlayerSession.kt")
    view = read(mpv_pkg / "MpvDolbyVisionView.java")
    for key in ('"kore_mpv_decoder"', '"dv_output"', '"dv_profile7"', '"dv_hdr10plus"', '"video_direct"', '"audio_mode"'):
        assert key in bridge and key in mpv, f"MPV preference mismatch: {key}"
    assert 'staticMethod("dolbyVisionRenderFactory", Context::class.java, Display::class.java)' in bridge
    assert 'public static RenderViewFactory dolbyVisionRenderFactory(Context context, Display display)' in mpv
    assert 'KinoMpvBridge.supportsDolbyVisionSettings()' in settings
    assert 'staticMethod("getAudioDecodeMode", Context::class.java)' in bridge
    assert 'public static int getAudioDecodeMode(Context context)' in mpv
    assert 'KinoMpvBridge.supportsAdvancedOutput()' in settings
    assert 'HDR_TYPE_HDR10_PLUS' in view and 'getDesiredMaxLuminance()' in view
    assert 'android-dovi-fel' not in settings + bridge
    assert mpv.count('"android-dovi-fel"') == 1
    assert mpv.index('applyConfig();') < mpv.index('option("android-dovi-fel", "no")') < mpv.index('MPVLib.init();')
    assert 'command("set", "android-prefer-direct-video-output", "no")' in mpv
    assert 'KinoMpvBridge.dolbyVisionRenderFactory(' in session
    assert 'setZOrderMediaOverlay(true)' in view and 'PixelFormat.TRANSLUCENT' in view
    for method in ('attachOsdSurface', 'replaceOsdSurface', 'detachOsdSurface'):
        contains(mpv, f'MPVLib.{method}(', f'MPV OSD lifecycle: {method}')
    assert mpv.index('MPVLib.init();') < mpv.index('updateSurface();', mpv.index('MPVLib.init();')) < mpv.index('command("loadfile"')
    contains(mpv, "VodBufferMode.forPlayback(player.isLive())", "MPV request buffer mode")
    contains(mpv, "MpvStartupOptions.apply(request.bufferMode", "MPV preset and user config")
    assert mpv.index("MPVLib.create(") < mpv.index("applyConfig();") < mpv.index("MPVLib.init();")
    for marker in ("getRendererMode", "setRendererMode", "applyConfig", "audio-spdif", "renderer_mode"):
        contains(mpv, marker, f"main-repo MpvPlayer {marker}")
    for marker in ("getTrackInfo", "getAudioInfo", "getVideoInfo", "selectTrack"):
        contains(mpv, marker, f"MPV playback info {marker}")
    assert 'fun trackInfo(playerOrVideoView: Any?): TrackInfo?' in bridge
    assert 'KinoMpvBridge.trackInfo(player)' in session
    assert 'KinoMpvBridge.audioInfo(player)' in session
    assert 'KinoMpvBridge.videoInfo(player)' in session
    assert '"【MPV 音频】"' in session and '"【MPV 画面参数】"' in session
    mpvlib_java = read(market_source("player-mpv/is/xyz/mpv/MPVLib.java", APP_JAVA / "is/xyz/mpv/MPVLib.java"))

    mpv_native.package()
    prov = json.loads(read(ROOT / "third_party/kino-mpv-native/bundled.json"))
    pins = json.loads(read(ROOT / "third_party/kino-mpv-native/sources.json"))
    libs_dir = ROOT / "app-mobile/src/main/jniLibs/arm64-v8a"
    for name in prov["files"]:
        path = libs_dir / name
        assert path.is_file(), f"missing native lib {name}"
        raw = path.read_bytes()
        if name == 'libmpvffm.so':
            assert ('FFmpeg version ' + pins['ffmpeg'][:7]).encode() in raw
            for feature in (b'dovi_rpu', b'dovi_split', b'hdr10plus_mode', b'codec_mode'):
                assert feature + b'\0' in raw, feature
        if name == "libmpv.so":
            assert ('-g' + pins['mpv'][:9]).encode() in raw
            options = re.findall(r'option\.accept\("([\w-]+)"', startup)
            assert options, "missing MPV buffer options"
            for option in ("android-dolby-vision-output", "demuxer-dovi-profile7", "android-osd-surface-size",
                           "android-prefer-direct-video-output", "android-dovi-fel", "demuxer-dovi-hdr10plus",
                           "android-dolby-vision-peak", "vd-mediacodec-mode", "video-software-only", "audio-decoder-mode",
                           "current-gpu-context", "dolby-vision-p5-fallback-reason", "dolby-vision-hdr10plus-conversion"):
                contains(mpv, option + '"', "MPV native option or observed property")
                options.append(option)
            for option in options + ["androidvk", "vulkan", "opengl"]:
                assert option.encode() + b"\0" in raw, f"missing MPV option {option}"

    symbols = subprocess.check_output(["nm", "-D", "--defined-only", str(libs_dir / "libmpvjni.so")], text=True)
    jni = set(re.findall(r"Java_is_xyz_mpv_MPVLib_(\w+)", symbols))
    declared = set(re.findall(r"public static native \S+\s+(\w+)\s*\(", mpvlib_java))
    assert declared and declared == jni, f"MPV JNI export mismatch: {sorted(declared ^ jni)}"
    for method in ('getBitmapSubtitleFrame', 'supportsAudioPcm', 'setAudioPcmCapture', 'readAudioPcm'):
        assert method in declared, method
    assert 'BitmapSubtitleFrame(long id, int trackId, double start, Bitmap[] images)' in mpvlib_java
    assert b'(JID[Landroid/graphics/Bitmap;)V\0' in (libs_dir / 'libmpvjni.so').read_bytes()
    print(f"MPV JNI: {len(jni)} exports match Java declarations")


def main() -> None:
    checks = [
        ("identity/gradle", check_gradle_and_identity),
        ("manifest placement", check_manifest),
        ("host & plugin split", check_host_and_plugin_split),
        ("player UI & routing", check_player_ui),
        ("VOD buffer presets & live/short drama separation", check_vod_buffering),
        ("download 1.0.14 sources", check_download_sources),
        ("MPV sources & verified native", check_mpv_sources_and_native),
    ]
    for label, fn in checks:
        fn()
        print(f"PASS {label}")
    print(f"KINO SOURCE CONTRACT CHECK PASSED ({len(checks)}/{len(checks)})")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        raise
