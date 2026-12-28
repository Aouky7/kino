package com.github.tvbox.osc.mobile.plugins

import com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap
import java.util.Locale
import org.junit.Assert.assertEquals
import org.junit.Test

class PluginValidationEncodingTest {
    @Test fun installerAndBootstrapPreserveLowercaseHexForEveryByte() {
        val installer = PluginPackageInstaller::class.java.getDeclaredMethod("hex", ByteArray::class.java)
        val bootstrap = CapabilityBootstrap::class.java.getDeclaredMethod("hex", ByteArray::class.java)
        installer.isAccessible = true
        bootstrap.isAccessible = true
        for (bytes in listOf(byteArrayOf(), ByteArray(32), ByteArray(256) { it.toByte() })) {
            val expected = bytes.joinToString("") { String.format(Locale.ROOT, "%02x", it.toInt() and 0xff) }
            assertEquals(expected, installer.invoke(PluginPackageInstaller, bytes))
            assertEquals(expected, bootstrap.invoke(null, bytes))
        }
    }
}
