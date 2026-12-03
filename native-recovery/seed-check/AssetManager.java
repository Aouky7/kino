package android.content.res;

import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

/** Real APK assets plus deterministic environment faults, no copy/seeding implementation. */
public class AssetManager implements AutoCloseable {
    private final ZipFile apk;
    public final String[] names;
    public String mode = "normal";
    public int listCalls, openCalls;
    public AssetManager(String path) throws IOException {
        apk = new ZipFile(path);
        ArrayList<String> found = new ArrayList<>();
        Enumeration<? extends ZipEntry> entries = apk.entries();
        String prefix = "assets/kore-own/plugins/";
        while (entries.hasMoreElements()) {
            String name = entries.nextElement().getName();
            if (name.startsWith(prefix) && !name.equals(prefix)) found.add(name.substring(prefix.length()));
        }
        Collections.sort(found);
        names = found.toArray(new String[0]);
    }
    public String[] list(String path) throws IOException {
        listCalls++;
        if (!path.equals("kore-own/plugins")) throw new AssertionError("Unexpected list: " + path);
        if (mode.equals("no-access")) throw new AssertionError("Assets touched after marker");
        if (mode.equals("null-list")) return null;
        if (mode.equals("eight")) return Arrays.copyOf(names, 8);
        String[] result = names.clone();
        if (mode.equals("invalid-name")) result[0] = "../escape.koreplugin";
        if (mode.equals("ui-first") || mode.equals("open-fail") || mode.equals("read-fail")) {
            for (int i = 0; i < result.length; i++) if (result[i].equals("ui-arm64-v8a.koreplugin")) {
                String first = result[0]; result[0] = result[i]; result[i] = first; break;
            }
        }
        return result;
    }
    public InputStream open(String path) throws IOException {
        openCalls++;
        if (mode.equals("open-fail")) throw new IOException("Injected asset open failure");
        InputStream input = apk.getInputStream(apk.getEntry("assets/" + path));
        if (!mode.equals("read-fail")) return input;
        return new FilterInputStream(input) {
            int remaining = 65536;
            @Override public int read(byte[] b, int off, int len) throws IOException {
                if (remaining == 0) throw new IOException("Injected asset read failure after 64 KiB");
                int count = in.read(b, off, Math.min(len, remaining));
                if (count > 0) remaining -= count;
                return count;
            }
        };
    }
    public byte[] asset(String name) throws IOException {
        try (InputStream input = apk.getInputStream(apk.getEntry("assets/kore-own/plugins/" + name));
             ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            byte[] b = new byte[65536]; int n;
            while ((n = input.read(b)) != -1) output.write(b, 0, n);
            return output.toByteArray();
        }
    }
    public void close() throws IOException { apk.close(); }
}
