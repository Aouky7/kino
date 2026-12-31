package com.github.catvod.crawler.js;

import com.whl.quickjs.wrapper.JSCallFunction;
import com.whl.quickjs.wrapper.JSFunction;
import com.whl.quickjs.wrapper.JSObject;

import org.junit.Test;

import java.lang.reflect.InvocationHandler;
import java.lang.reflect.Proxy;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;

import static org.junit.Assert.*;

public class QuickJsBridgeTest {
    @Test public void arrayBufferBytesAreNotConvertedToAnObjectName() {
        byte[] data = {0, 127, -128, -1};
        assertArrayEquals(data, JsFile.toBytes(data));
        assertArrayEquals(new byte[]{65}, JsFile.toBytes("A"));
    }

    @Test public void promiseHandlersOutliveReleasedJavaHandles() throws Exception {
        AtomicInteger released = new AtomicInteger();
        AtomicReference<Object[]> handlers = new AtomicReference<>();
        JSFunction then = mock(JSFunction.class, (proxy, method, args) -> {
            if (method.getName().equals("callVoid")) handlers.set((Object[]) args[0]);
            else if (method.getName().equals("release")) released.incrementAndGet();
            else throw new AssertionError(method);
            return null;
        });
        JSObject promise = mock(JSObject.class, (proxy, method, args) -> {
            if (method.getName().equals("getJSFunction") && "then".equals(args[0])) return then;
            if (method.getName().equals("release")) return released.incrementAndGet();
            throw new AssertionError(method);
        });
        JSFunction fn = mock(JSFunction.class, (proxy, method, args) -> {
            if (method.getName().equals("call")) return promise;
            if (method.getName().equals("release")) return released.incrementAndGet();
            throw new AssertionError(method);
        });
        JSObject spider = mock(JSObject.class, (proxy, method, args) -> fn);
        Async.Result result = Async.run(spider, "home", new Object[0]);
        assertEquals(3, released.get());
        assertEquals(2, handlers.get().length);
        assertThrows(TimeoutException.class, () -> result.get(0, TimeUnit.SECONDS));
        ((JSCallFunction) handlers.get()[0]).call("done");
        assertEquals("done", result.get(0, TimeUnit.SECONDS));
    }

    @Test public void failedInvocationStillReleasesItsFunction() {
        AtomicInteger released = new AtomicInteger();
        JSFunction fn = mock(JSFunction.class, (proxy, method, args) -> {
            if (method.getName().equals("call")) throw new IllegalStateException("failure");
            if (method.getName().equals("release")) return released.incrementAndGet();
            throw new AssertionError(method);
        });
        Async.Result result = Async.run(mock(JSObject.class, (proxy, method, args) -> fn), "home", new Object[0]);
        assertThrows(IllegalStateException.class, () -> result.get(0, TimeUnit.SECONDS));
        assertEquals(1, released.get());
    }

    private static <T> T mock(Class<T> type, InvocationHandler handler) {
        return type.cast(Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[]{type}, handler));
    }
}
