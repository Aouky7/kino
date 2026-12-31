package com.github.tvbox.osc.mobile.security

import android.content.Context
import android.content.pm.ApplicationInfo
import android.content.pm.PackageManager
import android.os.Build
import com.github.tvbox.osc.mobile.BuildConfig
import com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap
import com.github.tvbox.osc.mobile.bootstrap.StartupFailure
import org.json.JSONObject
import java.security.MessageDigest
import java.security.Signature
import java.security.cert.CertificateFactory
import java.security.cert.X509Certificate
import java.util.concurrent.ExecutionException
import java.util.concurrent.FutureTask
import java.util.zip.ZipFile

/** Authenticates the running issuer and the exact capability files sealed by the release build. */
object ReleaseIntegrity {
    @Volatile internal var startupFailure: StartupFailure? = null
        private set
    val failure: String? get() = startupFailure?.message

    // Only the synchronized bootstrap publishes this snapshot, after a successful install.
    class VerifiedHost internal constructor(
        internal val application: Context,
        internal val sourceDir: String,
        internal val uiEntry: String,
        internal val releaseVersion: String,
    )

    /** Bootstrap already checked the embedded issuer. Independently verify the same bytes with the running signer. */
    @JvmStatic
    fun verifyHost(
        application: Context, apk: ZipFile, payload: ByteArray, signature: ByteArray, descriptor: JSONObject,
    ): VerifiedHost? = checkingHost {
        // attachBaseContext supplies the Application itself; applicationContext is not ready yet.
        require(application.packageName == BuildConfig.APPLICATION_ID && apk.name == application.applicationInfo.sourceDir) { "应用身份不匹配" }
        require(application.applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE == 0) { "发行包状态不匹配" }
        require(NativeIdentity.verify(application)) { "发行签名校验失败" }
        val certificate = currentCertificate(application)
        require(hex(MessageDigest.getInstance("SHA-256").digest(certificate.encoded)) == BuildConfig.RELEASE_CERTIFICATE_SHA256) { "发行证书不匹配" }
        require(payload.size <= 4 * 1024 * 1024) { "能力包清单过大" }
        val verifier = Signature.getInstance(if (certificate.publicKey.algorithm == "EC") "SHA256withECDSA" else "SHA256withRSA")
        verifier.initVerify(certificate)
        verifier.update(payload)
        require(verifier.verify(signature)) { "能力包签名无效" }
        require(descriptor.getInt("schema") == 1 && descriptor.getString("applicationId") == BuildConfig.APPLICATION_ID &&
            descriptor.getLong("versionCode") == BuildConfig.VERSION_CODE.toLong() &&
            descriptor.getString("signerSha256") == BuildConfig.RELEASE_CERTIFICATE_SHA256) { "能力包版本不匹配" }
        verifyHostFiles(apk, descriptor)
        VerifiedHost(application, apk.name, descriptor.optString("uiEntry"), descriptor.optString("releaseVersion"))
    }

    fun initialize(application: Context): Boolean = BuildConfig.DEBUG || checkingHost {
        val host = checkNotNull(CapabilityBootstrap.verifiedHost()) { "发行清单尚未验证" }
        check(host.application === application && host.sourceDir == application.applicationInfo.sourceDir) { "应用身份不匹配" }
        requireCapability("host")
        true
    } == true

    private inline fun <T> checkingHost(check: () -> T): T? = try {
        check()
    } catch (error: Exception) {
        recordFailure("校验本体完整性", "软件完整性校验失败，请安装官方原版。", error)
        null
    } catch (error: LinkageError) {
        recordFailure("加载本体原生组件", "软件组件无法加载，请重新安装适合此设备的官方版本。", error)
        null
    }

    private class HostFile(val path: String, val size: Long, val sha256: String)

    internal fun verifyHostFiles(apk: ZipFile, descriptor: JSONObject) {
        val listed = HashSet<String>()
        val groups = listOf(mutableListOf<HostFile>(), mutableListOf<HostFile>())
        val sizes = LongArray(2)
        val files = descriptor.getJSONArray("files")
        for (index in 0 until files.length()) {
            val file = files.getJSONObject(index)
            val path = file.getString("path")
            require(listed.add(path)) { "能力包清单重复" }
            if (file.getString("capability") != "host") continue
            val group = if (sizes[0] <= sizes[1]) 0 else 1
            val entry = HostFile(path, file.getLong("size"), file.getString("sha256"))
            groups[group].add(entry)
            sizes[group] += entry.size
        }
        val actual = HashSet<String>()
        for (entry in apk.entries()) {
            if (entry.isDirectory || isSignature(entry.name) || entry.name == MANIFEST || entry.name == SIGNATURE) continue
            require(actual.add(entry.name)) { "安装包条目重复" }
        }
        require(actual == listed) { "安装包文件已改变" }
        if (groups[1].isEmpty()) return verifyEntries(apk, groups[0])

        // The caller holds the bootstrap monitor. The worker owns its ZIP, digest and buffer,
        // and must not call the bootstrap or any class that depends on the sealed payload.
        val path = apk.name
        val secondary = groups[1]
        val other = FutureTask<Unit> { ZipFile(path).use { verifyEntries(it, secondary) } }
        val worker = Thread(other, "host-verify")
        worker.start()
        try {
            verifyEntries(apk, groups[0])
            other.get()
        } catch (error: ExecutionException) {
            throw error.cause ?: error
        } catch (error: InterruptedException) {
            Thread.currentThread().interrupt()
            throw error
        } finally {
            if (!other.isDone) {
                other.cancel(true)
                var interrupted = false
                while (worker.isAlive) {
                    try { worker.join() } catch (_: InterruptedException) { interrupted = true }
                }
                if (interrupted) Thread.currentThread().interrupt()
            }
        }
    }

    private fun verifyEntries(zip: ZipFile, entries: List<HostFile>) {
        val buffer = ByteArray(65536)
        val digest = MessageDigest.getInstance("SHA-256")
        for (file in entries) {
            val entry = zip.getEntry(file.path) ?: error("本体文件缺失")
            check(entry.size == file.size) { "本体文件大小不匹配" }
            zip.getInputStream(entry).use { stream ->
                while (true) {
                    if (Thread.currentThread().isInterrupted) throw InterruptedException()
                    val count = stream.read(buffer)
                    if (count < 0) break
                    digest.update(buffer, 0, count)
                }
            }
            // digest() resets the state before the next entry.
            check(hex(digest.digest()) == file.sha256) { "本体文件完整性校验失败" }
        }
    }

    @JvmStatic
    fun requireCapability(capability: String) {
        if (BuildConfig.DEBUG) return
        check(failure == null) { failure ?: "发行身份无效" }
        val host = checkNotNull(CapabilityBootstrap.verifiedHost()) { "发行清单尚未验证" }
        check(NativeIdentity.verify(host.application)) { "发行签名校验失败" }
        require(CapabilityBootstrap.hasCapability(capability)) {
            "尚未安装 $capability 插件"
        }
    }

    fun uiEntry(): String {
        requireCapability("ui")
        if (BuildConfig.DEBUG) return "com.github.tvbox.osc.mobile.plugins.BuiltinMobileUiPlugin"
        val host = checkNotNull(CapabilityBootstrap.verifiedHost())
        return NativeIdentity.uiEntry(host.application) ?: host.uiEntry.ifEmpty { error("缺少界面入口") }
    }

    fun releaseVersion(): String = if (BuildConfig.DEBUG) BuildConfig.VERSION_NAME
        else CapabilityBootstrap.verifiedHost()?.releaseVersion?.takeIf { it.isNotBlank() } ?: "unknown"

    fun rejectUi(error: Throwable) = recordFailure("加载界面插件", "界面组件加载失败", error)

    internal fun recordFailure(stage: String, message: String, error: Throwable) {
        android.util.Log.e("ReleaseIntegrity", stage, error)
        startupFailure = StartupFailure(stage, message, error)
    }

    internal fun currentCertificate(context: Context): X509Certificate {
        val manager = context.packageManager
        @Suppress("DEPRECATION")
        val signatures = if (Build.VERSION.SDK_INT >= 28) {
            manager.getPackageInfo(context.packageName, PackageManager.GET_SIGNING_CERTIFICATES).signingInfo!!.apkContentsSigners
        } else manager.getPackageInfo(context.packageName, PackageManager.GET_SIGNATURES).signatures!!
        require(signatures.size == 1) { "不支持的发行签名数量" }
        return CertificateFactory.getInstance("X.509").generateCertificate(signatures[0].toByteArray().inputStream()) as X509Certificate
    }

    @JvmStatic
    fun hex(bytes: ByteArray): String {
        val chars = CharArray(bytes.size * 2)
        for (index in bytes.indices) {
            val value = bytes[index].toInt() and 0xff
            chars[index * 2] = HEX[value ushr 4]
            chars[index * 2 + 1] = HEX[value and 15]
        }
        return String(chars)
    }

    private const val HEX = "0123456789abcdef"
    private val signaturePattern = Regex(".*\\.(SF|RSA|DSA|EC)", RegexOption.IGNORE_CASE)
    private fun isSignature(path: String) = path == "META-INF/MANIFEST.MF" ||
        (path.startsWith("META-INF/") && signaturePattern.matches(path))
    private const val MANIFEST = "assets/koreplay/protection.json"
    private const val SIGNATURE = "assets/koreplay/protection.sig"
}
