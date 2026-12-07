package com.github.tvbox.osc.mobile.plugins;

import android.content.Context;
import android.net.Uri;
import android.os.Build;
import android.os.Process;
import android.util.Base64;
import android.util.Log;
import com.github.tvbox.osc.mobile.plugins.manager.PluginCompatibility;
import com.github.tvbox.osc.mobile.security.NativeIdentity;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import java.security.Signature;
import java.security.cert.CertificateFactory;
import java.security.cert.X509Certificate;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import kotlin.Pair;
import kotlin.Unit;
import kotlin.collections.ArraysKt___ArraysKt;
import kotlin.collections.CollectionsKt__CollectionsKt;
import kotlin.collections.CollectionsKt__IteratorsJVMKt;
import kotlin.collections.CollectionsKt___CollectionsKt;
import kotlin.collections.SetsKt__SetsKt;
import kotlin.io.ByteStreamsKt;
import kotlin.io.CloseableKt;
import kotlin.io.FilesKt__FileReadWriteKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.sequences.SequencesKt__SequencesKt;
import kotlin.sequences.SequencesKt___SequencesKt;
import kotlin.text.Charsets;
import kotlin.text.Regex;
import kotlin.text.StringsKt__StringsKt;
import org.json.JSONArray;
import org.json.JSONObject;

/** Recovered from the fixed Hotfix2 primary DEX; native identity stays external. */
public final class PluginPackageInstaller {
    public static final int $stable = 0;
    public static final PluginPackageInstaller INSTANCE = new PluginPackageInstaller();
    private static final int MAX_MANIFEST_SIZE = 0x800000;
    public static final long MAX_PACKAGE_SIZE = 0x10000000L;
    private static final int MAX_SIGNATURE_SIZE = 0x10000;
    private static Pair<String, JSONObject> cachedCatalog;

    public PluginPackageInstaller() {}

    public static boolean $r8$lambda$3HZx5hkC7yKIs9lZaLC8tVbWhbk(ZipEntry entry) {
        return validate$lambda$0$0(entry);
    }

    public static boolean $r8$lambda$8h6LuoY2nFrT7y5D2gALyc8aDZ4(File file) {
        if (!file.isFile()) return false;
        String name = file.getName();
        name.getClass();
        return name.endsWith(".koreplugin");
    }

    public static boolean $r8$lambda$eWqgorN12CqwHmnLcDS2m9uZ3P0(File incoming, File file) {
        if (!file.isFile()) return false;
        String name = file.getName();
        name.getClass();
        return name.endsWith(".koreplugin") && !Intrinsics.areEqual(file, incoming);
    }

    public static boolean $r8$lambda$omWLoyooc_Zw86pTI8H8fIX2zMA(String id, File file) {
        if (!file.isFile()) return false;
        String name = file.getName();
        name.getClass();
        if (!name.startsWith(new StringBuilder().append(id).append("-").toString())) return false;
        name = file.getName();
        name.getClass();
        return name.endsWith(".koreplugin");
    }

    public static CharSequence $r8$lambda$pSkL61P6IlG23ZiVxab9bSitKH8(byte value) {
        return String.format("%02x", Arrays.copyOf(new Object[] {Integer.valueOf(value & 255)}, 1));
    }

    public static final Validated validate(Context context, File file) {
        context.getClass();
        file.getClass();
        ZipFile zip = new ZipFile(file);
        Throwable zipFailure = null;
        try {
            java.util.Enumeration entries = zip.entries();
            entries.getClass();
            List<ZipEntry> content = SequencesKt___SequencesKt.toList(
                    SequencesKt___SequencesKt.filterNot(SequencesKt__SequencesKt.asSequence(
                            CollectionsKt__IteratorsJVMKt.iterator(entries)),
                            new $$ExternalSynthetic$kp$e2cd206275ff7c90c99c90ad3d3dea84()));
            ArrayList<String> names = new ArrayList<String>(content.size());
            for (ZipEntry entry : content) names.add(entry.getName());
            if (names.size() != CollectionsKt___CollectionsKt.toSet(names).size()) {
                throw new IllegalArgumentException("插件包含有重复文件");
            }
            if (!Intrinsics.areEqual(CollectionsKt___CollectionsKt.toSet(names),
                    SetsKt__SetsKt.setOf(new String[] {"plugin.json", "plugin.sig", "payload.kpg"}))) {
                throw new IllegalArgumentException("插件包结构无效");
            }
            long size = zip.getEntry("plugin.json").getSize();
            if (size < 1 || size > MAX_MANIFEST_SIZE) {
                throw new IllegalArgumentException("插件清单过大");
            }
            size = zip.getEntry("plugin.sig").getSize();
            if (size < 1 || size > MAX_SIGNATURE_SIZE) {
                throw new IllegalArgumentException("插件签名大小无效");
            }
            size = zip.getEntry("payload.kpg").getSize();
            if (size < 1 || size > MAX_PACKAGE_SIZE) {
                throw new IllegalArgumentException("插件载荷大小无效");
            }
            byte[] manifestBytes;
            InputStream manifestInput = zip.getInputStream(zip.getEntry("plugin.json"));
            Throwable manifestFailure = null;
            try {
                ByteArrayOutputStream output = new ByteArrayOutputStream();
                byte[] buffer = new byte[0x2000];
                int total = 0;
                while (true) {
                    int read = manifestInput.read(buffer);
                    if (read < 0) break;
                    total += read;
                    if (total > MAX_MANIFEST_SIZE) throw new IllegalArgumentException("插件清单过大");
                    output.write(buffer, 0, read);
                }
                manifestBytes = output.toByteArray();
            } catch (Throwable thrown) {
                manifestFailure = thrown;
                throw thrown;
            } finally {
                CloseableKt.closeFinally(manifestInput, manifestFailure);
            }
            if (manifestBytes.length > MAX_MANIFEST_SIZE) throw new IllegalArgumentException("插件清单过大");
            JSONObject manifest = new JSONObject(new String(manifestBytes, Charsets.UTF_8));
            int schema = manifest.getInt("schema");
            if (schema < 1 || schema > 2) throw new IllegalArgumentException("不支持的插件格式");
            if (!Intrinsics.areEqual(manifest.getString("applicationId"), "com.koreplay.ownapp")) {
                throw new IllegalArgumentException("插件不适用于此软件");
            }
            if (!Intrinsics.areEqual(manifest.getString("variant"), "universal")) {
                throw new IllegalArgumentException("插件与本体版本不匹配");
            }
            String id = manifest.getString("pluginId");
            id.getClass();
            if (!new Regex("[a-z][a-z0-9-]{0,39}").matches(id)) {
                throw new IllegalArgumentException("插件编号无效");
            }
            String version = manifest.optString("pluginVersion");
            version.getClass();
            if (!new Regex("[0-9]+\\.[0-9]+\\.[0-9]+|[0-9]+").matches(version)) {
                throw new IllegalArgumentException("插件版本无效");
            }
            if (!SetsKt__SetsKt.setOf(new String[] {"builtin", "extension"})
                    .contains(manifest.optString("kind", "builtin"))) {
                throw new IllegalArgumentException("不支持的插件类型");
            }
            if (manifest.optString("title").length() > 40 || manifest.optString("description").length() > 200) {
                throw new IllegalArgumentException("插件说明过长");
            }
            byte[] certificateBytes = Base64.decode(manifest.getString("signingCertificate"), 0);
            PluginPackageInstaller installer = INSTANCE;
            certificateBytes.getClass();
            byte[] certificateDigest = installer.sha(certificateBytes);
            certificateDigest.getClass();
            String certificateHash = installer.hex(certificateDigest);
            if (!Intrinsics.areEqual(certificateHash,
                    "dc00781f56d0d448d54a156594604a5866a254cd06b0a31bcf7164c2c504579d")) {
                throw new IllegalArgumentException("插件不是官方发行版本");
            }
            if (!Intrinsics.areEqual(manifest.getString("signerSha256"), certificateHash)) {
                throw new IllegalArgumentException("插件签发者信息无效");
            }
            java.security.cert.Certificate certificate = (X509Certificate) CertificateFactory.getInstance("X.509")
                    .generateCertificate(new ByteArrayInputStream(certificateBytes));
            certificate.getClass();
            // Preserve the original JCA receiver types within the primary DEX reference budget.
            java.security.Key publicKey = certificate.getPublicKey();
            Signature verifier = Signature.getInstance(Intrinsics.areEqual(
                    publicKey.getAlgorithm(), "EC") ? "SHA256withECDSA" : "SHA256withRSA");
            verifier.initVerify(certificate);
            verifier.update(manifestBytes);
            byte[] signature;
            InputStream signatureInput = zip.getInputStream(zip.getEntry("plugin.sig"));
            Throwable signatureFailure = null;
            try {
                signatureInput.getClass();
                signature = ByteStreamsKt.readBytes(signatureInput);
            } catch (Throwable thrown) {
                signatureFailure = thrown;
                throw thrown;
            } finally {
                CloseableKt.closeFinally(signatureInput, signatureFailure);
            }
            String abi = manifest.getJSONArray("abis").getString(0);
            byte[] manifestDigest = installer.sha(manifestBytes);
            manifestDigest.getClass();
            String manifestHash = installer.hex(manifestDigest);
            File tokenFile = new File(file.getParentFile(), new StringBuilder().append(".").append(id)
                    .append("-").append(abi).append(".token").toString());
            String storedToken;
            try {
                storedToken = tokenFile.isFile()
                        ? FilesKt__FileReadWriteKt.readText$default(tokenFile, null, 1, null) : null;
            } catch (Throwable ignored) {
                storedToken = null;
            }
            abi.getClass();
            byte[] token = NativeIdentity.INSTANCE.pluginToken(context, id, abi, manifestHash);
            if (storedToken == null || token == null || !Intrinsics.areEqual(storedToken, INSTANCE.hex(token))) {
                if (!verifier.verify(signature)) throw new IllegalArgumentException("插件签名无效");
                if (token != null) {
                    try {
                        FilesKt__FileReadWriteKt.writeText$default(tokenFile, INSTANCE.hex(token), null, 2, null);
                        Unit ignored = Unit.INSTANCE;
                    } catch (Throwable ignored) {
                    }
                }
            }
            String[] supported = Process.is64Bit() ? Build.SUPPORTED_64_BIT_ABIS : Build.SUPPORTED_32_BIT_ABIS;
            JSONArray abis = manifest.getJSONArray("abis");
            ArrayList<String> declaredAbis = new ArrayList<String>(abis.length());
            for (int i = 0; i < abis.length(); i++) declaredAbis.add(abis.getString(i));
            if (declaredAbis.size() != 1) {
                throw new IllegalArgumentException("请选择与设备匹配的插件版本");
            }
            supported.getClass();
            if (!ArraysKt___ArraysKt.contains(supported, CollectionsKt___CollectionsKt.single(declaredAbis))) {
                throw new IllegalArgumentException("请选择与设备匹配的插件版本");
            }
            JSONObject host = INSTANCE.hostCatalog(context);
            PluginCompatibility.INSTANCE.checkGuard$app_mobile(manifest, host, abi);
            String plainHash = manifest.getJSONObject("payload").getString("plainSha256");
            plainHash.getClass();
            byte[] payloadKey = NativeIdentity.INSTANCE.pluginKey(context, id, abi, plainHash, manifestBytes, signature);
            if (payloadKey == null) throw new IllegalArgumentException("插件不是官方发行版本");
            JSONObject payload = manifest.getJSONObject("payload");
            if (!Intrinsics.areEqual(payload.getString("path"), "payload.kpg")) {
                throw new IllegalArgumentException("插件载荷路径无效");
            }
            if (zip.getEntry("payload.kpg").getSize() != payload.getLong("size")) {
                throw new IllegalArgumentException("插件文件已损坏或被修改");
            }
            if (Base64.decode(payload.getString("iv"), 0).length != 12) {
                throw new IllegalArgumentException("插件加密信息无效");
            }
            JSONArray files = manifest.getJSONArray("files");
            if (files.length() <= 0) throw new IllegalArgumentException("插件没有可安装内容");
            HashSet<String> paths = new HashSet<String>();
            int fileCount = files.length();
            for (int i = 0; i < fileCount; i++) {
                JSONObject item = files.getJSONObject(i);
                String path = item.getString("path");
                path.getClass();
                boolean invalid = StringsKt__StringsKt.startsWith$default(path, '/', false, 2, null);
                if (!invalid) {
                    List<String> segments = StringsKt__StringsKt.split$default(path, new char[] {'/'}, false, 0, 6, null);
                    for (String segment : segments) {
                        if (Intrinsics.areEqual(segment, "..")) {
                            invalid = true;
                            break;
                        }
                    }
                }
                if (invalid || !paths.add(path)) throw new IllegalArgumentException("插件文件清单无效");
                if (item.getLong("size") < 0) throw new IllegalArgumentException("插件文件摘要无效");
                String hash = item.getString("sha256");
                hash.getClass();
                if (!new Regex("[0-9a-f]{64}").matches(hash)) {
                    throw new IllegalArgumentException("插件文件摘要无效");
                }
            }
            PluginCompatibility.check(manifest, host);
            return new Validated(manifest, payloadKey, manifestBytes, signature);
        } catch (Throwable thrown) {
            zipFailure = thrown;
            throw thrown;
        } finally {
            CloseableKt.closeFinally(zip, zipFailure);
        }
    }

    public static final boolean validate$lambda$0$0(ZipEntry entry) {
        return entry.isDirectory();
    }

    public final String hex(byte[] bytes) {
        return ArraysKt___ArraysKt.joinToString$default(bytes, "", null, null, 0, null,
                new $$ExternalSynthetic$kp$729212ffd217c2f72b6945b6732f13ee(), 30, null);
    }

    public final synchronized JSONObject hostCatalog(Context context) {
        File apk = new File(context.getApplicationInfo().sourceDir);
        String key = new StringBuilder().append(apk.getPath()).append(":").append(apk.length())
                .append(":").append(apk.lastModified()).toString();
        Pair<String, JSONObject> cached = cachedCatalog;
        if (cached != null) {
            String priorKey = cached.component1();
            JSONObject prior = cached.component2();
            if (Intrinsics.areEqual(priorKey, key)) return prior;
        }
        JSONObject catalog;
        ZipFile zip = new ZipFile(apk);
        Throwable zipFailure = null;
        try {
            String text;
            InputStream input = zip.getInputStream(zip.getEntry("assets/koreplay/protection.json"));
            Throwable inputFailure = null;
            try {
                input.getClass();
                text = new String(ByteStreamsKt.readBytes(input), Charsets.UTF_8);
            } catch (Throwable thrown) {
                inputFailure = thrown;
                throw thrown;
            } finally {
                CloseableKt.closeFinally(input, inputFailure);
            }
            catalog = new JSONObject(text);
        } catch (Throwable thrown) {
            zipFailure = thrown;
            throw thrown;
        } finally {
            CloseableKt.closeFinally(zip, zipFailure);
        }
        cachedCatalog = kotlin.TuplesKt.to(key, catalog);
        return catalog;
    }

    public final InstalledPlugin install(Context context, Uri uri) {
        context.getClass();
        uri.getClass();
        if (!NativeIdentity.INSTANCE.verify(context)) {
            okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m("本体发行签名校验失败");
            return null;
        }
        File directory = new File(context.getNoBackupFilesDir(), "plugins");
        if (!directory.isDirectory() && !directory.mkdirs()) {
            okio.$$ExternalSynthetic$kp$b9fadf21bdf53103713d4f881ce784bf.m("无法创建插件目录");
            return null;
        }
        File incoming = File.createTempFile("incoming-", ".koreplugin", directory);
        try {
            InputStream input = context.getContentResolver().openInputStream(uri);
            if (input == null) throw new IllegalStateException("无法读取插件文件");
            Throwable inputFailure = null;
            try {
                FileOutputStream output = new FileOutputStream(incoming);
                Throwable outputFailure = null;
                try {
                    byte[] buffer = new byte[0x10000];
                    long total = 0;
                    while (true) {
                        int read = input.read(buffer);
                        if (read < 0) break;
                        total += read;
                        if (total > MAX_PACKAGE_SIZE) throw new IllegalArgumentException("插件文件过大");
                        output.write(buffer, 0, read);
                    }
                    output.getFD().sync();
                    Unit ignored = Unit.INSTANCE;
                } catch (Throwable thrown) {
                    outputFailure = thrown;
                    throw thrown;
                } finally {
                    CloseableKt.closeFinally(output, outputFailure);
                }
            } catch (Throwable thrown) {
                inputFailure = thrown;
                throw thrown;
            } finally {
                CloseableKt.closeFinally(input, inputFailure);
            }
            incoming.getClass();
            JSONObject manifest = validate(context, incoming).getManifest();
            ZipFile zip = new ZipFile(incoming);
            Throwable zipFailure = null;
            try {
                JSONObject payload = manifest.getJSONObject("payload");
                InputStream payloadInput = zip.getInputStream(zip.getEntry("payload.kpg"));
                Throwable payloadFailure = null;
                try {
                    payloadInput.getClass();
                    long size = payload.getLong("size");
                    String hash = payload.getString("sha256");
                    hash.getClass();
                    INSTANCE.verifyIncomingPayload$app_mobile(payloadInput, size, hash);
                } catch (Throwable thrown) {
                    payloadFailure = thrown;
                    throw thrown;
                } finally {
                    CloseableKt.closeFinally(payloadInput, payloadFailure);
                }
            } catch (Throwable thrown) {
                zipFailure = thrown;
                throw thrown;
            } finally {
                CloseableKt.closeFinally(zip, zipFailure);
            }
            File[] installed = directory.listFiles(new $$ExternalSynthetic$kp$70546b2f546533a4b722d1e90f420040(incoming));
            if (installed != null) {
                for (File priorFile : installed) {
                    JSONObject prior;
                    try {
                        priorFile.getClass();
                        prior = validate(context, priorFile).getManifest();
                    } catch (Throwable ignored) {
                        prior = null;
                    }
                    if (prior == null) continue;
                    if (!Intrinsics.areEqual(prior.getString("pluginId"), manifest.getString("pluginId"))) {
                        PluginCompatibility.checkPair(manifest, prior);
                        PluginCompatibility.checkPair(prior, manifest);
                    }
                }
            }
            String id = manifest.getString("pluginId");
            String abi = manifest.getJSONArray("abis").getString(0);
            File target = new File(directory, new StringBuilder().append(id).append("-").append(abi)
                    .append(".koreplugin").toString());
            Files.move(incoming.toPath(), target.toPath(), StandardCopyOption.REPLACE_EXISTING);
            Log.i("PluginInstaller", new StringBuilder().append("Installed ").append(id).append(" (")
                    .append(abi).append(")").toString());
            id.getClass();
            abi.getClass();
            String version = manifest.optString("pluginVersion", "未知");
            version.getClass();
            boolean extension = Intrinsics.areEqual(manifest.optString("kind"), "extension");
            String title = manifest.optString("title");
            if (StringsKt__StringsKt.isBlank(title)) title = id;
            title.getClass();
            String description = manifest.optString("description");
            description.getClass();
            return new InstalledPlugin(id, abi, version, target, extension, title, description);
        } finally {
            if (incoming.exists()) incoming.delete();
        }
    }

    public final List<InstalledPlugin> installedPlugins(Context context) {
        context.getClass();
        File directory = new File(context.getNoBackupFilesDir(), "plugins");
        File[] files = directory.listFiles(new $$ExternalSynthetic$kp$74f77e2b7a7f1b1829fdc70b050f7356());
        if (files == null) return CollectionsKt__CollectionsKt.emptyList();
        ArrayList<InstalledPlugin> result = new ArrayList<InstalledPlugin>();
        for (File file : files) {
            InstalledPlugin installed;
            try {
                file.getClass();
                JSONObject manifest = validate(context, file).getManifest();
                String id = manifest.getString("pluginId");
                String abi = manifest.getJSONArray("abis").getString(0);
                if (!Intrinsics.areEqual(file.getName(), new StringBuilder().append(id).append("-")
                        .append(abi).append(".koreplugin").toString())) {
                    throw new IllegalArgumentException("Failed requirement.");
                }
                id.getClass();
                abi.getClass();
                String version = manifest.optString("pluginVersion", "未知");
                version.getClass();
                boolean extension = Intrinsics.areEqual(manifest.optString("kind"), "extension");
                String title = manifest.optString("title");
                if (StringsKt__StringsKt.isBlank(title)) title = id;
                title.getClass();
                String description = manifest.optString("description");
                description.getClass();
                installed = new InstalledPlugin(id, abi, version, file, extension, title, description);
            } catch (Throwable ignored) {
                installed = null;
            }
            if (installed != null) result.add(installed);
        }
        List<InstalledPlugin> sorted = CollectionsKt___CollectionsKt.sortedWith(result,
                new PluginPackageInstaller$installedPlugins$$inlined$sortedBy$1());
        return sorted != null ? sorted : CollectionsKt__CollectionsKt.<InstalledPlugin>emptyList();
    }

    public final byte[] sha(byte[] bytes) {
        return MessageDigest.getInstance("SHA-256").digest(bytes);
    }

    public final boolean uninstall(Context context, String id) {
        context.getClass();
        id.getClass();
        if (!new Regex("[a-z][a-z0-9-]{0,39}").matches(id)) {
            coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637.m("插件编号无效");
            return false;
        }
        File directory = new File(context.getNoBackupFilesDir(), "plugins");
        File[] files = directory.listFiles(new $$ExternalSynthetic$kp$f7e65cb3504b8bc72f03d59914fc822e(id));
        if (files == null) return true;
        for (File file : files) if (!file.delete()) return false;
        return true;
    }

    public final void verifyIncomingPayload$app_mobile(InputStream input, long expectedSize, String expectedHash) {
        input.getClass();
        expectedHash.getClass();
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        byte[] buffer = new byte[0x10000];
        long total = 0;
        while (true) {
            int read = input.read(buffer);
            if (read < 0) break;
            total += read;
            if (total > expectedSize) {
                coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637.m("插件载荷长度异常，请重新下载");
                return;
            }
            digest.update(buffer, 0, read);
        }
        if (total == expectedSize) {
            byte[] bytes = digest.digest();
            bytes.getClass();
            if (Intrinsics.areEqual(hex(bytes), expectedHash)) return;
        }
        coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637.m("插件文件校验失败，请重新下载后再安装");
    }

    public static final class Validated {
        public static final int $stable = 8;
        private final JSONObject manifest;
        private final byte[] manifestBytes;
        private final byte[] payloadKey;
        private final byte[] signature;

        static {}

        public Validated(JSONObject manifest, byte[] payloadKey, byte[] manifestBytes, byte[] signature) {
            manifest.getClass();
            payloadKey.getClass();
            manifestBytes.getClass();
            signature.getClass();
            this.manifest = manifest;
            this.payloadKey = payloadKey;
            this.manifestBytes = manifestBytes;
            this.signature = signature;
        }

        public final JSONObject getManifest() { return manifest; }
        public final byte[] getManifestBytes() { return manifestBytes; }
        public final byte[] getPayloadKey() { return payloadKey; }
        public final byte[] getSignature() { return signature; }
    }

    public static final class InstalledPlugin {
        public static final int $stable = 8;
        private final String abi;
        private final String description;
        private final boolean extension;
        private final File file;
        private final String id;
        private final String title;
        private final String version;

        static {}

        public InstalledPlugin(String id, String abi, String version, File file, boolean extension,
                String title, String description) {
            id.getClass();
            abi.getClass();
            version.getClass();
            file.getClass();
            title.getClass();
            description.getClass();
            this.id = id;
            this.abi = abi;
            this.version = version;
            this.file = file;
            this.extension = extension;
            this.title = title;
            this.description = description;
        }

        @Override public boolean equals(Object other) {
            if (this == other) return true;
            if (!(other instanceof InstalledPlugin)) return false;
            InstalledPlugin plugin = (InstalledPlugin) other;
            return Intrinsics.areEqual(id, plugin.id) && Intrinsics.areEqual(abi, plugin.abi)
                    && Intrinsics.areEqual(version, plugin.version) && Intrinsics.areEqual(file, plugin.file)
                    && extension == plugin.extension && Intrinsics.areEqual(title, plugin.title)
                    && Intrinsics.areEqual(description, plugin.description);
        }

        public final String getDescription() { return description; }
        public final boolean getExtension() { return extension; }
        public final String getId() { return id; }
        public final String getTitle() { return title; }
        public final String getVersion() { return version; }

        @Override public int hashCode() {
            int hash = id.hashCode();
            hash = hash * 31 + abi.hashCode();
            hash = hash * 31 + version.hashCode();
            hash = hash * 31 + file.hashCode();
            hash = hash * 31 + Boolean.hashCode(extension);
            hash = hash * 31 + title.hashCode();
            return hash * 31 + description.hashCode();
        }

        @Override public String toString() {
            return new StringBuilder("InstalledPlugin(id=").append(id).append(", abi=").append(abi)
                    .append(", version=").append(version).append(", file=").append(file)
                    .append(", extension=").append(extension).append(", title=").append(title)
                    .append(", description=").append(description).append(")").toString();
        }
    }
}
