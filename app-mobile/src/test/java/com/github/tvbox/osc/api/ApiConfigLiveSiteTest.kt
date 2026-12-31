package com.github.tvbox.osc.api

import com.google.gson.JsonObject
import org.junit.Assert.assertEquals
import org.junit.Test

class ApiConfigLiveSiteTest {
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
