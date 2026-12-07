package com.github.tvbox.osc.mobile.extension;

import android.util.Log;
import com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap;
import com.github.tvbox.osc.mobile.security.ReleaseIntegrity;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import kotlin.Lazy;
import kotlin.LazyKt__LazyJVMKt;
import kotlin.collections.CollectionsKt___CollectionsKt;

/** Runtime extension entry recovered from the pinned Hotfix2 primary DEX. */
public final class MobileExtensions {
    public static final int $stable = 0;
    private static final String ENTRY_CLASS = ".PluginEntry";
    private static final String ENTRY_PACKAGE = "com.github.tvbox.osc.mobile.ext.";
    public static final MobileExtensions INSTANCE = new MobileExtensions();
    private static final LinkedHashMap<String, String> failureMap = new LinkedHashMap<>();
    private static final Lazy registry$delegate = LazyKt__LazyJVMKt.lazy(
            new $$ExternalSynthetic$kp$10568abc73946900b2c07a1336c60c6f());

    private MobileExtensions() {}

    public static ExtensionRegistry $r8$lambda$Cw6UefZILJ_yz5tZn2cJneXw36M() {
        return INSTANCE.load();
    }

    private final List<String> installedIds() {
        Set<String> ids = CapabilityBootstrap.extensionIds();
        ids.getClass();
        return CollectionsKt___CollectionsKt.sorted(ids);
    }

    private final synchronized ExtensionRegistry load() {
        ExtensionRegistry registry = new ExtensionRegistry();
        for (String id : installedIds()) {
            ExtensionRegistry staged = new ExtensionRegistry();
            try {
                ReleaseIntegrity.requireCapability(id);
                String entry = ENTRY_PACKAGE + id + ENTRY_CLASS;
                Object instance = Class.forName(entry, true, MobileExtensions.class.getClassLoader())
                        .getDeclaredConstructor((Class<?>[]) null).newInstance((Object[]) null);
                instance.getClass();
                ((MobileExtension) instance).register(staged);
                registry.addAll$app_mobile(staged);
            } catch (Throwable failure) {
                if (failure instanceof VirtualMachineError && !(failure instanceof InternalError)) {
                    throw (VirtualMachineError) failure;
                }
                Log.e("MobileExtensions", "Extension " + id + " failed to load", failure);
                ((Map<String, String>) failureMap).put(id, "扩展加载失败，请更新此插件或本体");
            }
        }
        return registry;
    }

    public final synchronized Map<String, String> getFailures() {
        return new LinkedHashMap<>(failureMap);
    }

    public final ExtensionRegistry getRegistry() {
        return (ExtensionRegistry) registry$delegate.getValue();
    }
}
