// Compile-only declaration; never include in a runtime artifact.
// The constructor parameter type is the real owner type: it decides the
// emitted <init> descriptor, which must match the shipped class. The shape
// shim (SourceViewModelShape.java) provides that type to the stub pass only.
package com.github.tvbox.osc.viewmodel;

import com.github.tvbox.osc.bean.AbsJson;
import com.google.gson.reflect.TypeToken;

public class SourceViewModel$27 extends TypeToken<AbsJson> {
    public SourceViewModel$27(SourceViewModel owner) { }
}
