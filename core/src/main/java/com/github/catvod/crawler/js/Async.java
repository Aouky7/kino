package com.github.catvod.crawler.js;

import com.whl.quickjs.wrapper.JSCallFunction;
import com.whl.quickjs.wrapper.JSFunction;
import com.whl.quickjs.wrapper.JSObject;

import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;

public class Async {

    private final Result future;

    private final JSCallFunction success = new JSCallFunction() {
        @Override
        public Object call(Object... args) {
            future.complete(args != null && args.length > 0 ? args[0] : null);
            return null;
        }
    };

    private final JSCallFunction error = new JSCallFunction() {
        @Override
        public Object call(Object... args) {
            String msg = args != null && args.length > 0 && args[0] != null ? args[0].toString() : "";
            future.completeExceptionally(new Exception(msg));
            return null;
        }
    };

    public static Result run(JSObject object, String name, Object[] args) {
        return new Async().call(object, name, args);
    }

    private Async() {
        this.future = new Result();
    }

    private Result call(JSObject object, String name, Object[] args) {
        JSFunction function = object.getJSFunction(name);
        if (function == null) return empty();
        try {
            Object result = function.call(args);
            if (result instanceof JSObject) then((JSObject) result);
            else future.complete(result);
        } catch (Throwable t) {
            future.completeExceptionally(t);
        } finally {
            function.release();
        }
        return future;
    }

    private Result empty() {
        future.markMissing();
        future.complete(null);
        return future;
    }

    private void then(JSObject promise) {
        JSFunction then = promise.getJSFunction("then");
        if (then == null) {
            future.complete(promise);
            return;
        }
        try {
            // Register both handlers on the same chain and discard its returned promise.
            then.callVoid(success, error);
        } finally {
            then.release();
            promise.release();
        }
    }

    public static class Result {
        private final CountDownLatch latch = new CountDownLatch(1);
        private Object value;
        private Throwable error;
        private boolean missing;

        void complete(Object value) {
            this.value = value;
            latch.countDown();
        }

        void markMissing() {
            this.missing = true;
        }

        /** 源里没有这个方法 */
        public boolean isMissing() {
            return missing;
        }

        void completeExceptionally(Throwable error) {
            if (latch.getCount() == 0) return;
            this.error = error;
            latch.countDown();
        }

        public Object get() throws Exception {
            return get(60, TimeUnit.SECONDS);
        }

        Object get(long timeout, TimeUnit unit) throws Exception {
            if (!latch.await(timeout, unit)) throw new TimeoutException("QuickJS Promise timed out");
            if (error != null) {
                if (error instanceof Exception) throw (Exception) error;
                throw new Exception(error);
            }
            return value;
        }
    }
}
