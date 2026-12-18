// B5c1 harness double: replaceCache falls back to a plain copy.
package com.github.tvbox.osc.util;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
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
        try {
            if (target.getParentFile() != null) target.getParentFile().mkdirs();
            Files.write(target.toPath(), Files.readAllBytes(source.toPath()));
        } catch (IOException failure) {
            throw new RuntimeException(failure);
        }
    }
}
