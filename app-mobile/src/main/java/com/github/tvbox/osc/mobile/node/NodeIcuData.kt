package com.github.tvbox.osc.mobile.node

import android.content.Context
import java.io.File
import java.io.InputStream
import java.nio.file.Files
import java.nio.file.StandardCopyOption
import java.security.MessageDigest
import java.util.zip.ZipInputStream

/** The Android Node build uses small-icu. Both entry points need a real directory before node::Start. */
internal object NodeIcuData {
    private const val ASSET = "nodejs/icu-78.3.zip"
    private const val FILE = "icudt78l.dat"
    private const val DIGEST = "d5cf2a40dccbe471781ec7af85693bff542ff12f0b670c9630c4e72d60714b8b"

    fun prepare(context: Context): File = install(context.noBackupFilesDir) { context.assets.open(ASSET) }

    @Synchronized
    internal fun install(root: File, open: () -> InputStream): File {
        val directory = File(root, "node-icu/78.3")
        check(directory.mkdirs() || directory.isDirectory) { "无法创建 Node.js 语言数据目录" }
        val target = File(directory, FILE)
        if (target.isFile && valid(target)) return directory

        // Two Android processes may start together. Never expose a partial file to ICU's mmap.
        val temp = File.createTempFile("icu", ".tmp", directory)
        try {
            ZipInputStream(open().buffered()).use { zip ->
                while (true) {
                    val entry = zip.nextEntry ?: error("Node.js 语言数据缺失")
                    if (entry.name == FILE) break
                    zip.closeEntry()
                }
                temp.outputStream().use { zip.copyTo(it, 64 * 1024) }
            }
            check(valid(temp)) { "Node.js 语言数据校验失败" }
            Files.move(temp.toPath(), target.toPath(), StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING)
        } finally {
            temp.delete()
        }
        return directory
    }

    private fun valid(file: File): Boolean {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().use { input ->
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val count = input.read(buffer)
                if (count < 0) break
                digest.update(buffer, 0, count)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it) } == DIGEST
    }
}
