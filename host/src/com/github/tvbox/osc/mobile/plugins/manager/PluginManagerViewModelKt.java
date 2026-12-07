package com.github.tvbox.osc.mobile.plugins.manager;

import com.koreplay.plugins.open.OpenPluginCatalog;
import java.net.SocketTimeoutException;
import java.net.UnknownHostException;
import java.util.List;
import java.util.concurrent.ConcurrentHashMap;
import java.util.zip.ZipException;
import javax.net.ssl.SSLHandshakeException;

/** Recovered from the fixed Hotfix2 DEX; title ownership stays in the catalog. */
public abstract class PluginManagerViewModelKt {
    private static final ConcurrentHashMap<String, String> extensionTitles =
            new ConcurrentHashMap<>();

    // The build removes only javac's implicit Object constructor and restores synthetic flags.
    public static final String access$installFailure(Exception error) {
        return installFailure(error);
    }

    public static final void access$rememberTitles(List installed) {
        rememberTitles(installed);
    }

    public static final String installFailure(Exception error) {
        if (error instanceof UnknownHostException) {
            return "无法连接下载地址，请检查链接和网络";
        }
        if (error instanceof SocketTimeoutException) {
            return "下载超时，请重试";
        }
        if (error instanceof SSLHandshakeException) {
            return "下载地址的证书校验失败";
        }
        if (error instanceof ZipException) {
            return "文件不是有效的插件包，请检查文件或下载链接";
        }
        String message = ((Throwable) error).getMessage();
        return message == null ? "操作失败，请重试" : message;
    }

    public static final String pluginTitle(String id) {
        return OpenPluginCatalog.title(id);
    }

    public static final void rememberTitles(List installed) {
        OpenPluginCatalog.remember(installed);
    }
}
