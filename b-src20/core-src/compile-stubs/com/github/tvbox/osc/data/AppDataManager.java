// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.data;

public class AppDataManager {
    public static AppDataBase get() { throw new AssertionError("compile-only"); }
}
