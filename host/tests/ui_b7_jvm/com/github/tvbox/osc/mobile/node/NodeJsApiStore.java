package com.github.tvbox.osc.mobile.node;

import java.nio.charset.Charset;
import java.security.MessageDigest;

import com.orhanobut.hawk.Hawk;
import core.ui.fixture.SchedulerBridge;

/**
 * Desk port of the shipped node api store for the source-configuration replay.
 *
 * <p>Four shipped members matter here: the digest the home keys use, the node-url predicate, the
 * cache-duration pair the save path copies and the active-url reset the remove path performs.  The
 * shipped bodies reach {@code android.net.Uri} and two package-private Kotlin facades, so this twin
 * reimplements them; both sides of a replay resolve this class.  Every call that changes state is
 * recorded in the shared event log.
 */
public final class NodeJsApiStore {

    public static final NodeJsApiStore INSTANCE = new NodeJsApiStore();

    private static final String CACHE_PREFIX = "node_cache_minutes:";

    private NodeJsApiStore() {
    }

    public String md5(String value) {
        if (value == null) {
            throw new NullPointerException("value");
        }
        try {
            byte[] digest = MessageDigest.getInstance("MD5")
                    .digest(value.getBytes(Charset.forName("UTF-8")));
            StringBuilder text = new StringBuilder();
            for (byte item : digest) {
                text.append(Character.forDigit((item >> 4) & 0xf, 16));
                text.append(Character.forDigit(item & 0xf, 16));
            }
            return text.toString();
        } catch (Exception error) {
            throw new IllegalStateException(error);
        }
    }

    /** A trimmed url is a node entry when its last path segment is {@code index.js.md5}. */
    public boolean isNodeUrl(String url) {
        String value = url == null ? "" : url.trim();
        SchedulerBridge.event("node.isNodeUrl:" + value);
        if (value.isEmpty()) {
            return false;
        }
        String name;
        if (value.startsWith("/")) {
            name = value.substring(value.lastIndexOf('/') + 1);
        } else {
            int scheme = value.indexOf("://");
            if (scheme >= 0 && value.substring(0, scheme).equalsIgnoreCase("assets")) {
                name = null;
            } else {
                String path = value;
                int cut = path.indexOf('?');
                if (cut < 0) {
                    cut = path.indexOf('#');
                }
                if (cut >= 0) {
                    path = path.substring(0, cut);
                }
                name = path.substring(path.lastIndexOf('/') + 1);
            }
        }
        return "index.js.md5".equalsIgnoreCase(name);
    }

    public int cacheDurationMinutes(String url) {
        int stored = Hawk.get(cachePolicyKey(url), Integer.valueOf(0)).intValue();
        int value = Math.max(stored, 0);
        SchedulerBridge.event("node.cacheDuration:" + url + ":" + value);
        return value;
    }

    public void setCacheDurationMinutes(String url, int minutes) {
        SchedulerBridge.event("node.setCacheDuration:" + url + ":" + minutes);
        if (minutes <= 0) {
            Hawk.delete(cachePolicyKey(url));
        } else {
            Hawk.put(cachePolicyKey(url), Integer.valueOf(minutes));
        }
    }

    public void clearActive() {
        SchedulerBridge.event("node.clearActive");
    }

    public void setActive(String apiUrl) {
        SchedulerBridge.event("node.setActive:" + apiUrl);
    }

    /** Scripted preferred source the activation adopts; null means the shipped no-op path. */
    public static com.github.tvbox.osc.bean.SourceBean preferred;

    public com.github.tvbox.osc.bean.SourceBean preferredSource() {
        SchedulerBridge.event("node.preferredSource:"
                + (preferred == null ? "null" : preferred.getKey()));
        return preferred;
    }

    private String cachePolicyKey(String url) {
        if (url == null) {
            throw new NullPointerException("url");
        }
        return CACHE_PREFIX + md5(url.trim());
    }
}