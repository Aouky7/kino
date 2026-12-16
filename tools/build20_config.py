#!/usr/bin/env python3
"""Pinned constants for the official build.20 migration (phase 1).

Everything here is either taken from out/upstream-build20-20261215/inputs-auth.json
(verified asset SHA-256), from the build.20 contract comparison
(reports/upstream-build20-20261215/contracts.md) or marked pending for the
decisions that still need the user's confirmation
(reports/upstream-build20-20261215/decisions.md section 7).

Nothing in this module touches files, network or devices.
"""
from __future__ import annotations

TAG = 'v1.6.0-build.20'
UPSTREAM = 'out/upstream-build20-20261215'
UPSTREAM_VERSION_CODE = 1006000
UPSTREAM_VERSION_HEX = '0xf59b0'
# Own release code chosen on takeover: one above the official code so both
# packages can be installed side by side. 1006001 == 0xf59b1.
OWN_VERSION_CODE = 1006001
OWN_VERSION_HEX = '0xf59b1'
UI_VERSION = '1.0.28'
MEDIA3_VERSION = '1.0.9'
ZHUIJU_VERSION = '1.0.12'

# Verified official build.20 assets (inputs-auth.json, GitHub digest checked).
BUILD20 = {
    'host': {'path': UPSTREAM + '/Koreplay-mobile-universal-v1.0.17.apk',
             'sha256': 'e93132cc85d8e10a6db04ee21d826c091215863e5a5d7e9388b060ad769b6be5',
             'versionCode': 1006000, 'versionName': '1.6.0', 'releaseVersion': '1.0.17'},
    'ui': {'path': UPSTREAM + '/ui-arm64-v8a-v1.0.19.koreplugin',
           'sha256': '31e37f7ca5ff4b70e2761a36307030d02445bfe9caee4898c00182d8d0ce86dc',
           'pluginVersion': '1.0.19', 'dexSha256': '5181715db5b28290'},
    'media3': {'path': UPSTREAM + '/media3-arm64-v8a-v1.0.8.koreplugin',
               'sha256': '51348e5989672c099afe3e476952b36f17517e6992d3d3178edf8f6cc3d1374f',
               'pluginVersion': '1.0.8'},
    'zhuiju': {'path': UPSTREAM + '/zhuiju-arm64-v8a-v1.0.11.koreplugin',
               'sha256': '59c81350f70ef693b5e19b20de071a00ce65a04f512f18ff392a739c0df28e2c',
               'pluginVersion': '1.0.11'},
    'node': {'path': UPSTREAM + '/node-arm64-v8a-v1.0.2.koreplugin',
             'sha256': 'dbf17ee8e19e32b44973c45c246644070a401b5c919db938701b60d87f69615a',
             'pluginVersion': '1.0.2'},
}

# build.13 official baselines, needed as the "original" side of the three-way merge.
PREVIOUS = {
    'host': {'path': 'out/upstream-build13-20261207/Koreplay-mobile-universal-v1.0.10.apk',
             'sha256': '7579635d411e4713425cf6743a51459ee45254d8994977c3963291dde1fa35a4'},
    'ui': {'path': 'out/upstream-build13-20261207/ui-arm64-v8a-v1.0.12.koreplugin',
           'sha256': '79a8a82fcdc95c7f48995c40057405c67db74db0e4088794376bb370e117d868',
           'pluginVersion': '1.0.12'},
    'media3': {'path': 'out/upstream-build13-20261207/media3/media3-arm64-v8a-v1.0.6.koreplugin',
               'sha256': 'faa976fcbd2733acc01fc407b858491c9bbacafeba88707d2974bae269649190',
               'pluginVersion': '1.0.6'},
    'zhuiju': {'path': 'mpv-channel/out/open-plugins/plugins/zhuiju-arm64-v8a-own-1.0.7.koreplugin',
               'sha256': '27c65ae45069513e0bfe0d8f46df418fbfd19e7a317c88b118c714fdbfd5dece'},
}

# Own release13 inputs stay exactly as pinned by tools/build-inputs.json.
OWN = {
    'host': {'path': 'mpv-channel/out/open-plugins/host/Kore-Own-Open-Hotfix2-arm64-20261205-120535-529249.apk',
             'sha256': '9828a8c5a9bdbde42c76e844aeb1ac3cd9c5186ed65ecf192fe8cbc5136f89e5',
             'versionCode': 10009},
    'ui': {'path': 'out/progress-controls/ui-arm64-v8a-own-1.0.26.koreplugin',
           'sha256': '632f5983fcf5bb2e3abf41493b52257d97db9f01310037812447a9d9a7a32774',
           'pluginVersion': '1.0.26'},
}

IDENTITY = {'package': 'com.koreplay.ownapp',
            'signerSha256': 'dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d',
            'keyId': '372507f512204ddaa25f6587b609951f085e4b4e4bc4264306bdc5837e05a9b7'}

# Phase 1 owns only these seams; S1 sources and baselines must never be touched here.
# The delta is measured with tools/patch_core20.py as (own Hotfix2 core vs the v11
# original core), never (own vs build.13): build.13/buid.20 carry their own upstream
# edits in 15 further classes, and adopting those as "Own" would revert upstream work.
PHASE1_CORE_METHODS = {
    'com/github/tvbox/osc/util/PlayerHelper.smali': (
        'getPlayersInfo()Ljava/util/HashMap;',
        'updateCfg(Lxyz/doikki/videoplayer/player/VideoView;)V',
        'updateCfg(Lxyz/doikki/videoplayer/player/VideoView;Lorg/json/JSONObject;I)V'),
    'com/github/tvbox/osc/bean/LivePlayerManager.smali': (
        'changeLivePlayerType(Lxyz/doikki/videoplayer/player/VideoView;I)V',
        'getLivePlayerType()I',
        'switchLivePlayer(Lxyz/doikki/videoplayer/player/VideoView;)Z'),
    # Own branding strings (P2-E pre-work): "Koreplay" -> "KoreOwn_".
    'com/github/tvbox/osc/server/RemoteServer.smali': (
        'getTransferDirectory()Ljava/io/File;',
    ),
    'com/github/tvbox/osc/util/ImgUtil.smali': (
        'createTextDrawable(Ljava/lang/String;IIF)Landroid/graphics/drawable/Drawable;',
        'load(Ljava/lang/String;Landroid/widget/ImageView;IIILjava/lang/String;Landroid/widget/ImageView$ScaleType;)V'),
}
PHASE1_FORBIDDEN = (
    'core-src', 'ui-src', 'source-config', 'tools/baselines', 'tools/baselines20',
    'patch_core13.build_dex', 'patch_ui13.build_dex',
)

# Decisions taken on takeover (2026-12-16). They can still be changed before
# release packaging; a None value keeps pending() non-empty.
PENDING = {
    'ownVersionCode': OWN_VERSION_CODE,
    'uiPluginVersion': UI_VERSION,
    'media3PluginVersion': MEDIA3_VERSION,
    'zhuijuPluginVersion': ZHUIJU_VERSION,
    'features': {
        'smartSkipIntroOutro': 'default off, admit or drop',
        'newRecommendPage': 'admit or drop',
        'webvttExternalSubtitle': 'admit',
        'seamlessNextEpisode': 'admit',
        'pluginMarket': 'conflicts with zero-embedded-plugin约定, needs decision',
        'webdavAutoBackup': 'needs decision',
    },
}


def pending():
    """Return the list of decisions that block a release20 baseline package."""
    return sorted(name for name, value in PENDING.items() if value is None)
