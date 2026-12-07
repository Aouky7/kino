package com.github.tvbox.osc.mobile.plugins.manager;

import androidx.compose.ui.graphics.vector.ImageVector;

public final class PluginSpec {
    private final String id;
    private final String description;
    private final ImageVector icon;

    public PluginSpec(String id, String description, ImageVector icon) {
        ((Object) id).getClass();
        ((Object) description).getClass();
        ((Object) icon).getClass();
        this.id = id;
        this.description = description;
        this.icon = icon;
    }

    public final String getId() { return id; }

    public final String getDescription() { return description; }

    public final ImageVector getIcon() { return icon; }
}
