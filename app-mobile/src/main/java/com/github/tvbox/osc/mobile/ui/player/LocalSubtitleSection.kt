package com.github.tvbox.osc.mobile.ui.player

import android.content.ActivityNotFoundException
import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.github.tvbox.osc.subtitle.SubtitleImportPolicy
import com.github.tvbox.osc.subtitle.SubtitleLoadSuccessResult
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

@Composable
internal fun LocalSubtitleSection(session: PlayerSession, onDismiss: () -> Unit) {
    val context = LocalContext.current
    val version = session.subtitleMediaVersion
    val scope = rememberCoroutineScope()
    val dismiss by rememberUpdatedState(onDismiss)
    var loading by remember { mutableStateOf(false) }
    var pickerVersion by remember { mutableStateOf<Long?>(null) }
    var message by remember { mutableStateOf("") }
    var job by remember { mutableStateOf<Job?>(null) }

    val picker = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        val selectedVersion = pickerVersion
        pickerVersion = null
        // A picker can return after a media change or after this panel was closed and reopened.
        if (uri != null && selectedVersion == version && !loading) {
            loading = true
            message = ""
            job = scope.launch {
                var pending: SubtitleLoadSuccessResult? = null
                try {
                    // Assign on IO before returning across the cancellable dispatcher boundary.
                    val result = withContext(Dispatchers.IO) {
                        SubtitleImport.local(context.applicationContext, uri).also { pending = it }
                    }
                    if (!session.applyImportedSubtitle(version, result)) return@launch
                    pending = null // The playback session now owns the private file.
                    Toast.makeText(context, "本地字幕已加载", Toast.LENGTH_SHORT).show()
                    dismiss()
                } catch (e: CancellationException) {
                    throw e
                } catch (e: SubtitleImportPolicy.Problem) {
                    message = e.message.orEmpty()
                } catch (e: SubtitleProblem) {
                    message = e.reason
                } catch (_: Exception) {
                    message = "读取字幕失败，请检查文件或文档提供程序后重试"
                } finally {
                    pending?.let(SubtitleImport::discard)
                    loading = false
                    job = null
                }
            }
        }
    }

    PanelSection("添加字幕")
    Column(Modifier.fillMaxWidth().padding(horizontal = 8.dp)) {
        OutlinedButton(
            onClick = {
                message = ""
                pickerVersion = version
                try {
                    picker.launch(arrayOf("*/*"))
                } catch (_: ActivityNotFoundException) {
                    pickerVersion = null
                    message = "未找到系统文件选择器"
                } catch (_: Exception) {
                    pickerVersion = null
                    message = "无法打开文件选择器，请重试"
                }
            },
            enabled = !loading && pickerVersion == null,
            modifier = Modifier.fillMaxWidth().heightIn(min = 48.dp),
        ) { Text("加载本地字幕") }
        Text(
            "SRT / ASS / SSA / VTT · 最大 10 MiB；复杂特效可能简化显示",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            modifier = Modifier.padding(vertical = 8.dp),
        )
        if (loading) {
            LinearProgressIndicator(Modifier.fillMaxWidth())
            Text(
                "正在读取并检查字幕，原字幕保持不变",
                style = MaterialTheme.typography.bodySmall,
                modifier = Modifier.padding(top = 8.dp).semantics { liveRegion = LiveRegionMode.Polite },
            )
            TextButton(onClick = {
                job?.cancel()
                message = "已取消导入；文档提供程序若未响应，将在其返回后清理"
            }, modifier = Modifier.heightIn(min = 48.dp)) { Text("取消导入") }
        }
        if (message.isNotBlank()) Text(
            message,
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.error,
            modifier = Modifier.padding(vertical = 8.dp).semantics { liveRegion = LiveRegionMode.Polite },
        )
    }
}
