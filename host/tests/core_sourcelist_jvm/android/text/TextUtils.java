package android.text;

public class TextUtils {
    public static boolean isEmpty(CharSequence text) { return text == null || text.length() == 0; }

    public static String join(CharSequence delimiter, Iterable tokens) {
        StringBuilder builder = new StringBuilder();
        boolean first = true;
        for (Object token : tokens) {
            if (!first) builder.append(delimiter);
            first = false;
            builder.append(token);
        }
        return builder.toString();
    }
}
