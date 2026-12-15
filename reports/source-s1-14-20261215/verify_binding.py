#!/usr/bin/env python3
"""Independently re-hash a release13 output and its gate evidence.

This reads only public build output, source and fixed public inputs.  It does
not decrypt the authenticated containers and does not read signing archives.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

ROUTE_SHA = "2241016d0f1f30e6273110ce8f2abb54c1dc541cdef4a79c1961048b8bc8bced"
S1_12_CORE = "9bcf0a3f21282525d833687dbad42d240e8a641cef92cf44825dd5b2acf4019f"
S1_13_CORE = "43dadb8c514dcb970621c79e0ccf853729323a32d955de40979e7faa35515b75"
UI_SHA_12 = "11843b3d62b3a3a00c7c44602cd72e17a3cf3b1ef3e7300ecc515976f2da8f79"


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path):
    return json.loads(Path(path).read_bytes())


def require(value, message):
    if not value:
        raise AssertionError(message)


def gate_negatives(name, report):
    """Return detected negative-control rows for either list/dict report shape."""
    raw = report.get("negativeControls")
    if isinstance(raw, list):
        rows = raw
    elif isinstance(raw, dict):
        require(raw.get("status") == "PASS" and raw.get("allDetected") is True,
                name + ": negativeControls summary is not PASS")
        rows = report.get("negativeControlResults") or []
        require(len(rows) == raw.get("count"), name + ": negative control count differs")
    else:
        raise AssertionError(name + ": missing negativeControls")
    require(rows and all(row.get("detected") is True for row in rows),
            name + ": a negative control escaped")
    return rows


def check_gate_common(name, report, core_sha=None, ui_sha=None, ref_sha=None):
    require(report.get("status") == "PASS", name + ": status is not PASS")
    if core_sha is not None:
        if "candidateCore" in report:
            require(report["candidateCore"].get("sha256") == core_sha,
                    name + ": candidate Core differs from the built Core")
        if "candidateCoreSha256" in report:
            require(report["candidateCoreSha256"] == core_sha,
                    name + ": candidateCoreSha256 differs from the built Core")
        if "candidateDexSha256" in report:
            require(report["candidateDexSha256"] == core_sha,
                    name + ": candidateDexSha256 differs from the built Core")
    if ref_sha is not None and "referenceCore" in report:
        require(report["referenceCore"].get("sha256") == ref_sha,
                name + ": reference Core differs from the pinned baseline")
    if ui_sha is not None:
        if "candidateUi" in report:
            require(report["candidateUi"].get("sha256") == ui_sha,
                    name + ": candidate UI differs from the built UI")
        if "candidateOwner" in report:
            require(report["candidateOwner"].get("fullDexSha256") == ui_sha,
                    name + ": candidate UI differs from the built UI")
        if "candidateDexSha256" in report:
            require(report["candidateDexSha256"] == ui_sha,
                    name + ": candidate UI DEX differs from the built UI")
    for key in ("deviceTestsExecuted", "androidArtExecuted", "networkExecuted", "pluginExecuted",
                "dispatcherExecuted"):
        if key in report:
            require(report[key] is False, name + ": crossed boundary " + key)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", required=True, type=Path)
    ap.add_argument("--outer", required=True, type=Path)
    ap.add_argument("--source-root", required=True, type=Path)
    ap.add_argument("--mode", choices=("e3", "s1"), required=True)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--expected-core")
    ap.add_argument("--expected-ui")
    ap.add_argument("--search-report", type=Path)
    ap.add_argument("--source-snapshot", type=Path)
    a = ap.parse_args(argv)
    release = a.release.resolve()
    outer = load(a.outer)
    source_root = a.source_root.resolve()
    checks = []

    def check(cond, msg):
        require(cond, msg)
        checks.append(msg)

    # Build and package records.
    check(outer.get("status") == "passed" and list(outer.get("targets", {})) == ["release13"],
          "outer build record passed with only release13")
    target = outer["targets"]["release13"]
    check(target.get("status") == "passed", "release13 target passed")
    build_file = load(release / "build-record.json")
    check(target == build_file, "outer target record equals release build-record.json")
    package = load(release / "package-record.json")
    check(package.get("status") == "PASS", "package record is PASS")
    check(package.get("applicationId") == "com.koreplay.ownapp", "package identity is unchanged")
    check(package.get("versionName") == "1.6.0" and package.get("versionCode") == 10010,
          "host version is 1.6.0 / 10010")
    check(package.get("versions") == {"host": "build.13 / 1.6.0 (10010)", "ui": "1.0.27",
                                      "media3": "1.0.7", "mpv": "1.0.9"}, "versions match release13")
    check(package.get("bundledPlugins") == 0 and package.get("startupSeeding") is False,
          "host has no bundled plugin and does not seed at startup")
    check(package.get("apkSignaturesVerified") == [2, 3] and package.get("zipalignVerified") is True,
          "package record reports v2/v3 and zipalign")
    check(package.get("privateSigningMaterialInArtifacts") is False,
          "no private signing material is reported in artifacts")
    check(package.get("deviceTestsExecuted") is False and package.get("installedAutomatically") is False,
          "package did not install or claim device tests")

    # Source snapshot recomputed from the build tree.
    spec = importlib.util.spec_from_file_location("binding_build", source_root / "tools/build.py")
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    recomputed = driver.source_inventory(source_root)
    check(outer.get("sourceSha256") == recomputed,
          "outer source snapshot matches the source tree (%d files)" % len(recomputed))
    if a.source_snapshot:
        expected = load(a.source_snapshot)
        if any(k.startswith("ui-src/") for k in expected):
            expected = {k: v for k, v in expected.items() if not k.startswith("ui-src/")}
        check(expected == recomputed, "source snapshot equals the pre-build reference")
    core_source = target.get("coreSource", {})
    check(core_source.get("status") == "PASS", "core source report is PASS")
    for rel, digest in (core_source.get("sourceSha256") or {}).items():
        p = source_root / rel
        check(p.is_file() and sha_file(p) == digest, "core source input matches: " + rel)
    for component in ("core13", "ui13", "host13"):
        comp = load(release / "reports" / (component + ".json"))
        for rel, digest in (comp.get("sourceSha256") or {}).items():
            if not Path(rel).is_absolute():
                p = source_root / rel
                check(p.is_file() and sha_file(p) == digest,
                      component + " source input matches: " + rel)
    check(target.get("sourceCoreClasses") == (8 if a.mode == "e3" else 9),
          "sourceCoreClasses matches the selected stage")

    # Recompute all four output artifact digests and the checksum manifest.
    sums = {}
    for line in (release / "SHA256SUMS").read_text().splitlines():
        if line.strip():
            digest, name = line.split(None, 1)
            sums[name.strip()] = digest.strip()
    artifacts = package.get("artifacts") or {}
    check(set(sums) == set(artifacts) and len(sums) == 4, "SHA256SUMS has four artifacts")
    artifact_rows = {}
    for name, row in artifacts.items():
        path = release / name
        check(path.is_file() and path.stat().st_size == row.get("bytes")
              and sha_file(path) == row.get("sha256") == sums[name],
              "artifact bytes and digest match: " + name)
        check(Path(row.get("path", "")).name == name, "artifact record names the file: " + name)
        artifact_rows[name] = {"bytes": path.stat().st_size, "sha256": sha_file(path)}
    apk = release / Path(package["artifact"]).name
    check(apk.is_file() and sha_file(apk) == package["artifacts"][apk.name]["sha256"],
          "APK path matches the artifact record")

    # Independent APK signature and alignment checks.
    apksigner = shutil.which("apksigner")
    zipalign = shutil.which("zipalign")
    check(apksigner is not None and zipalign is not None, "system signature tools are available")
    env = dict(os.environ)
    java_home = "/usr/lib/jvm/java-21-openjdk-arm64"
    if Path(java_home).is_dir():
        env["JAVA_HOME"] = java_home
        env["PATH"] = java_home + "/bin:" + env.get("PATH", "")
    sig = subprocess.run([apksigner, "verify", "--verbose", "--print-certs", str(apk)],
                         capture_output=True, text=True, env=env)
    check(sig.returncode == 0, "apksigner verifies the APK")
    check("Verified using v2 scheme (APK Signature Scheme v2): true" in sig.stdout
          and "Verified using v3 scheme (APK Signature Scheme v3): true" in sig.stdout,
          "APK v2/v3 signatures verify")
    certs = re.findall(r"Signer #1 certificate SHA-256 digest: ([0-9a-f]{64})", sig.stdout)
    check(certs == [package["signerSha256"]], "APK signer certificate matches package record")
    align = subprocess.run([zipalign, "-c", "-p", "4", str(apk)],
                           capture_output=True, text=True, env=env)
    check(align.returncode == 0, "zipalign confirms 4-byte alignment")

    # Host DEX bytes inside the APK, core payload envelope, and built DEX files.
    dex_paths = {
        "primary": release / "dex/host13/classes.dex",
        "secondary": release / "dex/host13/classes2.dex",
        "core": release / "dex/core13/classes.dex",
        "ui": release / "dex/ui13/classes.dex",
    }
    for key, path in dex_paths.items():
        check(path.is_file() and sha_file(path) == package["dexSha256"][key],
              "built DEX digest matches package record: " + key)
    with zipfile.ZipFile(apk) as archive:
        names = set(archive.namelist())
        for member, key in (("classes.dex", "primary"), ("classes2.dex", "secondary")):
            check(member in names, "APK contains " + member)
            data = archive.read(member)
            check(sha_bytes(data) == package["dexSha256"][key] == sha_file(dex_paths[key]),
                  "APK " + member + " bytes equal built host DEX")
        protection_path = "assets/koreplay/protection.json"
        check(protection_path in names and "assets/koreplay/protection.sig" in names,
              "APK contains the sealed protection manifest and signature")
        protection = json.loads(archive.read(protection_path))
        check(protection.get("applicationId") == package["applicationId"]
              and protection.get("versionCode") == package["versionCode"]
              and protection.get("versionName") == package["versionName"]
              and protection.get("signerSha256") == package["signerSha256"],
              "APK protection manifest identity matches package")
        payload = protection.get("corePayload") or {}
        payload_path = payload.get("path")
        check(payload_path == "assets/koreplay/core.kpg" and payload_path in names,
              "APK contains the core payload named by protection.json")
        data = archive.read(payload_path)
        check(sha_bytes(data) == payload.get("sha256") and len(data) == payload.get("size"),
              "APK core payload bytes match protection.json size and digest")
        payload_files = {row.get("path"): row for row in payload.get("files", [])}
        check(payload_files.get("classes.dex", {}).get("sha256") == package["dexSha256"]["core"]
              and payload_files.get("classes.dex", {}).get("size") == dex_paths["core"].stat().st_size,
              "protection.json core classes.dex record matches built Core")
        check(len(archive.read("assets/koreplay/protection.sig")) > 0,
              "APK protection signature is present")

    # Final plugin JSONs must identify the same UI/Media3/MPV bytes and signer.
    ui_plugin = release / "ui-arm64-v8a-own-1.0.27.koreplugin"
    media3_plugin = release / "media3-arm64-v8a-own-1.0.7.koreplugin"
    mpv_plugin = release / "mpv-arm64-v8a-own-1.0.9.koreplugin"
    for path, plugin_id, plugin_version in (
            (ui_plugin, "ui", "1.0.27"), (media3_plugin, "media3", "1.0.7")):
        check(path.is_file() and sha_file(path) == package["artifacts"][path.name]["sha256"],
              "final plugin digest matches package: " + path.name)
        with zipfile.ZipFile(path) as archive:
            pj = json.loads(archive.read("plugin.json"))
            check(pj.get("applicationId") == package["applicationId"]
                  and pj.get("pluginId") == plugin_id and pj.get("pluginVersion") == plugin_version
                  and pj.get("signerSha256") == package["signerSha256"],
                  "plugin.json identity/version/signer matches: " + plugin_id)
            payload = pj.get("payload") or {}
            check(payload.get("path") == "payload.kpg" and "payload.kpg" in archive.namelist()
                  and sha_bytes(archive.read(payload["path"])) == payload.get("sha256")
                  and len(archive.read(payload["path"])) == payload.get("size"),
                  "plugin payload bytes match plugin.json: " + plugin_id)
            if plugin_id == "ui":
                classes = {row.get("path"): row for row in pj.get("files", [])}.get("classes.dex")
                check(classes and classes.get("sha256") == package["dexSha256"]["ui"]
                      and classes.get("size") == dex_paths["ui"].stat().st_size,
                      "UI plugin classes.dex matches built UI bytes")
    check(mpv_plugin.is_file()
          and sha_file(mpv_plugin) == package["artifacts"][mpv_plugin.name]["sha256"],
          "MPV plugin digest matches package")
    with zipfile.ZipFile(mpv_plugin) as archive:
        mpv_json = json.loads(archive.read("plugin.json"))
        check(mpv_json.get("pluginId") == "mpv" and mpv_json.get("pluginVersion") == "1.0.9"
              and mpv_json.get("signerSha256") == package["signerSha256"],
              "MPV plugin.json identity/version/signer matches")

    # Component reports and the nine-suite host gate.
    host = load(release / "reports/host13.json")
    for member, key in (("classes.dex", "primary"), ("classes2.dex", "secondary")):
        check(host["dex"][member]["sha256"] == package["dexSha256"][key]
              and host["dex"][member]["bytes"] == dex_paths[key].stat().st_size,
              "host13 report matches built " + member)
    core_report = load(release / "reports/core13.json")
    check(core_report["status"] == "PASS" and core_report["dexSha256"] == package["dexSha256"]["core"]
          and core_report["bytes"] == dex_paths["core"].stat().st_size
          and Path(core_report["artifact"]).name == "classes.dex", "core13 report matches built Core")
    ui_report = load(release / "reports/ui13.json")
    check(ui_report["status"] == "PASS" and ui_report["dexSha256"] == package["dexSha256"]["ui"]
          and ui_report["bytes"] == dex_paths["ui"].stat().st_size
          and Path(ui_report["artifact"]).name == "classes.dex", "ui13 report matches built UI")
    host_reg = load(release / "reports/actual-dex-regression.json")
    check(host_reg["status"] == "PASS" and host_reg["passedSuiteCount"] == 9
          and host_reg["failedSuiteCount"] == 0 and host_reg["targetCount"] == 45
          and host_reg["candidateDexPatched"] is False
          and host_reg["inputs"]["candidatePrimary"]["sha256"] == package["dexSha256"]["primary"]
          and host_reg["inputs"]["candidateSecondary"]["sha256"] == package["dexSha256"]["secondary"],
          "nine-suite host regression is bound to exact host DEX")
    check(len(host_reg["suites"]) == 9 and all(
        row["status"] == "PASS" and row["targetOriginsVerified"] is True
        and row["caseCount"] > 0 and row["assertionCount"] > 0
        for row in host_reg["suites"].values()), "all nine host suites verify target origins")
    check(host_reg["caseCount"] == 651 and host_reg["assertionCount"] == 3858,
          "host regression covers 651 cases and 3858 assertions")
    check(target["regression"]["caseCount"] == 651
          and target["regression"]["assertionCount"] == 3858
          and target["regression"]["suiteCount"] == 9, "host regression summary matches target")

    core_sha = package["dexSha256"]["core"]
    ui_sha = package["dexSha256"]["ui"]
    if a.expected_core:
        check(core_sha == a.expected_core, "Core digest equals the expected stage digest")
    if a.expected_ui:
        check(ui_sha == a.expected_ui, "UI digest equals the expected stage digest")
    if a.mode == "s1":
        check(core_sha != S1_13_CORE, "S1-14 Core differs from the S1-13 baseline")
        if a.expected_ui:
            check(a.expected_ui == ui_sha, "S1-14 UI digest equals the expected stage digest")
    else:
        # D8's output bytes can differ across output paths even when the
        # canonical class trees are identical.  E3 therefore checks the
        # canonical baseline gates, not equality to the S1-12 artifact bytes.
        core13 = load(release / "reports/core13.json")
        for key in ("routeOnlyBaseline", "historyBaseline", "sourceBeanBaseline"):
            base = core13.get(key) or {}
            canon = base.get("canonicalizer") or {}
            check(base.get("status") == "PASS"
                  and base.get("ownerSetEqual") is True
                  and base.get("canonicalChangedOwners") == []
                  and (base.get("dexFacts", {}).get("symbolsEqual") is True
                       and base.get("dexFacts", {}).get("referencesEqual") is True)
                  and (canon.get("referenceOwnerAggregateSha256")
                       == canon.get("rebuiltOwnerAggregateSha256")),
                  "E3 canonical baseline gate passed: " + key)
        room = core13.get("roomDataBaseline") or {}
        check(room.get("status") == "PASS"
              and room.get("referenceMatchesPreRoomDataRebuild") is True
              and room.get("nonTargetOwnerCount") == 511,
              "E3 pre-RoomDataManger canonical baseline matches")

    # Core behavior reports: exact candidate, pinned reference, counts and controls.
    core_gates = {}
    core_gates["collection"] = load(release / "reports/actual-core-regression.json")
    core_gates["history"] = load(release / "reports/actual-history-regression.json")
    core_gates["sourcebean"] = load(release / "reports/actual-sourcebean-regression.json")
    core_gates["appdata"] = load(release / "reports/actual-appdata-regression.json")
    core_gates["historyhelper"] = load(release / "reports/actual-historyhelper-regression.json")
    core_gates["roomdata"] = load(release / "reports/actual-roomdata-regression.json")
    core_gates["search"] = load(release / "reports/actual-search-regression.json")
    expected = {
        "collection": (ROUTE_SHA, 70, 104, 5),
        "history": ("6f871f27f1440c89310fd8789a72ada5c55960d527caaf69944058881f8a2524", 41, 41, 6),
        "sourcebean": ("a6e1c2d6877cf711adcc4374e8600cffe4ef737a42f7881c53fb31c817eb2051", 62, 62, 6),
        "appdata": ("2ccace53de39aa3f300ee59ca946acc3bd05b1257db0e11093e4429776196dcf", 12, 12, 7),
        "historyhelper": ("3abcd9c6efc1a1bc8059be110d1807fbe8f97a63ecda381d8b99a82f065b8bc4", 16, 16, 11),
        "roomdata": ("3e95f2cc72bf6ee624fab9059cc97b44b9ba0b67a5a5e42314b231c9ec9208b0", 17, 17, 8),
    }
    gate_rows = {}
    for key, report in core_gates.items():
        name = "actual-" + key
        if key == "search":
            check_gate_common(name, report, core_sha=core_sha, ref_sha=ROUTE_SHA)
            check(report.get("referenceDexSha256") == ROUTE_SHA and report.get("candidateDexSha256") == core_sha,
                  "search report binds exact reference and candidate Core")
            check(report.get("caseCount") == 51 and report.get("assertionCount") == 222
                  and report.get("failures") == [], "search report has 51/222 and no failures")
            rows = gate_negatives(name, report)
            check(len(rows) == 12 and all(r.get("detected") is True for r in rows),
                  "search report detects 12 negative controls")
            # E3 is built from the S1-12 source whose frozen search runner
            # predates the candidate-execution fix; its own report is retained
            # as historical evidence and the corrected runner is checked below.
            if a.mode == "s1":
                for side in ("reference", "candidate"):
                    check(report["replays"][side]["targetOriginsVerified"] is True,
                          "search " + side + " replay verifies target origins")
            gate_rows["search"] = {"caseCount": 51, "assertionCount": 222, "negativeControls": 12}
            continue
        ref, cases, steps, negatives = expected[key]
        check_gate_common(name, report, core_sha=core_sha, ref_sha=ref)
        check(report.get("calibrationOnly") is False, name + ": not calibration-only")
        check(report.get("caseCount") == cases and report.get("stepCount") == steps,
              name + ": case/step counts match")
        for field in ("independentExpected", "differential", "nonTargetPreservation", "sqliteProbes"):
            if field in report:
                check(report[field].get("status") == "PASS", name + ": " + field + " is PASS")
        rows = gate_negatives(name, report)
        check(len(rows) == negatives, name + ": negative control count matches")
        gate_rows[key] = {"caseCount": cases, "stepCount": steps, "negativeControls": len(rows)}
    # Report assertion counts where the runners expose them.
    for key, count in (("history", 792), ("appdata", 77), ("historyhelper", 175), ("roomdata", 67)):
        check(core_gates[key].get("assertionCount") == count,
              "core " + key + " assertion count matches")
    check(target["coreRegression"]["candidateCoreSha256"] == core_sha
          and target["historyRegression"]["candidateCoreSha256"] == core_sha
          and target["sourceBeanRegression"]["candidateCoreSha256"] == core_sha
          and target["appDataRegression"]["candidateCoreSha256"] == core_sha
          and target["historyHelperRegression"]["candidateCoreSha256"] == core_sha
          and target["roomDataRegression"]["candidateCoreSha256"] == core_sha
          and target["searchRegression"]["candidateCoreSha256"] == core_sha
          and target["playableDetailRegression"]["candidateCoreSha256"] == core_sha,
          "all Core regression summaries bind the exact built Core")
    for key, expected_count in (("coreRegression", (70, 104)), ("historyRegression", (41, 41)),
                                ("sourceBeanRegression", (62, 62)), ("appDataRegression", (12, 77)),
                                ("historyHelperRegression", (16, 175)), ("roomDataRegression", (17, 67)),
                                ("searchRegression", (51, 222)),
                                ("playableDetailRegression", (33, 198))):
        row = target[key]
        if key in ("coreRegression", "historyRegression", "sourceBeanRegression"):
            check(row.get("caseCount") == expected_count[0] and row.get("stepCount") == expected_count[1],
                  key + " target summary count matches")
        else:
            check(row.get("caseCount") == expected_count[0] and row.get("assertionCount") == expected_count[1],
                  key + " target summary count matches")

    # S1-13 VodInfo gate.
    if a.mode == "s1":
        vod = load(release / "reports/actual-vodinfo-regression.json")
        check_gate_common("vodinfo", vod, core_sha=core_sha)
        check(vod.get("referenceCoreSha256") == S1_12_CORE
              and vod.get("candidateCoreSha256") == core_sha
              and vod.get("caseCount") == 48 and vod.get("assertionCount") == 869,
              "VodInfo report binds S1-12 reference and 48/869 results")
        gate = vod.get("staticGate", {})
        check(gate.get("status") == "PASS" and gate.get("targetChanged") is True
              and set(gate.get("changedOwners", [])) == {
                  "com/github/tvbox/osc/bean/VodInfo",
                  "com/github/tvbox/osc/viewmodel/SourceViewModel"}
              and gate.get("preservedOwnerCount") == 510 and gate.get("methodAbiPreserved") is True
              and gate.get("dependencyClassesIdentical") is True
              and gate.get("playableDetailChangedMethods") == {
                  "com/github/tvbox/osc/viewmodel/SourceViewModel":
                      ["hasPlayableDetail(Lcom/github/tvbox/osc/bean/AbsXml;)Z"]}
              and len(gate.get("changedMethods", [])) == 4,
              "VodInfo changes only the four reviewed methods and one later predicated method")
        rows = gate_negatives("vodinfo", vod)
        check(len(rows) == 7 and all(r.get("detected") is True for r in rows),
              "VodInfo detects all seven bytecode negative controls")
        check(vod.get("targetOriginsVerified") is True
              and all(r.get("targetOriginsVerified") is True for r in rows)
              and all(r.get("candidateDexMutated") is False for r in rows),
              "VodInfo replay checks both origins and does not mutate candidate DEX")
        check(target["vodInfoRegression"]["candidateCoreSha256"] == core_sha
              and target["coreVodInfoMigratedMethods"] == 4
              and target["coreVodInfoBehaviorCases"] == 48
              and target["coreVodInfoNegativeControls"] == 7,
              "VodInfo target summary matches the report")
        gate_rows["vodinfo"] = {"caseCount": 48, "assertionCount": 869, "negativeControls": 7}

        # S1-14 PlayableDetail gate: SourceViewModel.hasPlayableDetail only.
        playable = load(release / "reports/actual-playabledetail-regression.json")
        check_gate_common("playabledetail", playable, core_sha=core_sha)
        playable_cases_match = all(
            row.get("expected") == {
                key: value for key, value in row.get("observed", {}).items() if key != "name"}
            == {
                key: value for key, value in row.get("candidateObserved", {}).items() if key != "name"}
            and row.get("observed", {}).get("name", row.get("name")) == row.get("name")
            and row.get("candidateObserved", {}).get("name", row.get("name")) == row.get("name")
            for row in (playable.get("cases") or []))
        check(playable.get("referenceDexSha256") == S1_13_CORE
              and playable.get("candidateDexSha256") == core_sha
              and playable.get("cases") and playable_cases_match
              and playable.get("failures") == []
              and playable.get("caseCount") == 33 and playable.get("assertionCount") == 198,
              "PlayableDetail report binds the S1-13 reference and 33/198 results")
        rows = gate_negatives("playabledetail", playable)
        check(len(rows) == 8 and all(r.get("detected") is True and r.get("divergedCount", 0) > 0 for r in rows),
              "PlayableDetail detects all eight bytecode negative controls")
        rep = playable.get("replays") or {}
        check(set(rep) == {"reference", "candidate"}
              and rep["reference"]["dexSha256"] == S1_13_CORE
              and rep["candidate"]["dexSha256"] == core_sha
              and rep["reference"]["jarSha256"] != rep["candidate"]["jarSha256"]
              and all(rep[side].get("targetOriginsVerified") is True
                      and rep[side].get("gsonOriginVerified") is True
                      and set(rep[side].get("origins", {})) == {
                          "com.github.tvbox.osc.viewmodel.SourceViewModel",
                          "com.github.tvbox.osc.bean.AbsXml", "com.github.tvbox.osc.bean.Movie",
                          "com.github.tvbox.osc.bean.Movie$Video",
                          "com.github.tvbox.osc.bean.Movie$Video$UrlBean",
                          "com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo",
                          "com.github.tvbox.osc.bean.Movie$Video$UrlBean$UrlInfo$InfoBean",
                          "com.google.gson.Gson"}
                      for side in ("reference", "candidate")),
              "PlayableDetail replay proves both DEX-built JARs and all eight class origins")
        check(all(playable.get(key) is False for key in
                  ("deviceTestsExecuted", "networkExecuted", "pluginExecuted", "androidArtExecuted")),
              "PlayableDetail replay stayed inside its stated boundary")
        core_report = load(release / "reports/core13.json")
        pds = core_report.get("playableDetailSource") or {}
        check(pds.get("status") == "PASS"
              and pds.get("owner") == "Lcom/github/tvbox/osc/viewmodel/SourceViewModel;"
              and pds.get("migratedMethods") == pds.get("changedMethods")
              == ["hasPlayableDetail(Lcom/github/tvbox/osc/bean/AbsXml;)Z"]
              and pds.get("preservedOwnerCount") == 511
              and pds.get("classShellAndFieldMetadataPreserved") is True
              and pds.get("memberReferencesPreserved") is True
              and pds.get("dexSymbolsPreserved") is True
              and pds.get("dexReferencesPreserved") is True
              and pds.get("dexBudgetPreserved") is True
              and pds.get("candidateCoreSha256") == core_sha
              and pds.get("referenceSha256") == S1_13_CORE,
              "PlayableDetail source splice preserves the class shell and 511 other owners")
        check(target["playableDetailRegression"]["candidateCoreSha256"] == core_sha
              and target["corePlayableDetailMigratedMethods"] == 1
              and target["corePlayableDetailBehaviorCases"] == 33
              and target["corePlayableDetailNegativeControls"] == 8,
              "PlayableDetail target summary matches the report")
        gate_rows["playabledetail"] = {"caseCount": 33, "assertionCount": 198, "negativeControls": 8}

    # UI behavior reports.
    ui_gates = {}
    ui_gates["sourceline"] = load(release / "reports/actual-sourceline-regression.json")
    ui_gates["visibility"] = load(release / "reports/actual-ui-source-visibility.json")
    ui_gates["scheduler"] = load(release / "reports/actual-ui-search-scheduler.json")
    ui_gates["history"] = load(release / "reports/actual-ui-search-history.json")
    ui_gates["aggregate"] = load(release / "reports/actual-ui-search-aggregate.json")
    ui_gates["prefs"] = load(release / "reports/actual-ui-search-prefs.json")
    ui_gates["state"] = load(release / "reports/actual-ui-search-state.json")
    for key, report in ui_gates.items():
        name = "ui-" + key
        check_gate_common(name, report, ui_sha=ui_sha)
        if key == "sourceline":
            check(report.get("behaviourChecks") >= 23
                  and report.get("structuralGates", {}).get("candidateViewModelOnlyTwoMethodsChanged") is True
                  and report.get("structuralGates", {}).get("referenceViewModelInlinePreferencePreserved") is True,
                  "source-line UI replay passes structural gates")
            neg = report.get("negativeControls", {})
            check(neg.get("count") == 5 and neg.get("allDetected") is True
                  and len(neg.get("results", [])) == 5, "source-line UI replay detects five controls")
            gate_rows["ui_" + key] = {"behaviourChecks": report["behaviourChecks"], "negativeControls": 5}
        elif key == "visibility":
            check(report.get("caseCount") == 3
                  and report.get("differential", {}).get("outputsEqual") is True
                  and report.get("independentExpected", {}).get("status") == "PASS",
                  "UI source visibility behavior passes")
            neg = report.get("negativeControls", {})
            check(neg.get("count") == 1 and neg.get("allDetected") is True,
                  "UI source visibility detects its negative control")
            gate_rows["ui_" + key] = {"caseCount": 3, "negativeControls": 1}
        else:
            counts = {"scheduler": (75, 840, 4), "history": (10, 120, 4),
                      "aggregate": (13, 870, 6), "prefs": (16, 288, 6), "state": (50, 200, 9)}
            cases, assertions, negatives = counts[key]
            check(report.get("caseCount") == cases and report.get("assertionCount") == assertions,
                  name + ": case/assertion counts match")
            rows = report.get("negatives") or []
            check(len(rows) == negatives and all(r.get("detected") is True for r in rows),
                  name + ": negative controls detected")
            check(report.get("targetOwnerChanged") is True, name + ": target owner changed")
            gate_rows["ui_" + key] = {"caseCount": cases, "assertionCount": assertions, "negativeControls": negatives}
    for key in ("sourceLineRegression", "sourceVisibilityRegression", "searchSchedulerRegression",
                "searchHistoryRegression", "searchAggregateRegression", "searchPrefsRegression",
                "searchUiStateRegression"):
        check(target[key].get("status") == "PASS", key + " target summary is PASS")

    # Corrected search verifier for E3 (and optionally S1-13).
    if a.search_report:
        corrected = load(a.search_report)
        check_gate_common("corrected-search", corrected, core_sha=core_sha, ref_sha=ROUTE_SHA)
        check(corrected.get("candidateDexSha256") == core_sha
              and corrected.get("referenceDexSha256") == ROUTE_SHA
              and corrected.get("caseCount") == 51 and corrected.get("assertionCount") == 222
              and corrected.get("failures") == [],
              "corrected search report binds exact DEX and 51/222")
        rows = gate_negatives("corrected-search", corrected)
        check(len(rows) == 12 and all(r.get("detected") is True for r in rows),
              "corrected search detects all 12 negative controls")
        for side in ("reference", "candidate"):
            check(corrected["replays"][side]["targetOriginsVerified"] is True,
                  "corrected search " + side + " verifies origins")
        gate_rows["corrected_search"] = {"caseCount": 51, "assertionCount": 222,
                                         "negativeControls": 12,
                                         "candidateDexSha256": core_sha,
                                         "referenceDexSha256": ROUTE_SHA}
    elif a.mode == "e3":
        raise AssertionError("E3 requires --search-report from the corrected verifier")

    # The package authentication flags and per-core execution flags are reported.
    auth = package["authentication"]
    check(auth.get("finalHostAndCore") is True and auth.get("finalUiAndMedia3") is True
          and auth.get("unchangedMpv") is True, "package authentication flags are true")
    check(core_source.get("packagedCoreBytesIdentical") is True
          and core_source.get("authenticatedContainerReadback") is True,
          "core source report binds packaged bytes and authenticated readback")
    for key in ("coreBehaviorTestsExecuted", "coreHistoryBehaviorTestsExecuted",
                "coreSourceBeanBehaviorTestsExecuted", "coreAppDataBehaviorTestsExecuted",
                "coreHistoryHelperBehaviorTestsExecuted", "coreRoomDataBehaviorTestsExecuted",
                "coreSearchBehaviorTestsExecuted"):
        check(core_source.get(key) is True, "core source flag is true: " + key)
    if a.mode == "s1":
        check(core_source.get("coreVodInfoBehaviorTestsExecuted") is True,
              "VodInfo execution flag is true")
        check(core_source.get("corePlayableDetailBehaviorTestsExecuted") is True,
              "PlayableDetail execution flag is true")

    # All recorded commands that expose an exit code succeeded.
    commands = target.get("commands") or []
    check(commands and all(row.get("exitCode") == 0 and row.get("timedOut") is not True for row in commands),
          "all recorded target commands exited 0")
    result = {
        "status": "PASS",
        "mode": a.mode,
        "release": str(release),
        "outerBuildRecordSha256": sha_file(a.outer),
        "build": {"startedAt": outer.get("startedAt"), "finishedAt": outer.get("finishedAt"),
                  "status": outer["status"], "target": target["status"]},
        "source": {"snapshotFileCount": len(recomputed),
                   "snapshotSha256": hashlib.sha256(json.dumps(recomputed, sort_keys=True,
                                                               separators=(",", ":")).encode()).hexdigest(),
                   "coreSnapshotFileCount": len(core_source.get("sourceSha256") or {})},
        "versions": package["versions"],
        "artifacts": artifact_rows,
        "dex": {"primary": package["dexSha256"]["primary"], "secondary": package["dexSha256"]["secondary"],
                "core": core_sha, "ui": ui_sha},
        "signature": {"apksignerExit": sig.returncode, "schemes": [2, 3],
                      "certificateSha256": certs[0], "zipalignExit": align.returncode},
        "gates": gate_rows,
        "checksPassed": len(checks),
        "boundaries": ["No private signing archive or payload-root key was read.",
                       "APK signatures and alignment were independently rechecked with public tools.",
                       "Core/UI/Media3 encrypted container authentication is recorded by the build; "
                       "this verifier does not decrypt it.",
                       "No Android/ART, device, network, Compose rendering or playback test was executed."],
    }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"status": result["status"], "checksPassed": len(checks),
                      "core": core_sha, "ui": ui_sha,
                      "artifacts": {k: v["sha256"] for k, v in artifact_rows.items()}},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except AssertionError as error:
        print("BINDING_FAILED: " + str(error), file=sys.stderr)
        raise SystemExit(1)
