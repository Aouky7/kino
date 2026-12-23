package com.github.tvbox.osc.mobile.ext.download

import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Download
import androidx.compose.ui.graphics.Color
import com.github.tvbox.osc.mobile.extension.ExtensionRegistry
import com.github.tvbox.osc.mobile.extension.MobileExtension
import com.github.tvbox.osc.mobile.extension.SettingsEntry

/** Registers the download extension with the source-built host; engine logic stays in DownloadCore. */
class PluginEntry : MobileExtension {
    override fun register(registry: ExtensionRegistry) {
        registry.onAppStart { context -> DownloadCore.attach(context) }
        registry.settingsEntry(
            SettingsEntry(
                id = "download.manager",
                group = "服务与存储",
                title = "下载管理",
                icon = Icons.Rounded.Download,
                iconColor = Color(0xFF2196F3),
                order = 20,
                value = { DownloadCore.summaryLive() },
                onClick = { DownloadCore.openManager() },
            ),
        )
    }
}
