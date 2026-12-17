// Compile-only declaration; never include in a runtime artifact.
// The constructor parameter types are the real owner types: they decide the
// emitted <init> descriptor, which must match the shipped class. The shape
// shim (SourceViewModelShape.java) provides that type to the stub pass only.
package com.github.tvbox.osc.viewmodel;

import androidx.lifecycle.MutableLiveData;
import com.github.tvbox.osc.bean.AbsXml;

public class SourceViewModel$28 implements Runnable {
    public SourceViewModel$28(SourceViewModel owner, MutableLiveData result, AbsXml absXml) { }
    public void run() { }
}
