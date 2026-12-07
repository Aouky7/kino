package com.github.tvbox.osc.mobile.plugins;

import com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap;
import com.github.tvbox.osc.mobile.security.ReleaseIntegrity;

/** Runtime UI entry recovered from the pinned Hotfix2 primary DEX. */
public final class MobileUiPlugins {
    public static final int $stable;
    public static final MobileUiPlugins INSTANCE = new MobileUiPlugins();
    private static volatile MobileUiPlugin loaded;

    static {
        $stable = 0;
    }

    private MobileUiPlugins() {}

    public final synchronized MobileUiPlugin load() {
        MobileUiPlugin cached = loaded;
        if (cached != null) {
            ReleaseIntegrity.requireCapability("ui");
            return cached;
        }
        if (!CapabilityBootstrap.hasCapability("ui")) {
            return null;
        }
        String entry = ReleaseIntegrity.INSTANCE.uiEntry();
        Object instance = Class.forName(entry, true, MobileUiPlugins.class.getClassLoader())
                .getDeclaredConstructor((Class<?>[]) null).newInstance((Object[]) null);
        instance.getClass();
        MobileUiPlugin plugin = (MobileUiPlugin) instance;
        loaded = plugin;
        return plugin;
    }
}
