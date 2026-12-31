package com.github.tvbox.osc.mobile.plugins.manager

import java.io.ByteArrayOutputStream
import java.util.Base64
import java.util.zip.GZIPOutputStream
import org.json.JSONObject
import org.junit.Assert.assertThrows
import org.junit.Test

class KinoOpenPluginCompatibilityTest {
    private fun symbols(vararg values: String): String {
        val bytes = ByteArrayOutputStream()
        GZIPOutputStream(bytes).use { it.write(values.joinToString("\n").toByteArray()) }
        return Base64.getEncoder().encodeToString(bytes.toByteArray())
    }

    private fun playerPlugin(id: String = "mpv") = JSONObject()
        .put("schema", 2)
        .put("pluginId", id)
        .put("category", "player")
        .put("displayOrder", 30)
        .put("compatibility", JSONObject()
            .put("hostApiMin", 1).put("hostApiMax", 1)
            .put("pluginApi", 1).put("keyId", "a".repeat(64))
            .put("exports", symbols("eval()V"))
            .put("imports", JSONObject())
            .put("resources", symbols()))

    private fun catalog() = JSONObject().put("pluginSystem", JSONObject()
        .put("schema", 2).put("hostApi", 1).put("keyId", "a".repeat(64))
        .put("apis", JSONObject().put("media3", 1).put("ijk", 1))
        .put("categoryApis", JSONObject().put("ui", 1).put("runtime", 1).put("player", 1).put("extension", 1))
        .put("extensionApi", 1)
        .put("exports", symbols())
        .put("imports", JSONObject())
        .put("resources", symbols()))

    @Test fun playerCategoryUsesCategoryApiNotFixedCatalog() {
        val candidate = playerPlugin()
        candidate.put("player", JSONObject().put("engineId", 3).put("factoryClass", "com.koreplay.player.mpv.MpvPlayerFactory"))
        PluginCompatibility.check(candidate, catalog())

        val badCatalog = catalog()
        badCatalog.getJSONObject("pluginSystem").getJSONObject("categoryApis").put("player", 2)
        assertThrows(IllegalArgumentException::class.java) { PluginCompatibility.check(candidate, badCatalog) }
    }

    @Test fun pythonInterpreterAbiCannotMixEvenWhenTheRuntimeCategoryMatches() {
        fun host(api: Int) = catalog().apply {
            getJSONObject("pluginSystem").getJSONObject("apis").put("python", api)
        }
        fun runtime(id: String, api: Int) = playerPlugin(id).put("category", "runtime").apply {
            getJSONObject("compatibility").put("pluginApi", api)
        }
        for (api in 1..2) {
            val candidate = runtime("python", api)
            PluginCompatibility.check(candidate, host(api))
            assertThrows(IllegalArgumentException::class.java) { PluginCompatibility.check(candidate, host(3 - api)) }
            assertThrows(IllegalArgumentException::class.java) { PluginCompatibility.check(candidate.put("category", "ui"), host(api)) }
            PluginCompatibility.check(runtime("node", 1), host(api))
        }
    }

    @Test fun unsupportedCategoryAndInvalidDependencyAreRejected() {
        val badCategory = playerPlugin().put("category", "unknown")
        assertThrows(IllegalArgumentException::class.java) { PluginCompatibility.check(badCategory, catalog()) }

        val badRequires = playerPlugin().put("requires", org.json.JSONArray().put("Bad ID"))
        assertThrows(IllegalArgumentException::class.java) { PluginCompatibility.check(badRequires, catalog()) }
    }

    @Test fun nonLegacyPlayerWithoutMetadataIsRejected() {
        val missingPlayer = playerPlugin("customengine")
        assertThrows(IllegalArgumentException::class.java) { PluginCompatibility.check(missingPlayer, catalog()) }
    }
}
