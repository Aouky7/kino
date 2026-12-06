#!/usr/bin/env python3
"""Compare resolved instructions in the assembled DEX, not just the patch text."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from package_subtitles import dex_facts, sha
from loguru import logger
logger.remove()
from androguard.core.dex import DEX

P = 'Lcom/github/tvbox/osc/mobile/ui/player/'
ALLOWED = {
    P + 'PlayerSheet;': {'$values', '<clinit>'},
    P + 'PlayerSheetsKt;': {'$r8$lambda$gJq6GCOUMW-znmUwi2ds52vnP7Y'},
    P + 'PlayerSettingsSheetKt;': {'PlayerSettingsPanel_fPzlwME$lambda$5$1'},
    P + 'ModernPlayerSettingsKt;': {'ModernSettingsRoot_hAhCLxo$lambda$0$4'},
}


def methods(data):
    dex = DEX(data)
    result = {}
    for cls in dex.get_classes():
        for method in cls.get_methods():
            sig = cls.get_name() + '->' + method.get_name() + method.get_descriptor().replace(' ', '')
            code = method.get_code()
            result[sig] = None if not code else (
                code.get_registers_size(), code.get_ins_size(), code.get_outs_size(),
                [(i.get_name(), i.get_output()) for i in method.get_instructions()])
    return result


def verify(before, after):
    old, new = methods(before), methods(after)
    assert old.keys() <= new.keys(), 'Existing method removed'
    changed = [sig for sig, value in old.items() if new[sig] != value]
    actual = {}
    for sig in changed:
        owner, name = sig.split('->', 1)
        short = name.split('(', 1)[0]
        assert short in ALLOWED.get(owner, set()), 'Unexpected assembled method change: ' + sig
        actual.setdefault(owner, set()).add(short)
    assert actual == ALLOWED, 'Expected exactly the enum setup, two rows and one dispatch change'
    added = sorted(new.keys() - old.keys())
    assert all(sig.startswith(P + 'MpvNativeAudio') for sig in added), 'Unexpected added method'
    facts = dex_facts(after, 'native-panel/assembled')
    baseline = dex_facts(before, 'native-panel/baseline')
    assert baseline['symbols'] <= facts['symbols'], 'Existing declaration removed'
    # New application references resolve inside this same plugin. These Java API1
    # methods and the D8 method-parameter annotation are supplied by Android itself.
    platform = {
        'C|Ldalvik/annotation/MethodParameters;',
        'M|Ljava/lang/String;->replace(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Ljava/lang/String;',
        'M|Ljava/lang/String;->split(Ljava/lang/String;)[Ljava/lang/String;',
        'M|Ljava/lang/String;->split(Ljava/lang/String;I)[Ljava/lang/String;',
        'M|Ljava/lang/String;->startsWith(Ljava/lang/String;)Z',
        'M|Ljava/util/Arrays;->equals([Ljava/lang/Object;[Ljava/lang/Object;)Z',
    }
    ids = {row.rsplit('|', 1)[0] if row.startswith(('M|', 'F|')) else '|'.join(row.split('|')[:2])
           for row in facts['symbols']}
    references = facts['references'] - baseline['references']
    unresolved = sorted(ref for ref in references
                        if ref.startswith(('M|', 'F|', 'C|')) and ref not in ids and ref not in platform)
    assert not unresolved, 'Unexpected new external ABI reference: ' + repr(unresolved)
    return {'baselineDexSha256': sha(before), 'candidateDexSha256': sha(after),
            'baselineMethods': len(old), 'unchangedMethods': len(old) - len(changed),
            'changedMethods': sorted(changed), 'addedMethods': added,
            'allExistingDeclarationsPreserved': True, 'newExternalPluginReferences': [],
            'newPlatformReferences': sorted(references & platform),
            'existingAudioBridgeUnchanged': True, 'playerSessionAndSubtitleCodeUnchanged': True,
            'verificationKind': 'static resolved instruction comparison; no Android runtime execution'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, default=Path('/tmp/rev-kore-native-panel'))
    parser.add_argument('--report', type=Path, default=HERE / 'reports/dex-isolation.json')
    args = parser.parse_args()
    result = verify((args.work / 'input/ui/classes.dex').read_bytes(),
                    (args.work / 'build/ui/classes.dex').read_bytes())
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'addedMethods'}, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
