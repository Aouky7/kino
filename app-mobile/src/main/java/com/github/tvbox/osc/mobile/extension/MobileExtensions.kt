package com.github.tvbox.osc.mobile.extension

import com.github.tvbox.osc.mobile.BuildConfig
import com.github.tvbox.osc.mobile.bootstrap.CapabilityBootstrap
import com.github.tvbox.osc.mobile.security.ReleaseIntegrity
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicBoolean

/**
 * 加载已安装的扩展插件。正式包里扩展 id 来自启动时验证通过的插件文件，本体和界面插件
 * 都不写死任何扩展的名字；debug 包没有插件拆分，按 BuildConfig.DEBUG_EXTENSIONS 加载源码里的扩展。
 */
object MobileExtensions {
    private const val ENTRY_PACKAGE = "com.github.tvbox.osc.mobile.ext."
    private const val ENTRY_CLASS = ".PluginEntry"

    private val failureMap = LinkedHashMap<String, String>()
    private val loadLock = Any()
    private val warmupExecutor = Executors.newSingleThreadExecutor { runnable ->
        Thread(runnable, "mobile-ext-preload").apply { isDaemon = true }
    }
    private val warmupQueued = AtomicBoolean(false)

    /** 加载失败的扩展：id → 原因 */
    val failures: Map<String, String> @Synchronized get() = LinkedHashMap(failureMap)

    @Volatile
    private var cachedRegistry: ExtensionRegistry? = null

    /**
     * 公开签名不变：首次同步访问通过同一把锁一次性初始化；
     * 若后台预热已完成，主线程只读 @Volatile 引用，不再执行 Class.forName / register。
     */
    val registry: ExtensionRegistry
        get() {
            cachedRegistry?.let { return it }
            return synchronized(loadLock) {
                cachedRegistry ?: load().also { cachedRegistry = it }
            }
        }

    /**
     * 后台预加载扩展类字节码（initialize=false 不提前跑静态初始化）并构造 ExtensionRegistry。
     * ExtensionRegistry.register 只写纯内存 ArrayList（见 ExtensionRegistry 各 add 方法），
     * 且与界面组合读取之间由 loadLock + @Volatile 保证安全发布与 happens-before。
     */
    fun warmup() {
        if (cachedRegistry != null) return
        if (!warmupQueued.compareAndSet(false, true)) return
        warmupExecutor.execute {
            runCatching {
                val loader = MobileExtensions::class.java.classLoader
                for (id in installedIds()) {
                    runCatching { Class.forName(ENTRY_PACKAGE + id + ENTRY_CLASS, false, loader) }
                }
                registry
            }
        }
    }

    private fun installedIds(): List<String> =
        if (BuildConfig.DEBUG) BuildConfig.DEBUG_EXTENSIONS.split(',').map { it.trim() }.filter { it.isNotEmpty() }
        else CapabilityBootstrap.extensionIds().sorted()

    @Synchronized
    private fun load(): ExtensionRegistry {
        val result = ExtensionRegistry()
        for (id in installedIds()) {
            // 一个扩展坏了只丢它自己的入口，不连累界面和其它扩展
            val own = ExtensionRegistry()
            try {
                ReleaseIntegrity.requireCapability(id)
                val extension = Class.forName(ENTRY_PACKAGE + id + ENTRY_CLASS, true, MobileExtensions::class.java.classLoader)
                    .getDeclaredConstructor().newInstance() as MobileExtension
                extension.register(own)
                result.addAll(own)
            } catch (error: Throwable) {
                // ART 拒绝加载插件包时抛的是 InternalError，按这个扩展坏掉处理
                if (error is VirtualMachineError && error !is InternalError) throw error
                android.util.Log.e("MobileExtensions", "Extension $id failed to load", error)
                failureMap[id] = "扩展加载失败，请更新此插件或本体"
            }
        }
        return result
    }
}
