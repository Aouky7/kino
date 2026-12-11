package com.koreplay.sourceconfig;

/**
 * One API-source entry as stored in the {@code api_line_list} preference.
 *
 * <p>Storage form is {@code name + "\t" + url}; see {@link ApiLineCodec} for the
 * exact rules observed in the shipped {@code com.github.tvbox.osc.util.HistoryHelper}.
 */
public final class ApiLine {

    private final String name;
    private final String url;

    public ApiLine(String name, String url) {
        // Both parts are trimmed and null-safe on construction, matching buildApiLine.
        String resolvedUrl = url == null ? "" : url.trim();
        String resolvedName = name == null ? "" : name.trim();
        if (resolvedName.isEmpty()) {
            // An unnamed line carries the url as its label (observed behaviour).
            resolvedName = resolvedUrl;
        }
        this.name = resolvedName;
        this.url = resolvedUrl;
    }

    public String getName() {
        return name;
    }

    public String getUrl() {
        return url;
    }

    /** The exact string written back into the {@code api_line_list} array. */
    public String toRaw() {
        return name + "\t" + url;
    }

    /** Parses a stored raw line. A line without a tab keeps its whole text as the url. */
    public static ApiLine parse(String raw) {
        return new ApiLine(ApiLineCodec.name(raw), ApiLineCodec.url(raw));
    }

    @Override
    public boolean equals(Object other) {
        if (this == other) {
            return true;
        }
        if (!(other instanceof ApiLine)) {
            return false;
        }
        ApiLine that = (ApiLine) other;
        return name.equals(that.name) && url.equals(that.url);
    }

    @Override
    public int hashCode() {
        return 31 * name.hashCode() + url.hashCode();
    }

    @Override
    public String toString() {
        return "ApiLine{name=" + name + ", url=" + url + '}';
    }
}
