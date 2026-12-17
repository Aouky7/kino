package com.koreplay.sourceconfig;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * Assert-based self-check for the recovered source-config codec.
 *
 * <p>Runs on a plain JVM with {@code -ea}; no Android, preference or network dependency.
 * Exits non-zero on the first failed expectation.
 */
public final class ApiLineCodecSelfCheck {

    private static int checks;

    public static void main(String[] args) {
        buildContract();
        nameUrlContract();
        readContract();
        upsertContract();
        deleteContract();
        moveContract();
        mergeContract();
        legacyAndRoundTrip();
        System.out.println("PASS checks=" + checks);
    }

    private static void buildContract() {
        eq("富源\thttps://a.invalid/api", ApiLineCodec.build("富源", "https://a.invalid/api"), "build");
        eq("https://a.invalid/api\thttps://a.invalid/api",
                ApiLineCodec.build("", "https://a.invalid/api"), "build empty name falls back to url");
        eq("y\ty", ApiLineCodec.build(null, "y"), "build null name falls back to url");
        eq("\t", ApiLineCodec.build(null, null), "build both null yields tab only");
        eq("n\thttps://a.invalid/api", ApiLineCodec.build("  n  ", " https://a.invalid/api "), "build trims both");
    }

    private static void nameUrlContract() {
        eq("n", ApiLineCodec.name("n\thttps://a.invalid/api"), "name splits on tab");
        eq("https://a.invalid/api", ApiLineCodec.url("n\thttps://a.invalid/api"), "url splits on tab");
        eq("", ApiLineCodec.name(null), "name of null");
        eq("", ApiLineCodec.url(null), "url of null");
        eq("only", ApiLineCodec.name("only"), "line without tab is the name");
        eq("only", ApiLineCodec.url("only"), "line without tab is also the url");
        eq("n", ApiLineCodec.name("  n  \t  u  "), "name trimmed");
        eq("u", ApiLineCodec.url("  n  \t  u  "), "url trimmed");
        // Only the first tab separates: the remainder stays in the url.
        eq("b\tc", ApiLineCodec.url("a\tb\tc"), "url keeps later tabs");
    }

    private static void readContract() {
        eq(liste(), ApiLineCodec.read(null), "read null list");
        eq(liste("a\t1", "b\t2"), ApiLineCodec.read(liste("a\t1", "  ", "b\t2", "", null)), "read drops blanks");
        eq(liste("b\t2", "a\t1"), ApiLineCodec.read(liste("b\t2", "a\t1")), "read keeps order");
    }

    private static void upsertContract() {
        eq(liste("a\t1", "b\t2"), ApiLineCodec.upsert(liste("a\t1"), "b", "2"), "upsert appends");
        eq(liste("new\t1", "b\t2"),
                ApiLineCodec.upsert(liste("old\t1", "b\t2"), "new", "1"), "upsert replaces in place by url");
        eq(liste("a\t1"), ApiLineCodec.upsert(liste("a\t1"), "ignored", "  "), "upsert ignores blank url");
        eq(liste("1\t1"), ApiLineCodec.upsert(liste(), null, "1"), "upsert nameless uses url as name");
        eq(liste("a\t1", "n\t2"),
                ApiLineCodec.upsert(liste("a\t1"), "n", "2"), "upsert appends new url after existing");
    }

    private static void deleteContract() {
        eq(liste("b\t2"), ApiLineCodec.delete(liste("a\t1", "b\t2"), "1"), "delete removes match");
        eq(liste("a\t1"), ApiLineCodec.delete(liste("a\t1"), "missing"), "delete keeps when absent");
        eq(liste("a\t1", "a\t1"), ApiLineCodec.delete(liste("a\t1", "a\t1"), "  "), "delete blank url is no-op");
        eq(liste(), ApiLineCodec.delete(liste("a\t1", "a\t1"), "1"), "delete removes every duplicate");
    }

    private static void moveContract() {
        eq(liste("b\t2", "a\t1", "c\t3"), ApiLineCodec.move(liste("a\t1", "b\t2", "c\t3"), 0, 1), "move forward");
        eq(liste("c\t3", "a\t1", "b\t2"), ApiLineCodec.move(liste("a\t1", "b\t2", "c\t3"), 2, 0), "move backward");
        eq(liste("a\t1", "b\t2"), ApiLineCodec.move(liste("a\t1", "b\t2"), 1, 1), "move same index");
        eq(liste("a\t1"), ApiLineCodec.move(liste("a\t1"), 0, 5), "move out of range");
        eq(liste("a\t1"), ApiLineCodec.move(liste("a\t1"), -1, 0), "move negative");
    }

    private static void mergeContract() {
        eq(liste("a\t1", "b\t2"), ApiLineCodec.merge(liste("a\t1"), liste("b\t2")), "merge appends distinct");
        eq(liste("first\t1"), ApiLineCodec.merge(liste("first\t1"), liste("second\t1")), "merge first wins per url");
        eq(liste("a\t1", "a\t9"), ApiLineCodec.merge(liste("a\t1"), liste("a\t9")), "merge keys on url, not name");
        eq(liste("a\t1"), ApiLineCodec.merge(liste("a\t1"), liste("\t", "")), "merge skips empty url");
        eq(liste("a\t1"), ApiLineCodec.merge(liste("a\t1"), null), "merge null group");
    }

    private static void legacyAndRoundTrip() {
        // Legacy line written before names existed: url only, no tab.
        List<String> legacy = liste("https://old.invalid/api", "旧名\thttps://named.invalid/api");
        List<ApiLine> parsed = ApiLineCodec.parseAll(legacy);
        eq("https://old.invalid/api", parsed.get(0).getName(), "legacy name falls back to url");
        eq("https://old.invalid/api", parsed.get(0).getUrl(), "legacy url kept");
        eq("旧名", parsed.get(1).getName(), "named legacy line");
        eq(liste("https://old.invalid/api\thttps://old.invalid/api", "旧名\thttps://named.invalid/api"),
                ApiLineCodec.toRaw(parsed), "legacy round-trip normalises unnamed line");
        // A second round-trip is stable.
        eq(ApiLineCodec.toRaw(parsed), ApiLineCodec.toRaw(ApiLineCodec.parseAll(ApiLineCodec.toRaw(parsed))),
                "round-trip is stable");
    }

    private static List<String> liste(String... values) {
        List<String> list = new ArrayList<String>();
        if (values.length == 0) {
            return list;
        }
        return new ArrayList<String>(Arrays.asList(values));
    }

    private static void eq(Object expected, Object actual, String label) {
        checks++;
        if (expected == null ? actual != null : !expected.equals(actual)) {
            throw new AssertionError(label + ": expected " + render(expected) + " but was " + render(actual));
        }
    }

    private static String render(Object value) {
        if (value instanceof List) {
            StringBuilder text = new StringBuilder("[");
            List<?> list = (List<?>) value;
            for (int i = 0; i < list.size(); i++) {
                if (i > 0) {
                    text.append(", ");
                }
                text.append(escape(list.get(i)));
            }
            return text.append(']').toString();
        }
        return escape(value);
    }

    private static String escape(Object value) {
        return value == null ? "null" : '"' + String.valueOf(value).replace("\t", "\\t") + '"';
    }
}
