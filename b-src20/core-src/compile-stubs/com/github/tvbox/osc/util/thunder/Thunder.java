// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util.thunder;

import android.content.Context;
import com.github.tvbox.osc.bean.Movie$Video$UrlBean;
import java.util.Map;

public abstract class Thunder {
    public interface ThunderCallback {
        void list(Map data);
        void status(int code, String msg);
    }

    public static boolean isSupportUrl(String url) { throw new AssertionError("compile-only"); }

    public static void parse(Context context, Movie$Video$UrlBean urlBean, ThunderCallback callback) {
        throw new AssertionError("compile-only");
    }
}
