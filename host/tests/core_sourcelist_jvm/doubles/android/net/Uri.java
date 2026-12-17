package android.net;

/**
 * Out-of-seam double for the Android platform URI helper.
 *
 * The pushed sources are checked with {@code DefaultConfig.isVideoFormat}, which asks
 * {@code Uri.parse(url).getPath()} only to reject empty paths before running a regex. Neither
 * the DEX jar nor the APK libraries ship {@code android.net.Uri}, so the replay supplies this
 * minimal shape: parse keeps the text, getPath returns the authority-free path component.
 */
public class Uri {
    private final String text;

    private Uri(String text) { this.text = text; }

    public static Uri parse(String text) { return new Uri(text); }

    public String getPath() {
        if (text == null) return null;
        int start = 0;
        int scheme = text.indexOf("://");
        if (scheme > 0) {
            start = scheme + 3;
            int slash = text.indexOf('/', start);
            if (slash < 0) return "";
            start = slash;
        }
        int end = text.length();
        int query = text.indexOf('?', start);
        if (query >= 0 && query < end) end = query;
        int fragment = text.indexOf('#', start);
        if (fragment >= 0 && fragment < end) end = fragment;
        return text.substring(start, end);
    }

    public String toString() { return text == null ? "" : text; }
}
