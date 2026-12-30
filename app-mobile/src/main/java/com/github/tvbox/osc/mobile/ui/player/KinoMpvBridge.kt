package com.github.tvbox.osc.mobile.ui.player

import android.content.Context
import android.view.Display
import com.github.tvbox.osc.player.TrackInfo
import xyz.doikki.videoplayer.render.RenderViewFactory
import java.io.ByteArrayOutputStream
import java.io.File
import java.lang.reflect.Method
import java.nio.charset.StandardCharsets

/**
 * MPV 插件能力反射桥：UI 插件运行时不直接链接 MpvPlayer 类，
 * 未安装 MPV 或类加载失败时全部安全回退，不抛异常。
 */
internal object KinoMpvBridge {
    private const val MPV_PLAYER_CLASS = "com.koreplay.player.mpv.MpvPlayer"
    private const val PREFS_NAME = "kore_mpv_decoder"
    private const val KEY_DECODE_MODE = "video_mode"
    private const val KEY_RENDERER_MODE = "renderer_mode"
    private const val KEY_DV_OUTPUT = "dv_output"
    private const val KEY_DV_PROFILE7 = "dv_profile7"
    private const val KEY_VIDEO_DIRECT = "video_direct"
    private const val KEY_DV_HDR10PLUS = "dv_hdr10plus"
    private const val KEY_AUDIO_MODE = "audio_mode"
    private const val CONF_LIMIT = 64 * 1024

    fun isPluginClassAvailable(): Boolean = mpvClass() != null

    private fun mpvClass(): Class<*>? {
        return try {
            Class.forName(MPV_PLAYER_CLASS)
        } catch (_: Throwable) {
            try {
                Class.forName(MPV_PLAYER_CLASS, false, Thread.currentThread().contextClassLoader)
            } catch (_: Throwable) {
                null
            }
        }
    }

    private fun staticMethod(name: String, vararg params: Class<*>): Method? {
        return try {
            mpvClass()?.getMethod(name, *params)
        } catch (_: Throwable) {
            null
        }
    }

    private fun prefs(context: Context) = context.applicationContext.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)

    // Older MPV plugins expose the JNI declarations but do not manage a second Surface.
    private fun dolbyFactoryMethod() = staticMethod("dolbyVisionRenderFactory", Context::class.java, Display::class.java)

    fun supportsDolbyVisionSettings() = dolbyFactoryMethod() != null
    fun supportsAdvancedOutput() = staticMethod("getAudioDecodeMode", Context::class.java) != null

    fun dolbyVisionRenderFactory(context: Context, display: Display?): RenderViewFactory? = runCatching {
        dolbyFactoryMethod()?.invoke(null, context, display) as? RenderViewFactory
    }.getOrNull()

    private fun dvMode(context: Context, key: String, range: IntRange): Int = runCatching {
        prefs(context).getInt(key, 0).takeIf { it in range } ?: 0
    }.getOrDefault(0)

    fun dolbyVisionOutput(context: Context) = dvMode(context, KEY_DV_OUTPUT, 0..2)
    fun dolbyVisionProfile7(context: Context) = dvMode(context, KEY_DV_PROFILE7, 0..3)
    fun videoDirect(context: Context) = dvMode(context, KEY_VIDEO_DIRECT, 0..1)
    fun hdr10Plus(context: Context) = dvMode(context, KEY_DV_HDR10PLUS, 0..1)
    fun audioMode(context: Context) = dvMode(context, KEY_AUDIO_MODE, 0..3)

    fun setVideoDirect(context: Context, mode: Int) {
        if (mode in 0..1) prefs(context).edit().putInt(KEY_VIDEO_DIRECT, mode).apply()
    }

    fun setHdr10Plus(context: Context, mode: Int) {
        if (mode in 0..1) prefs(context).edit().putInt(KEY_DV_HDR10PLUS, mode).apply()
    }

    fun setAudioMode(context: Context, mode: Int) {
        if (mode in 0..3) prefs(context).edit().putInt(KEY_AUDIO_MODE, mode).apply()
    }

    fun setDolbyVisionOutput(context: Context, mode: Int) {
        if (mode in 0..2) prefs(context).edit().putInt(KEY_DV_OUTPUT, mode).apply()
    }

    fun setDolbyVisionProfile7(context: Context, mode: Int) {
        if (mode in 0..3) prefs(context).edit().putInt(KEY_DV_PROFILE7, mode).apply()
    }

    fun getVideoDecodeMode(context: Context): Int {
        val reflected = try {
            (staticMethod("getVideoDecodeMode", Context::class.java)?.invoke(null, context) as? Number)?.toInt()
        } catch (_: Throwable) {
            null
        }
        val mode = reflected ?: try {
            prefs(context).getInt(KEY_DECODE_MODE, 0)
        } catch (_: Throwable) {
            0
        }
        return mode.coerceIn(0, 2)
    }

    fun setVideoDecodeMode(context: Context, mode: Int) {
        val safeMode = mode.coerceIn(0, 2)
        try {
            staticMethod("setVideoDecodeMode", Context::class.java, Int::class.javaPrimitiveType!!)
                ?.invoke(null, context, safeMode)
        } catch (_: Throwable) {
        }
        try {
            prefs(context).edit().putInt(KEY_DECODE_MODE, safeMode).apply()
        } catch (_: Throwable) {
        }
    }

    fun getRendererMode(context: Context): Int {
        val reflected = try {
            (staticMethod("getRendererMode", Context::class.java)?.invoke(null, context) as? Number)?.toInt()
        } catch (_: Throwable) {
            null
        }
        val mode = reflected ?: try {
            prefs(context).getInt(KEY_RENDERER_MODE, 0)
        } catch (_: Throwable) {
            0
        }
        return mode.coerceIn(0, if (supportsAdvancedOutput()) 2 else 1)
    }

    fun setRendererMode(context: Context, mode: Int) {
        val safeMode = mode.coerceIn(0, if (supportsAdvancedOutput()) 2 else 1)
        try {
            staticMethod("setRendererMode", Context::class.java, Int::class.javaPrimitiveType!!)
                ?.invoke(null, context, safeMode)
        } catch (_: Throwable) {
        }
        try {
            prefs(context).edit().putInt(KEY_RENDERER_MODE, safeMode).apply()
        } catch (_: Throwable) {
        }
    }

    /** 与 MpvPlayer.mpvConfFile / MpvConfDialog 一致的 <files>/mpv/mpv.conf 路径。 */
    fun mpvConfFile(context: Context): File {
        try {
            val method = mpvClass()?.getDeclaredMethod("mpvConfFile", Context::class.java)
            if (method != null) {
                method.isAccessible = true
                (method.invoke(null, context) as? File)?.let { return it }
            }
        } catch (_: Throwable) {
        }
        return File(File(context.filesDir, "mpv"), "mpv.conf")
    }

    fun readMpvConf(context: Context): String {
        return try {
            val file = mpvConfFile(context)
            if (!file.isFile) return ""
            file.inputStream().use { readStreamCapped(it) }
        } catch (_: Throwable) {
            ""
        }
    }

    fun writeMpvConf(context: Context, content: String): Boolean {
        return try {
            val file = mpvConfFile(context)
            val dir = file.parentFile
            if (dir != null && !dir.isDirectory && !dir.mkdirs()) return false
            file.writeText(content, StandardCharsets.UTF_8)
            true
        } catch (_: Throwable) {
            false
        }
    }

    fun clearMpvConf(context: Context): Boolean {
        return try {
            val file = mpvConfFile(context)
            !file.exists() || file.delete()
        } catch (_: Throwable) {
            false
        }
    }

    fun readMpvConfUri(context: Context, uri: android.net.Uri): String? {
        return try {
            context.contentResolver.openInputStream(uri)?.use { readStreamCapped(it) }
        } catch (_: Throwable) {
            null
        }
    }

    private fun readStreamCapped(input: java.io.InputStream): String {
        val out = ByteArrayOutputStream()
        val buffer = ByteArray(8192)
        var total = 0
        while (total < CONF_LIMIT) {
            val read = input.read(buffer, 0, minOf(buffer.size, CONF_LIMIT - total))
            if (read <= 0) break
            out.write(buffer, 0, read)
            total += read
        }
        return String(out.toByteArray(), StandardCharsets.UTF_8)
    }

    private fun getterValue(playerOrVideoView: Any?, name: String): Any? {
        if (playerOrVideoView == null) return null
        val targets = listOfNotNull(playerOrVideoView, unwrapPlayer(playerOrVideoView))
        for (target in targets) {
            try {
                val value = target.javaClass.getMethod(name).invoke(target)
                if (value != null) return value
            } catch (_: Throwable) {
            }
        }
        return null
    }

    fun trackInfo(playerOrVideoView: Any?): TrackInfo? =
        getterValue(playerOrVideoView, "getTrackInfo") as? TrackInfo

    fun audioInfo(playerOrVideoView: Any?): String? =
        (getterValue(playerOrVideoView, "getAudioInfo") as? String)?.takeIf { it.isNotBlank() }

    fun videoInfo(playerOrVideoView: Any?): String? =
        (getterValue(playerOrVideoView, "getVideoInfo") as? String)?.takeIf { it.isNotBlank() }

    fun selectTrack(playerOrVideoView: Any?, kind: Int, mpvId: Int): Boolean {
        if (playerOrVideoView == null || kind !in 1..3) return false
        val targets = listOfNotNull(playerOrVideoView, unwrapPlayer(playerOrVideoView))
        for (target in targets) {
            try {
                target.javaClass.getMethod(
                    "selectTrack",
                    Int::class.javaPrimitiveType!!,
                    Int::class.javaPrimitiveType!!,
                ).invoke(target, kind, mpvId)
                return true
            } catch (_: Throwable) {
            }
        }
        return false
    }

    /** Hide both native subtitle slots without discarding either selected ID. */
    fun setSubtitleEnabled(playerOrVideoView: Any?, enabled: Boolean): Boolean {
        if (playerOrVideoView == null) return false
        val targets = listOfNotNull(playerOrVideoView, unwrapPlayer(playerOrVideoView))
        for (target in targets) {
            try {
                target.javaClass.getMethod("setSubtitleEnabled", Boolean::class.javaPrimitiveType!!)
                    .invoke(target, enabled)
                return true
            } catch (_: Throwable) {
            }
        }
        return false
    }

    /**
     * 读取当前播放器解码信息（支持传 videoView 或 mediaPlayer 实例）：
     * 反射调用公开 getDecoderInfo()，非 MPV 或失败时安静返回 null。
     */
    fun decoderInfo(playerOrVideoView: Any?): String? {
        if (playerOrVideoView == null) return null
        return try {
            val direct = readDecoderInfoOn(playerOrVideoView)
            if (direct != null) return direct
            val player = unwrapPlayer(playerOrVideoView) ?: return null
            readDecoderInfoOn(player)
        } catch (_: Throwable) {
            null
        }
    }

    private fun readDecoderInfoOn(target: Any): String? {
        return try {
            val method = target.javaClass.getMethod("getDecoderInfo")
            (method.invoke(target) as? String)?.takeIf { it.isNotBlank() }
        } catch (_: Throwable) {
            null
        }
    }

    private fun unwrapPlayer(view: Any): Any? {
        for (name in listOf("getMediaPlayer", "getPlayer")) {
            try {
                val method = view.javaClass.getMethod(name)
                val result = method.invoke(view)
                if (result != null) return result
            } catch (_: Throwable) {
            }
        }
        var cls: Class<*>? = view.javaClass
        while (cls != null) {
            try {
                val field = cls.getDeclaredField("mMediaPlayer")
                field.isAccessible = true
                field.get(view)?.let { return it }
            } catch (_: Throwable) {
            }
            cls = cls.superclass
        }
        return null
    }
}
