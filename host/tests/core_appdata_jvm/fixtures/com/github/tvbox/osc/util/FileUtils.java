package com.github.tvbox.osc.util;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;

import fixture.Trace;

/**
 * Copy double with the shipped read/write loop: the frozen class exposes OkHttp types in
 * other method signatures, so the JVM replay shadows it and keeps the copy path it uses.
 */
public final class FileUtils {
    private FileUtils() { }

    public static void copyFile(File source, File target) {
        Trace.event("fileutils.copy:" + source.getName() + "->" + target.getName());
        InputStream in = null;
        OutputStream out = null;
        try {
            in = new FileInputStream(source);
            out = new FileOutputStream(target);
            byte[] buffer = new byte[1024];
            int count;
            while ((count = in.read(buffer)) > 0) {
                out.write(buffer, 0, count);
            }
            in.close();
            out.close();
        } catch (IOException error) {
            close(in);
            close(out);
            throw new IllegalStateException(error.getClass().getName() + ": " + error.getMessage(), error);
        }
    }

    private static void close(Object stream) {
        try {
            if (stream instanceof InputStream) {
                ((InputStream) stream).close();
            } else if (stream instanceof OutputStream) {
                ((OutputStream) stream).close();
            }
        } catch (IOException ignored) {
            // The shipped copy reports the copy failure, not a close failure.
        }
    }
}
