#!/usr/bin/env python3
"""Back up this exact host and its ten matching plugins, without private keys."""
import base64
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import zipfile
from zoneinfo import ZoneInfo

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

ROOT = Path(__file__).resolve().parent
DEST = Path('/sdcard/Download/DSH-Go/kore-own-mpv/backup-20261204-0942')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    build = json.loads((ROOT/'reports/build-record.json').read_text())
    static = json.loads((ROOT/'out/static-verification.json').read_text())
    apk = Path(build['apk'])
    assert sha(apk) == build['apkSha256'] == static['apk_sha256']
    expected = {item['id']: item['container_sha256'] for item in static['plugins']}
    assert len(expected) == 10
    plugins = sorted((ROOT/'out/plugins').glob('*.koreplugin'))
    assert len(plugins) == 10
    signer = build['signerSha256']
    cert_der = None
    identities = []
    with zipfile.ZipFile(apk) as host:
        host_manifest = json.loads(host.read('assets/koreplay/protection.json'))
        for plugin_path in plugins:
            with zipfile.ZipFile(plugin_path) as plugin:
                assert sorted(plugin.namelist()) == ['payload.kpg', 'plugin.json', 'plugin.sig']
                raw = plugin.read('plugin.json')
                manifest = json.loads(raw)
                plugin_id = manifest['pluginId']
                assert sha(plugin_path) == expected[plugin_id]
                der = base64.b64decode(manifest['signingCertificate'], validate=True)
                assert hashlib.sha256(der).hexdigest() == signer == manifest['signerSha256']
                x509.load_der_x509_certificate(der).public_key().verify(plugin.read('plugin.sig'), raw, padding.PKCS1v15(), hashes.SHA256())
                assert manifest['applicationId'] == build['package']
                assert manifest['compatibility']['keyId'] == host_manifest['pluginSystem']['keyId']
                payload = plugin.read('payload.kpg')
                assert hashlib.sha256(payload).hexdigest() == manifest['payload']['sha256']
                embedded = host.read('assets/kore-own/plugins/' + plugin_id + '-arm64-v8a.koreplugin')
                assert hashlib.sha256(embedded).hexdigest() == expected[plugin_id]
                cert_der = der
                identities.append({'pluginId': plugin_id, 'file': plugin_path.name, 'version': manifest['pluginVersion'], 'sha256': expected[plugin_id]})
    signature = subprocess.run(['apksigner', 'verify', '--verbose', '--print-certs', str(apk)], check=True, capture_output=True, text=True).stdout
    assert 'Signer #1 certificate SHA-256 digest: ' + signer in signature
    assert 'Verified using v2 scheme (APK Signature Scheme v2): true' in signature
    assert 'Verified using v3 scheme (APK Signature Scheme v3): true' in signature
    assert not DEST.exists(), 'Choose a new destination; existing backups are never overwritten'
    DEST.mkdir(parents=True)
    readme = '''# Kore Own MPV 匹配备份（ARM64）

本备份保存当前 MPV 通道宿主 APK、10个匹配的自有签名插件、公开证书和校验记录。
宿主 SHA-256：''' + build['apkSha256'] + '''

EXO 对应 plugins/media3-arm64-v8a-own-1.0.5.koreplugin。
IJK 对应 plugins/ijk-arm64-v8a-own-1.0.2.koreplugin。
MPV 对应 plugins/mpv-arm64-v8a-own-1.0.0.koreplugin。

当前手机已安装本宿主时，无需重装、卸载或清数据。在原插件管理里导入配套的 EXO、IJK 插件，按 App 提示关闭并重新打开，然后人工检查 EXO → MPV → IJK → MPV。
原版签发者与此分支不同；原版插件不作为此自有签名宿主的匹配包。不要靠改文件名或跳过校验安装。

手测状态：用户报告单MPV播放、暂停、快进和快退暂未发现问题。三内核共存、倍速、EOF及反复释放重建仍待验证。P0结果不作共存通过证明。

本备份不包含用户配置、历史或收藏；需要保留这些数据时，请另外使用 App 自带导出备份。本轮没有读取或导出这些用户数据。
本备份不包含签名私钥、密码或载荷root。更新签名材料保留在本机独立归档中，公开证书不能代替私钥发布更新。
建议再把本ZIP存到另一处可靠存储；手机本地副本不能覆盖手机损坏或丢失。
'''
    generated = {
        'README.md': readme.encode(),
        'signer-public.der': cert_der,
        'reports/apk-signature.txt': signature.encode(),
    }
    files = {'apk/' + apk.name: apk}
    files.update({'plugins/' + path.name: path for path in plugins})
    files.update({'reports/' + name: ROOT/'reports'/name for name in ['build-record.json', 'device-verification.json']})
    files['reports/static-verification.json'] = ROOT/'out/static-verification.json'
    entries = {name: sha(path) for name, path in files.items()}
    entries.update({name: hashlib.sha256(data).hexdigest() for name, data in generated.items()})
    generated['SHA256SUMS.txt'] = ''.join(value + '  ' + name + '\n' for name, value in sorted(entries.items())).encode()
    backup = DEST/'Kore-Own-MPV-arm64-matched-backup-20261204.zip'
    with zipfile.ZipFile(backup, 'x', compression=zipfile.ZIP_STORED, allowZip64=True) as package:
        for name, path in files.items():
            package.write(path, name)
        for name, data in generated.items():
            package.writestr(name, data)
    with zipfile.ZipFile(backup) as package:
        assert set(package.namelist()) == set(files) | set(generated)
        assert package.testzip() is None
        for name, digest in entries.items():
            with package.open(name) as stream:
                assert hashlib.file_digest(stream, 'sha256').hexdigest() == digest, name
    exports = []
    for plugin_path in plugins:
        if plugin_path.name.startswith(('media3-', 'ijk-')):
            destination = DEST/plugin_path.name
            shutil.copy2(plugin_path, destination)
            assert sha(destination) == sha(plugin_path)
            exports.append(str(destination))
    result = {
        'createdAt': datetime.now(ZoneInfo('Asia/Shanghai')).isoformat(),
        'backup': str(backup), 'backupSha256': sha(backup), 'backupBytes': backup.stat().st_size,
        'hostSha256': build['apkSha256'], 'signerSha256': signer, 'plugins': identities,
        'zipMemberCount': len(files) + len(generated), 'allMemberHashesVerified': True,
        'allPluginSignaturesVerified': True, 'allPluginsMatchEmbeddedHostCopies': True,
        'privateSigningMaterialIncluded': False, 'userDataIncluded': False, 'exports': exports,
    }
    (DEST/'backup-verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    (DEST/'SHA256SUMS.txt').write_text(sha(backup) + '  ' + backup.name + '\n' + ''.join(sha(path) + '  ' + Path(path).name + '\n' for path in exports))
    (DEST/'README.md').write_text(readme)
    (ROOT/'reports/backup-verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
