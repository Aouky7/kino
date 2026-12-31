package com.github.tvbox.osc.mobile.plugins.market

import java.io.File
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotSame
import org.junit.Assert.assertNull
import org.junit.Assert.assertSame
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class MarketHostSnapshotTest {
    @get:Rule val folder = TemporaryFolder()

    private fun writeApk(file: File, api: Int, guard: String) {
        ZipOutputStream(file.outputStream()).use { zip ->
            zip.putNextEntry(ZipEntry("assets/koreplay/protection.json"))
            zip.write("""{
                "releaseVersion":"1.2.3", "versionCode":123, "pluginSystem":{"hostApi":$api},
                "files":[{"path":"classes.dex"}, {"path":"lib/arm64-v8a/libmobile_guard.so","sha256":"$guard"}]
            }""".toByteArray())
            zip.closeEntry()
            zip.setComment(guard)
        }
    }

    @Test fun reusesOnlyMatchingApkAndPackageCode() {
        val file = folder.newFile("host.apk")
        writeApk(file, 3, "old")
        val first = readMarketHostSnapshot(file, 123)
        assertSame(first, readMarketHostSnapshot(file, 123))
        assertEquals(3, first.hostApi)
        assertEquals(mapOf("arm64-v8a" to "old"), first.guardDigests)

        writeApk(file, 4, "replacement")
        val updated = readMarketHostSnapshot(file, 123)
        assertEquals(4, updated.hostApi)
        assertEquals(mapOf("arm64-v8a" to "replacement"), updated.guardDigests)
        assertNotSame(updated, readMarketHostSnapshot(file, 124))
    }

    @Test fun brokenArchiveIsNotCachedOrTreatedAsVerified() {
        val file = folder.newFile("bad.apk")
        val snapshot = readMarketHostSnapshot(file, 123)
        assertNull(snapshot.hostApi)
        assertEquals(emptyMap<String, String>(), snapshot.guardDigests)
        assertNotSame(snapshot, readMarketHostSnapshot(file, 123))
        assertFalse(resolveMarketHostIdentity(null, 123, debug = false).installSupported)
    }
}
