#!/usr/bin/env python3
"""Regression for OpenPlayers calls before App.onCreate has supplied its Context.

Compile the unmodified production source against the existing JVM boundary
fixtures. Each scenario has its own JVM; no private registry state is reset.
"""
import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

import players_check as base

HARNESS = r'''package com.koreplay.plugins.open;
import com.github.tvbox.osc.base.App;
import com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap;
import java.io.File;
import java.util.Arrays;
import java.util.LinkedHashSet;

public final class PlayersContextHarness {
    static int checks;
    static void ok(boolean value, String message) {
        checks++;
        if (!value) throw new AssertionError(message);
    }
    static void unavailable() {
        ok(!OpenPlayers.hasInstalledPlayer(), "no App: overview reports no ready player");
        ok(OpenPlayers.choices().isEmpty(), "no App: choices are empty");
        ok(OpenPlayers.playersInfo().keySet().equals(
            new LinkedHashSet<Integer>(Arrays.asList(10, 11, 12, 13, 14))),
            "no App: external player entries survive");
        ok(!OpenPlayers.isAvailable(100), "no App: installed player is not exposed early");
        try {
            OpenPlayers.createFactory(100);
            throw new AssertionError("no App: factory must report unavailable");
        } catch (IllegalStateException expected) {
            ok(expected.getMessage().contains("unavailable"), "no App: clear factory diagnostic");
        }
    }
    static void available() {
        ok(OpenPlayers.hasInstalledPlayer(), "initialized App: overview sees installed player");
        ok(OpenPlayers.choices().size() == 1 && OpenPlayers.choices().get(0).a.equals(100),
            "initialized App: installed player choice recovers");
        ok(OpenPlayers.isAvailable(100), "initialized App: player availability recovers");
        ok("Test context100".equals(OpenPlayers.playersInfo().get(100)),
            "initialized App: manifest title recovers");
        ok("new-player-100".equals(OpenPlayers.createFactory(100).createPlayer(App.current).identity()),
            "initialized App: separate factory creates the selected new player");
    }
    static void install() throws Exception {
        PlayersHarness.install(PlayersHarness.custom("context100", 100, "fixture.player.Factory100"));
    }
    public static void main(String[] args) throws Exception {
        String scenario = args[0];
        File root = new File(System.getProperty("players.test.dir"), "plugins");
        ok(root.mkdirs(), "fresh private plugin directory");
        if ("boot-empty".equals(scenario)) {
            ok(App.getInstance() == null, "startup really has no App instance");
            unavailable();
            unavailable();
            App.current = new App();
            ok(!OpenPlayers.hasInstalledPlayer() && OpenPlayers.choices().isEmpty(),
                "initialized App with empty directory remains empty");
            install();
            available();
        } else if ("boot-installed".equals(scenario)) {
            install();
            ok(App.getInstance() == null, "plugin can be on disk before App initialization");
            unavailable();
            unavailable();
            // Keep disk, capabilities and manifests unchanged across initialization.
            App.current = new App();
            available();
        } else if ("ready-installed".equals(scenario)) {
            App.current = new App();
            install();
            available();
            App.current = null;
            unavailable();
            App.current = new App();
            available();
            OpenPluginLoader.manifests.clear();
            CapabilityBootstrap.ready.clear();
            ok(new File(root, "snapshot.koreplugin").delete(), "remove sole installed fixture");
            ok(!OpenPlayers.hasInstalledPlayer() && OpenPlayers.choices().isEmpty(),
                "removed plugins disappear after a cached successful scan");
        } else throw new AssertionError("unknown scenario: " + scenario);
        System.out.println("PLAYERS_CONTEXT_CHECKS=" + checks + " SCENARIO=" + scenario);
    }
}'''


def check(source):
    results = []
    with tempfile.TemporaryDirectory(prefix='rev-kore-players-context-') as temporary:
        root = Path(temporary)
        stubs, classes = root / 'stubs', root / 'classes'
        classes.mkdir()
        fixtures = dict(base.STUBS)
        fixtures['com/github/tvbox/osc/base/App.java'] = '''package com.github.tvbox.osc.base;
public class App extends android.content.Context {
    public static App current;
    public static App getInstance(){return current;}
}'''
        base.write_sources(stubs, fixtures)
        base.run(['javac', '-source', '8', '-target', '8', '-cp', base.JSON_JAR,
                  '-d', classes, *sorted(stubs.rglob('*.java'))])
        cp = str(classes) + ':' + str(base.JSON_JAR)
        base.run(['javac', '-source', '8', '-target', '8', '-cp', cp, '-d', classes, source])
        factory_src, factory_classes = root / 'factory-src', root / 'factory-classes'
        factory_classes.mkdir()
        base.write_sources(factory_src, {'fixture/player/Factory100.java':
                                       base.FACTORIES['fixture/player/Factory100.java']})
        base.run(['javac', '-source', '8', '-target', '8', '-cp', classes, '-d', factory_classes,
                  *sorted(factory_src.rglob('*.java'))])
        factory_jar = root / 'new-player.jar'
        base.jar(factory_classes, factory_jar)
        cp += ':' + str(factory_jar)
        support = root / 'harness'
        base.write_sources(support, {
            'com/koreplay/plugins/open/PlayersHarness.java': base.HARNESS,
            'com/koreplay/plugins/open/PlayersContextHarness.java': HARNESS,
        })
        base.run(['javac', '-source', '8', '-target', '8', '-cp', cp, '-d', classes,
                  *sorted(support.rglob('*.java'))])
        for scenario in ('boot-empty', 'boot-installed', 'ready-installed'):
            result = subprocess.run([
                'java', '-Dplayers.test.dir=' + str(root / scenario), '-cp', cp,
                'com.koreplay.plugins.open.PlayersContextHarness', scenario,
            ], text=True, capture_output=True)
            results.append({'scenario': scenario, 'exitCode': result.returncode,
                            'stdout': result.stdout.strip(), 'stderr': result.stderr.strip()})
    return {'status': 'PASS' if all(r['exitCode'] == 0 for r in results) else 'FAIL',
            'source': str(source), 'sourceSha256': hashlib.sha256(source.read_bytes()).hexdigest(),
            'scope': 'Production OpenPlayers on JVM; Android/App/loader/capability boundaries are fixtures, not device execution.',
            'scenarios': results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=base.SOURCE)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    report = check(args.source.resolve())
    output = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(output)
    print(output, end='')
    raise SystemExit(0 if report['status'] == 'PASS' else 1)


if __name__ == '__main__':
    main()
