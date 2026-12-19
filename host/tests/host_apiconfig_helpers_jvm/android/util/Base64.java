// B5a harness double: android.util.Base64 over the JDK decoder, with a call log.
package android.util;

import java.io.ByteArrayOutputStream;
import java.util.ArrayList;
import java.util.List;

public final class Base64 {
    public static final int DEFAULT = 0;
    public static final List<String> calls = new ArrayList<String>();

    private Base64() { }

    public static void reset() { calls.clear(); }

    public static byte[] decode(String text, int flags) {
        calls.add("decode:" + text);
        return java.util.Base64.getMimeDecoder().decode(text);
    }

    public static String encodeToString(byte[] data, int flags) {
        String value = java.util.Base64.getMimeEncoder().encodeToString(data);
        calls.add("encode:" + value);
        return value;
    }

    static byte[] concat(byte[][] parts) {
        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        for (byte[] part : parts) buffer.write(part, 0, part.length);
        return buffer.toByteArray();
    }
}
