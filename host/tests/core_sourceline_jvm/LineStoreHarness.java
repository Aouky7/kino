import com.github.tvbox.osc.mobile.data.ApiLineStore;
import com.koreplay.sourceconfig.ApiLine;
import com.koreplay.sourceconfig.ApiLineCodec;
import com.orhanobut.hawk.Hawk;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import kotlin.jvm.functions.Function1;

/**
 * Behavioural replay for the source-config seam extracted from the shipped UI DEX.
 *
 * <p>Drives {@link ApiLineStore} through the real preference calls against an in-memory Hawk
 * double, plus the pure codec. No Android, network, or device access. Exits non-zero on the
 * first failed expectation so a mutant build is detected.
 */
public final class LineStoreHarness {

    private static final String KEY = "api_line_list";
    private static int checks;

    public static void main(String[] args) {
        readDefaults();
        readNormalisation();
        writeUpsert();
        writeDelete();
        writeMove();
        writeRequiresInPlaceMutation();
        codecContract();
        legacyLines();
        System.out.println("PASS checks=" + checks);
    }

    private static void readDefaults() {
        Hawk.reset();
        eq(liste(), ApiLineStore.readLines(), "readLines on empty preference");
        eq(KEY, Hawk.lastGetKey(), "readLines uses the api_line_list key");
    }

    private static void readNormalisation() {
        seed("a\t1", "  ", "b\t2", "", null, "c\t3");
        eq(liste("a\t1", "b\t2", "c\t3"), ApiLineStore.readLines(), "readLines drops blanks and keeps order");
    }

    private static void writeUpsert() {
        seed("a\t1");
        ApiLineStore.apply(new Function1() {
            public Object invoke(Object lines) {
                List target = (List) lines;
                target.clear();
                target.add(ApiLineCodec.build("n", "2"));
                return null;
            }
        });
        eq(liste("n\t2"), stored(), "apply persists a replaced list");
        eq(KEY, Hawk.lastPutKey(), "apply writes the api_line_list key");
    }

    private static void writeDelete() {
        seed("a\t1", "b\t2");
        ApiLineStore.apply(remove("1"));
        eq(liste("b\t2"), stored(), "apply persists a delete");
    }

    private static void writeMove() {
        seed("a\t1", "b\t2", "c\t3");
        ApiLineStore.apply(new Function1() {
            public Object invoke(Object lines) {
                List target = (List) lines;
                List moved = ApiLineCodec.move(target, 2, 0);
                target.clear();
                target.addAll(moved);
                return null;
            }
        });
        eq(liste("c\t3", "a\t1", "b\t2"), stored(), "apply persists a reorder");
    }

    private static void writeRequiresInPlaceMutation() {
        seed("a\t1");
        // The shipped bytecode ignores the lambda result and copies the list it passed in.
        ApiLineStore.apply(new Function1() {
            public Object invoke(Object lines) {
                return new ArrayList<String>(Arrays.asList("ignored\t9"));
            }
        });
        eq(liste("a\t1"), stored(), "apply ignores a returned-but-unmutated list");
    }

    private static void codecContract() {
        eq("富源\thttps://a.invalid/api", ApiLineCodec.build("富源", "https://a.invalid/api"), "build");
        eq("u\tu", ApiLineCodec.build("", "u"), "build falls back to url when name blank");
        eq("\t", ApiLineCodec.build(null, null), "build both null");
        eq("n", ApiLineCodec.name("  n  \t  u  "), "name trims");
        eq("u", ApiLineCodec.url("  n  \t  u  "), "url trims");
        eq("b\tc", ApiLineCodec.url("a\tb\tc"), "url keeps later tabs");
        eq("", ApiLineCodec.name(null), "name of null");
        eq("first\t1", ApiLineCodec.merge(liste("first\t1"), liste("second\t1")).get(0), "merge first wins per url");
        eq(2, ApiLineCodec.merge(liste("a\t1"), liste("a\t9")).size(), "merge keys on url, not name");
        eq(1, ApiLineCodec.merge(liste("a\t1"), liste("\t", "")).size(), "merge skips empty url");
    }

    private static void legacyLines() {
        // A line stored before names existed: url only, no tab, and it survives a read.
        seed("https://old.invalid/api");
        eq(liste("https://old.invalid/api"), ApiLineStore.readLines(), "legacy url-only line survives read");
        ApiLine legacy = ApiLine.parse("https://old.invalid/api");
        eq("https://old.invalid/api", legacy.getName(), "legacy name falls back to url");
        eq("https://old.invalid/api", legacy.getUrl(), "legacy url kept");
        eq("https://old.invalid/api\thttps://old.invalid/api", legacy.toRaw(), "legacy round-trip normalises");
        // Mixed legacy and current lines keep their stored order.
        seed("https://old.invalid/api", "新\thttps://new.invalid/api");
        eq(2, ApiLineStore.readLines().size(), "legacy and current lines coexist");
    }

    private static Function1 remove(final String url) {
        return new Function1() {
            public Object invoke(Object lines) {
                List target = (List) lines;
                List kept = ApiLineCodec.delete(target, url);
                target.clear();
                target.addAll(kept);
                return null;
            }
        };
    }

    private static void seed(String... lines) {
        Hawk.reset();
        Hawk.put(KEY, new ArrayList<String>(Arrays.asList(lines)));
        Hawk.clearProbes();
    }

    private static List<String> stored() {
        Object value = Hawk.raw(KEY);
        return value == null ? new ArrayList<String>() : new ArrayList<String>((java.util.Collection<String>) value);
    }

    private static List<String> liste(String... values) {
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
