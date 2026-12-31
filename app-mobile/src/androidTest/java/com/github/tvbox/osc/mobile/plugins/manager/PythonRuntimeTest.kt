package com.github.tvbox.osc.mobile.plugins.manager

import android.app.Application
import androidx.test.platform.app.InstrumentationRegistry
import com.undcover.freedom.pyramid.PythonLoader
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/** Exercise the real app bootstrap, Python extensions and Chaquopy JNI on Android, without a site. */
class PythonRuntimeTest {
    @Test fun python311LoadsNativeModulesAndRoundTripsUnicode() {
        val app = InstrumentationRegistry.getInstrumentation().targetContext.applicationContext as Application
        PythonLoader.getInstance().setApplication(app)
        val report = RuntimeSelfCheck.pythonReport()
        assertTrue(report, report.contains("Python 3.11.17"))
        for (module in listOf("lxml.etree", "ujson", "Crypto.Protocol.DH")) {
            assertTrue(report, report.contains("import $module ok"))
        }
        val python = Class.forName("com.chaquo.python.Python")
        val instance = python.getMethod("getInstance").invoke(null)
        val ujson = python.getMethod("getModule", String::class.java).invoke(instance, "ujson")
        val call = ujson.javaClass.getMethod("callAttr", String::class.java, Array<Any>::class.java)
        val text = "Kino 中文"
        val encoded = call.invoke(ujson, "dumps", arrayOf<Any>(text))
        assertEquals(text, call.invoke(ujson, "loads", arrayOf<Any>(encoded)).toString())
    }
}
