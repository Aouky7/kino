// B5e harness double: records the config cache writes instead of touching the store.
package com.github.tvbox.osc.util;

import java.io.File;
import java.util.ArrayList;
import java.util.List;

public final class FileUtils {
    public static final List<String> calls = new ArrayList<String>();

    private FileUtils() { }

    public static void reset() {
        calls.clear();
    }

    public static void copyFile(File source, File target) {
        calls.add("copyFile:" + source.getName() + "->" + target.getName());
    }

    public static void saveCache(File file, String text) {
        calls.add("saveCache:" + file.getName() + ":" + text.length());
    }
}
