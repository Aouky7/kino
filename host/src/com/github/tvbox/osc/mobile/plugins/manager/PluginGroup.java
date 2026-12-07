package com.github.tvbox.osc.mobile.plugins.manager;

import java.util.List;

public final class PluginGroup {
    private final String title;
    private final String hint;
    private final List plugins;

    public PluginGroup(String title, String hint, List plugins) {
        ((Object) title).getClass();
        ((Object) hint).getClass();
        ((Object) plugins).getClass();
        this.title = title;
        this.hint = hint;
        this.plugins = plugins;
    }

    public final String getTitle() { return title; }

    public final String getHint() { return hint; }

    public final List getPlugins() { return plugins; }
}
