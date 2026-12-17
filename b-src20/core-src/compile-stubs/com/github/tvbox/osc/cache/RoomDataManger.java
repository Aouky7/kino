// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.cache;

import com.github.tvbox.osc.bean.VodInfo;
import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;

public abstract class RoomDataManger {
    public static Gson getVodInfoGson() { throw new AssertionError("compile-only"); }
    public static String getVodRecordName(VodInfo info) { throw new AssertionError("compile-only"); }
}
