package com.github.catvod.crawler.js;

import com.whl.quickjs.android.QuickJSLoader;
import com.whl.quickjs.wrapper.JSObject;
import com.whl.quickjs.wrapper.QuickJSContext;

import org.junit.BeforeClass;
import org.junit.Test;

import java.util.HashMap;

import static org.junit.Assert.*;

/** Run on both ARM ABIs. The JVM tests cannot exercise the Android JNI library. */
public class QuickJsRuntimeTest {
    @BeforeClass public static void loadLibrary() {
        QuickJSLoader.init();
    }

    @Test public void bytecodeAndNewWrapperTypesRoundTrip() {
        try (QuickJSContext context = QuickJSContext.create()) {
            assertEquals(0x43, context.compileModule("export default 42", "example.js")[0]);
            assertEquals(42, context.execute(context.compile("40 + 2")));
            byte[] bytes = (byte[]) context.evaluate("new Uint8Array([0, 128, 255]).buffer");
            assertArrayEquals(new byte[]{0, -128, -1}, JsFile.toBytes(bytes));
            JSObject view = (JSObject) context.evaluate("new Uint8Array([0, 128, 255]).subarray(1, 2)");
            try {
                assertArrayEquals(new byte[]{-128}, JsFile.toBytes(view));
            } finally {
                view.release();
            }
            JSObject object = (JSObject) context.parse("{\"key\":\"value\"}");
            try {
                assertEquals("value", object.toMap(null, null, HashMap::new).get("key"));
            } finally {
                object.release();
            }
            assertTrue(object.isRefCountZero());
        }
    }

    @Test(timeout = 15000) public void jsonInitAndTimerUseTheContextThread() throws Exception {
        JsSpider spider = new JsSpider("fixture", "模板.js", Fixture.class);
        try {
            spider.init(null, "{\"name\":\"ready\"}");
            assertEquals("ready", spider.homeContent(false));
            assertNull(spider.action("unused"));
        } finally {
            spider.destroy();
            spider.destroy();
        }
        assertFalse(spider.isLoaded());
    }

    // Use the existing JS API hook and a bundled module, without fetching a site or opening a server.
    public static final class Fixture {
        public Fixture(QuickJSContext context) {
            context.evaluate("globalThis.__JS_SPIDER__ = {"
                    + "init(ext) { this.ext = ext; },"
                    + "home() { return new Promise(resolve => setTimeout(() => resolve(this.ext.name), 1)); },"
                    + "action() { return null; }"
                    + "}; void 0;");
        }
    }
}
