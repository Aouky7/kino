#!/usr/bin/env python3
"""Compile the compatible identity class, check its public ABI and crypto vectors."""
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import subprocess
from loguru import logger

PROJECT = Path(__file__).resolve().parent
BUILD = Path('/tmp/rev-kore-stage1/identity-build')
ARCHIVE = Path('/root/archive/kore-own-stage1')
ANDROID = Path('/usr/share/java/com.android.android-23.jar')


def run(args):
    subprocess.run([str(a) for a in args], check=True)


def main():
    os.umask(0o077)
    metadata = json.loads((ARCHIVE / 'signer-public.json').read_text())
    root_path = ARCHIVE / 'payload-root.key'
    if not root_path.exists():
        with root_path.open('xb') as f:
            f.write(secrets.token_bytes(32))
    root = root_path.read_bytes()
    assert len(root) == 32 and root_path.stat().st_mode & 0o077 == 0
    source = BUILD / 'source/com/github/tvbox/osc/mobile/security/NativeIdentity.java'
    source.parent.mkdir(parents=True, exist_ok=True)
    template = (PROJECT / 'NativeIdentity.java.in').read_text()
    source.write_text(template.replace('@CERT_SHA@', metadata['certificate_sha256'])
                     .replace('@ROOT_HEX@', root.hex()))
    classes = BUILD / 'classes'
    classes.mkdir(exist_ok=True)
    run(['javac', '--release', '8', '-cp', ANDROID, '-d', classes, source])
    test = BUILD / 'IdentityCryptoCheck.java'
    test.write_text('''import java.lang.reflect.Method;
import com.github.tvbox.osc.mobile.security.NativeIdentity;
public class IdentityCryptoCheck {
  static String hex(byte[] b) { StringBuilder s = new StringBuilder();
    for (byte x : b) s.append(String.format("%02x", x & 255)); return s.toString(); }
  public static void main(String[] args) throws Exception {
    NativeIdentity n = NativeIdentity.INSTANCE;
    if (!n.selfCheck() || n.verify(null) || n.keyId(null) != null)
      throw new AssertionError("identity preconditions");
    if (n.pluginKey(null, "core", "core-payload", "bad", new byte[0], new byte[0]) != null)
      throw new AssertionError("null context accepted");
    Method derive = NativeIdentity.class.getDeclaredMethod("derive", String.class, String.class, String.class, String.class);
    derive.setAccessible(true);
    byte[] key = (byte[]) derive.invoke(null, "own-plugin-v1", "core", "core-payload", new String(new char[64]).replace('\\0', '0'));
    if (!hex(key).equals(args[0])) throw new AssertionError("KDF vector");
    byte[] token = (byte[]) derive.invoke(null, "own-token-v1", "ui", "cache|arm64-v8a", "test-digest");
    if (!hex(token).equals(args[1])) throw new AssertionError("token vector");
    if (java.util.Arrays.equals(key, token)) throw new AssertionError("missing domain separation");
    System.out.println("PASS: identity preconditions, Python/Java KDF and token vectors");
  }
}''')
    cp = str(classes) + ':' + str(ANDROID)
    run(['javac', '--release', '8', '-cp', cp, '-d', classes, test])
    pkg = metadata['package']
    expected_key = hmac.digest(root, (pkg + '|own-plugin-v1|core|core-payload|' + '0' * 64).encode(), 'sha256')
    expected_token = hmac.digest(root, (pkg + '|own-token-v1|ui|cache|arm64-v8a|test-digest').encode(), 'sha256')
    run(['java', '-cp', cp, 'IdentityCryptoCheck', expected_key.hex(), expected_token.hex()])
    dex_path = BUILD / 'identity.dex'
    class_path = classes / 'com/github/tvbox/osc/mobile/security/NativeIdentity.class'
    import zipfile
    jar_path = BUILD / 'identity-input.jar'
    with zipfile.ZipFile(jar_path, 'w') as jar:
        jar.write(class_path, 'com/github/tvbox/osc/mobile/security/NativeIdentity.class')
    run(['dalvik-exchange', '--dex', '--output=' + str(dex_path), jar_path])
    logger.remove()
    from androguard.core.dex import DEX
    cls_name = 'Lcom/github/tvbox/osc/mobile/security/NativeIdentity;'
    original = DEX(Path('/tmp/rev-kore-stage1/host-selected/classes2.dex').read_bytes()).get_class(cls_name)
    updated_dex = DEX(dex_path.read_bytes())
    updated = updated_dex.get_class(cls_name)
    public = lambda c: {(m.get_name(), m.get_descriptor()) for m in c.get_methods()
                        if 'public' in m.get_access_flags_string().split()}
    assert original and updated and public(original) == public(updated), 'Public identity ABI changed'
    assert len(updated_dex.get_classes()) == 1, 'Unexpected compiler/test classes in patch'
    smali = BUILD / 'smali'
    run(['baksmali', 'disassemble', dex_path, '-o', smali])
    report = {'public_abi_unchanged': True, 'crypto_cross_check': 'PASS',
              'identity_dex_sha256': hashlib.sha256(dex_path.read_bytes()).hexdigest(),
              'key_id': hashlib.sha256(root).hexdigest(), 'certificate_sha256': metadata['certificate_sha256'],
              'package': pkg, 'private_signing_key_embedded': False}
    (BUILD / 'identity-check.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
