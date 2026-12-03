#!/usr/bin/env python3
"""Rewrite identity literals through smali so DEX indexes remain canonical."""
from collections import Counter
import fcntl
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

from binary_patch import NEW_PACKAGE, OLD_PACKAGE, OLD_SIGNER, valid_dex
from verify_dex_order import violations

_CACHE = Path('/tmp/rev-kore-stage1/dex-rewrite')
_RECIPE = 'v2-api26-j2-literal-only'
_LITERAL = re.compile(r'"(?:[^"\\\n]|\\.)*"')


def patch_smali(text: str, signer: str) -> tuple[str, dict]:
    """Change quoted values only; descriptors and member declarations stay intact."""
    if not re.fullmatch(r'[0-9a-f]{64}', signer):
        raise ValueError('Expected a lowercase SHA-256 certificate fingerprint')
    counts = Counter()

    def replace(match):
        value = match.group()[1:-1]
        for old, new, name in [
                (OLD_PACKAGE, NEW_PACKAGE, 'package'),
                (OLD_SIGNER, signer, 'certificate'),
                ('Koreplay/', 'KoreOwn_/', 'data-root:path-prefix'),
                ('Koreplay.korebackup', 'KoreOwn_.korebackup', 'data-root:webdav-name')]:
            if old != new and old in value:
                counts[name] += value.count(old)
                value = value.replace(old, new)
        for old, new, name in [
                ('Koreplay', 'KoreOwn_', 'data-root:media-root'),
                ('/Koreplay', '/KoreOwn_', 'data-root:screenshot-root')]:
            if value == old:
                counts[name] += 1
                value = new
        return '"' + value + '"'

    return _LITERAL.sub(replace, text), dict(counts)


def _validate(data):
    if not valid_dex(data):
        raise ValueError('DEX size/checksum/signature mismatch')
    report = violations(data)
    if report['violations']:
        raise ValueError('DEX string_ids are not strictly sorted: ' + json.dumps(report))


def _inventory(data):
    from loguru import logger
    logger.remove()
    from androguard.core.dex import DEX
    classes, methods, fields = set(), set(), set()
    for cls in DEX(data).get_classes():
        owner = cls.get_name()
        classes.add(owner)
        methods.update((owner, m.get_name(), m.get_descriptor()) for m in cls.get_methods())
        fields.update((owner, f.get_name(), f.get_descriptor()) for f in cls.get_fields())
    return classes, methods, fields


def rewrite_dex(data: bytes, signer: str) -> tuple[bytes, dict]:
    """Reassemble changed literals, verify structure and preserve declared symbols."""
    _validate(data)
    # Check exact DEX string prefixes for whole-value changes before invoking Java.
    needles = [OLD_PACKAGE.encode(), b'Koreplay/', b'Koreplay.korebackup',
               b'\x08Koreplay\0', b'\x09/Koreplay\0']
    if signer != OLD_SIGNER:
        needles.append(OLD_SIGNER.encode())
    patch_smali('', signer)
    if not any(needle in data for needle in needles):
        return data, {}

    identity = hashlib.sha256(data + signer.encode() + _RECIPE.encode()).hexdigest()
    cache = _CACHE / identity
    cache.mkdir(parents=True, exist_ok=True)
    expected = _inventory(data)
    with (cache / 'lock').open('a+b') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        output, metadata = cache / 'result.dex', cache / 'counts.json'
        if output.is_file() and metadata.is_file():
            updated = output.read_bytes()
            _validate(updated)
            if _inventory(updated) != expected:
                raise ValueError('Cached DEX declared symbols differ from input')
            return updated, json.loads(metadata.read_text())

        with tempfile.TemporaryDirectory(prefix='work-', dir=cache) as temporary:
            work = Path(temporary)
            source, tree, result = work / 'input.dex', work / 'smali', work / 'result.dex'
            source.write_bytes(data)
            subprocess.run(['baksmali', 'disassemble', '-a', '26', '-j', '2',
                            '-o', str(tree), str(source)], check=True)
            counts = Counter()
            for path in tree.rglob('*.smali'):
                before = path.read_text(encoding='utf-8')
                after, changes = patch_smali(before, signer)
                if changes:
                    path.write_text(after, encoding='utf-8')
                    counts.update(changes)
            if not counts:
                return data, {}
            subprocess.run(['smali', 'assemble', '-a', '26', '-j', '2',
                            '-o', str(result), str(tree)], check=True)
            updated = result.read_bytes()
            _validate(updated)
            if _inventory(updated) != expected:
                raise ValueError('Reassembled DEX declared symbols differ from input')
            # Atomic files under the per-input lock; work tree is removed after Java exits.
            staged = cache / 'result.part'
            staged.write_bytes(updated)
            staged.replace(output)
            metadata.write_text(json.dumps(dict(counts), sort_keys=True) + '\n')
            return updated, dict(counts)


if __name__ == '__main__':
    signer = 'd' * 64
    sample = ('.class Lcom/koreplay/mobile/Koreplay;\n'
              '.method public Koreplay()V\n'
              ' const-string v0, "com.koreplay.mobile"\n'
              ' const-string v1, "Koreplay/Transfer"\n'
              ' const-string v2, "Koreplay.korebackup"\n'
              ' const-string v3, "Koreplay"\n'
              ' const-string v4, "/Koreplay"\n'
              ' const-string v5, "Koreplay suffix"\n'
              ' const-string v6, "' + OLD_SIGNER + '"\n.end method\n')
    patched, counts = patch_smali(sample, signer)
    assert '.class Lcom/koreplay/mobile/Koreplay;' in patched
    assert '.method public Koreplay()V' in patched
    assert '"com.koreplay.ownapp"' in patched and '"KoreOwn_/Transfer"' in patched
    assert '"KoreOwn_.korebackup"' in patched and '"KoreOwn_"' in patched
    assert '"/KoreOwn_"' in patched and '"Koreplay suffix"' in patched
    assert signer in patched and sum(counts.values()) == 6
    assert patch_smali(patched, signer) == (patched, {})
    print('patch_smali self-check passed')
