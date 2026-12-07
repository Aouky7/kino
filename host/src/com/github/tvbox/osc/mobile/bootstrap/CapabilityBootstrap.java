package com.github.tvbox.osc.mobile.bootstrap;

import android.content.Context;
import android.content.res.AssetManager;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.Process;
import android.os.SystemClock;
import android.util.Base64;
import android.util.Log;
import com.github.tvbox.osc.mobile.plugins.manager.PluginCompatibility;
import com.github.tvbox.osc.mobile.security.NativeIdentity;
import com.koreplay.plugins.open.OpenPluginLoader;
import dalvik.system.BaseDexClassLoader;
import dalvik.system.DexClassLoader;
import java.io.BufferedOutputStream;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.Closeable;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.FilenameFilter;
import java.io.FilterOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.io.RandomAccessFile;
import java.lang.reflect.Array;
import java.lang.reflect.Constructor;
import java.lang.reflect.Field;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.channels.FileLock;
import java.nio.charset.Charset;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.security.Signature;
import java.security.cert.CertificateFactory;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Enumeration;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.zip.CRC32;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import java.util.zip.ZipOutputStream;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Recovered from fixed Hotfix2 DEX; native identity and issued R8 adapters remain external. */
public final class CapabilityBootstrap {
    private static final String ASSET_PACK = "assets.zip";
    private static final String CACHE_FORMAT = "kp-cache-3";
    private static final String CACHE_META = "meta";
    private static final String CACHE_STAMP = "stamp";
    private static final String CODE_PACK = "code.zip";
    private static final long PACK_TIME = 1262304000000L;
    private static AssetManager assets;
    private static String cachedGuardDigest;
    private static boolean installed;
    private static File libraries;
    private static int mountedAssetPacks;
    private static List<File> pendingAssetPacks = new ArrayList();
    private static final Set<String> installedCapabilities = new HashSet();
    private static final Set<String> extensionIds = new HashSet();
    private static final Map<String, String> pluginFailures = new LinkedHashMap();
    private static final Map<String, String> nativeLoadWarnings = new LinkedHashMap();

    static final class CountingStream extends FilterOutputStream {
        long count;

        public CountingStream(OutputStream outputStream) {
            super(outputStream);
        }

        @Override // java.io.FilterOutputStream, java.io.OutputStream
        public void write(int i) {
            this.out.write(i);
            this.count++;
        }

        @Override // java.io.FilterOutputStream, java.io.OutputStream
        public void write(byte[] bArr, int i, int i2) {
            this.out.write(bArr, i, i2);
            this.count += i2;
        }
    }

    static final class Entry {
        final File file;
        final String kind;
        final File owner;
        final String sha256;
        final long size;

        public Entry(String str, File file, File file2, long j, String str2) {
            this.kind = str;
            this.file = file;
            this.owner = file2;
            this.size = j;
            this.sha256 = str2;
        }
    }

    static final class PackWriter implements Closeable {
        private CountingStream counter;
        private int entries;
        private FileOutputStream file;
        private final File target;
        private ZipOutputStream zip;

        public PackWriter(File file) {
            this.target = file;
        }

        private ZipOutputStream open() {
            ZipOutputStream zipOutputStream = this.zip;
            if (zipOutputStream != null) {
                return zipOutputStream;
            }
            this.file = new FileOutputStream(this.target);
            this.counter = new CountingStream(new BufferedOutputStream(this.file, 65536));
            ZipOutputStream zipOutputStream2 = new ZipOutputStream(this.counter);
            this.zip = zipOutputStream2;
            return zipOutputStream2;
        }

        @Override // java.io.Closeable, java.lang.AutoCloseable
        public void close() {
            ZipOutputStream zipOutputStream = this.zip;
            if (zipOutputStream != null) {
                zipOutputStream.close();
            }
        }

        public boolean commit() {
            ZipOutputStream zipOutputStream = this.zip;
            if (zipOutputStream == null) {
                return false;
            }
            zipOutputStream.finish();
            ((OutputStream) this.zip).flush();
            this.file.getFD().sync();
            return this.entries > 0;
        }

        public void deflated(String str, byte[] bArr) {
            ZipOutputStream zipOutputStreamOpen = open();
            ZipEntry zipEntry = new ZipEntry(str);
            zipEntry.setTime(CapabilityBootstrap.PACK_TIME);
            zipOutputStreamOpen.putNextEntry(zipEntry);
            ((OutputStream) zipOutputStreamOpen).write(bArr);
            zipOutputStreamOpen.closeEntry();
            this.entries++;
        }

        public void stored(String str, byte[] bArr) {
            ZipOutputStream zipOutputStreamOpen = open();
            int length = (int) ((4 - ((((this.counter.count + 30) + str.getBytes(StandardCharsets.UTF_8).length) + 4) % 4)) % 4);
            byte[] bArr2 = new byte[length + 4];
            bArr2[0] = 53;
            bArr2[1] = -39;
            bArr2[2] = (byte) length;
            ZipEntry zipEntry = new ZipEntry(str);
            zipEntry.setMethod(0);
            zipEntry.setTime(CapabilityBootstrap.PACK_TIME);
            zipEntry.setSize(bArr.length);
            zipEntry.setCompressedSize(bArr.length);
            CRC32 crc32 = new CRC32();
            crc32.update(bArr, 0, bArr.length);
            zipEntry.setCrc(crc32.getValue());
            zipEntry.setExtra(bArr2);
            zipOutputStreamOpen.putNextEntry(zipEntry);
            ((OutputStream) zipOutputStreamOpen).write(bArr);
            zipOutputStreamOpen.closeEntry();
            this.entries++;
        }
    }

    static final class Staged {
        File assets;
        boolean cached;
        long checkMillis;
        final List<File> code;
        final List<Entry> deferred;
        final List<Entry> entries;
        long hashedBytes;
        final Set<String> natives;

        private Staged() {
            this.code = new ArrayList();
            this.natives = new LinkedHashSet();
            this.entries = new ArrayList();
            this.deferred = new ArrayList();
        }

        public  Staged(CapabilityBootstrap_IA r1) {
            this();
        }
    }

    public static  boolean $r8$lambda$9ZwwciB_92st3qDkldTZWfk_jNg(File file, String str) {
        return str.endsWith(".apk") && !str.endsWith("-assets.apk");
    }

    public static  int $r8$lambda$KvFPON4PbQIpmJixAu4BkpafEWo(ZipEntry zipEntry, ZipEntry zipEntry2) {
        boolean zDexEntry = dexEntry(zipEntry.getName());
        if (zDexEntry != dexEntry(zipEntry2.getName())) {
            return zDexEntry ? -1 : 1;
        }
        if (zDexEntry) {
            return Integer.compare(dexIndex(zipEntry.getName()), dexIndex(zipEntry2.getName()));
        }
        return 0;
    }

    public static  boolean $r8$lambda$_OqvDgl_RbeVBGf3DYFlHoRiLIY(Handler handler, Runnable runnable) {
        handler.postDelayed(runnable, 2000L);
        return false;
    }

    public static  void $r8$lambda$gY9orqSmdf4GSA4dbu_X8v1CDh0(String str, UnsatisfiedLinkError unsatisfiedLinkError) {
        nativeLoadWarnings.put(str, ((Object) unsatisfiedLinkError).toString());
        Log.w("CapabilityBootstrap", "Optional FFmpeg dependency preload failed: " + str, unsatisfiedLinkError);
    }

    public static  void $r8$lambda$iVuk8jTAurHcF9YM2zMuMLokXM8(Runnable runnable) {
        Thread thread = new Thread(runnable, "capability-verify");
        thread.setPriority(1);
        thread.start();
    }

    public static  Staged $r8$lambda$rLuglw76_tDpt8ZKPvi53CiVjHw(JSONObject jSONObject, String str, String str2, byte[] bArr, File file, String str3, String str4, Context context, File file2, File file3, File file4, byte[] bArr2) {
        String str5;
        long jElapsedRealtime = SystemClock.elapsedRealtime();
        JSONObject jSONObject2 = jSONObject.getJSONObject("payload");
        String string = jSONObject2.getString("plainSha256");
        if (!string.matches("[0-9a-f]{64}")) {
            throw new SecurityException("Invalid plugin digest");
        }
        String str6 = str + "|" + str2 + "|" + string + "|" + hex(sha(bArr)) + "|" + file.length() + ":" + file.lastModified() + "|" + str3 + "|" + str4;
        Staged stagedLoadCache = loadCache(context, file2, str, str2, str6, file3);
        if (stagedLoadCache == null) {
            str5 = str;
            stagedLoadCache = buildPluginCache(context, file4, file2, file3, str5, str2, str4, str6, file, jSONObject2, jSONObject, bArr, bArr2);
        } else {
            str5 = str;
        }
        Log.i("CapabilityBootstrap", (stagedLoadCache.cached ? "cache hit " : "staged ") + str5 + " in " + (SystemClock.elapsedRealtime() - jElapsedRealtime) + " ms");
        return stagedLoadCache;
    }

    public static  void $r8$lambda$vXljcVHW_FBp_AIhl9zw841fcCs(List list) {
        boolean zEquals;
        long jElapsedRealtime = SystemClock.elapsedRealtime();
        Iterator it = list.iterator();
        long j = 0;
        while (it.hasNext()) {
            Entry entry = (Entry) it.next();
            try {
                zEquals = hash(entry.file).equals(entry.sha256);
            } catch (Exception unused) {
                zEquals = false;
            }
            if (!zEquals) {
                Log.e("CapabilityBootstrap", "integrity mismatch " + entry.file.getName() + ", rebuilding on next launch");
                entry.file.delete();
                deleteTree(entry.owner);
                Process.killProcess(Process.myPid());
                return;
            }
            j += entry.size;
        }
        Log.i("CapabilityBootstrap", "deferred check " + list.size() + " native libs, " + (j >> 20) + " MB in " + (SystemClock.elapsedRealtime() - jElapsedRealtime) + " ms");
    }

    private CapabilityBootstrap() {
    }

    private static boolean addDexPath(Object pathList, String path) {
        Method method;
        try {
            method = pathList.getClass().getDeclaredMethod("addDexPath", String.class, File.class);
            ((java.lang.reflect.AccessibleObject) method).setAccessible(true);
        } catch (ReflectiveOperationException | RuntimeException failure) {
            return false;
        }
        method.invoke(pathList, path, null);
        return true;
    }

    private static void append(Object obj, Object obj2, String str) {
        Field declaredField = obj.getClass().getDeclaredField(str);
        ((java.lang.reflect.AccessibleObject) declaredField).setAccessible(true);
        Object obj3 = declaredField.get(obj);
        int length = Array.getLength(obj3);
        int length2 = Array.getLength(obj2);
        Object objNewInstance = Array.newInstance(obj3.getClass().getComponentType(), length + length2);
        System.arraycopy(obj3, 0, objNewInstance, 0, length);
        System.arraycopy(obj2, 0, objNewInstance, length, length2);
        declaredField.set(obj, objNewInstance);
    }

    public static AssetManager assets() {
        return assets;
    }

    private static void atomicWrite(File target, InputStream input) {
        File temporary = File.createTempFile("install-", ".tmp", target.getParentFile());
        try {
            try (FileOutputStream output = new FileOutputStream(temporary)) {
                byte[] buffer = new byte[65536];
                int count;
                while ((count = input.read(buffer)) != -1) output.write(buffer, 0, count);
                output.getFD().sync();
            }
            if (!temporary.setReadOnly()) throw new IOException("Cannot seal capability file");
            if (!temporary.renameTo(target)) throw new IOException("Cannot commit capability file");
        } finally {
            if (temporary.exists()) temporary.delete();
        }
    }

    private static Staged buildPluginCache(Context context, File cacheRoot, File target, File nativeRoot,
            String id, String abi, String keyId, String fingerprint, File plugin, JSONObject payload,
            JSONObject manifest, byte[] manifestBytes, byte[] signatureBytes) {
        Map<String, String> hashes = new HashMap<String, String>();
        JSONArray files = manifest.getJSONArray("files");
        for (int i = 0; i < files.length(); i++) {
            JSONObject item = files.getJSONObject(i);
            hashes.put(item.getString("path"), item.getString("sha256"));
        }
        File temporary = freshDirectory(cacheRoot, target.getName());
        File decrypted = decrypt(context, plugin, payload, manifest, id, abi, keyId,
                manifestBytes, signatureBytes, temporary);
        Set<String> nativeNames = new LinkedHashSet<String>();
        File codeFile = new File(temporary, CODE_PACK);
        File assetFile = new File(temporary, ASSET_PACK);
        PackWriter code = new PackWriter(codeFile);
        PackWriter assets = new PackWriter(assetFile);
        boolean hasCode;
        boolean hasAssets;
        try {
            try (ZipFile zip = new ZipFile(decrypted)) {
                ArrayList<ZipEntry> entries = new ArrayList<ZipEntry>();
                Enumeration<? extends ZipEntry> all = zip.entries();
                while (all.hasMoreElements()) {
                    ZipEntry entry = all.nextElement();
                    if (!entry.isDirectory()) entries.add(entry);
                }
                Collections.sort(entries, new $$ExternalSynthetic$kp$ab4609ad870c9a1a3537f9fc4f3a0317());
                for (int i = 0; i < entries.size(); i++) {
                    ZipEntry entry = entries.get(i);
                    String name = entry.getName();
                    if (name.startsWith("lib/" + abi + "/")) {
                        try (InputStream input = zip.getInputStream(entry)) {
                            installNative(nativeRoot, nativeNames, hashes, name, input);
                        }
                    } else {
                        byte[] bytes = readAll(zip.getInputStream(entry));
                        try {
                            if (dexEntry(name)) code.stored(name, bytes);
                            else if (name.startsWith("classes")) code.deflated(name, bytes);
                            else {
                                assets.deflated(name, bytes);
                                if (javaResource(name)) code.deflated(name, bytes);
                            }
                        } finally {
                            Arrays.fill(bytes, (byte) 0);
                        }
                    }
                }
                hasCode = code.commit();
                hasAssets = assets.commit();
            }
        } finally {
            code.close();
            assets.close();
            decrypted.delete();
        }
        StringBuilder meta = new StringBuilder();
        long started = SystemClock.elapsedRealtime();
        long hashed;
        if (hasCode) {
            hashed = codeFile.length();
            meta.append(metaLine("code", codeFile, hash(codeFile)));
        } else {
            codeFile.delete();
            hashed = 0;
        }
        if (hasAssets) {
            hashed += assetFile.length();
            meta.append(metaLine("assets", assetFile, hash(assetFile)));
        } else assetFile.delete();
        for (String name : nativeNames) {
            meta.append(metaLine("native", new File(nativeRoot, name), hashes.get("lib/" + abi + "/" + name)));
        }
        Log.i("CapabilityBootstrap", "sealed " + id + ": hashed " + (hashed >> 20)
                + " MB, total " + (SystemClock.elapsedRealtime() - started) + " ms");
        return commitCache(context, temporary, target, id, abi, fingerprint, meta.toString(), nativeRoot);
    }

    private static String cacheStamp(Context context, String str, String str2, String str3, String str4) {
        String strHex = hex(sha(("kp-cache-3\n" + str3 + "\n" + str4).getBytes(StandardCharsets.UTF_8)));
        NativeIdentity nativeIdentity = NativeIdentity.INSTANCE;
        StringBuilder sb = new StringBuilder("cache|");
        sb.append(str2);
        byte[] bArrPluginToken = nativeIdentity.pluginToken(context, str, sb.toString(), strHex);
        if (bArrPluginToken == null || bArrPluginToken.length != 32) {
            return null;
        }
        String strHex2 = hex(bArrPluginToken);
        Arrays.fill(bArrPluginToken, (byte) 0);
        return strHex2;
    }

    private static Staged commitCache(Context context, File file, File file2, String str, String str2, String str3, String str4, File file3) {
        File file4 = new File(file, CACHE_META);
        Charset charset = StandardCharsets.UTF_8;
        atomicWrite(file4, new ByteArrayInputStream(str4.getBytes(charset)));
        String strCacheStamp = cacheStamp(context, str, str2, str3, str4);
        if (strCacheStamp != null) {
            atomicWrite(new File(file, CACHE_STAMP), new ByteArrayInputStream(strCacheStamp.getBytes(charset)));
        } else {
            Log.w("CapabilityBootstrap", "no cache stamp for " + str + ", it will be rebuilt next launch");
        }
        deleteTree(file2);
        if (!file.renameTo(file2)) {
            okhttp3.$$ExternalSynthetic$kp$1b807f214c1ef1a7cd968b6762c096d2.m("Cannot commit capability cache");
            return null;
        }
        Staged cache = parseCache(file2, str4, file3);
        if (cache != null) {
            return cache;
        }
        okhttp3.$$ExternalSynthetic$kp$1b807f214c1ef1a7cd968b6762c096d2.m("Invalid capability cache");
        return null;
    }

    private static File decrypt(Context context, File plugin, JSONObject payload, JSONObject manifest,
            String id, String abi, String keyId, byte[] manifestBytes, byte[] signatureBytes, File temporary) {
        byte[] encrypted;
        try (ZipFile zip = new ZipFile(plugin)) {
            encrypted = read(zip, "payload.kpg");
        }
        if (encrypted.length != payload.getLong("size")) throw new SecurityException("Modified capability pack");
        String guard = manifest.getString("guardSha256");
        if (!guard.equals(guardDigest(context, abi))) throw new SecurityException("Guard library mismatch");
        String aad = context.getPackageName() + "|plugin-v2|" + id + "|" + abi + "|" + keyId + "|" + guard;
        File output = new File(temporary, id + "-" + abi + ".part");
        if (NativeIdentity.INSTANCE.decryptPayloadToFile(context, id, abi, payload.getString("plainSha256"),
                Base64.decode(payload.getString("iv"), 0), encrypted, aad, output.getAbsolutePath(),
                manifestBytes, signatureBytes) == null) throw new SecurityException("Plugin payload verification failed");
        if (hash(output).equals(payload.getString("plainSha256"))) return output;
        output.delete();
        throw new SecurityException("Invalid decrypted capability");
    }

    private static void deleteTree(File file) {
        File[] fileArrListFiles = file.listFiles();
        if (fileArrListFiles != null) {
            for (File file2 : fileArrListFiles) {
                deleteTree(file2);
            }
        }
        file.delete();
    }

    private static boolean dexEntry(String str) {
        return str.matches("classes[0-9]*\\.dex");
    }

    private static int dexIndex(String str) {
        String strSubstring = str.substring(7, str.length() - 4);
        if (strSubstring.isEmpty()) {
            return 1;
        }
        return Integer.parseInt(strSubstring);
    }

    private static String digest(InputStream inputStream) {
        MessageDigest messageDigest = MessageDigest.getInstance("SHA-256");
        byte[] bArr = new byte[65536];
        while (true) {
            int i = inputStream.read(bArr);
            if (i == -1) {
                return hex(messageDigest.digest());
            }
            messageDigest.update(bArr, 0, i);
        }
    }

    private static void dropMissingExtensions(Map map, Set set) {
        OpenPluginLoader.prune(map, pluginFailures);
    }

    private static Object elementsOf(Object obj, String str) {
        Field declaredField = obj.getClass().getDeclaredField(str);
        ((java.lang.reflect.AccessibleObject) declaredField).setAccessible(true);
        return declaredField.get(obj);
    }

    public static synchronized Set<String> extensionIds() {
        return new HashSet(extensionIds);
    }

    private static File freshDirectory(File file, String str) {
        File file2 = new File(file, str + ".tmp");
        deleteTree(file2);
        if (file2.mkdirs()) {
            return file2;
        }
        okhttp3.$$ExternalSynthetic$kp$1b807f214c1ef1a7cd968b6762c096d2.m("Cannot create capability cache");
        return null;
    }

    private static String guardDigest(Context context, String abi) {
        if (cachedGuardDigest != null) return cachedGuardDigest;
        try (ZipFile zip = new ZipFile(context.getApplicationInfo().sourceDir)) {
            ZipEntry entry = zip.getEntry("lib/" + abi + "/libmobile_guard.so");
            if (entry == null) throw new SecurityException("Missing guard library");
            try (InputStream input = zip.getInputStream(entry)) {
                cachedGuardDigest = digest(input);
            }
        }
        return cachedGuardDigest;
    }

    public static synchronized boolean hasCapability(String str) {
        return installedCapabilities.contains(str);
    }

    private static String hash(File file) {
        try (FileInputStream input = new FileInputStream(file)) {
            return digest(input);
        }
    }

    private static String hex(byte[] bArr) {
        StringBuilder sb = new StringBuilder(bArr.length * 2);
        for (byte b : bArr) {
            sb.append(String.format(Locale.ROOT, "%02x", Integer.valueOf(b & 255)));
        }
        return sb.toString();
    }

    public static synchronized void install(Context context) {
        if (installed) return;
        long started = SystemClock.elapsedRealtime();
        NativeIdentity identity = NativeIdentity.INSTANCE;
        if (!identity.verify(context)) throw new SecurityException("Invalid release issuer");
        byte[] key = identity.keyId(context);
        if (key == null || key.length != 32) throw new SecurityException("Capability key unavailable");
        ArrayList<File> code = new ArrayList<File>();
        ArrayList<File> assetPacks = new ArrayList<File>();
        ArrayList<Staged> stagedPacks = new ArrayList<Staged>();
        File nativeRoot;
        int hits = 0;
        int rebuilt = 0;
        try {
            try (ZipFile host = new ZipFile(context.getApplicationInfo().sourceDir)) {
                byte[] protectionBytes = read(host, "assets/koreplay/protection.json");
                JSONObject protection = new JSONObject(new String(protectionBytes, StandardCharsets.UTF_8));
                byte[] certificateBytes = Base64.decode(protection.getString("signingCertificate"), 0);
                if (!hex(sha(certificateBytes)).equals("dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d")) {
                    throw new SecurityException("Wrong capability issuer");
                }
                X509Certificate certificate = (X509Certificate) CertificateFactory.getInstance("X.509")
                        .generateCertificate(new ByteArrayInputStream(certificateBytes));
                Signature verifier = Signature.getInstance(((java.security.Key) ((java.security.cert.Certificate) certificate).getPublicKey()).getAlgorithm().equals("EC")
                        ? "SHA256withECDSA" : "SHA256withRSA");
                verifier.initVerify(certificate);
                verifier.update(protectionBytes);
                byte[] protectionSignature = read(host, "assets/koreplay/protection.sig");
                if (!verifier.verify(protectionSignature)) throw new SecurityException("Invalid capability signature");
                if (protection.getInt("schema") != 1
                        || !protection.getString("applicationId").equals(context.getPackageName())
                        || protection.getLong("versionCode") != 10009) {
                    throw new SecurityException("Wrong capability version");
                }
                installedCapabilities.clear();
                extensionIds.clear();
                pluginFailures.clear();
                installedCapabilities.add("host");
                JSONObject system = protection.getJSONObject("pluginSystem");
                if (!hex(key).equals(system.getString("keyId"))) throw new SecurityException("Plugin key version unavailable");
                File root = new File(context.getNoBackupFilesDir(), "capabilities/plugin-v2");
                nativeRoot = new File(root, "lib");
                File cacheRoot = new File(root, "cache");
                if (!nativeRoot.isDirectory() && !nativeRoot.mkdirs()) throw new IOException("Cannot create capability storage");
                if (!cacheRoot.isDirectory() && !cacheRoot.mkdirs()) throw new IOException("Cannot create capability storage");
                try (RandomAccessFile lockFile = new RandomAccessFile(new File(root, ".lock"), "rw");
                        FileLock lock = lockFile.getChannel().lock()) {
                    File[] legacy = root.listFiles(new $$ExternalSynthetic$kp$39a33da5001c7f1dd415e38bef3aaa4f());
                    if (legacy != null) for (File file : legacy) file.delete();
                    deleteTree(new File(root, "oat"));
                    deleteTree(new File(root, "code"));
                    String keyId = system.getString("keyId");
                    File hostFile = new File(context.getApplicationInfo().sourceDir);
                    String hostStamp = hostFile.getAbsolutePath() + ":" + hostFile.length() + ":" + hostFile.lastModified() + ":10009";
                    Set<String> activeCaches = new HashSet<String>();
                    JSONObject core = protection.optJSONObject("corePayload");
                    if (core != null) {
                        File coreTarget = new File(cacheRoot, "core");
                        activeCaches.add(coreTarget.getName());
                        String fingerprint = "core|" + core.getString("plainSha256") + "|" + core.getString("sha256")
                                + "|" + hostStamp + "|" + keyId;
                        Staged staged = loadCache(context, coreTarget, "core", "core", fingerprint, nativeRoot);
                        if (staged == null) {
                            byte[] coreKey = NativeIdentity.INSTANCE.pluginKey(context, "core", "core-payload",
                                    core.getString("plainSha256"), protectionBytes, protectionSignature);
                            if (coreKey == null) throw new SecurityException("Core payload key unavailable");
                            byte[] encrypted = read(host, core.getString("path"));
                            if (encrypted.length != core.getLong("size") || !hex(sha(encrypted)).equals(core.getString("sha256"))) {
                                throw new SecurityException("Modified core payload");
                            }
                            Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
                            cipher.init(2, new SecretKeySpec(coreKey, "AES"), new GCMParameterSpec(128, Base64.decode(core.getString("iv"), 0)));
                            cipher.updateAAD((context.getPackageName() + "|plugin-v2|core|core-payload|" + keyId).getBytes(StandardCharsets.UTF_8));
                            byte[] plain = cipher.doFinal(encrypted);
                            Arrays.fill(coreKey, (byte) 0);
                            if (!hex(sha(plain)).equals(core.getString("plainSha256"))) throw new SecurityException("Invalid core payload");
                            File temporary = freshDirectory(cacheRoot, coreTarget.getName());
                            File dex = new File(temporary, "classes.dex");
                            atomicWrite(dex, new ByteArrayInputStream(plain));
                            Arrays.fill(plain, (byte) 0);
                            staged = commitCache(context, temporary, coreTarget, "core", "core", fingerprint,
                                    metaLine("code", dex, core.getString("plainSha256")), nativeRoot);
                            rebuilt = 1;
                        } else hits = 1;
                        code.addAll(staged.code);
                        stagedPacks.add(staged);
                    }
                    JSONArray abis = protection.getJSONArray("abis");
                    Set<String> available = new HashSet<String>();
                    for (int i = 0; i < abis.length(); i++) available.add(abis.getString(i));
                    String abi = null;
                    for (String candidate : Process.is64Bit() ? Build.SUPPORTED_64_BIT_ABIS : Build.SUPPORTED_32_BIT_ABIS) {
                        if (available.contains(candidate)) { abi = candidate; break; }
                    }
                    if (abi == null) throw new SecurityException("Unsupported capability ABI");
                    Map<String, JSONObject> manifests = new LinkedHashMap<String, JSONObject>();
                    Map unused = new LinkedHashMap();
                    Map<String, byte[]> manifestBytes = new LinkedHashMap<String, byte[]>();
                    Map<String, byte[]> signatures = new LinkedHashMap<String, byte[]>();
                    Map<String, File> plugins = new LinkedHashMap<String, File>();
                    Set<String> extensions = new HashSet<String>();
                    OpenPluginLoader.scan(context, abi, manifests, unused, manifestBytes, signatures, plugins, extensions, pluginFailures);
                    long validated = SystemClock.elapsedRealtime();
                    Set<String> rejected = new HashSet<String>();
                    for (Map.Entry<String, JSONObject> entry : manifests.entrySet()) {
                        for (Map.Entry<String, JSONObject> other : manifests.entrySet()) {
                            if (entry.getKey().equals(other.getKey())) continue;
                            try {
                                PluginCompatibility.checkPair(entry.getValue(), other.getValue());
                            } catch (Exception failure) {
                                rejected.add(entry.getKey());
                                pluginFailures.put(entry.getKey(), ((Throwable) failure).getMessage());
                            }
                        }
                    }
                    for (String id : rejected) manifests.remove(id);
                    dropMissingExtensions(manifests, extensions);
                    Log.i("CapabilityBootstrap", "Validated " + manifests.size() + " plugins in " + (validated - started)
                            + " ms, pair checks " + (SystemClock.elapsedRealtime() - validated) + " ms");
                    Map<String, Future<Staged>> futures = new LinkedHashMap<String, Future<Staged>>();
                    ExecutorService pool = Executors.newFixedThreadPool(Math.max(1, Math.min(4, manifests.size())));
                    try {
                        for (Map.Entry<String, JSONObject> entry : manifests.entrySet()) {
                            String id = entry.getKey();
                            JSONObject manifest = entry.getValue();
                            File plugin = plugins.get(id);
                            byte[] bytes = manifestBytes.get(id);
                            byte[] signature = signatures.get(id);
                            File target = new File(cacheRoot, id + "-" + abi);
                            activeCaches.add(target.getName());
                            futures.put(id, pool.submit(new $$ExternalSynthetic$kp$0c7d9850bd04538cfa9cb4fa17a771ac(
                                    manifest, id, abi, bytes, plugin, hostStamp, keyId, context, target, nativeRoot, cacheRoot, signature)));
                        }
                    } finally {
                        pool.shutdown();
                    }
                    Map<String, Staged> results = new LinkedHashMap<String, Staged>();
                    IOException firstFailure = null;
                    for (Map.Entry<String, Future<Staged>> entry : futures.entrySet()) {
                        try {
                            results.put(entry.getKey(), entry.getValue().get());
                        } catch (ExecutionException failure) {
                            Throwable cause = ((Throwable) failure).getCause();
                            String id = entry.getKey();
                            if (rejectOptionalPlayer(id, cause)) {
                                manifests.remove(id);
                                activeCaches.remove(id + "-" + abi);
                            } else if (cause instanceof Error) throw (Error) cause;
                            else if (firstFailure == null) firstFailure = new IOException("准备插件 " + id + " (" + abi + ") 失败", cause);
                        } catch (InterruptedException failure) {
                            Thread.currentThread().interrupt();
                            throw failure;
                        }
                    }
                    if (firstFailure != null) throw firstFailure;
                    dropMissingExtensions(manifests, extensions);
                    results.keySet().retainAll(manifests.keySet());
                    Set<String> nativeNames = new HashSet<String>();
                    for (Map.Entry<String, Staged> entry : results.entrySet()) {
                        Staged staged = entry.getValue();
                        for (String name : staged.natives) nativeNames.add(name);
                        code.addAll(staged.code);
                        if (staged.assets != null) assetPacks.add(staged.assets);
                        if (staged.cached) hits++; else rebuilt++;
                        stagedPacks.add(staged);
                        installedCapabilities.add(entry.getKey());
                        if (extensions.contains(entry.getKey())) extensionIds.add(entry.getKey());
                    }
                    File[] nativeFiles = nativeRoot.listFiles();
                    if (nativeFiles != null) for (File file : nativeFiles) {
                        if (!nativeNames.contains(file.getName()) && !file.delete()) throw new IOException("Cannot remove stale native library");
                    }
                    File[] caches = cacheRoot.listFiles();
                    if (caches != null) for (File file : caches) {
                        if (!activeCaches.contains(file.getName())) deleteTree(file);
                    }
                }
            }
        } finally {
            Arrays.fill(key, (byte) 0);
        }
        ClassLoader loader = context.getClassLoader();
        long attached = SystemClock.elapsedRealtime();
        if (!code.isEmpty()) {
            StringBuilder paths = new StringBuilder();
            for (int i = 0; i < code.size(); i++) {
                File file = code.get(i);
                if (paths.length() > 0) paths.append(File.pathSeparator);
                paths.append(file.getAbsolutePath());
            }
            Field field = BaseDexClassLoader.class.getDeclaredField("pathList");
            ((java.lang.reflect.AccessibleObject) field).setAccessible(true);
            Object destination = field.get(loader);
            if (addDexPath(destination, paths.toString())) {
                append(destination, nativeElements(destination, nativeRoot), "nativeLibraryPathElements");
            } else {
                Log.w("CapabilityBootstrap", "No DexPathList.addDexPath, attaching packs through a temporary loader");
                DexClassLoader temporary = new DexClassLoader(paths.toString(), context.getCodeCacheDir().getAbsolutePath(), nativeRoot.getAbsolutePath(), loader);
                Object source = field.get(temporary);
                append(destination, elementsOf(source, "dexElements"), "dexElements");
                append(destination, elementsOf(source, "nativeLibraryPathElements"), "nativeLibraryPathElements");
            }
        }
        libraries = nativeRoot;
        for (String name : new String[] {"crypto_python", "ssl_python", "sqlite3_python", "crypto_chaquopy", "ssl_chaquopy", "sqlite3_chaquopy"}) {
            String path = libraryPath(name);
            if (path != null) System.load(path);
        }
        nativeLoadWarnings.clear();
        OptionalFfmpegPreloader.load(new $$ExternalSynthetic$kp$fe8636a158f98ff779230f7c9d67ab02(),
                new $$ExternalSynthetic$kp$4b62fd5d966245a9f59c5875ae2768ac(),
                new $$ExternalSynthetic$kp$ebb615b5756e1e3591c267039ac2dd98());
        pendingAssetPacks = new ArrayList<File>(assetPacks);
        Log.i("CapabilityBootstrap", "attached code+assets in " + (SystemClock.elapsedRealtime() - attached) + " ms");
        installed = true;
        ArrayList<Entry> deferred = new ArrayList<Entry>();
        long hashed = 0;
        long checked = 0;
        for (int i = 0; i < stagedPacks.size(); i++) {
            Staged staged = stagedPacks.get(i);
            hashed += staged.hashedBytes;
            checked += staged.checkMillis;
            deferred.addAll(staged.deferred);
        }
        scheduleDeferredChecks(deferred);
        Log.i("CapabilityBootstrap", "Loaded " + installedCapabilities + " in " + (SystemClock.elapsedRealtime() - started)
                + " ms (cache hits " + hits + ", rebuilt " + rebuilt + "; integrity: hashed " + (hashed >> 20)
                + " MB, deferred " + deferred.size() + ", " + checked + " ms)");
    }

    private static void installNative(File file, Set<String> set, Map<String, String> map, String str, InputStream inputStream) {
        String strSubstring = str.substring(str.lastIndexOf(47) + 1);
        if (!strSubstring.matches("lib[A-Za-z0-9_+.-]+\\.so") || !set.add(strSubstring)) {
            throw new SecurityException("Invalid native dependency");
        }
        String str2 = map.get(str);
        if (str2 == null) {
            throw new SecurityException("Unlisted native dependency");
        }
        File file2 = new File(file, strSubstring);
        try {
            if (file2.isFile()) {
                if (hash(file2).equals(str2)) {
                    return;
                }
            }
        } catch (IOException unused) {
        }
        atomicWrite(file2, inputStream);
        if (!hash(file2).equals(str2)) {
            throw new SecurityException("Invalid native dependency");
        }
    }

    public static synchronized Set<String> installedCapabilities() {
        return new HashSet(installedCapabilities);
    }

    private static boolean javaResource(String str) {
        return (str.startsWith("assets/") || str.startsWith("lib/") || str.startsWith("res/") || str.equals("resources.arsc") || str.equals("AndroidManifest.xml")) ? false : true;
    }

    public static String libraryPath(String str) {
        File file = libraries == null ? null : new File(libraries, System.mapLibraryName(str));
        if (file == null || !file.isFile()) {
            return null;
        }
        return file.getAbsolutePath();
    }

    private static Staged loadCache(Context context, File file, String str, String str2, String str3, File file2) {
        Staged cache;
        try {
            File file3 = new File(file, CACHE_META);
            File file4 = new File(file, CACHE_STAMP);
            if (file3.isFile() && file4.isFile() && file3.length() <= 65536 && file4.length() <= 256) {
                byte[] file5 = readFile(file3);
                Charset charset = StandardCharsets.UTF_8;
                String str4 = new String(file5, charset);
                String strCacheStamp = cacheStamp(context, str, str2, str3, str4);
                if (strCacheStamp != null && strCacheStamp.equals(new String(readFile(file4), charset).trim()) && (cache = parseCache(file, str4, file2)) != null && verifyEntries(cache, str)) {
                    cache.cached = true;
                    return cache;
                }
            }
            return null;
        } catch (Exception e) {
            Log.w("CapabilityBootstrap", "cache unreadable " + file.getName(), e);
            return null;
        }
    }

    private static String metaLine(String str, File file, String str2) {
        if (!file.setReadOnly()) {
            okhttp3.$$ExternalSynthetic$kp$1b807f214c1ef1a7cd968b6762c096d2.m("Cannot seal capability file");
            return null;
        }
        return str + "=" + file.getName() + ":" + file.length() + ":" + str2 + "\n";
    }

    public static synchronized void mountAssets(Context context) {
        if (!pendingAssetPacks.isEmpty() && assets == null) {
            List<File> list = pendingAssetPacks;
            pendingAssetPacks = new ArrayList();
            mountPluginAssets(context, list);
        }
    }

    private static void mountPluginAssets(Context context, List<File> packs) {
        if (packs.isEmpty()) return;
        AssetManager manager = context.getAssets();
        Method method;
        try {
            method = AssetManager.class.getMethod("addAssetPath", String.class);
        } catch (Throwable failure) {
            Log.w("CapabilityBootstrap", "no addAssetPath", failure);
            return;
        }
        int count = 0;
        for (File pack : packs) {
            try {
                if (((Integer) method.invoke(manager, pack.getAbsolutePath())).intValue() == 0) {
                    Log.w("CapabilityBootstrap", "cannot mount " + pack.getName());
                } else count++;
            } catch (Throwable failure) {
                Log.w("CapabilityBootstrap", "mount failed " + pack.getName(), failure);
            }
        }
        assets = manager;
        mountedAssetPacks = count;
        Log.i("CapabilityBootstrap", "mounted " + count + "/" + packs.size() + " asset pack(s)");
    }

    public static synchronized int mountedAssetPackCount() {
        return mountedAssetPacks;
    }

    private static Object nativeElements(Object obj, File file) {
        Field declaredField = obj.getClass().getDeclaredField("nativeLibraryPathElements");
        ((java.lang.reflect.AccessibleObject) declaredField).setAccessible(true);
        Class<?> componentType = declaredField.get(obj).getClass().getComponentType();
        boolean zEndsWith = componentType.getName().endsWith("$NativeLibraryElement");
        Constructor<?> declaredConstructor = zEndsWith ? componentType.getDeclaredConstructor(File.class) : componentType.getDeclaredConstructor(File.class, Boolean.TYPE, File.class, Class.forName("dalvik.system.DexFile"));
        ((java.lang.reflect.AccessibleObject) declaredConstructor).setAccessible(true);
        Object objNewInstance = Array.newInstance(componentType, 1);
        Array.set(objNewInstance, 0, zEndsWith ? declaredConstructor.newInstance(file) : declaredConstructor.newInstance(file, Boolean.TRUE, null, null));
        return objNewInstance;
    }

    public static synchronized Map<String, String> nativeLoadWarnings() {
        return new LinkedHashMap(nativeLoadWarnings);
    }

    private static Staged parseCache(File directory, String metadata, File nativeRoot) {
        Staged staged = new Staged((CapabilityBootstrap_IA) null);
        for (String line : metadata.split("\n")) {
            if (line.isEmpty()) continue;
            int split = line.indexOf('=');
            if (split <= 0) return null;
            String kind = line.substring(0, split);
            String[] values = line.substring(split + 1).split(":", -1);
            if (values.length != 3) return null;
            String name = values[0];
            long size;
            try {
                size = Long.parseLong(values[1]);
            } catch (NumberFormatException failure) {
                return null;
            }
            String sha256 = values[2];
            if (!name.matches("[A-Za-z0-9_+.-]+") || !sha256.matches("[0-9a-f]{64}")) return null;
            File file = "native".equals(kind) ? new File(nativeRoot, name) : new File(directory, name);
            if (!file.isFile() || file.length() != size) return null;
            switch (kind) {
                case "assets": staged.assets = file; break;
                case "native": staged.natives.add(name); break;
                case "code": staged.code.add(file); break;
                default: return null;
            }
            staged.entries.add(new Entry(kind, file, directory, size, sha256));
        }
        return staged;
    }

    private static Object pathList(ClassLoader classLoader) {
        Field declaredField = BaseDexClassLoader.class.getDeclaredField("pathList");
        ((java.lang.reflect.AccessibleObject) declaredField).setAccessible(true);
        return declaredField.get(classLoader);
    }

    public static synchronized Map<String, String> pluginFailures() {
        return new LinkedHashMap(pluginFailures);
    }

    private static byte[] read(ZipFile zip, String name) {
        ZipEntry entry = zip.getEntry(name);
        if (entry == null || entry.getSize() < 0 || entry.getSize() > 0x10000000L) {
            okhttp3.$$ExternalSynthetic$kp$1b807f214c1ef1a7cd968b6762c096d2.m("Missing or oversized capability payload");
            return null;
        }
        try (InputStream input = zip.getInputStream(entry);
                ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[65536];
            int count;
            while ((count = input.read(buffer)) != -1) output.write(buffer, 0, count);
            return output.toByteArray();
        }
    }

    private static byte[] readAll(InputStream inputStream) {
        ByteArrayOutputStream byteArrayOutputStream = new ByteArrayOutputStream();
        byte[] bArr = new byte[65536];
        while (true) {
            int i = inputStream.read(bArr);
            if (i == -1) {
                return byteArrayOutputStream.toByteArray();
            }
            byteArrayOutputStream.write(bArr, 0, i);
        }
    }

    private static byte[] readFile(File file) {
        try (FileInputStream input = new FileInputStream(file)) {
            return readAll(input);
        }
    }

    public static boolean rejectOptionalPlayer(String str, Throwable th) {
        if (!(th instanceof Exception) && !(th instanceof LinkageError)) {
            return false;
        }
        String message = th.getMessage();
        Map<String, String> map = pluginFailures;
        StringBuilder sb = new StringBuilder(str);
        sb.append(" 准备失败：");
        sb.append(th.getClass().getSimpleName());
        sb.append(message == null ? "" : "：".concat(message));
        map.put(str, sb.toString());
        Log.e("CapabilityBootstrap", "Rejected optional player during startup", th);
        return true;
    }

    private static boolean sameFiles(JSONArray jSONArray, JSONArray jSONArray2) {
        if (jSONArray.length() != jSONArray2.length()) {
            return false;
        }
        HashMap map = new HashMap();
        for (int i = 0; i < jSONArray.length(); i++) {
            JSONObject jSONObject = jSONArray.getJSONObject(i);
            if (map.put(jSONObject.getString("path"), jSONObject.getLong("size") + ":" + jSONObject.getString("sha256")) != null) {
                return false;
            }
        }
        for (int i2 = 0; i2 < jSONArray2.length(); i2++) {
            JSONObject jSONObject2 = jSONArray2.getJSONObject(i2);
            if (!Objects.equals(map.get(jSONObject2.getString("path")), jSONObject2.getLong("size") + ":" + jSONObject2.getString("sha256"))) {
                return false;
            }
        }
        return true;
    }

    private static void scheduleDeferredChecks(List<Entry> list) {
        if (list.isEmpty()) {
            return;
        }
        $$ExternalSynthetic$kp$a03ed2522adbe7ffacee9efd8480b2a5 a03ed2522adbe7ffacee9efd8480b2a5Var = new $$ExternalSynthetic$kp$a03ed2522adbe7ffacee9efd8480b2a5(new $$ExternalSynthetic$kp$a5a8d27ac5607ae2f1fa55d59b19112c(new ArrayList(list)));
        if (Looper.myLooper() != Looper.getMainLooper()) {
            a03ed2522adbe7ffacee9efd8480b2a5Var.run();
        } else {
            Looper.myQueue().addIdleHandler(new $$ExternalSynthetic$kp$65ed3ef2413b9148d116cd62e6764946(new Handler(Looper.getMainLooper()), a03ed2522adbe7ffacee9efd8480b2a5Var));
        }
    }

    private static byte[] sha(byte[] bArr) {
        return MessageDigest.getInstance("SHA-256").digest(bArr);
    }

    private static boolean verifyEntries(Staged staged, String str) {
        long jElapsedRealtime = SystemClock.elapsedRealtime();
        for (Entry entry : staged.entries) {
            if ("native".equals(entry.kind)) {
                staged.deferred.add(entry);
            } else {
                if (!hash(entry.file).equals(entry.sha256)) {
                    Log.w("CapabilityBootstrap", "integrity mismatch " + str + "/" + entry.file.getName());
                    return false;
                }
                staged.hashedBytes += entry.size;
            }
        }
        staged.checkMillis = SystemClock.elapsedRealtime() - jElapsedRealtime;
        return true;
    }
}
