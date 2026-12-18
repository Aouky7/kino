// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

import java.util.ArrayList;
import java.util.List;

public final class HistoryHelper {
    private HistoryHelper() { }

    public static String buildApiLine(String name, String url) {
        throw new AssertionError("compile-only");
    }
    public static String getApiLineUrl(String line) { throw new AssertionError("compile-only"); }
    public static String getApiLineName(String line) { throw new AssertionError("compile-only"); }
    public static ArrayList mergeApiLines(List stored, List added) {
        throw new AssertionError("compile-only");
    }
    public static void clearApiLineList() { throw new AssertionError("compile-only"); }
    public static void setApiHistory(String url) { throw new AssertionError("compile-only"); }
    public static void setLiveApiHistory(String url) { throw new AssertionError("compile-only"); }
}
