package com.github.tvbox.osc.mobile.security

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.security.MessageDigest
import java.util.zip.ZipEntry
import java.util.zip.ZipFile
import java.util.zip.ZipOutputStream

class ReleaseIntegrityTest {
    @get:Rule val directory = TemporaryFolder()

    private fun withHost(vararg sizes: Int, check: (ZipFile, JSONArray) -> Unit) {
        val apk = directory.newFile()
        val files = JSONArray()
        ZipOutputStream(apk.outputStream()).use { zip ->
            for ((index, size) in sizes.withIndex()) {
                val path = "assets/$index.bin"
                val bytes = ByteArray(size) { (it + index).toByte() }
                zip.putNextEntry(ZipEntry(path))
                zip.write(bytes)
                zip.closeEntry()
                val sha = MessageDigest.getInstance("SHA-256").digest(bytes)
                files.put(JSONObject().put("path", path).put("capability", "host").put("size", size)
                    .put("sha256", ReleaseIntegrity.hex(sha)))
            }
            for (path in listOf("META-INF/CERT.RSA", "META-INF/CERT.sf", "META-INF/MANIFEST.MF",
                "assets/koreplay/protection.json", "assets/koreplay/protection.sig")) {
                zip.putNextEntry(ZipEntry(path))
                zip.closeEntry()
            }
        }
        ZipFile(apk).use { check(it, files) }
    }

    private fun verify(zip: ZipFile, files: JSONArray) =
        ReleaseIntegrity.verifyHostFiles(zip, JSONObject().put("files", files))

    @Test fun hexRetainsLeadingZerosAndUnsignedBytes() {
        assertEquals("00010f1080ff", ReleaseIntegrity.hex(byteArrayOf(0, 1, 15, 16, -128, -1)))
    }

    @Test fun verifiesBothGroupsIncludingEmptyAndMultiBufferEntries() = withHost(131073, 0, 37, 65537) { zip, files ->
        verify(zip, files)
        // The largest file stays on the caller; an equal-length digest mismatch must fail on either side.
        for (index in 0 until files.length()) {
            val file = files.getJSONObject(index)
            val digest = file.getString("sha256")
            file.put("sha256", "0".repeat(64))
            assertThrows(IllegalStateException::class.java) { verify(zip, files) }
            file.put("sha256", digest)
        }
        verify(zip, files)
    }

    @Test fun rejectsWrongSizeEvenWithoutAWorker() = withHost(37) { zip, files ->
        verify(zip, files)
        files.getJSONObject(0).put("size", 38)
        assertThrows(IllegalStateException::class.java) { verify(zip, files) }
    }

    @Test fun rejectsMissingExtraAndDuplicatePathsAcrossAllCapabilities() = withHost(7, 9) { zip, files ->
        val second = files.getJSONObject(1).put("capability", "ui")
        verify(zip, files)
        second.put("path", "assets/missing.bin")
        assertThrows(IllegalArgumentException::class.java) { verify(zip, files) }
        second.put("path", "assets/0.bin")
        assertThrows(IllegalArgumentException::class.java) { verify(zip, files) }
        files.remove(1)
        assertThrows(IllegalArgumentException::class.java) { verify(zip, files) }
    }

    @Test fun interruptionAbortsVerificationAndRestoresInterruptFlag() = withHost(1024, 65537) { zip, files ->
        try {
            Thread.currentThread().interrupt()
            assertThrows(InterruptedException::class.java) { verify(zip, files) }
            assertTrue(Thread.currentThread().isInterrupted)
        } finally {
            Thread.interrupted()
        }
        verify(zip, files)
    }
}
