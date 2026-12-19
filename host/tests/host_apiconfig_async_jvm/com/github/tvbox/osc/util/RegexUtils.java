// B5a harness double: real java.util.regex compilation with a call log.
package com.github.tvbox.osc.util;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;

public final class RegexUtils {
    public static final List<String> calls = new ArrayList<String>();

    private RegexUtils() { }

    public static void reset() { calls.clear(); }

    public static Pattern getPattern(String regex) {
        calls.add("getPattern:" + regex);
        return Pattern.compile(regex);
    }

    public static Pattern getPattern(String regex, int flags) {
        calls.add("getPattern:" + regex + ":" + flags);
        return Pattern.compile(regex, flags);
    }
}
