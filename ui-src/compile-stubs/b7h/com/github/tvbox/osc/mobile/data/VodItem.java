// Compile-only declaration; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.data;

/**
 * Compile-only stub for the shipped {@code VodItem} model, in the phase B variant.
 *
 * <p>The search main chain builds one item per video, so this copy adds the released twelve
 * argument constructor. It lives beside the build.13 stub rather than replacing it because the
 * {@code SearchUiState} compile only needs the type and keeps the build.13 stub list frozen; the
 * two copies are never compiled together.
 */
public final class VodItem {

    private VodItem() {
    }

    public VodItem(String id, String name, String pic, String note, int year, String type,
            String area, String sourceKey, String tag, String yearText, String action,
            VodStyle style) {
        throw new AssertionError("compile stub");
    }
}
