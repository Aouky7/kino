// Source owner interface for the home recommendation callback (B1a compile input).
// The shipped interface is frozen; this declaration exists so the B1a inner
// classes and getHomeRecList can be compiled against the same ABI.
package com.github.tvbox.osc.viewmodel;

import java.util.List;

public interface SourceViewModel$HomeRecCallback {
    void done(List list);
}
