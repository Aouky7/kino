// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.util;

import java.util.regex.Pattern;

public abstract class RegexUtils {
    public static Pattern getPattern(String regex) { throw new AssertionError("compile-only"); }
}
