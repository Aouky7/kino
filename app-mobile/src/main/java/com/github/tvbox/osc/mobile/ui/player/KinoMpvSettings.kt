package com.github.tvbox.osc.mobile.ui.player

import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.width
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap
import com.github.tvbox.osc.mobile.ui.settings.SettingsBlock
import com.github.tvbox.osc.mobile.ui.settings.SettingsChoices
import com.github.tvbox.osc.mobile.ui.settings.SettingsRow

private val MpvDecodeChoices = listOf(0 to "自动", 1 to "硬件", 2 to "FFmpeg 软件")
private val MpvRendererChoices = listOf(0 to "gpu", 1 to "gpu-next")
private val MpvAudioChoices = listOf(0 to "自动", 1 to "系统硬解", 2 to "系统软解", 3 to "FFmpeg 软件")
private val MpvDirectChoices = listOf(0 to "跟随渲染器", 1 to "优先直出")
private val MpvHdrChoices = listOf(0 to "关闭", 1 to "按屏幕适配")
private val MpvDvOutputs = listOf(0 to "跟随渲染器", 1 to "自动检测", 2 to "尝试直出")
private val MpvDvProfiles = listOf(0 to "默认", 1 to "自动适配", 2 to "转为 8.1", 3 to "仅 HDR10")

@Composable
private fun MpvOutputSettings(decode: Int, panel: Boolean = false) {
    val context = LocalContext.current
    val advanced = remember { KinoMpvBridge.supportsAdvancedOutput() }
    var renderer by remember { mutableIntStateOf(KinoMpvBridge.getRendererMode(context)) }
    val renderers = if (advanced) MpvRendererChoices + (2 to "Vulkan") else MpvRendererChoices
    val rendererHint = if (renderer == 2) "gpu-next 优先使用 Vulkan，初始化失败时尝试 OpenGL ES。下次起播生效。"
        else "gpu 兼容性更好；gpu-next 基于 libplacebo。下次起播生效。"
    MpvChoices("MPV 渲染器", rendererHint, renderers, renderer, panel) {
        KinoMpvBridge.setRendererMode(context, it)
        renderer = it
    }
    if (!remember { KinoMpvBridge.supportsDolbyVisionSettings() }) return
    var output by remember { mutableIntStateOf(KinoMpvBridge.dolbyVisionOutput(context)) }
    var profile by remember { mutableIntStateOf(KinoMpvBridge.dolbyVisionProfile7(context)) }
    val outputHint = when {
        decode == 2 -> "FFmpeg 软件解码不支持直出，切回自动或硬件解码后生效。"
        output == 0 -> "沿用 gpu 或 gpu-next，不请求系统直出。下次起播生效。"
        output == 1 -> "屏幕报告支持时尝试直出，失败时回到渲染器。下次起播生效。"
        else -> "跳过屏幕检测，优先使用硬解。若出现偏色或黑屏，请改为跟随渲染器。"
    }
    val profileHint = when (profile) {
        1 -> "内核按解码能力选择保留原流、转为 8.1 或使用 HDR10 基础层。"
        2 -> "将兼容的 Profile 7 转为 8.1，不保留增强层。"
        3 -> "仅使用 HDR10 基础层，不输出杜比视界。"
        else -> "默认保留原流，允许 mpv.conf 指定处理方式。仅影响 Profile 7 片源。"
    }
    MpvChoices("MPV 杜比视界输出", outputHint, MpvDvOutputs, output, panel) {
        KinoMpvBridge.setDolbyVisionOutput(context, it)
        output = it
    }
    MpvChoices("MPV 杜比视界 · Profile 7", profileHint, MpvDvProfiles, profile, panel) {
        KinoMpvBridge.setDolbyVisionProfile7(context, it)
        profile = it
    }
    if (!advanced) return
    var direct by remember { mutableIntStateOf(KinoMpvBridge.videoDirect(context)) }
    var hdr by remember { mutableIntStateOf(KinoMpvBridge.hdr10Plus(context)) }
    var audio by remember { mutableIntStateOf(KinoMpvBridge.audioMode(context)) }
    val directHint = if (decode == 2) "FFmpeg 软件解码不支持直出。"
        else "仅针对非杜比视界视频。直出会绕过 GPU 滤镜，不可用时回到渲染器。下次起播生效。"
    MpvChoices("MPV 常规视频输出", directHint, MpvDirectChoices, direct, panel) {
        KinoMpvBridge.setVideoDirect(context, it)
        direct = it
    }
    val hdrHint = when {
        decode != 0 -> "需要将视频解码设为“自动”。"
        output == 2 -> "请先取消杜比视界“尝试直出”。"
        direct != 1 -> "需要将常规视频输出设为“优先直出”。"
        profile != 3 -> "需要将 Profile 7 设为“仅 HDR10”，也会影响兼容的 8.1 片源。"
        else -> "仅在支持 HDR10+ 但不支持杜比视界的屏幕上尝试合成。优先保留片源自带的 HDR10+，失败时退回 HDR10。"
    }
    MpvChoices("MPV 杜比视界转 HDR10+", hdrHint, MpvHdrChoices, hdr, panel) {
        KinoMpvBridge.setHdr10Plus(context, it)
        hdr = it
    }
    val audioHint = if (audio == 0) "自动模式保留音频直通。下次起播生效。"
        else "指定解码器会关闭音频直通。若没有声音，请改回自动。"
    MpvChoices("MPV 音频解码", audioHint, MpvAudioChoices, audio, panel) {
        KinoMpvBridge.setAudioMode(context, it)
        audio = it
    }
}

@Composable
private fun MpvChoices(
    title: String, hint: String, choices: List<Pair<Int, String>>, selected: Int,
    panel: Boolean, onSelect: (Int) -> Unit,
) {
    if (panel) {
        PanelSection(title)
        choices.forEachIndexed { index, (mode, label) ->
            if (index > 0) PanelDivider()
            PanelRow(title = label, selected = selected == mode) { onSelect(mode) }
        }
        PanelSection(hint)
    } else {
        SettingsBlock(title = title, hint = hint) {
            SettingsChoices(choices, selected, onSelect, columns = if (choices.size == 3) 3 else 2)
        }
    }
}

private fun mpvCapable(): Boolean {
    return try {
        CapabilityBootstrap.hasCapability("mpv")
    } catch (_: Throwable) {
        false
    }
}

/** 播放设置页「渲染与解码」分组内嵌的 MPV 设置块；仅 MPV capability 存在时展示。 */
@Composable
internal fun KinoMpvSettingsBlocks() {
    if (!mpvCapable()) return
    val context = LocalContext.current
    var decode by remember { mutableIntStateOf(KinoMpvBridge.getVideoDecodeMode(context)) }
    var confVersion by remember { mutableIntStateOf(0) }
    var showConf by remember { mutableStateOf(false) }

    SettingsBlock(title = "MPV 视频解码", hint = "下次起播生效；当前实际状态见播放器信息") {
        SettingsChoices(MpvDecodeChoices, decode, { mode ->
            KinoMpvBridge.setVideoDecodeMode(context, mode)
            decode = mode
        })
    }
    MpvOutputSettings(decode)
    val confSummary = remember(confVersion) {
        if (KinoMpvBridge.readMpvConf(context).isBlank()) "未配置" else "已配置"
    }
    SettingsRow(
        title = "mpv.conf",
        subtitle = "每行 key=value，可导入或手动编辑，保存后下次起播生效",
        value = confSummary,
        divider = false,
        onClick = { showConf = true },
    )

    if (showConf) {
        KinoMpvConfDialog(
            onDismiss = {
                showConf = false
                confVersion++
            },
        )
    }
}

/** 播放器「更多设置」下钻页内容（经典与现代面板共用 PanelRow，自动适配现代样式）。 */
@Composable
internal fun KinoMpvPanelContent() {
    if (!mpvCapable()) {
        PanelRow(title = "MPV 插件未启用", detail = "请到插件管理中安装并启用") {}
        return
    }
    val context = LocalContext.current
    var decode by remember { mutableIntStateOf(KinoMpvBridge.getVideoDecodeMode(context)) }
    var confVersion by remember { mutableIntStateOf(0) }
    var showConf by remember { mutableStateOf(false) }

    PanelSection("MPV 视频解码")
    MpvDecodeChoices.forEachIndexed { index, (mode, label) ->
        PanelRow(title = label, selected = decode == mode) {
            KinoMpvBridge.setVideoDecodeMode(context, mode)
            decode = mode
        }
        if (index != MpvDecodeChoices.lastIndex) PanelDivider()
    }
    MpvOutputSettings(decode, panel = true)
    PanelSection("配置文件")
    val confSummary = remember(confVersion) {
        if (KinoMpvBridge.readMpvConf(context).isBlank()) "未配置" else "已配置"
    }
    PanelRow(
        title = "mpv.conf",
        detail = "$confSummary · 点击编辑",
    ) { showConf = true }

    if (showConf) {
        KinoMpvConfDialog(
            onDismiss = {
                showConf = false
                confVersion++
            },
        )
    }
}

/** mpv.conf 编辑/导入/清空/保存对话框，与 Kino MpvConfDialog 行为对齐。 */
@Composable
internal fun KinoMpvConfDialog(onDismiss: () -> Unit) {
    val context = LocalContext.current
    var draft by remember { mutableStateOf(KinoMpvBridge.readMpvConf(context)) }
    val importLauncher = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            val text = KinoMpvBridge.readMpvConfUri(context, uri)
            if (text != null) {
                draft = text.take(64 * 1024)
                Toast.makeText(context, "已载入，按保存生效", Toast.LENGTH_SHORT).show()
            } else {
                Toast.makeText(context, "无法读取所选文件", Toast.LENGTH_SHORT).show()
            }
        }
    }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("mpv.conf") },
        text = {
            Column {
                Text("每行 key=value，保存后下次起播生效")
                Spacer(Modifier.height(10.dp))
                OutlinedTextField(
                    value = draft,
                    onValueChange = { draft = it.take(64 * 1024) },
                    modifier = Modifier.fillMaxWidth(),
                    minLines = 8,
                    maxLines = 14,
                    placeholder = { Text("volume-max=130\nprofile=high-quality\ndeband=yes") },
                )
                Spacer(Modifier.height(6.dp))
                Row {
                    TextButton(onClick = {
                        try {
                            importLauncher.launch(arrayOf("*/*"))
                        } catch (_: Throwable) {
                            Toast.makeText(context, "当前界面不支持选择文件", Toast.LENGTH_SHORT).show()
                        }
                    }) { Text("导入") }
                    Spacer(Modifier.width(8.dp))
                    TextButton(onClick = { draft = "" }) { Text("清空") }
                }
            }
        },
        confirmButton = {
            TextButton(onClick = {
                val ok = KinoMpvBridge.writeMpvConf(context, draft)
                Toast.makeText(context, if (ok) "已保存，下次起播生效" else "保存失败", Toast.LENGTH_SHORT).show()
                if (ok) onDismiss()
            }) { Text("保存") }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("取消") }
        },
    )
}
