package com.github.tvbox.osc.mobile.node.projects

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File
import java.security.MessageDigest
import java.util.Base64
import java.util.zip.GZIPInputStream

class NpmPackageTest {
    @get:Rule val temporary = TemporaryFolder()

    @Test fun bundledArchiveMatchesMetadataAndUnpacksWithRuntimeReader() {
        val assets = listOf(File("src/main/assets/nodejs"), File("app-mobile/src/main/assets/nodejs"))
            .first { it.isDirectory }
        val metadata = JSONObject(File(assets, "npm-package.json").readText())
        val archive = File(assets, "npm.tgz").readBytes()
        val digest = MessageDigest.getInstance("SHA-512").digest(archive)
        assertEquals("sha512-" + Base64.getEncoder().encodeToString(digest), metadata.getString("integrity"))

        GZIPInputStream(archive.inputStream()).use { ProjectRuntimeFiles.unpackTar(it, temporary.root) }
        val npm = File(temporary.root, "package")
        val manifest = JSONObject(File(npm, "package.json").readText())
        assertEquals("npm", manifest.getString("name"))
        val version = manifest.getString("version")
        assertEquals("https://registry.npmjs.org/npm/-/npm-$version.tgz", metadata.getString("source"))
        for (key in listOf("name", "version", "license")) {
            assertEquals(key, metadata.getString(key), manifest.getString(key))
        }
        for (path in listOf("bin/npm-cli.js", "bin/npx-cli.js", "LICENSE")) {
            assertTrue(path, File(npm, path).length() > 0)
        }
    }
}
