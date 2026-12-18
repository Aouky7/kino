// B5a harness double: real MD5 digest (lowercase hex) with a call log.
package com.github.tvbox.osc.util;

import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.List;

public final class MD5 {
    public static final List<String> calls = new ArrayList<String>();

    private MD5() { }

    public static void reset() {
        calls.clear();
    }

    public static String string2MD5(String source) {
        calls.add("md5:" + source);
        if (source == null) return null;
        try {
            MessageDigest digest = MessageDigest.getInstance("MD5");
            byte[] bytes = digest.digest(source.getBytes("UTF-8"));
            StringBuilder builder = new StringBuilder();
            for (byte value : bytes) {
                builder.append(Character.forDigit((value >> 4) & 0xf, 16));
                builder.append(Character.forDigit(value & 0xf, 16));
            }
            return builder.toString();
        } catch (Exception failure) {
            return null;
        }
    }
}
