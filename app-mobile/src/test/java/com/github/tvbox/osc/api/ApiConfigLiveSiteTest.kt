package com.github.tvbox.osc.api

import com.github.tvbox.osc.bean.SourceBean
import com.google.gson.JsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ApiConfigLiveSiteTest {
    @Test fun explicitRemoteScriptDoesNotFallBackToPreviousSite() {
        val source = SourceBean().apply { type = 4; key = "remote"; api = "https://test.invalid/?src=B.py" }
        for (action in listOf("py", "js")) {
            assertTrue(ApiConfig.isRemoteScriptRequest(source, "remote", action))
            assertFalse(ApiConfig.isRemoteScriptRequest(source, null, action))
            assertFalse(ApiConfig.isRemoteScriptRequest(source, "other", action))
        }
        assertFalse(ApiConfig.isRemoteScriptRequest(source, "remote", "play"))
        source.type = 3
        assertFalse(ApiConfig.isRemoteScriptRequest(source, "remote", "py"))
    }

    @Test fun liveSiteFallbackIgnoresExplicitRemoteTypes() {
        val site = JsonObject().apply { addProperty("api", "https://example.org/config?src=test.py") }
        site.addProperty("type", 4)
        assertEquals("", ApiConfig.liveSiteSpiderApi(site))
        site.addProperty("type", "4")
        assertEquals("", ApiConfig.liveSiteSpiderApi(site))
    }

    @Test fun liveSiteFallbackKeepsLegacyAndTypeThreeScripts() {
        val api = "https://example.org/live.js?version=2"
        val site = JsonObject().apply { addProperty("api", api) }
        assertEquals(api, ApiConfig.liveSiteSpiderApi(site))
        site.addProperty("type", 3)
        assertEquals(api, ApiConfig.liveSiteSpiderApi(site))
    }
}
