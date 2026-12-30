package com.github.tvbox.osc.mobile.ui.player

import android.content.Context
import android.net.Uri
import android.provider.OpenableColumns
import com.github.tvbox.osc.subtitle.SubtitleImportPolicy
import com.github.tvbox.osc.subtitle.SubtitleLoadSuccessResult
import com.github.tvbox.osc.subtitle.SubtitleLoader
import java.io.File
import java.io.IOException
import java.io.InputStream
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock

internal class SubtitleProblem(val reason: String) : IOException(reason)

/** Local documents only. Call on IO; no persistent URI permission or network access is needed. */
internal object SubtitleImport {
    internal const val CACHE_BYTES = 20L * 1024 * 1024
    internal const val CACHE_FILES = 4
    // A blocked document provider may ignore coroutine cancellation. Keep at most one such import
    // running, including query/open, rather than accumulating IO workers on repeated retries.
    private val gate = Mutex()
    private val filesLock = Any()
    private val owned = mutableSetOf<String>()

    suspend fun local(context: Context, uri: Uri): SubtitleLoadSuccessResult = gate.withLock {
        currentCoroutineContext().ensureActive()
        if (uri.scheme != "content") throw SubtitleProblem("请通过系统文件选择器选择本地字幕")
        val resolver = context.contentResolver
        val columns = arrayOf(OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE)
        val metadata = resolver.query(uri, columns, null, null, null)?.use { cursor ->
            if (!cursor.moveToFirst()) return@use null
            val nameIndex = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
            val sizeIndex = cursor.getColumnIndex(OpenableColumns.SIZE)
            val name = if (nameIndex >= 0 && !cursor.isNull(nameIndex)) cursor.getString(nameIndex) else null
            val size = if (sizeIndex >= 0 && !cursor.isNull(sizeIndex)) cursor.getLong(sizeIndex) else -1L
            name?.takeIf { it.isNotBlank() }?.let { it to size }
        } ?: throw SubtitleProblem("无法读取字幕文件名，请换一个文件重试")
        SubtitleImportPolicy.extension(metadata.first)
        SubtitleImportPolicy.checkSize(metadata.second)
        currentCoroutineContext().ensureActive()
        var pending: SubtitleLoadSuccessResult? = null
        try {
            val result = resolver.openInputStream(uri)?.use { input ->
                prepareLocked(context.cacheDir, metadata.first, input, metadata.second).also { pending = it }
            } ?: throw SubtitleProblem("无法打开字幕文件，请重试")
            pending = null
            result
        } finally {
            // A provider's close() can fail after parsing succeeded, before the caller sees it.
            pending?.let(::discard)
        }
    }

    /** The caller owns input and must close it, including validation failures. */
    internal suspend fun prepare(cache: File, name: String, input: InputStream, size: Long): SubtitleLoadSuccessResult =
        gate.withLock { prepareLocked(cache, name, input, size) }

    private suspend fun prepareLocked(cache: File, name: String, input: InputStream, size: Long): SubtitleLoadSuccessResult {
        val ext = SubtitleImportPolicy.extension(name)
        SubtitleImportPolicy.checkSize(size)
        val coroutine = currentCoroutineContext()
        coroutine.ensureActive()
        val target = reserve(cache, ext)
        var ready = false
        try {
            target.outputStream().use { output ->
                SubtitleImportPolicy.copy(input, output, size) { coroutine.ensureActive() }
            }
            coroutine.ensureActive()
            val result = try {
                SubtitleLoader.loadFromLocalForImport(target.absolutePath)
            } catch (e: SubtitleImportPolicy.Problem) {
                throw e
            } catch (_: Exception) {
                throw SubtitleProblem("未解析到有效字幕，请换一个文件")
            }
            coroutine.ensureActive()
            val captions = result?.timedTextObject?.captions
                ?: throw SubtitleProblem("未解析到有效字幕，请换一个文件")
            if (captions.size > SubtitleImportPolicy.MAX_CUES) throw SubtitleProblem("字幕条目过多，请换一个文件")
            captions.values.removeAll {
                it.start == null || it.end == null || it.start.mseconds < 0 ||
                    it.end.mseconds <= it.start.mseconds || it.content.isNullOrBlank()
            }
            if (captions.isEmpty()) throw SubtitleProblem("未解析到有效字幕，请换一个文件")
            if (captions.values.any { it.content.length > SubtitleImportPolicy.MAX_CUE_CHARS }) {
                throw SubtitleProblem("单条字幕过长，请换一个文件")
            }
            result.fileName = name
            coroutine.ensureActive()
            ready = true
            return result
        } finally {
            if (!ready) discardPath(target.absolutePath)
        }
    }

    private fun reserve(cache: File, ext: String): File = synchronized(filesLock) {
        val dir = File(cache, "local-subtitles")
        if (!dir.isDirectory && !dir.mkdirs()) throw SubtitleProblem("无法创建字幕缓存，请清理空间后重试")
        val files = dir.listFiles() ?: throw SubtitleProblem("无法读取字幕缓存，请重试")
        // Reclaim abandoned files after a process exit, but never evict an active session's file.
        files.filter { it.isFile && it.name.startsWith("import-") && it.absolutePath !in owned }
            .forEach { it.delete() }
        val remaining = dir.listFiles() ?: throw SubtitleProblem("无法读取字幕缓存，请重试")
        if (remaining.size >= CACHE_FILES ||
            remaining.sumOf { it.length().coerceAtLeast(0) } > CACHE_BYTES - SubtitleImportPolicy.MAX_FILE_BYTES
        ) throw SubtitleProblem("字幕缓存已满，请先关闭其他播放页或清理应用缓存")
        File.createTempFile("import-", ".$ext", dir).also { owned.add(it.absolutePath) }
    }

    internal fun discard(result: SubtitleLoadSuccessResult) = discardPath(result.subtitlePath)

    internal fun discardPath(path: String) = synchronized(filesLock) {
        // Only paths reserved by this process are ours to delete. Failed deletes remain counted
        // on disk and are retried on the next import; never report reclaimed space optimistically.
        if (owned.remove(path)) File(path).delete()
        Unit
    }
}
