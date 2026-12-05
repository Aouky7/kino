#!/usr/bin/env python3
"""Check the shipped Compose entry with baksmali's DEX register-type analyzer."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DEFAULT_APK = HERE.parent / "out/open-plugins/host/Kore-Own-Open-arm64-20261205-104121-835914.apk"
APK_SHA256 = "952ff71f078303b138923d4d40539ab6f4a5e070cc08f4866248b6f7c8f63e8b"
HOTFIX1_APK_SHA256 = "de54c7b1c7eadfd8575e8cce1d99ae0969974e1a7574127b02e5981acc6706c7"
BAD_HOST2_SHA256 = "e40fe5fe81d280e368f28a3e79f63848b11dbdc4f5deb2ff16c38e42e4fe3fa7"
FIXED_HOST2_SHA256 = "9ced40ed4d169d33b825b9daa61301313bf984cb269af8b2771ec494a4146812"
CLASS_DESC = "Lcom/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt;"
CLASS_REL = Path("com/github/tvbox/osc/mobile/plugins/manager/PluginManagerScreenKt.smali")
LAMBDA = "$r8$lambda$0xoomyUPxj9aOPGcJt-EbnMkk5c"
PADDING = "Landroidx/compose/foundation/layout/PaddingKt;->padding-VpY3zN4$default"
GROUP = "->PluginGroupCard("
SCRATCH = Path("/tmp/rev-kore-plugin-crash-catalog")
sys.path.insert(0, str(HERE))
from patch_catalog import restore_tail_marker


class CheckError(RuntimeError):
    pass


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def method_body(smali: str, name: str) -> str:
    lines = smali.splitlines()
    starts = [i for i, line in enumerate(lines)
              if line.startswith(".method ") and re.search(r"\s" + re.escape(name) + r"\(", line)]
    if len(starts) != 1:
        raise CheckError(f"expected one {name} method, found {len(starts)}")
    end = next((i for i in range(starts[0] + 1, len(lines)) if lines[i] == ".end method"), None)
    if end is None:
        raise CheckError(f"unterminated method {name}")
    return "\n".join(lines[starts[0]:end + 1]) + "\n"


def ops(body: str) -> list[str]:
    return [s for raw in body.splitlines() if (s := raw.strip()) and
            not s.startswith((".", "#", ":"))]


def run_baksmali(dex: Path, host: Path, out: Path, typed: bool) -> str:
    cmd = [shutil.which("baksmali") or "baksmali", "d", "--jobs", "2",
           "--bootclasspath", "", "--classpath", f"{host}:{dex}", "--classes", CLASS_DESC]
    if typed:
        cmd += ["--register-info", "ARGS,MERGE"]
    cmd += [str(dex), "-o", str(out)]
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    class_file = out / CLASS_REL
    if not class_file.is_file():
        raise CheckError(f"baksmali omitted {CLASS_DESC} from {dex}")
    return class_file.read_text(encoding="utf-8")


def snapshot_before(lines: list[str], index: int) -> dict[str, str]:
    found: dict[str, str] = {}
    cursor = index - 1
    while cursor >= 0 and lines[cursor].strip().startswith("#"):
        for reg, typ in re.findall(r"([vp]\d+)=\(([^)]*)\)", lines[cursor]):
            found[reg] = typ
        cursor -= 1
    return found


def call_registers(line: str) -> list[str]:
    m = re.search(r"\{([^}]*)\}", line)
    if not m:
        raise CheckError("invoke lacks register list: " + line)
    fields = m.group(1).split()
    if len(fields) == 3 and fields[1] == "..":
        a, b = re.fullmatch(r"([vp])(\d+)", fields[0]), re.fullmatch(r"([vp])(\d+)", fields[2])
        if not a or not b or a.group(1) != b.group(1):
            raise CheckError("invalid invoke/range: " + line)
        return [f"{a.group(1)}{n}" for n in range(int(a.group(2)), int(b.group(2)) + 1)]
    return [x.rstrip(",") for x in fields]


def invocation_records(body: str) -> list[dict]:
    lines = body.splitlines()
    records = []
    for i, raw in enumerate(lines):
        line = raw.strip()
        if not line.startswith("invoke-"):
            continue
        regs = call_registers(line)
        state = snapshot_before(lines, i)
        target = line.split("},", 1)[1].strip() if "}," in line else line
        records.append({"target": target, "registers": regs,
                        "conflicted_arguments": [r for r in regs if state.get(r) == "Conflicted"],
                        "argument_types": {r: state.get(r, "unreported") for r in regs},
                        "source_line": i + 1})
    return records


def analyze(dex: Path, host: Path, root: Path, label: str) -> dict:
    typed_dir = root / (label + "-typed")
    smali = run_baksmali(dex, host, typed_dir, typed=True)
    body = method_body(smali, LAMBDA)
    lines = body.splitlines()
    records = invocation_records(body)
    group = next((r for r in records if GROUP in r["target"]), None)
    padding = next((r for r in records if PADDING in r["target"]), None)
    if group is None or padding is None:
        raise CheckError(f"{label}: target Compose group/padding invoke missing")
    group_reg = group["registers"][-1]
    padding_reg = padding["registers"][-1]
    if group_reg != padding_reg:
        raise CheckError(f"{label}: expected shared join register, got {group_reg} and {padding_reg}")
    if not group["target"].endswith(";I)V") or "Ljava/lang/Object;" not in padding["target"]:
        raise CheckError(f"{label}: unexpected group/padding ABI")
    typed_call = next(i for i, line in enumerate(lines) if PADDING in line)
    prior_ops = [s for s in (line.strip() for line in lines[:typed_call])
                 if s and not s.startswith((".", "#", ":"))]
    return {"dex": str(dex.resolve()), "dexSha256": digest(dex),
            "composeLambda": LAMBDA,
            "groupCallRegister": group_reg,
            "groupCallType": group["argument_types"].get(group_reg),
            "paddingObjectRegister": padding_reg,
            "paddingObjectType": padding["argument_types"].get(padding_reg),
            "paddingCall": padding["target"],
            "paddingPreviousInstruction": prior_ops[-1] if prior_ops else None,
            "invokeCount": len(records),
            "conflictedInvokeArguments": [{"target": r["target"], "registers": r["conflicted_arguments"]}
                                          for r in records if r["conflicted_arguments"]],
            "_invocations": records}


def check_helper(apk: Path, root: Path) -> dict:
    raw_dex = root / "helper-baseline.dex"
    host = root / "helper-host.dex"
    with zipfile.ZipFile(apk) as package:
        raw_dex.write_bytes(package.read("classes2.dex"))
        host.write_bytes(package.read("classes.dex"))
    raw = run_baksmali(raw_dex, host, root / "helper-raw", typed=False)
    original = method_body(raw, LAMBDA)
    fixed = method_body(restore_tail_marker(raw), LAMBDA)
    before, after = ops(original), ops(fixed)
    at = next((i for i, op in enumerate(before) if PADDING in op), None)
    expected = "const/4 v7, 0x0"
    if at is None or after != before[:at] + [expected] + before[at:]:
        raise CheckError("restore_tail_marker must add only const/4 v7, 0x0 before the tail padding call")
    return {"helper": "patch_catalog.restore_tail_marker", "insertedInstruction": expected,
            "instructionDelta": 1, "allOtherMethodInstructionsIdentical": True}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apk", type=Path, default=DEFAULT_APK,
                        help="known bad shipped APK used as the baseline red input")
    parser.add_argument("--dex", type=Path, help="fixed host2.dex to validate; never assembled by this checker")
    parser.add_argument("--host-dex", type=Path, help="host classes.dex for baksmali classpath with --dex")
    parser.add_argument("--fixed-apk", type=Path, help="final signed APK to validate directly; extracts only its two DEX members")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    SCRATCH.mkdir(parents=True, exist_ok=True)

    try:
        with tempfile.TemporaryDirectory(prefix="entry-check-", dir=SCRATCH) as tmp:
            root = Path(tmp)
            if digest(args.apk) != APK_SHA256:
                raise CheckError(f"baseline APK SHA mismatch: {digest(args.apk)}")
            with zipfile.ZipFile(args.apk) as package:
                base_host = root / "base-host.dex"
                base_dex = root / "base-host2.dex"
                base_host.write_bytes(package.read("classes.dex"))
                base_dex.write_bytes(package.read("classes2.dex"))
            if digest(base_dex) != BAD_HOST2_SHA256:
                raise CheckError("baseline classes2.dex SHA mismatch")
            helper = check_helper(args.apk, root)
            baseline = analyze(base_dex, base_host, root, "baseline")
            baseline_calls = baseline.pop("_invocations")
            report = {"apk": str(args.apk.resolve()), "apkSha256": APK_SHA256,
                      "baselineDexSha256": BAD_HOST2_SHA256, "entry": "PluginManagerScreen → Compose content → " + LAMBDA,
                      "overviewEntry": "OverviewCard reads root-ui/player state and draws its Surface",
                      "helperCheck": helper, "baseline": baseline,
                      "runtimeScope": "Shipped DEX and baksmali register-type analysis only; Android/device execution was not performed."}
            bad = baseline["paddingObjectType"] == "Conflicted"
            if args.dex and args.fixed_apk:
                raise CheckError("choose one of --dex or --fixed-apk")
            fixed_dex = args.dex
            fixed_host = args.host_dex
            fixed_apk_sha = None
            if args.fixed_apk:
                fixed_apk_sha = digest(args.fixed_apk)
                if fixed_apk_sha != HOTFIX1_APK_SHA256:
                    raise CheckError(f"Hotfix1 APK SHA mismatch: {fixed_apk_sha}")
                with zipfile.ZipFile(args.fixed_apk) as package:
                    fixed_host = root / "hotfix1-host.dex"
                    fixed_dex = root / "hotfix1-host2.dex"
                    fixed_host.write_bytes(package.read("classes.dex"))
                    fixed_dex.write_bytes(package.read("classes2.dex"))
            if fixed_dex:
                if not fixed_host:
                    raise CheckError("--host-dex is required with --dex")
                fixed_sha = digest(fixed_dex)
                if args.dex and fixed_sha != FIXED_HOST2_SHA256:
                    raise CheckError(f"fixed host2 SHA mismatch: expected {FIXED_HOST2_SHA256}, got {fixed_sha}")
                fixed = analyze(fixed_dex, fixed_host, root, "fixed")
                fixed_calls = fixed.pop("_invocations")
                base_calls = baseline_calls
                if len(base_calls) != len(fixed_calls) or any(a["target"] != b["target"] for a, b in zip(base_calls, fixed_calls)):
                    raise CheckError("fixed entry method changed its invoke sequence")
                introduced = []
                for i, (old, new) in enumerate(zip(base_calls, fixed_calls)):
                    extra = sorted(set(new["conflicted_arguments"]) - set(old["conflicted_arguments"]))
                    if extra:
                        introduced.append({"invokeIndex": i, "target": new["target"], "registers": extra})
                if introduced:
                    raise CheckError("fixed DEX introduced conflicted invoke arguments: " + json.dumps(introduced))
                if fixed["paddingObjectType"] != "Null" or fixed["paddingPreviousInstruction"] != "const/4 v7, 0x0":
                    raise CheckError("fixed tail padding call is not protected by the null reset")
                if not bad:
                    raise CheckError("baseline APK no longer reproduces the conflict")
                report.update({"status": "PASS", "fixedDex": str(fixed_dex.resolve()),
                               "fixedDexSha256": fixed_sha, "fixed": fixed,
                               "newConflictedInvokeArguments": introduced,
                               "redToGreen": {"baselinePaddingArg": baseline["paddingObjectType"],
                                              "fixedPaddingArg": fixed["paddingObjectType"]}})
                if fixed_apk_sha:
                    report["fixedApk"] = str(args.fixed_apk.resolve())
                    report["fixedApkSha256"] = fixed_apk_sha
                default_report = HERE / "reports/crash-catalog-entry.json"
                exit_code = 0
            else:
                report.update({"status": "RED" if bad else "PASS", "failure": "padding Object argument is Conflicted after a group iteration" if bad else None})
                default_report = HERE / "reports/crash-catalog-red.json"
                exit_code = 1 if bad else 0
            out = args.report or default_report
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(json.dumps(report, indent=2, ensure_ascii=False))
            return exit_code
    except (CheckError, OSError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        print(f"CHECK_ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
