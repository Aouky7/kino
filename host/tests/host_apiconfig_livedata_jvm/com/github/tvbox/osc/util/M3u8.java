// B5b harness double: an ad rule is any line containing "ad" (deterministic and recorded).
package com.github.tvbox.osc.util;

public final class M3u8 {
    private M3u8() { }

    public static boolean isAd(String line) {
        return line != null && line.contains("ad");
    }
}
