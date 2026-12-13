package android.util;

public class Base64 {
    public static final int DEFAULT = 0;
    public static byte[] decode(String text, int flags) {
        return text == null ? new byte[0] : text.getBytes();
    }
    public static String encodeToString(byte[] data, int flags) {
        return data == null ? "" : new String(data);
    }
}
