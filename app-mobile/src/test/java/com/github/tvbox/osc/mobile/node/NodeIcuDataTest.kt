package com.github.tvbox.osc.mobile.node

import java.io.File
import java.io.ByteArrayOutputStream
import java.util.zip.ZipEntry
import java.util.zip.ZipOutputStream
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class NodeIcuDataTest {
    @get:Rule val temporary = TemporaryFolder()

    @Test fun installsFullDataReusesOnlyValidBytesAndRepairsSameSizeCorruption() {
        val zip = listOf(File("src/main/assets"), File("app-mobile/src/main/assets"))
            .map { File(it, "nodejs/icu-78.3.zip") }.first { it.isFile }
        fun install() = NodeIcuData.install(temporary.root) { zip.inputStream() }
        val dir = install()
        val data = File(dir, "icudt78l.dat")
        assertEquals(33107232L, data.length())
        assertEquals(dir, NodeIcuData.install(temporary.root) { error("unnecessary extraction") })
        java.io.RandomAccessFile(data, "rw").use {
            val first = it.read()
            it.seek(0)
            it.write(first xor 1)
        }
        install()
        assertEquals(dir, NodeIcuData.install(temporary.root) { error("repair failed") })
    }

    @Test fun invalidDataIsNotPublished() {
        val zip = ByteArrayOutputStream()
        ZipOutputStream(zip).use { it.putNextEntry(ZipEntry("icudt78l.dat")); it.write(1) }
        assertThrows(IllegalStateException::class.java) {
            NodeIcuData.install(temporary.root) { zip.toByteArray().inputStream() }
        }
        assertFalse(temporary.root.walk().any { it.isFile })
    }
}
