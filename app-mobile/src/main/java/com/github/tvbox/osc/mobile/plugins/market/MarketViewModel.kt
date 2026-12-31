package com.github.tvbox.osc.mobile.plugins.market

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import java.io.File
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.NonCancellable
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

internal class MarketViewModel(application: Application) : AndroidViewModel(application) {
    private val repository = MarketRepository(application)
    private val mutableState = MutableStateFlow(PluginMarketState(sourceUrl = repository.sourceUrl, proxyPrefix = repository.proxyPrefix,
        hostVersionKnown = false, releaseInstallSupported = false, hostVersionLabel = "正在读取本体版本…",
        homeUpdateNoticesEnabled = repository.homeUpdateNoticesEnabled, ignoredHomeUpdates = repository.ignoredHomeUpdates))
    val state = mutableState.asStateFlow()
    private var refreshJob: Job? = null
    private var operationJob: Job? = null
    private var installedJob: Job? = null
    private var refreshGeneration = 0
    private var sourceGeneration = 0
    private var installedGeneration = 0
    private var lastAttemptAt = 0L
    private var lastRefreshFailed = false
    private var pendingApk: File? = null
    private var pendingApkTarget: Triple<String, String, String>? = null
    private var pendingApkPrefix = ""
    private var lastInstallRequest: Pair<MarketEntry, MarketVersion>? = null
    private var lastBatch = false
    private var resultSequence = 0L

    init {
        installedJob = viewModelScope.launch {
            val originalSource = mutableState.value.sourceUrl
            val originalGeneration = sourceGeneration
            val cache = withContext(Dispatchers.IO) { repository.cachedCatalog() }
            // A same-source network refresh may start in onResume while disk I/O is pending.
            // It must not hide the usable cache; only an actual source change invalidates this read.
            if (mutableState.value.catalog == null && mutableState.value.sourceUrl == originalSource && originalGeneration == sourceGeneration)
                mutableState.update { it.copy(catalog = cache, cached = cache != null) }
            refreshInstalledNow()
            refreshIfStale()
        }
    }

    fun refreshInstalled() {
        if (installedJob?.isActive == true) return
        refreshAfterPluginChange()
    }

    // A scan started before a local install/removal cannot stand in for the post-change scan.
    fun refreshAfterPluginChange() {
        installedJob = viewModelScope.launch { refreshInstalledNow() }
    }

    private suspend fun refreshInstalledNow() {
        val generation = ++installedGeneration
        try {
            val installed = withContext(Dispatchers.IO) { repository.installedState(mutableState.value) }
            if (generation == installedGeneration) mutableState.update { it.copy(installedVersions = installed.installedVersions,
                hostVersion = installed.hostVersion, hostVersionCode = installed.hostVersionCode,
                hostVersionKnown = installed.hostVersionKnown, hostVersionLabel = installed.hostVersionLabel,
                releaseInstallSupported = installed.releaseInstallSupported, installationUnsupportedReason = installed.installationUnsupportedReason,
                hostApi = installed.hostApi, supportedAbis = installed.supportedAbis,
                deviceAbis = installed.deviceAbis, sdkInt = installed.sdkInt, guardDigests = installed.guardDigests) }
        } catch (cancelled: CancellationException) { throw cancelled }
        catch (_: Exception) { /* A missing optional plugin must not make a cached market unavailable. */ }
    }

    fun refreshIfStale() {
        if (mutableState.value.sourceUrl.isBlank() || mutableState.value.loading) return
        val now = System.currentTimeMillis()
        if (shouldRefreshMarket(now, repository.checkedAt, lastAttemptAt, lastRefreshFailed)) refresh()
    }

    fun saveSource(source: String, prefix: String) {
        if (mutableState.value.busy) return
        val url = source.trim()
        val head = prefix.trim()
        try {
            if (url.isNotEmpty()) marketDownloadAddress(url, head)
            val changed = url != mutableState.value.sourceUrl
            refreshJob?.cancel()
            refreshGeneration++
            repository.saveSource(url, head)
            if (changed) sourceGeneration++
            lastAttemptAt = 0
            lastRefreshFailed = false
            mutableState.update { it.copy(sourceUrl = url, proxyPrefix = head,
                catalog = if (changed) null else it.catalog, cached = if (changed) false else it.cached,
                loading = false, message = null, error = false) }
            if (url.isNotEmpty()) refresh()
        } catch (error: Exception) {
            mutableState.update { it.copy(message = marketNetworkFailure(error), error = true) }
        }
    }

    fun refresh() {
        val current = mutableState.value
        if (current.sourceUrl.isBlank() || current.loading) return
        val generation = ++refreshGeneration
        lastAttemptAt = System.currentTimeMillis()
        mutableState.update { it.copy(loading = true, message = null, error = false) }
        refreshJob = viewModelScope.launch {
            try {
                val catalog = withContext(Dispatchers.IO) { repository.loadCatalog(current.sourceUrl, current.proxyPrefix) }
                if (generation == refreshGeneration) {
                    lastRefreshFailed = false
                    mutableState.update { it.copy(catalog = catalog, cached = false) }
                }
                refreshInstalledNow()
            } catch (cancelled: CancellationException) { throw cancelled }
            catch (error: Exception) {
                if (generation == refreshGeneration) {
                    lastRefreshFailed = true
                    mutableState.update { it.copy(message = marketNetworkFailure(error), error = true) }
                }
            } finally {
                if (generation == refreshGeneration) mutableState.update { it.copy(loading = false) }
            }
        }
    }

    fun install(entry: MarketEntry, version: MarketVersion) {
        val current = mutableState.value
        if (current.busy) return
        lastBatch = false
        lastInstallRequest = entry to version
        if (current.catalog?.entries?.none { it == entry && version in it.versions } != false) {
            emitResult(entry, version, MarketResultStatus.ERROR, "市场已变更，请重新选择版本")
            return
        }
        current.compatibility(version)?.let { reason ->
            emitResult(entry, version, MarketResultStatus.ERROR, reason)
            return
        }
        mutableState.update { it.copy(operation = MarketOperation.DOWNLOADING,
            progress = MarketProgress(entry.id, version.version, 0, version.size),
            installResult = null, message = null, error = false) }
        operationJob = viewModelScope.launch {
            var temporary: File? = null
            try {
                val downloaded = repository.download(entry, version, current.proxyPrefix) { received, total ->
                    mutableState.update { state ->
                        if (state.operation == MarketOperation.DOWNLOADING) {
                            state.copy(progress = MarketProgress(entry.id, version.version, received, total ?: version.size))
                        } else state
                    }
                }
                temporary = downloaded
                ensureActive()
                mutableState.update { it.copy(operation = MarketOperation.VERIFYING) }
                withContext(Dispatchers.IO) { repository.verifyDownload(downloaded, version) { isActive } }
                ensureActive()
                mutableState.update { it.copy(operation = MarketOperation.INSTALLING) }
                if (entry.kind == "host") {
                    pendingApk = withContext(Dispatchers.IO) { repository.prepareApk(downloaded, version) }
                    pendingApkTarget = Triple(entry.id, entry.name, version.version)
                    pendingApkPrefix = ""
                    mutableState.update { it.copy(pendingApk = true) }
                    launchPendingApk()
                } else {
                    withContext(Dispatchers.IO) { repository.installPlugin(downloaded, entry, version) }
                    refreshInstalledNow()
                    emitResult(
                        entry,
                        version,
                        MarketResultStatus.SUCCESS,
                        "${entry.name} v${version.version} 已安装完成，重启应用后生效。",
                        restartRequired = true,
                    )
                }
            } catch (cancelled: CancellationException) {
                emitResult(entry, version, MarketResultStatus.CANCELLED, "已取消下载 ${entry.name} v${version.version}")
                throw cancelled
            } catch (error: Exception) {
                emitResult(entry, version, MarketResultStatus.ERROR, marketNetworkFailure(error))
            } finally {
                // 必须在挂起清理之前归零状态：协程取消后 withContext 返回外层上下文会重抛 CancellationException，
                // 放在后面会导致 operation 永远停在 DOWNLOADING、取消按钮彻底失效。
                mutableState.update { it.copy(operation = MarketOperation.IDLE, progress = null) }
                val toDelete = temporary
                if (toDelete != null) {
                    withContext(NonCancellable + Dispatchers.IO) { toDelete.delete() }
                }
            }
        }
    }

    /**
     * Updates every compatible entry in one flow. The host APK still has to go through Android's
     * package installer, so when a host update is present it goes first and a pending marker lets
     * the plugin part resume automatically when the market is opened again on the new host.
     */
    fun updateAll() {
        val current = mutableState.value
        if (current.busy) return
        val targets = current.updateTargets
        if (targets.isEmpty()) {
            mutableState.update { it.copy(message = "当前没有可安装的更新", error = false) }
            return
        }
        lastBatch = true
        lastInstallRequest = null
        val host = targets.firstOrNull { it.first.kind == "host" }
        if (host != null) {
            // Count every plugin update in the catalog, not only those compatible with the old host:
            // the plugin pass runs after the new host is installed and re-checks compatibility then.
            val pluginUpdates = current.updates.count { it.entryId != host.first.id }
            launchHostUpdate(host, targets, pluginUpdates)
        } else launchPluginUpdates(targets)
    }

    /** Called when the market opens; continues a one-tap update after the new host is installed. */
    fun resumePendingUpdate() {
        if (mutableState.value.busy) return
        val current = mutableState.value
        val pendingVersion = repository.pendingBatchHostVersion
        val pendingCode = repository.pendingBatchHostCode
        if (pendingVersion.isBlank() && pendingCode <= 0L) return
        if (!current.hostVersionKnown || current.catalog == null) return
        val hostReady = if (pendingCode > 0L) current.hostVersionCode >= pendingCode
            else compareMarketVersions(current.hostVersion, pendingVersion) >= 0
        repository.clearPendingBatchHost()
        if (!hostReady) {
            mutableState.update {
                it.copy(message = "本体尚未完成更新，一键更新已暂停；请先更新本体后再试", error = true)
            }
            return
        }
        val targets = current.updateTargets.filter { it.first.kind != "host" }
        if (targets.isEmpty()) return
        lastBatch = true
        lastInstallRequest = null
        launchPluginUpdates(targets, continuation = true)
    }

    private fun launchHostUpdate(
        host: Pair<MarketEntry, MarketVersion>,
        targets: List<Pair<MarketEntry, MarketVersion>>,
        pluginCount: Int,
    ) {
        val (entry, version) = host
        mutableState.update {
            it.copy(
                operation = MarketOperation.DOWNLOADING,
                progress = MarketProgress(entry.id, version.version, 0, version.size, batchIndex = 1, batchTotal = targets.size),
                installResult = null,
                message = null,
                error = false,
            )
        }
        operationJob = viewModelScope.launch {
            var temporary: File? = null
            try {
                val downloaded = repository.download(entry, version, mutableState.value.proxyPrefix) { received, total ->
                    mutableState.update { state ->
                        if (state.operation == MarketOperation.DOWNLOADING) {
                            state.copy(progress = state.progress?.copy(received = received, total = total ?: version.size))
                        } else state
                    }
                }
                temporary = downloaded
                ensureActive()
                mutableState.update { it.copy(operation = MarketOperation.VERIFYING) }
                withContext(Dispatchers.IO) { repository.verifyDownload(downloaded, version) { isActive } }
                ensureActive()
                mutableState.update { it.copy(operation = MarketOperation.INSTALLING) }
                pendingApk = withContext(Dispatchers.IO) { repository.prepareApk(downloaded, version) }
                pendingApkTarget = Triple(entry.id, entry.name, version.version)
                if (pluginCount > 0) repository.savePendingBatchHost(version.version, version.versionCode)
                else repository.clearPendingBatchHost()
                mutableState.update { it.copy(pendingApk = true) }
                pendingApkPrefix = if (pluginCount > 0) {
                    "本体安装完成后重新打开 Kino，进入插件市场会自动继续更新其余 $pluginCount 个组件。\n"
                } else ""
                launchPendingApk()
            } catch (cancelled: CancellationException) {
                emitResult(entry, version, MarketResultStatus.CANCELLED, "已取消更新 ${entry.name} v${version.version}", batch = true)
                throw cancelled
            } catch (error: Exception) {
                emitResult(entry, version, MarketResultStatus.ERROR, marketNetworkFailure(error), batch = true)
            } finally {
                mutableState.update { it.copy(operation = MarketOperation.IDLE, progress = null) }
                val toDelete = temporary
                if (toDelete != null) withContext(NonCancellable + Dispatchers.IO) { toDelete.delete() }
            }
        }
    }

    private fun launchPluginUpdates(
        targets: List<Pair<MarketEntry, MarketVersion>>,
        continuation: Boolean = false,
    ) {
        if (targets.isEmpty()) return
        mutableState.update {
            it.copy(
                operation = MarketOperation.DOWNLOADING,
                progress = MarketProgress(
                    targets.first().first.id, targets.first().second.version, 0, targets.first().second.size,
                    batchIndex = 1, batchTotal = targets.size,
                ),
                installResult = null,
                message = null,
                error = false,
            )
        }
        operationJob = viewModelScope.launch {
            val updated = mutableListOf<String>()
            val failures = linkedMapOf<String, String>()
            try {
                for ((index, target) in targets.withIndex()) {
                    ensureActive()
                    val (entry, version) = target
                    mutableState.update {
                        it.copy(
                            operation = MarketOperation.DOWNLOADING,
                            progress = MarketProgress(
                                entry.id, version.version, 0, version.size,
                                batchIndex = index + 1, batchTotal = targets.size,
                            ),
                        )
                    }
                    var temporary: File? = null
                    try {
                        val downloaded = repository.download(entry, version, mutableState.value.proxyPrefix) { received, total ->
                            mutableState.update { state ->
                                if (state.operation == MarketOperation.DOWNLOADING) {
                                    state.copy(progress = state.progress?.copy(received = received, total = total ?: version.size))
                                } else state
                            }
                        }
                        temporary = downloaded
                        ensureActive()
                        mutableState.update { it.copy(operation = MarketOperation.VERIFYING) }
                        withContext(Dispatchers.IO) { repository.verifyDownload(downloaded, version) { isActive } }
                        ensureActive()
                        mutableState.update { it.copy(operation = MarketOperation.INSTALLING) }
                        withContext(Dispatchers.IO) { repository.installPlugin(downloaded, entry, version) }
                        updated += "${entry.name} v${version.version}"
                        refreshInstalledNow()
                    } catch (cancelled: CancellationException) {
                        throw cancelled
                    } catch (error: Exception) {
                        failures[entry.id] = "${entry.name}：${error.message?.takeIf { it.isNotBlank() } ?: marketNetworkFailure(error)}"
                    } finally {
                        val toDelete = temporary
                        if (toDelete != null) withContext(NonCancellable + Dispatchers.IO) { toDelete.delete() }
                    }
                }
                val message = batchSummary(updated, failures, continuation)
                when {
                    updated.isEmpty() -> emitBatchResult(MarketResultStatus.ERROR, message, restartRequired = false)
                    failures.isNotEmpty() -> emitBatchResult(MarketResultStatus.SUCCESS, message, restartRequired = true, partial = true)
                    else -> emitBatchResult(MarketResultStatus.SUCCESS, message, restartRequired = true)
                }
            } catch (cancelled: CancellationException) {
                if (updated.isEmpty()) {
                    emitBatchResult(MarketResultStatus.CANCELLED, "已取消一键更新")
                } else {
                    emitBatchResult(
                        MarketResultStatus.SUCCESS,
                        "已取消一键更新：已更新 ${updated.size} 个组件，\n重启应用后生效。",
                        restartRequired = true,
                        partial = true,
                    )
                }
                throw cancelled
            } finally {
                mutableState.update { it.copy(operation = MarketOperation.IDLE, progress = null) }
            }
        }
    }

    private fun batchSummary(
        updated: List<String>,
        failures: Map<String, String>,
        continuation: Boolean,
    ): String = buildString {
        if (updated.isNotEmpty()) {
            append(if (continuation) "已继续更新 " else "已更新 ")
            append(updated.size).append(" 个组件：")
            append(updated.joinToString("、")).append("。\n")
        }
        if (failures.isNotEmpty()) {
            if (isNotEmpty()) append("\n")
            append("${failures.size} 个未更新：\n")
            append(failures.values.joinToString("\n"))
            append("\n")
        }
        if (updated.isNotEmpty()) {
            append(if (failures.isEmpty()) "重启应用后生效。" else "已更新的组件需重启应用后生效。")
        } else {
            append("没有组件更新成功，请检查网络或稍后重试。")
        }
    }.trim()

    private fun emitBatchResult(
        status: MarketResultStatus,
        message: String,
        restartRequired: Boolean = false,
        partial: Boolean = false,
    ) {
        mutableState.update {
            it.copy(
                installResult = MarketInstallResult(
                    id = ++resultSequence,
                    entryId = "batch",
                    entryName = "一键更新",
                    kind = "batch",
                    version = "",
                    status = status,
                    message = message,
                    restartRequired = restartRequired,
                    batch = true,
                    partial = partial,
                ),
                message = null,
                error = false,
                restartRequired = it.restartRequired || restartRequired,
            )
        }
    }

    fun retryLastInstall() {
        if (lastBatch) {
            updateAll()
            return
        }
        val (entry, version) = lastInstallRequest ?: return
        install(entry, version)
    }

    fun cancel() {
        if (mutableState.value.operation == MarketOperation.DOWNLOADING || mutableState.value.operation == MarketOperation.VERIFYING)
            operationJob?.cancel()
    }

    fun dismissMessage() { mutableState.update { it.copy(message = null, error = false, installResult = null) } }

    fun dismissInstallResult() { mutableState.update { it.copy(installResult = null) } }

    fun dismissHomeUpdates() { mutableState.update { it.copy(homeUpdatesDismissed = true) } }

    fun ignoreHomeUpdates() {
        val ignored = repository.ignoreHomeUpdates(mutableState.value.homeUpdates)
        mutableState.update { it.copy(ignoredHomeUpdates = ignored) }
    }

    fun setHomeUpdateNoticesEnabled(enabled: Boolean) {
        repository.setHomeUpdateNoticesEnabled(enabled)
        mutableState.update { it.copy(homeUpdateNoticesEnabled = enabled,
            homeUpdatesDismissed = if (enabled) false else it.homeUpdatesDismissed) }
    }

    fun resumeApkInstall() {
        if (mutableState.value.busy || pendingApk == null) return
        try { launchPendingApk() }
        catch (error: Exception) {
            val target = pendingApkTarget
            if (target != null) {
                mutableState.update {
                    it.copy(
                        installResult = MarketInstallResult(
                            id = ++resultSequence,
                            entryId = target.first,
                            entryName = target.second,
                            kind = "host",
                            version = target.third,
                            status = MarketResultStatus.ERROR,
                            message = marketNetworkFailure(error),
                        ),
                    )
                }
            } else {
                mutableState.update { it.copy(message = marketNetworkFailure(error), error = true) }
            }
        }
    }

    private fun launchPendingApk() {
        val file = pendingApk ?: return
        val prefix = pendingApkPrefix
        val launched = repository.launchApkInstaller(file)
        val target = pendingApkTarget ?: Triple("host", "Koreplay 本体", "")
        val status = if (launched) MarketResultStatus.APK_LAUNCHED else MarketResultStatus.APK_PERMISSION
        val text = prefix + if (launched) "已打开 Android 系统安装界面，请按系统提示完成安装。"
        else "请先在系统设置中允许本应用安装安装包，返回后点击「继续安装本体」。"
        mutableState.update {
            it.copy(
                installResult = MarketInstallResult(
                    id = ++resultSequence,
                    entryId = target.first,
                    entryName = target.second,
                    kind = "host",
                    version = target.third,
                    status = status,
                    message = text,
                ),
                message = null,
                error = false,
            )
        }
    }

    private fun emitResult(
        entry: MarketEntry,
        version: MarketVersion,
        status: MarketResultStatus,
        text: String,
        restartRequired: Boolean = false,
        batch: Boolean = false,
        partial: Boolean = false,
    ) {
        mutableState.update {
            it.copy(
                installResult = MarketInstallResult(
                    id = ++resultSequence,
                    entryId = entry.id,
                    entryName = entry.name,
                    kind = entry.kind,
                    version = version.version,
                    status = status,
                    message = text,
                    restartRequired = restartRequired,
                    batch = batch,
                    partial = partial,
                ),
                message = null,
                error = false,
                restartRequired = it.restartRequired || restartRequired,
            )
        }
    }
}
