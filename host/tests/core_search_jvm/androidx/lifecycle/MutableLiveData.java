package androidx.lifecycle;

import com.github.tvbox.osc.bean.AbsXml;
import core.search.fixture.SearchBridge;

public class MutableLiveData<T> {
    private T value;

    public MutableLiveData() { }

    public MutableLiveData(T initial) { this.value = initial; }

    public void postValue(T value) {
        this.value = value;
        if (value instanceof AbsXml) SearchBridge.lastResult = (AbsXml) value;
        SearchBridge.event("postValue:" + describe(value));
    }

    public void setValue(T value) {
        this.value = value;
        if (value instanceof AbsXml) SearchBridge.lastResult = (AbsXml) value;
        SearchBridge.event("setValue:" + describe(value));
    }

    public T getValue() { return value; }

    static String describe(Object value) {
        return value == null ? "null" : value.getClass().getName();
    }
}
