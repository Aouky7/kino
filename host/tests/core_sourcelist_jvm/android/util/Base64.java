package android.util;

/**
 * JVM boundary double for {@code android.util.Base64}, backed by {@code java.util.Base64}.
 *
 * <p>The seam decodes the {@code push://b64:} payload with flag {@code 2} (NO_WRAP) after
 * mapping the URL-safe alphabet to the standard one, and encodes the list filter as UTF-8
 * bytes with the same flags. A pass-through stub made {@code decodePushUrl} return the
 * encoded text, so the double reproduces the platform's alphabet, padding and wrap rules
 * instead of echoing its input.
 */
public class Base64 {
    public static final int DEFAULT = 0;
    public static final int NO_PADDING = 1;
    public static final int NO_WRAP = 2;
    public static final int CRLF = 4;
    public static final int URL_SAFE = 8;
    public static final int NO_CLOSE = 16;

    private static final int LINE_LENGTH = 76;

    public static byte[] decode(String text, int flags) {
        if (text == null) return new byte[0];
        StringBuilder buffer = new StringBuilder(text.length());
        for (int index = 0; index < text.length(); index++) {
            char character = text.charAt(index);
            if (Character.isWhitespace(character)) continue;
            if ((flags & URL_SAFE) != 0 && character == '-') character = '+';
            else if ((flags & URL_SAFE) != 0 && character == '_') character = '/';
            buffer.append(character);
        }
        String value = buffer.toString();
        if ((flags & NO_PADDING) != 0) {
            int remainder = value.length() % 4;
            if (remainder == 1) throw new IllegalArgumentException("bad base-64");
            while (value.length() % 4 != 0) value = value + "=";
        }
        return java.util.Base64.getDecoder().decode(value);
    }

    public static String encodeToString(byte[] data, int flags) {
        if (data == null) return "";
        String encoded = java.util.Base64.getEncoder().encodeToString(data);
        if ((flags & URL_SAFE) != 0) encoded = encoded.replace('+', '-').replace('/', '_');
        if ((flags & NO_PADDING) != 0) {
            int end = encoded.length();
            while (end > 0 && encoded.charAt(end - 1) == '=') end--;
            encoded = encoded.substring(0, end);
        }
        if ((flags & NO_WRAP) != 0) return encoded;
        String separator = (flags & CRLF) != 0 ? "\r\n" : "\n";
        StringBuilder buffer = new StringBuilder(encoded.length() + encoded.length() / LINE_LENGTH);
        for (int start = 0; start < encoded.length(); start += LINE_LENGTH) {
            buffer.append(encoded, start, Math.min(encoded.length(), start + LINE_LENGTH));
            buffer.append(separator);
        }
        return buffer.toString();
    }
}
