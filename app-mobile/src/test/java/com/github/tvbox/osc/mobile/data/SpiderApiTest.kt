package com.github.tvbox.osc.mobile.data

import com.github.catvod.crawler.JarLoader
import com.github.tvbox.osc.bean.SourceBean
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class SpiderApiTest {
    @Test fun remoteApiRemainsRemoteRegardlessOfScriptName() {
        val source = SourceBean().apply { type = 4; key = "py_example" }
        for (url in listOf(
            "https://example.org/config.php?src=test.py&key=123",
            "https://example.org/config.php?src=test.js",
            "https://example.org/test.py",
            "https://example.org/test.js?version=2",
        )) {
            source.api = url
            assertEquals("", source.spiderApi)
            assertEquals(url, source.api)
        }
    }

    @Test fun typeThreeKeepsItsOriginalSpiderApi() {
        val source = SourceBean().apply { type = 3 }
        for (api in listOf("https://example.org/test.py", "test.js?version=2", "csp_Example")) {
            source.api = api
            assertEquals(api, source.spiderApi)
        }
    }

    @Test fun missingJarMappingFallsThroughWithoutAProxy() {
        val loader = JarLoader()
        assertNull(loader.proxyInvoke(mapOf("siteKey" to "py_example")))
        assertNull(loader.proxyInvoke(emptyMap()))
        assertNull(loader.proxyInvoke(null))
    }
}
