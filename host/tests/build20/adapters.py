"""Explicit build.20 adapters. Missing or failing suites are mandatory failures."""
import importlib
from compatibility_check import require

SUITES = ('compatibility', 'bootstrap', 'manager', 'downloader', 'models', 'screen')


def run_suite(name, settings, inputs, host_report, work, out):
    require(name in SUITES, 'Unknown build.20 adapter: ' + name)
    return importlib.import_module('build20.' + name).run(settings, inputs, host_report, work, out)
