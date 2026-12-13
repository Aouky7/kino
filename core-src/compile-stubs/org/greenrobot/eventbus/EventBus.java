// Compile-only declaration; never include in a runtime artifact.
package org.greenrobot.eventbus;

public class EventBus {
    public static EventBus getDefault() { throw new AssertionError("compile-only"); }
    public void post(Object event) { throw new AssertionError("compile-only"); }
}
