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
}