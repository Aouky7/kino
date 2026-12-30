package com.github.tvbox.osc.mobile.ui.player

import android.content.ContentProvider
import android.content.ContentResolver
import android.content.ContentValues
import android.content.ContextWrapper
import android.content.pm.ProviderInfo
import android.content.res.AssetFileDescriptor
import android.database.Cursor
import android.database.MatrixCursor
import android.net.Uri
import android.os.ParcelFileDescriptor
import android.provider.OpenableColumns
import androidx.test.filters.SdkSuppress
import androidx.test.platform.app.InstrumentationRegistry
import com.github.tvbox.osc.subtitle.SubtitleImportPolicy
import com.github.tvbox.osc.subtitle.SubtitleLoadSuccessResult
import com.github.tvbox.osc.subtitle.DefaultSubtitleEngine
import java.io.File
import java.io.InputStream
import java.io.RandomAccessFile
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.async
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.runBlocking
import org.junit.Assert.*
import org.junit.Test

/** Only short, manually authored subtitle fixtures; never contacts subtitle services. */
class SubtitleImportDeviceTest {
    private val context get() = InstrumentationRegistry.getInstrumentation().targetContext
    private val srt = "1\n00:00:01,000 --> 00:00:05,000\n人工测试字幕\n\n"
    private val ass = "[Script Info]\nScriptType: v4.00+\n\n[Events]\n" +
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" +
        "Dialogue: 0,0:00:01.00,0:00:05.00,Default,,0,0,0,,人工测试字幕\n"

    @Test fun supportedFormatsBomAndChineseEncoding() = runBlocking {
        val dir = temporaryCache()
        try {
            val fixtures = listOf(
                "fixture.SRT" to srt.toByteArray(),
                "no-final-blank.srt" to srt.trimEnd().toByteArray(),
                "fixture.ass" to ass.toByteArray(),
                "fixture.ssa" to ass.replace("v4.00+", "v4.00").toByteArray(),
                "fixture.vtt" to "WEBVTT\n\n00:00:01.000 --> 00:00:05.000\n人工测试字幕\n\n".toByteArray(),
                "bom.srt" to ("\uFEFF" + srt).toByteArray(),
                "gb.srt" to srt.toByteArray(charset("GB18030")),
            )
            for ((name, bytes) in fixtures) {
                val result = bytes.inputStream().use { SubtitleImport.prepare(dir, name, it, -1) }
                try {
                    assertEquals(name, result.fileName)
                    assertEquals(1, result.timedTextObject.captions.size)
                    assertTrue(name, result.timedTextObject.captions.values.first().content.contains("人工测试字幕"))
                    assertFalse(File(result.subtitlePath).name.contains("fixture"))
                } finally { SubtitleImport.discard(result) }
            }
        } finally { dir.deleteRecursively() }
    }

    @Test fun invalidEmptyReverseTimeAndOversizeLeaveNoPrivateFile() = runBlocking {
        val dir = temporaryCache()
        try {
            for ((name, text) in listOf("empty.srt" to "", "html.srt" to "<html>not subtitles</html>",
                "reverse.srt" to srt.replace("00:00:05,000", "00:00:00,500"), "archive.zip" to srt)) {
                assertTrue(runCatching {
                    text.byteInputStream().use { SubtitleImport.prepare(dir, name, it, -1) }
                }.exceptionOrNull() is java.io.IOException)
                assertTrue(File(dir, "local-subtitles").listFiles().isNullOrEmpty())
            }
            val tooLarge = SubtitleImportPolicy.MAX_FILE_BYTES + 1
            assertTrue(runCatching {
                srt.byteInputStream().use { SubtitleImport.prepare(dir, "big.srt", it, tooLarge.toLong()) }
            }.exceptionOrNull() is SubtitleImportPolicy.Problem)
            var remaining = tooLarge
            val lying = object : InputStream() {
                override fun read() = if (remaining-- > 0) 'x'.code else -1
                override fun read(bytes: ByteArray, offset: Int, length: Int): Int {
                    if (remaining == 0) return -1
                    val count = minOf(remaining, length)
                    bytes.fill('x'.code.toByte(), offset, offset + count)
                    remaining -= count
                    return count
                }
            }
            assertTrue(runCatching {
                lying.use { SubtitleImport.prepare(dir, "lying.srt", it, 1) }
            }.exceptionOrNull() is SubtitleImportPolicy.Problem)
            assertTrue(File(dir, "local-subtitles").listFiles().isNullOrEmpty())
        } finally { dir.deleteRecursively() }
    }

    @Test fun cancellationDuringCopyCleansUp() = runBlocking {
        val dir = temporaryCache()
        try {
            val task = async(Dispatchers.IO) {
                val owner = currentCoroutineContext()[Job]!!
                val input = object : InputStream() {
                    override fun read(): Int { owner.cancel(); return 'a'.code }
                }
                input.use { SubtitleImport.prepare(dir, "cancel.srt", it, -1) }
            }
            try { task.await(); fail("Expected cancellation") } catch (_: CancellationException) { }
            assertTrue(File(dir, "local-subtitles").listFiles().isNullOrEmpty())
        } finally { dir.deleteRecursively() }
    }

    @Test fun cacheCountAndByteLimitsDoNotEvictOwnedResults() = runBlocking {
        val dir = temporaryCache()
        val owned = mutableListOf<SubtitleLoadSuccessResult>()
        try {
            repeat(SubtitleImport.CACHE_FILES) {
                owned += srt.byteInputStream().use { SubtitleImport.prepare(dir, "fixture.srt", it, -1) }
            }
            assertTrue(runCatching {
                srt.byteInputStream().use { SubtitleImport.prepare(dir, "extra.srt", it, -1) }
            }.exceptionOrNull() is SubtitleProblem)
            assertTrue(owned.all { File(it.subtitlePath).isFile })
            owned.forEach(SubtitleImport::discard)
            owned.clear()
            val unrelated = File(File(dir, "local-subtitles"), "not-owned")
            RandomAccessFile(unrelated, "rw").use {
                it.setLength(SubtitleImport.CACHE_BYTES - SubtitleImportPolicy.MAX_FILE_BYTES + 1)
            }
            assertTrue(runCatching {
                srt.byteInputStream().use { SubtitleImport.prepare(dir, "extra.srt", it, -1) }
            }.exceptionOrNull() is SubtitleProblem)
            assertTrue(unrelated.exists())
        } finally { owned.forEach(SubtitleImport::discard); dir.deleteRecursively() }
    }

    @Test fun staleMediaResultIsDeletedAndFailedImportRetainsCurrentSelection() = runBlocking {
        val dir = temporaryCache()
        var session: PlayerSession? = null
        try {
            val first = srt.byteInputStream().use { SubtitleImport.prepare(dir, "first.srt", it, -1) }
            val stale = srt.byteInputStream().use { SubtitleImport.prepare(dir, "stale.srt", it, -1) }
            val replacement = srt.byteInputStream().use { SubtitleImport.prepare(dir, "replacement.srt", it, -1) }
            InstrumentationRegistry.getInstrumentation().runOnMainSync {
                session = PlayerSession(context)
                assertTrue(session!!.applyImportedSubtitle(session!!.subtitleMediaVersion, first))
            }
            assertTrue(runCatching {
                "bad".byteInputStream().use { SubtitleImport.prepare(dir, "bad.srt", it, -1) }
            }.isFailure)
            InstrumentationRegistry.getInstrumentation().runOnMainSync {
                val active = session!!
                assertEquals(first.subtitlePath, active.externalSubtitleUrl)
                assertTrue(active.applyImportedSubtitle(active.subtitleMediaVersion, replacement))
                assertFalse(File(first.subtitlePath).exists())
                val version = active.subtitleMediaVersion
                active.stopForSwitch()
                assertFalse(File(replacement.subtitlePath).exists())
                assertFalse(active.applyImportedSubtitle(version, stale))
                assertFalse(File(stale.subtitlePath).exists())
                assertNull(active.importedSubtitle)
            }
        } finally {
            InstrumentationRegistry.getInstrumentation().runOnMainSync { session?.release() }
            dir.deleteRecursively()
        }
    }

    @Test fun preparedCuesAreNotMutatedByPlaybackDelayOrReselection() = runBlocking {
        val dir = temporaryCache()
        val result = srt.byteInputStream().use { SubtitleImport.prepare(dir, "fixture.srt", it, -1) }
        try {
            InstrumentationRegistry.getInstrumentation().runOnMainSync {
                val engine = DefaultSubtitleEngine()
                try {
                    engine.setSubtitlePath(result.subtitlePath, result)
                    engine.setSubtitleDelay(500)
                    assertEquals(1000, result.timedTextObject.captions.values.first().start.mseconds)
                    engine.setSubtitlePath(result.subtitlePath, result)
                    assertEquals(1000, result.timedTextObject.captions.values.first().start.mseconds)
                } finally { engine.destroy() }
            }
        } finally { SubtitleImport.discard(result); dir.deleteRecursively() }
    }

    @SdkSuppress(minSdkVersion = 29)
    @Test fun nullSizeIsUnknownAndOversizeMetadataIsCheckedBeforeOpen() = runBlocking {
        val dir = temporaryCache()
        val file = File(dir, "provider.srt").apply { writeText(srt) }
        val provider = DocumentProvider(file).apply {
            attachInfo(context, ProviderInfo().apply { authority = "local.subtitle.test" })
        }
        val resolver = ContentResolver.wrap(provider)
        val wrapped = object : ContextWrapper(context) {
            override fun getContentResolver() = resolver
            override fun getCacheDir() = dir
        }
        try {
            val uri = Uri.parse("content://local.subtitle.test/document/1")
            val result = SubtitleImport.local(wrapped, uri)
            SubtitleImport.discard(result)
            provider.size = SubtitleImportPolicy.MAX_FILE_BYTES + 1L
            provider.opens = 0
            assertTrue(runCatching { SubtitleImport.local(wrapped, uri) }.exceptionOrNull() is SubtitleImportPolicy.Problem)
            assertEquals(0, provider.opens)
            provider.name = null
            assertTrue(runCatching { SubtitleImport.local(wrapped, uri) }.exceptionOrNull() is SubtitleProblem)
            assertEquals(0, provider.opens)
        } finally { dir.deleteRecursively() }
    }

    private fun temporaryCache() = File(context.cacheDir, "subtitle-test-${System.nanoTime()}").apply { mkdirs() }

    private class DocumentProvider(private val file: File) : ContentProvider() {
        var size: Long? = null
        var name: String? = "provider.srt"
        var opens = 0
        override fun onCreate() = true
        override fun getType(uri: Uri) = "application/x-subrip"
        override fun query(uri: Uri, projection: Array<out String>?, selection: String?,
            selectionArgs: Array<out String>?, sortOrder: String?): Cursor =
            MatrixCursor(arrayOf(OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE)).apply { addRow(arrayOf<Any?>(name, size)) }
        override fun openAssetFile(uri: Uri, mode: String): AssetFileDescriptor {
            opens++
            return AssetFileDescriptor(ParcelFileDescriptor.open(file, ParcelFileDescriptor.MODE_READ_ONLY), 0, file.length())
        }
        override fun insert(uri: Uri, values: ContentValues?): Uri? = null
        override fun delete(uri: Uri, selection: String?, selectionArgs: Array<out String>?) = 0
        override fun update(uri: Uri, values: ContentValues?, selection: String?, selectionArgs: Array<out String>?) = 0
    }
}
