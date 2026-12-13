package com.github.tvbox.osc.event;

import com.github.tvbox.osc.bean.AbsXml;
import core.search.fixture.SearchBridge;

/** Event-boundary double: the issued core DEX posts RefreshEvent, the host DEX owns the real class. */
public class RefreshEvent {
    private final int code;
    private final Object obj;

    public RefreshEvent(int code, Object obj) {
        this.code = code;
        this.obj = obj;
        if (obj instanceof AbsXml) SearchBridge.lastResult = (AbsXml) obj;
    }

    public int getCode() { return code; }

    public Object getObj() { return obj; }
}
