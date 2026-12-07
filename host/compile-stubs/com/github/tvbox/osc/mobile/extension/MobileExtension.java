// Compile-only ABI fixture; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.extension;
public interface MobileExtension {
    void register(ExtensionRegistry registry);
}
