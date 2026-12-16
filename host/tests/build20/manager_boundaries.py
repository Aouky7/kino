"""Build.20-only fixtures; target manager/model/coroutine classes remain actual DEX."""
import importlib.util
from pathlib import Path

_path = Path(__file__).resolve().parents[1] / 'manager-fixtures/boundaries.py'
_spec = importlib.util.spec_from_file_location('manager20_legacy_boundaries', _path)
_legacy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_legacy)
STUBS = dict(_legacy.STUBS)
STUBS['com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.java'] = STUBS[
    'com/github/tvbox/osc/mobile/plugins/PluginPackageInstaller.java'].replace(
        'public String getId(){return null;}public String getTitle(){return null;}',
        'public String getId(){return null;}public String getTitle(){return null;}public String getVersion(){return null;}')
STUBS['com/github/tvbox/osc/mobile/plugins/market/MarketRepositoryKt.java'] = '''package com.github.tvbox.osc.mobile.plugins.market;
import android.content.Context;import test.manager.Trace;
public final class MarketRepositoryKt {
 public static MarketHostIdentity readMarketHostIdentity(Context c){return (MarketHostIdentity)Trace.request("host",c,null);}
 public static String marketNetworkFailure(Throwable error){Trace.titleCalls.add("market-network:"+error.getClass().getSimpleName());return "fixture-market-network";}
}'''
