package com.github.tvbox.osc.mobile.plugins.manager;

import com.koreplay.plugins.open.OpenPluginLoader;
import com.koreplay.plugins.open.OpenPlayers;
import java.io.BufferedReader;
import java.io.ByteArrayInputStream;
import java.io.InputStreamReader;
import java.util.Base64;
import java.util.Collections;
import java.util.HashSet;
import java.util.Iterator;
import java.util.Map;
import java.util.Set;
import java.util.zip.GZIPInputStream;
import kotlin.Unit;
import kotlin.collections.CollectionsKt___CollectionsKt;
import kotlin.io.CloseableKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.ranges.RangesKt___RangesKt;
import kotlin.sequences.Sequence;
import kotlin.sequences.SequencesKt___SequencesKt;
import kotlin.text.Charsets;
import org.json.JSONArray;
import org.json.JSONObject;

/** Recovered from the fixed Hotfix2 classes2.dex; external validation stays external. */
public final class PluginCompatibility {
    public static final int $stable = 0;
    public static final PluginCompatibility INSTANCE = new PluginCompatibility();
    private static final Map<String, Set<String>> decoded =
            Collections.synchronizedMap(new PluginCompatibility$decoded$1());

    public PluginCompatibility() {}

    public static final void check(JSONObject plugin, JSONObject host) {
        plugin.getClass();
        host.getClass();
        if (plugin.getInt("schema") != 2) {
            coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637.m(
                    "此插件为旧测试格式，请更新一次插件；新版支持保留插件升级本体");
            return;
        }
        JSONObject system = host.getJSONObject("pluginSystem");
        if (system.getInt("schema") != 2) {
            coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637.m(
                    "请更新本体以支持此插件格式");
            return;
        }
        JSONObject compatibility = plugin.getJSONObject("compatibility");
        int min = compatibility.getInt("hostApiMin");
        int max = compatibility.getInt("hostApiMax");
        if (min <= 0 || max < min) {
            coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637.m(
                    "插件接口与本体不兼容，请更新本体或此插件");
            return;
        }
        int api = system.getInt("hostApi");
        if (min > api || api > max) {
            coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637.m(
                    "插件接口与本体不兼容，请更新本体或此插件");
            return;
        }
        OpenPluginLoader.checkApi(plugin, system);
        String id = plugin.getString("pluginId");
        String key = compatibility.getString("keyId");
        if (!Intrinsics.areEqual(key, system.getString("keyId"))) {
            coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637.m(
                    "此插件使用了不受支持的加密密钥版本");
            return;
        }
        PluginCompatibility checker = INSTANCE;
        String required = compatibility.getJSONObject("imports").optString("host");
        String available = system.getString("exports");
        available.getClass();
        checker.checkSymbols(required, available, "插件需要的本体接口不可用，请更新此插件或本体");
        required = system.getJSONObject("imports").optString(id);
        available = compatibility.getString("exports");
        available.getClass();
        checker.checkSymbols(required, available, "插件缺少本体需要的接口，请更新此插件");
        required = compatibility.optString("resources");
        available = system.optString("resources");
        available.getClass();
        checker.checkSymbols(required, available, "插件需要的界面资源不可用，请更新此插件或本体");
    }

    public static final void checkPair(JSONObject first, JSONObject second) {
        OpenPlayers.validatePair(first, second);
        first.getClass();
        second.getClass();
        JSONObject imports = first.getJSONObject("compatibility").getJSONObject("imports");
        String required = imports.optString(second.getString("pluginId"));
        PluginCompatibility checker = INSTANCE;
        String available = second.getJSONObject("compatibility").getString("exports");
        available.getClass();
        String firstId = first.getString("pluginId");
        String secondId = second.getString("pluginId");
        String message = new StringBuilder().append(firstId).append(" 与 ").append(secondId)
                .append(" 插件接口不兼容，请更新受影响的插件").toString();
        checker.checkSymbols(required, available, message);
    }

    public final void checkGuard$app_mobile(JSONObject plugin, JSONObject host, String abi) {
        plugin.getClass();
        host.getClass();
        abi.getClass();
        String path = new StringBuilder("lib/").append(abi).append("/libmobile_guard.so").toString();
        JSONArray files = host.getJSONArray("files");
        Sequence indices = CollectionsKt___CollectionsKt.asSequence(
                RangesKt___RangesKt.until(0, files.length()));
        Sequence mapped = SequencesKt___SequencesKt.map(indices,
                new PluginCompatibility$checkGuard$guard$1(files));
        Iterator iterator = mapped.iterator();
        JSONObject guard = null;
        while (iterator.hasNext()) {
            Object item = iterator.next();
            JSONObject file = (JSONObject) item;
            if (Intrinsics.areEqual(file.getString("path"), path)) {
                guard = (JSONObject) item;
                break;
            }
        }
        if (guard != null && Intrinsics.areEqual(guard.getString("sha256"),
                plugin.getString("guardSha256"))) {
            return;
        }
        dev.chrisbanes.haze.glass.$$ExternalSynthetic$kp$9f9fe45c663db4057686b11ba15b4c25.m(
                plugin.getString("pluginId"),
                " 插件与当前本体的原生库不匹配，请从同一发布页选择对应架构的插件");
    }

    public final void checkSymbols(String required, String available, String message) {
        if (required == null || ((CharSequence) required).length() == 0) return;
        Set exports = symbols(available);
        Set imports = symbols(required);
        if (exports.containsAll(imports)) return;
        kotlin.random.$$ExternalSynthetic$kp$50bb63f2296f76baadca87b9cd177708.m(message);
    }

    public final Set decode(String encoded) {
        if (encoded.length() > 0x800000) {
            coil3.$$ExternalSynthetic$kp$41e302a04a68f408d323fcdbd9699637.m("插件接口信息过大");
            return null;
        }
        HashSet result = new HashSet();
        BufferedReader reader = new BufferedReader(new InputStreamReader(new GZIPInputStream(
                new ByteArrayInputStream(Base64.getDecoder().decode(encoded))), Charsets.UTF_8), 0x2000);
        Throwable failure = null;
        try {
            long characters = 0;
            while (true) {
                String line = reader.readLine();
                if (line == null) break;
                characters += (long) (line.length() + 1);
                if (characters > 0x4000000L || result.size() >= 1000000) {
                    throw new IllegalArgumentException("插件接口信息过大");
                }
                if (((CharSequence) line).length() > 0) result.add(line);
            }
            Unit ignored = Unit.INSTANCE;
        } catch (Throwable thrown) {
            failure = thrown;
            throw thrown;
        } finally {
            CloseableKt.closeFinally(reader, failure);
        }
        return result;
    }

    public final Set symbols(String encoded) {
        Map<String, Set<String>> cache = decoded;
        Set cached = cache.get(encoded);
        if (cached != null) return cached;
        Set result = decode(encoded);
        cache.getClass();
        cache.put(encoded, result);
        return result;
    }
}
