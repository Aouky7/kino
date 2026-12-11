package com.koreplay.sourceconfig;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;

/**
 * Source-config list codec and CRUD for the {@code api_line_list} preference.
 *
 * <p>{@link #build}, {@link #name}, {@link #url} and {@link #merge} reproduce the shipped
 * {@code com.github.tvbox.osc.util.HistoryHelper} bytecode exactly. {@link #read},
 * {@link #upsert}, {@link #delete} and {@link #move} are the list transformations the
 * {@code ApiConfigViewModel} entry points performed inline; they are reconstructed from
 * those call sites and carry no Android, preference or network dependency.
 */
public final class ApiLineCodec {

    private ApiLineCodec() {
    }

    /** {@code buildApiLine}: trim both parts, fall back to the url when the name is empty. */
    public static String build(String name, String url) {
        String resolvedName = name == null ? "" : name.trim();
        String resolvedUrl = url == null ? "" : url.trim();
        if (resolvedName.isEmpty()) {
            resolvedName = resolvedUrl;
        }
        return resolvedName + "\t" + resolvedUrl;
    }

    /** {@code getApiLineName}: text before the first tab, trimmed. */
    public static String name(String raw) {
        if (raw == null) {
            return "";
        }
        int tab = raw.indexOf('\t');
        if (tab >= 0) {
            raw = raw.substring(0, tab);
        }
        return raw.trim();
    }

    /** {@code getApiLineUrl}: text after the first tab, or the whole line, trimmed. */
    public static String url(String raw) {
        if (raw == null) {
            return "";
        }
        int tab = raw.indexOf('\t');
        if (tab >= 0) {
            raw = raw.substring(tab + 1);
        }
        return raw.trim();
    }

    /**
     * Normalises a stored list: blank lines are dropped and order is preserved.
     *
     * <p>Differs from the shipped loop only for a null element, which that loop would crash
     * on; a null entry is skipped here instead.
     */
    public static List<String> read(List<String> stored) {
        List<String> lines = new ArrayList<String>();
        if (stored == null) {
            return lines;
        }
        for (String raw : stored) {
            if (raw == null || raw.trim().isEmpty()) {
                continue;
            }
            lines.add(raw);
        }
        return lines;
    }

    /**
     * Inserts or replaces by url: an existing line keeps its position, otherwise the line is
     * appended. Blank urls are rejected so a nameless line cannot overwrite the list.
     */
    public static List<String> upsert(List<String> stored, String name, String url) {
        List<String> lines = read(stored);
        String target = url == null ? "" : url.trim();
        if (target.isEmpty()) {
            return lines;
        }
        String entry = build(name, target);
        for (int i = 0; i < lines.size(); i++) {
            if (target.equals(url(lines.get(i)))) {
                lines.set(i, entry);
                return lines;
            }
        }
        lines.add(entry);
        return lines;
    }

    /** Removes every line whose url matches, matching the delete-by-url entry point. */
    public static List<String> delete(List<String> stored, String url) {
        List<String> lines = read(stored);
        String target = url == null ? "" : url.trim();
        if (target.isEmpty()) {
            return lines;
        }
        List<String> kept = new ArrayList<String>();
        for (String raw : lines) {
            if (!target.equals(url(raw))) {
                kept.add(raw);
            }
        }
        return kept;
    }

    /**
     * Reorders a line. Out-of-range indices and a no-op move leave the list unchanged, as the
     * shipped bounds checks do.
     */
    public static List<String> move(List<String> stored, int from, int to) {
        List<String> lines = read(stored);
        if (from < 0 || from >= lines.size() || to < 0 || to >= lines.size() || from == to) {
            return lines;
        }
        lines.add(to, lines.remove(from));
        return lines;
    }

    /** {@code mergeApiLines}: first line wins per url, empty urls are skipped. */
    public static List<String> merge(List<String> first, List<String> second) {
        LinkedHashMap<String, String> byUrl = new LinkedHashMap<String, String>();
        List<List<String>> groups = new ArrayList<List<String>>();
        groups.add(first);
        groups.add(second);
        for (List<String> group : groups) {
            if (group == null) {
                continue;
            }
            for (String raw : group) {
                String resolved = url(raw);
                if (resolved.isEmpty() || byUrl.containsKey(resolved)) {
                    continue;
                }
                byUrl.put(resolved, raw);
            }
        }
        return new ArrayList<String>(byUrl.values());
    }

    /** Parses stored lines into models, dropping blank entries. */
    public static List<ApiLine> parseAll(List<String> stored) {
        List<ApiLine> parsed = new ArrayList<ApiLine>();
        for (String raw : read(stored)) {
            parsed.add(ApiLine.parse(raw));
        }
        return parsed;
    }

    /** Serialises models back to the stored form. */
    public static List<String> toRaw(List<ApiLine> lines) {
        List<String> raw = new ArrayList<String>();
        if (lines == null) {
            return raw;
        }
        for (ApiLine line : lines) {
            raw.add(line.toRaw());
        }
        return raw;
    }
}
