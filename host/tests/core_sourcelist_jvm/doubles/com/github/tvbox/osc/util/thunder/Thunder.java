package com.github.tvbox.osc.util.thunder;

import android.content.Context;
import com.github.tvbox.osc.bean.Movie;
import core.sourcelist.fixture.ListBridge;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Out-of-seam double for the Thunder (thunder:// / ed2k:// / magnet:) playback helper.
 *
 * {@code SourceViewModel.checkThunder} treats Thunder as a provider it cannot migrate yet, so the
 * real implementation still needs a device, a download engine and a player process. This double
 * lives in the harness source folder, which precedes the DEX jar on the classpath, so the replay
 * drives the callback deterministically instead of starting a player. Thunder is therefore NOT a
 * verified target class: its origin is recorded separately as a shadowed dependency.
 */
public final class Thunder {
    private Thunder() { }

    public interface ThunderCallback {
        void list(Map list);

        void status(int code, String message);
    }

    public static boolean isSupportUrl(String url) {
        ListBridge.event("thunder.isSupportUrl:" + url);
        return ListBridge.thunderSupport != null && ListBridge.thunderSupport.booleanValue();
    }

    public static void parse(Context context, Movie.Video.UrlBean urlBean, ThunderCallback callback) {
        ListBridge.event("thunder.parse:" + (urlBean == null ? "null"
                : (urlBean.infoList == null ? -1 : urlBean.infoList.size())));
        if (ListBridge.thunderParseThrows) {
            throw new IllegalStateException("fixture-thunder-parse-failure");
        }
        if ("list".equals(ListBridge.thunderCallback)) {
            callback.list(entries());
        } else if ("status".equals(ListBridge.thunderCallback)) {
            callback.status(ListBridge.thunderStatusCode, ListBridge.thunderStatusMessage);
        }
    }

    /** "index=urls,index=urls" -> an ordered index map, the shape {@code $26.list} iterates. */
    private static Map entries() {
        Map<Integer, String> result = new LinkedHashMap<Integer, String>();
        String spec = ListBridge.thunderListSpec;
        if (spec == null || spec.length() == 0) return result;
        for (String part : spec.split(",")) {
            int split = part.indexOf('=');
            if (split <= 0) continue;
            result.put(Integer.valueOf(part.substring(0, split)), part.substring(split + 1));
        }
        return result;
    }
}
