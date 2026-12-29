package com.github.tvbox.osc.mobile.plugins.market

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test

class MarketUpdateTargetsTest {
    private fun version(
        name: String,
        abi: String = "arm64-v8a",
        guard: String? = "guard",
        code: Long? = null,
    ) = MarketVersion(
        version = name,
        abi = abi,
        url = "https://example.invalid/$name",
        size = 1,
        sha256 = "00",
        versionCode = code,
        minSdk = 26,
        guardSha256 = guard,
    )

    private fun state(
        entries: List<MarketEntry>,
        installed: Map<String, String> = emptyMap(),
        hostVersion: String = "2.1.4",
        hostCode: Long = 2001004,
    ) = PluginMarketState(
        catalog = MarketCatalog(name = "test", entries = entries),
        installedVersions = installed,
        hostVersion = hostVersion,
        hostVersionCode = hostCode,
        hostVersionKnown = true,
        hostApi = 1,
        supportedAbis = listOf("arm64-v8a"),
        deviceAbis = listOf("arm64-v8a"),
        sdkInt = 35,
        guardDigests = mapOf("arm64-v8a" to "guard"),
        releaseInstallSupported = true,
    )

    @Test
    fun oneTapTargetsSkipIncompatiblePackagesAndPickHighestCompatible() {
        val host = MarketEntry("host", "Kino 本体", "host", versions = listOf(version("2.1.5", abi = "all", guard = null, code = 2001005)))
        val ui = MarketEntry(
            "ui", "界面插件", "plugin",
            versions = listOf(version("1.0.44", guard = "other"), version("1.0.43"), version("1.0.42")),
        )
        val node = MarketEntry("node", "Node", "plugin", versions = listOf(version("1.0.9", guard = "other")))
        val mpv = MarketEntry("mpv", "MPV", "plugin", versions = listOf(version("1.1.16")))
        val updates = state(
            listOf(host, ui, node, mpv),
            installed = mapOf("ui" to "1.0.42", "node" to "1.0.8", "mpv" to "1.1.16"),
        )

        // The general update strip still knows about entries whose latest package is incompatible.
        assertTrue(updates.updates.any { it.entryId == "node" })
        assertTrue(updates.updates.any { it.entryId == "ui" })

        val targets = updates.updateTargets
        assertEquals(listOf("host", "ui"), targets.map { it.first.id })
        assertEquals("2.1.5", targets[0].second.version)
        assertEquals("1.0.43", targets[1].second.version)
    }

    @Test
    fun hostWithSameVersionAndHigherCodeStillNeedsUpdate() {
        val host = MarketEntry(
            "host", "Kino 本体", "host",
            versions = listOf(version("2.1.5", abi = "all", guard = null, code = 2001005)),
        )
        val current = state(listOf(host), hostVersion = "2.1.5", hostCode = 2001004)

        assertTrue(current.updates.any { it.entryId == "host" })
        val target = current.updateTargets.single()
        assertEquals("host", target.first.id)
        assertEquals(2001005L, target.second.versionCode ?: 0L)
        assertNotNull(current.updateFor(host))
    }
}
