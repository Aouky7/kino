package com.github.tvbox.osc.mobile.node;

import java.security.MessageDigest;
import java.nio.charset.Charset;

/**
 * Desk port of the shipped node api store, limited to the digest the home memory keys on.
 *
 * <p>The shipped {@code md5} delegates the hex formatting to a Kotlin array facade that is not
 * public in the stdlib jar, so the slice cannot call it across loaders.  This twin formats the
 * same MD5 digest itself and returns it in the same lower-case hex the shipped body produces;
 * both sides of the replay resolve this class.
 */
public final class NodeJsApiStore {

    public static final NodeJsApiStore INSTANCE = new NodeJsApiStore();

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

    /**
     * Desk port of the shipped predicate: a trimmed url is a node entry when its last path
     * segment is {@code index.js.md5}.  The shipped body reaches that segment through
     * {@code android.net.Uri}; the twin splits the string instead.
     */
    public boolean isNodeUrl(String url) {
        String value = url == null ? "" : url.trim();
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
}