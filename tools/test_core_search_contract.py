#!/usr/bin/env python3
"""Tests for the Core search structural contract runner (synthetic smali only)."""
from __future__ import annotations
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / 'host/tests/core_search_contract.py'

ROOT_METHOD = """.method public final getSearch(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;Landroidx/lifecycle/MutableLiveData;Ljava/lang/String;)V
    .locals 2
    const-string v0, "wd"
    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;->query(Ljava/lang/String;)V
    return-void
.end method
"""

FALLBACK_METHOD = """.method public getDetailFallbackSearch(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V
    .locals 1
    const-string v0, "search"
    invoke-virtual {p0, v0}, Lcom/github/tvbox/osc/viewmodel/SourceViewModel;->query(Ljava/lang/String;)V
    return-void
.end method
"""

QUERY_METHOD = """.method public query(Ljava/lang/String;)V
    .locals 1
    const-string v0, "ac"
    new-instance v0, Lcom/github/tvbox/osc/bean/SourceBean;
    invoke-virtual {v0}, Lcom/github/tvbox/osc/bean/SourceBean;->getKey()Ljava/lang/String;
    return-void
.end method
"""

BEAN = """.class public Lcom/github/tvbox/osc/bean/SourceBean;
.super Ljava/lang/Object;

.method public getKey()Ljava/lang/String;
    .locals 1
    const-string v0, "k"
    return-object v0
.end method
"""


def write_tree(base: Path, *, drop_literal=False, extra_body=False):
    vm = base / 'com/github/tvbox/osc/viewmodel/SourceViewModel.smali'
    vm.parent.mkdir(parents=True, exist_ok=True)
    root = ROOT_METHOD if not drop_literal else ROOT_METHOD.replace('    const-string v0, "wd"\n', '')
    if extra_body:
        root = root.replace('    return-void\n', '    const-string v0, "detail"\n    return-void\n')
    vm.write_text('.class public Lcom/github/tvbox/osc/viewmodel/SourceViewModel;\n.super Ljava/lang/Object;\n\n'
                  + root + FALLBACK_METHOD + QUERY_METHOD)
    bean = base / 'com/github/tvbox/osc/bean/SourceBean.smali'
    bean.parent.mkdir(parents=True, exist_ok=True)
    bean.write_text(BEAN)


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.work = Path(tempfile.mkdtemp(prefix='rev-kore-search-contract-'))
        self.reference = self.work / 'reference'
        self.candidate = self.work / 'candidate'
        write_tree(self.reference)
        write_tree(self.candidate)

    def tearDown(self):
        shutil.rmtree(self.work, ignore_errors=True)

    def run_contract(self, *extra):
        report = self.work / 'report.json'
        result = subprocess.run([sys.executable, '-B', str(RUNNER),
                                 '--reference-smali', str(self.reference),
                                 '--candidate-smali', str(self.candidate),
                                 '--required-literal', 'wd', '--required-literal', 'ac',
                                 '--report', str(report), *extra],
                                capture_output=True, text=True)
        return result, json.loads(report.read_text()) if report.exists() else {}

    def test_identical_trees_pass(self):
        result, report = self.run_contract()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['methodCount'], 4)
        self.assertEqual(report['externalOwnerCount'], 0)

    def test_missing_request_literal_is_detected(self):
        write_tree(self.candidate, drop_literal=True)
        result, report = self.run_contract('--negative-control')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(report['status'], 'FAIL')
        self.assertTrue(any('request literals' in p for p in report['problems']))

    def test_changed_root_body_is_detected(self):
        write_tree(self.candidate, extra_body=True)
        result, report = self.run_contract('--negative-control')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(any('changed non-migrated bodies' in p for p in report['problems']))

    def test_migrated_owner_body_change_is_allowed(self):
        bean = self.candidate / 'com/github/tvbox/osc/bean/SourceBean.smali'
        bean.write_text(BEAN.replace('const-string v0, "k"', 'const-string v0, "kk"'))
        result, report = self.run_contract()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(len(report['changedMethodBodies']), 1)


if __name__ == '__main__':
    unittest.main()
