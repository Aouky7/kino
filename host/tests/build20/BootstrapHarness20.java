import java.io.*;
import java.lang.reflect.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import javax.json.*;

/** Real converted Bootstrap install with independently signed version inputs. */
public final class BootstrapHarness20 {
    public static void main(String[] args) throws Exception {
        String[] cp = args[0].split(java.util.regex.Pattern.quote(File.pathSeparator));
        URL[] urls = new URL[cp.length];
        for (int i = 0; i < cp.length; i++) urls[i] = new File(cp[i]).toURI().toURL();
        JsonArrayBuilder rows = Json.createArrayBuilder();
        for (int version : new int[]{10009, 10010, 1006001}) {
            try (URLClassLoader loader = new URLClassLoader(urls, null)) {
                Class<?> context = Class.forName("android.content.Context", true, loader);
                File root = new File(args[3], "v" + version);
                if (!root.mkdirs()) throw new AssertionError(root);
                Object ctx = context.getConstructor(File.class, String.class).newInstance(
                    root, new File(args[2], "v" + version + ".apk").toString());
                Class<?> identity = Class.forName("com.github.tvbox.osc.mobile.security.NativeIdentity", true, loader);
                byte[] key = new byte[32];
                Arrays.fill(key, (byte) 0x5a);
                identity.getField("key").set(null, key);
                Class<?> target = Class.forName("com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap", true, loader);
                File origin = new File(target.getProtectionDomain().getCodeSource().getLocation().toURI()).getCanonicalFile();
                if (!origin.equals(new File(args[1]).getCanonicalFile())) throw new AssertionError("Wrong target origin " + origin);
                String error = "none", message = "none";
                try { target.getDeclaredMethod("install", context).invoke(null, ctx); }
                catch (InvocationTargetException e) {
                    Throwable cause = e.getCause();
                    error = cause.getClass().getName();
                    message = String.valueOf(cause.getMessage());
                }
                Method caps = target.getDeclaredMethod("installedCapabilities");
                caps.setAccessible(true);
                JsonArrayBuilder capabilities = Json.createArrayBuilder();
                for (Object cap : (Iterable<?>) caps.invoke(null)) capabilities.add(String.valueOf(cap));
                boolean wiped = true;
                for (byte value : key) wiped &= value == 0;
                rows.add(Json.createObjectBuilder().add("side", args[4]).add("fixtureVersion", version)
                    .add("origin", origin.toString()).add("actual", Json.createObjectBuilder()
                        .add("error", error).add("message", message).add("capabilities", capabilities).add("keyWiped", wiped)));
            }
        }
        Files.write(Paths.get(args[5]), rows.build().toString().getBytes(StandardCharsets.UTF_8));
    }
}
