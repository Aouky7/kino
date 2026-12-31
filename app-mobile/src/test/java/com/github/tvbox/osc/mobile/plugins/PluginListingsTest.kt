package com.github.tvbox.osc.mobile.plugins

import java.nio.file.Files
import java.nio.file.StandardCopyOption
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class PluginListingsTest {
    @get:Rule val folder = TemporaryFolder()
    private val listings = PluginPackageInstaller.Listings()

    @Test fun replacementWithSameSizeAndMtimeCannotReusePreviousListing() {
        val file = folder.newFile("java-arm64-v8a.koreplugin").apply { writeText("abc") }
        val item = PluginPackageInstaller.InstalledPlugin("java", "arm64-v8a", "1", file)
        val old = listings.stamp(file)
        assertNotNull(old)
        listings.remember(old, item)
        assertEquals(item, listings.get(file))
        val next = folder.newFile().apply { writeText("xyz") }
        Files.setLastModifiedTime(next.toPath(), Files.getLastModifiedTime(file.toPath()))
        Files.move(next.toPath(), file.toPath(), StandardCopyOption.REPLACE_EXISTING)
        assertNull(listings.get(file))
        // A concurrent validation of the old file may finish after replacement.
        listings.remember(old, item)
        assertNull(listings.get(file))
    }

    @Test fun missingStampAndExplicitInvalidationAlwaysRequireARescan() {
        val file = folder.newFile("media3-arm64-v8a.koreplugin")
        val item = PluginPackageInstaller.InstalledPlugin("media3", "arm64-v8a", "1", file)
        listings.remember(null, item)
        assertNull(listings.get(file))
        listings.remember(listings.stamp(file), item)
        assertEquals(item, listings.get(file))
        listings.forget(file)
        assertNull(listings.get(file))
        listings.remember(listings.stamp(file), item)
        file.appendText("modified")
        assertNull(listings.get(file))
    }
}
