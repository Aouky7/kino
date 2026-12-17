package com.github.tvbox.osc.mobile.data;

import com.koreplay.sourceconfig.ApiLineCodec;
import com.orhanobut.hawk.Hawk;
import java.util.ArrayList;
import java.util.List;
import kotlin.jvm.functions.Function1;

/**
 * Hawk-backed storage for the user-editable API source list.
 *
 * <p>This is the adapter that replaces the two inline preference bodies of
 * {@code ApiConfigViewModel}: {@link #readLines()} returns the normalised list and
 * {@link #apply(Function1)} runs an in-place mutation and writes it back. The key and the
 * read-mutate-write order are preserved; the caller keeps its {@code refresh()} side effect.
 */
public final class ApiLineStore {

    /** Existing preference key; changing it would orphan every stored source list. */
    public static final String KEY = "api_line_list";

    private ApiLineStore() {
    }

    /** Stored list without blank entries, mutable for the caller. */
    public static List readLines() {
        Object stored = Hawk.get(KEY, new ArrayList());
        return ApiLineCodec.read((List) stored);
    }

    /**
     * Applies an in-place mutation and persists the result.
     *
     * <p>The shipped bytecode ignores the lambda's return value and copies the same list it
     * passed in, so a mutation is required to take effect.
     */
    public static void apply(Function1 transform) {
        List lines = readLines();
        transform.invoke(lines);
        Hawk.put(KEY, new ArrayList(lines));
    }
}
