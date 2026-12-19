// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

import java.io.File;

public final class FileUtils {
    private FileUtils() { }

    public static void copyFile(File source, File target) { throw new AssertionError("compile-only"); }
    public static void saveCache(File file, String text) { throw new AssertionError("compile-only"); }
    public static String getRootPath() { throw new AssertionError("compile-only"); }
    public static String readFileToString(String path, String charset) { throw new AssertionError("compile-only"); }
}
