package com.github.tvbox.osc.util;

import com.github.tvbox.osc.base.App;
import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.HashMap;
import java.util.Map;

public class EpgUtil {

    private static Map<String, String[]> channels;

    public static void init() {
        index();
    }

    // 首次直播查询才解析；完整构建后再发布，资源缺失时不要每次换台都重读。
    private static synchronized Map<String, String[]> index() {
        if (channels != null) return channels;
        App app = App.getInstance();
        if (app == null) return Collections.emptyMap();
        try (Reader input = new InputStreamReader(app.getAssets().open("epg_data.json"), StandardCharsets.UTF_8)) {
            channels = parseIndex(input);
        } catch (IOException | RuntimeException e) {
            channels = Collections.emptyMap();
        }
        return channels;
    }

    static Map<String, String[]> parseIndex(Reader input) {
        JsonElement root = new Gson().fromJson(input, JsonElement.class);
        if (root == null || !root.isJsonObject()) return Collections.emptyMap();
        JsonElement entries = root.getAsJsonObject().get("epgs");
        if (entries == null || !entries.isJsonArray()) return Collections.emptyMap();
        Map<String, String[]> result = new HashMap<>();
        for (JsonElement entry : entries.getAsJsonArray()) {
            if (!entry.isJsonObject()) continue;
            JsonObject obj = entry.getAsJsonObject();
            JsonElement name = obj.get("name"), logo = obj.get("logo"), id = obj.get("epgid");
            if (name == null || !name.isJsonPrimitive() || logo == null || !logo.isJsonPrimitive()
                    || id == null || !id.isJsonPrimitive()) continue;
            String[] info = {logo.getAsString(), id.getAsString()};
            for (String alias : name.getAsString().split(",")) {
                String key = alias.trim();
                if (!key.isEmpty()) result.put(key, info);
            }
        }
        return result;
    }

    public static String[] getEpgInfo(String channelName) {
        if (channelName == null || channelName.isEmpty()) return null;
        String[] info = index().get(channelName);
        return info == null ? null : info.clone();
    }
}
