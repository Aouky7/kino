// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

/**
 * Compile-only mirror of the shipped local-script record; the batch only passes one through to
 * the continuation it launches.
 */
public final class LocalScriptSourceStore$Record {

    public LocalScriptSourceStore$Record(String id, String name, String key, String path,
            String type, String apiUrl, Integer siteType, String ext, String digest,
            String updatedAt) {
        throw new AssertionError("compile stub");
    }
}
