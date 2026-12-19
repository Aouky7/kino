// B5a harness double: deterministic AES helper with a call log.
//
// The shipped methods only need the helper to be deterministic and to record exactly
// which call was made with which arguments; cryptographic correctness is out of scope
// for the replay contract.
package com.github.tvbox.osc.util;

import java.util.ArrayList;
import java.util.List;

public final class AES {
    public static final List<String> calls = new ArrayList<String>();

    private AES() { }

    public static void reset() { calls.clear(); }

    public static boolean isJson(String text) {
        calls.add("isJson:" + text);
        return text != null && text.trim().startsWith("{");
    }

    public static byte[] toBytes(String text) {
        calls.add("toBytes:" + text);
        String hex = text == null ? "" : text;
        byte[] out = new byte[hex.length() / 2];
        for (int i = 0; i < out.length; i++) {
            int high = digit(hex.charAt(i * 2));
            int low = digit(hex.charAt(i * 2 + 1));
            out[i] = (byte) ((high << 4) | low);
        }
        return out;
    }

    private static int digit(char value) {
        if (value >= '0' && value <= '9') return value - '0';
        if (value >= 'a' && value <= 'f') return value - 'a' + 10;
        if (value >= 'A' && value <= 'F') return value - 'A' + 10;
        throw new IllegalArgumentException("not hex: " + value);
    }

    public static String rightPadding(String text, String pad, int length) {
        calls.add("rightPadding:" + text + ":" + pad + ":" + length);
        StringBuilder buffer = new StringBuilder(text == null ? "" : text);
        while (buffer.length() < length) buffer.append(pad);
        return buffer.substring(0, length);
    }

    public static String CBC(String content, String iv, String key) {
        calls.add("CBC:" + content + ":" + iv + ":" + key);
        return "cbc(" + iv + "|" + key + ")" + content;
    }

    public static String ECB(String content, String key) {
        calls.add("ECB:" + content + ":" + key);
        return "ecb(" + key + ")" + content;
    }
}
