package com.github.tvbox.osc.mobile.ui.player

import android.widget.Toast
import com.github.tvbox.osc.mobile.data.PlayRequest
import java.lang.reflect.Method

/** 反射桥接下载插件入口，下载插件未安装或未启用时安静降级。 */
internal object KinoDownloadMenuBridge {
    private const val DOWNLOAD_CORE = "com.github.tvbox.osc.mobile.ext.download.DownloadCore"

    private fun coreMethod(name: String): Method? {
        return try {
            val clazz = Class.forName(DOWNLOAD_CORE)
            when (name) {
                "enqueue", "refreshFromPlay" -> clazz.getMethod(name, String::class.java, Map::class.java, String::class.java)
                else -> null
            }
        } catch (_: Throwable) {
            null
        }
    }

    /** 起播时刷新下载任务里可能失效的链接（暂停中跳过由 DownloadCore 自行判断）。 */
    fun notifyPlay(request: PlayRequest) {
        try {
            if (request.url.isBlank()) return
            val method = coreMethod("refreshFromPlay") ?: return
            method.invoke(null, request.url, request.headers, request.title)
        } catch (_: Throwable) {
            // 绝不影响播放
        }
    }

    /** 菜单点击：把当前播放请求加入下载。 */
    fun enqueue(session: PlayerSession) {
        val request: PlayRequest? = try {
            session.mediaRequest
        } catch (_: Throwable) {
            null
        }
        val url = request?.url.orEmpty()
        if (url.isBlank()) {
            toast("没有可下载的内容")
            return
        }
        val headers: Map<String, String> = request?.headers ?: emptyMap()
        val title: String = request?.title.orEmpty()
        val result = try {
            coreMethod("enqueue")?.invoke(null, url, headers, title)
        } catch (_: Throwable) {
            null
        }
        toast(if (result != null) "已加入下载" else "下载插件未安装或未启用")
    }

    private fun toast(text: String) {
        try {
            val context = com.github.tvbox.osc.base.App.getInstance() ?: return
            Toast.makeText(context, text, Toast.LENGTH_SHORT).show()
        } catch (_: Throwable) {
        }
    }
}
