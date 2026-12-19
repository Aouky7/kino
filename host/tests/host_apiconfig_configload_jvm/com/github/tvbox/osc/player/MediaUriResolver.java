// B5a harness double: deterministic relative resolution with a call log.
//
// Only the arguments matter for the replay contract, so the double resolves `.` and
// `..` against the base path deterministically instead of emulating every scheme.
package com.github.tvbox.osc.player;

import java.util.ArrayList;
import java.util.List;

public final class MediaUriResolver {
    public static final List<String> calls = new ArrayList<String>();

    private MediaUriResolver() { }

    public static void reset() { calls.clear(); }

    public static String resolve(String base, String relative) {
        calls.add("resolve:" + base + ":" + relative);
        if (base == null) return relative;
        int cut = base.lastIndexOf('/');
        String directory = cut < 0 ? base : base.substring(0, cut + 1);
        String resolved;
        if ("./".equals(relative)) {
            resolved = directory;
        } else if ("../".equals(relative)) {
            String trimmed = directory.endsWith("/")
                    ? directory.substring(0, directory.length() - 1) : directory;
            int cut2 = trimmed.lastIndexOf('/');
            resolved = cut2 < 0 ? trimmed : trimmed.substring(0, cut2 + 1);
        } else {
            resolved = directory + relative;
        }
        calls.add("resolved:" + resolved);
        return resolved;
    }
}
