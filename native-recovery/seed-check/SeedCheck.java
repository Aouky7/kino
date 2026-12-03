import android.content.Context;
import android.content.res.AssetManager;
import com.github.tvbox.osc.mobile.security.NativeIdentity;
import java.io.*;
import java.lang.reflect.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;

/** Reflects and executes the production class; no translated seeding logic. */
public class SeedCheck {
    static Method seed, broken;
    static Path root, plugins, marker, fixture;
    static AssetManager assets;
    static int assertions, cases;
    static final String UI = "ui-arm64-v8a.koreplugin";
    static final String BAD = "8ae72952818b5aedeab081b8dc5efab82f8bbcb2ac3b094741d8d9f25df5b124";
    static void check(boolean result, String label) {
        assertions++;
        if (!result) throw new AssertionError(label);
    }
    static String hash(byte[] bytes) throws Exception {
        byte[] digest = MessageDigest.getInstance("SHA-256").digest(bytes);
        StringBuilder text = new StringBuilder();
        for (byte b : digest) text.append(String.format("%02x", b & 255));
        return text.toString();
    }
    static String hash(Path path) throws Exception { return hash(Files.readAllBytes(path)); }
    static void write(Path path, String text) throws Exception {
        Files.createDirectories(path.getParent()); Files.write(path, text.getBytes(StandardCharsets.UTF_8));
    }
    static boolean isBroken(Path path) throws Exception { return (Boolean) broken.invoke(null, path.toFile()); }
    static void invoke() throws Exception {
        try { seed.invoke(null, new Context(root.toFile(), assets)); }
        catch (InvocationTargetException e) {
            Throwable t = e.getCause();
            if (t instanceof Exception) throw (Exception) t;
            throw (Error) t;
        }
    }
    static void failure(String label) throws Exception {
        try { invoke(); throw new AssertionError(label + ": expected IOException"); }
        catch (IOException expected) { check(true, label); }
        check(!Files.isRegularFile(marker), label + ": marker created");
        noPart();
    }
    static void noPart() throws Exception {
        if (!Files.isDirectory(plugins)) return;
        try (java.util.stream.Stream<Path> files = Files.list(plugins)) {
            check(!files.anyMatch(p -> p.toString().endsWith(".part")), "Leaked .part file");
        }
    }
    static void expectedFiles(String except) throws Exception {
        for (String name : assets.names) {
            if (name.equals(except)) continue;
            check(Files.isRegularFile(plugins.resolve(name)), "Missing " + name);
            check(hash(plugins.resolve(name)).equals(hash(assets.asset(name))), "Bundled bytes differ: " + name);
        }
    }
    static void clean() throws Exception {
        if (!Files.exists(root)) return;
        try (java.util.stream.Stream<Path> paths = Files.walk(root)) {
            for (Path p : (Iterable<Path>) paths.sorted(Comparator.reverseOrder())::iterator) Files.delete(p);
        }
    }
    static void start(String name, String mode) throws Exception {
        clean(); Files.createDirectories(root); assets.mode = mode; assets.listCalls = 0; assets.openCalls = 0;
        System.out.println("RUN " + name);
    }
    static void pass(String name) { cases++; System.out.println("PASS " + name); }
    public static void main(String[] args) throws Exception {
        root = Paths.get(args[0]); plugins = root.resolve("plugins"); marker = plugins.resolve(".own-baseline-v2");
        fixture = Paths.get(args[2]);
        seed = NativeIdentity.class.getDeclaredMethod("seedBundled", Context.class); seed.setAccessible(true);
        broken = NativeIdentity.class.getDeclaredMethod("brokenTrial", File.class); broken.setAccessible(true);
        System.out.println("CLASS_LOCATION " + NativeIdentity.class.getProtectionDomain().getCodeSource().getLocation());
        try (AssetManager a = new AssetManager(args[1])) {
            assets = a; check(a.names.length == 9, "Real APK must supply nine plugin entries");
            check(hash(fixture).equals(BAD), "Wrong historical UI fixture");

            start("first-nine-copy", "normal"); invoke();
            expectedFiles(""); check(Files.isRegularFile(marker), "Missing v2 marker");
            check(Files.size(marker) == 0, "Unexpected marker size");
            check(a.openCalls == 9, "Not exactly nine asset copies"); noPart(); pass("first-nine-copy");

            String uiHash = hash(plugins.resolve(UI));
            write(plugins.resolve(UI), "user-updated-ui-after-baseline");
            write(root.resolve("preferences/config.json"), "keep-after-marker");
            a.mode = "no-access"; a.listCalls = 0; a.openCalls = 0; invoke();
            check(new String(Files.readAllBytes(plugins.resolve(UI)), StandardCharsets.UTF_8).equals("user-updated-ui-after-baseline"), "Repeat overwrote UI");
            check(new String(Files.readAllBytes(root.resolve("preferences/config.json")), StandardCharsets.UTF_8).equals("keep-after-marker"), "Repeat altered config");
            check(a.listCalls == 0 && a.openCalls == 0, "Marker failed early return"); noPart(); pass("marker-repeat-preserves-update");

            start("unknown-ui-and-config-preserved", "normal");
            write(plugins.resolve(UI), "unknown-user-ui-v99");
            write(root.resolve("preferences/config.json"), "keep-config");
            write(plugins.resolve("custom-source.json"), "keep-plugin-config");
            write(plugins.resolve(".own-baseline"), "old-marker");
            check(!isBroken(plugins.resolve(UI)), "Unknown user UI treated as broken"); invoke();
            expectedFiles(UI); check(a.openCalls == 8, "Unknown UI was recopied");
            check(new String(Files.readAllBytes(plugins.resolve(UI)), StandardCharsets.UTF_8).equals("unknown-user-ui-v99"), "Unknown UI replaced");
            check(new String(Files.readAllBytes(root.resolve("preferences/config.json")), StandardCharsets.UTF_8).equals("keep-config"), "Config replaced");
            check(new String(Files.readAllBytes(plugins.resolve("custom-source.json")), StandardCharsets.UTF_8).equals("keep-plugin-config"), "Plugin config replaced");
            check(Files.exists(plugins.resolve(".own-baseline")), "Old marker changed");
            check(Files.isRegularFile(marker), "Unknown UI blocked marker"); noPart(); pass("unknown-ui-and-config-preserved");

            start("historical-bad-ui-migration", "normal"); Files.createDirectories(plugins);
            Files.copy(fixture, plugins.resolve(UI)); write(plugins.resolve(".own-baseline"), "old-marker");
            check(isBroken(plugins.resolve(UI)), "Actual old UI not recognized");
            check(!isBroken(plugins.resolve("missing.koreplugin")), "Missing file recognized as broken");
            Path renamed = plugins.resolve("media3-arm64-v8a.koreplugin"); Files.copy(fixture, renamed);
            check(!isBroken(renamed), "Non-UI filename recognized as broken"); Files.delete(renamed);
            invoke(); expectedFiles("");
            check(!hash(plugins.resolve(UI)).equals(BAD), "Bad UI unchanged");
            check(hash(plugins.resolve(UI)).equals(uiHash), "Migration did not use real bundled UI");
            check(!isBroken(plugins.resolve(UI)), "Bundled UI still recognized as broken");
            check(Files.isRegularFile(marker), "Migration missing marker"); noPart(); pass("historical-bad-ui-migration");

            start("eight-assets-fail-without-marker", "eight"); failure("eight assets");
            check(a.openCalls == 0, "Copied despite invalid asset count"); pass("eight-assets-fail-without-marker");

            start("null-list-fail-without-marker", "null-list"); failure("null assets"); pass("null-list-fail-without-marker");

            start("plugin-directory-is-file", "normal"); write(plugins, "occupied"); failure("occupied plugin directory");
            check(new String(Files.readAllBytes(plugins), StandardCharsets.UTF_8).equals("occupied"), "Occupied path overwritten"); pass("plugin-directory-is-file");

            start("target-is-directory", "ui-first"); Files.createDirectories(plugins.resolve(UI)); failure("target directory");
            check(Files.isDirectory(plugins.resolve(UI)), "Target directory changed"); pass("target-is-directory");

            start("invalid-asset-name", "invalid-name"); failure("invalid asset name");
            check(a.openCalls == 0, "Opened invalid asset name"); pass("invalid-asset-name");

            start("asset-open-failure-no-part", "open-fail"); failure("open fault");
            check(!Files.exists(plugins.resolve(UI)), "Open fault committed UI"); pass("asset-open-failure-no-part");

            start("asset-read-failure-no-part", "read-fail"); failure("read fault");
            check(!Files.exists(plugins.resolve(UI)), "Read fault committed UI"); pass("asset-read-failure-no-part");

            start("bad-ui-read-failure-preserves-old", "read-fail"); Files.createDirectories(plugins);
            Files.copy(fixture, plugins.resolve(UI)); failure("replacement read fault");
            check(hash(plugins.resolve(UI)).equals(BAD), "Read fault destroyed old UI"); pass("bad-ui-read-failure-preserves-old");
            clean();
        }
        System.out.println("RESULT cases=" + cases + " assertions=" + assertions + " all_passed=true");
    }
}
