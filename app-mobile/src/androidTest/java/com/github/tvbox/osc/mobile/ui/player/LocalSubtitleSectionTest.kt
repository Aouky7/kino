package com.github.tvbox.osc.mobile.ui.player

import androidx.activity.ComponentActivity
import androidx.activity.compose.LocalActivityResultRegistryOwner
import androidx.activity.result.ActivityResultRegistry
import androidx.activity.result.ActivityResultRegistryOwner
import androidx.activity.result.contract.ActivityResultContract
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.test.junit4.v2.createAndroidComposeRule
import androidx.compose.ui.test.onNodeWithText
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.assertIsEnabled
import androidx.core.app.ActivityOptionsCompat
import androidx.core.content.FileProvider
import java.io.File
import org.junit.Assert.*
import org.junit.Rule
import org.junit.Test

class LocalSubtitleSectionTest {
    @get:Rule val compose = createAndroidComposeRule<ComponentActivity>()

    @Test fun emptyPickerFileShowsRecoverableErrorThenRetryCommits() {
        val activity = compose.activity
        val dir = File(activity.cacheDir, "diagnostics_share").apply { mkdirs() }
        val file = File.createTempFile("subtitle-fixture-", ".SRT", dir)
        val uri = FileProvider.getUriForFile(activity, activity.packageName + ".fileprovider", file)
        val registryOwner = object : ActivityResultRegistryOwner {
            override val activityResultRegistry = object : ActivityResultRegistry() {
                override fun <I, O> onLaunch(requestCode: Int, contract: ActivityResultContract<I, O>,
                    input: I, options: ActivityOptionsCompat?) { dispatchResult(requestCode, uri) }
            }
        }
        lateinit var session: PlayerSession
        var dismissed = false
        compose.runOnIdle { session = PlayerSession(activity) }
        try {
            compose.setContent {
                MaterialTheme {
                    CompositionLocalProvider(LocalActivityResultRegistryOwner provides registryOwner) {
                        LocalSubtitleSection(session) { dismissed = true }
                    }
                }
            }
            compose.onNodeWithText("加载本地字幕").performClick()
            compose.waitUntil(timeoutMillis = 5_000) {
                runCatching { compose.onNodeWithText("字幕文件为空").assertIsDisplayed() }.isSuccess
            }
            assertFalse(dismissed)
            file.writeText("1\n00:00:01,000 --> 00:00:05,000\n人工测试字幕\n\n")
            compose.onNodeWithText("加载本地字幕").performClick()
            compose.waitUntil(timeoutMillis = 5_000) { dismissed }
            compose.runOnIdle {
                assertTrue(session.subtitleOn)
                assertEquals(file.name, session.importedSubtitle?.label)
                assertEquals(file.readText(), File(session.externalSubtitleUrl).readText())
            }
        } finally {
            compose.runOnIdle { session.release() }
            file.delete()
        }
    }

    @Test fun pickerResultAfterMediaInvalidationDoesNotAttachToNewMedia() {
        val activity = compose.activity
        val dir = File(activity.cacheDir, "diagnostics_share").apply { mkdirs() }
        val file = File.createTempFile("subtitle-fixture-", ".srt", dir).apply {
            writeText("1\n00:00:01,000 --> 00:00:05,000\n人工测试字幕\n\n")
        }
        val uri = FileProvider.getUriForFile(activity, activity.packageName + ".fileprovider", file)
        var pendingCode: Int? = null
        val registry = object : ActivityResultRegistry() {
            override fun <I, O> onLaunch(requestCode: Int, contract: ActivityResultContract<I, O>,
                input: I, options: ActivityOptionsCompat?) { pendingCode = requestCode }
        }
        val owner = object : ActivityResultRegistryOwner { override val activityResultRegistry = registry }
        lateinit var session: PlayerSession
        var dismissed = false
        compose.runOnIdle { session = PlayerSession(activity) }
        try {
            compose.setContent {
                MaterialTheme {
                    CompositionLocalProvider(LocalActivityResultRegistryOwner provides owner) {
                        LocalSubtitleSection(session) { dismissed = true }
                    }
                }
            }
            compose.onNodeWithText("加载本地字幕").performClick()
            compose.runOnIdle { session.stopForSwitch() }
            compose.runOnIdle { registry.dispatchResult(requireNotNull(pendingCode), uri) }
            compose.onNodeWithText("加载本地字幕").assertIsEnabled()
            compose.runOnIdle { assertNull(session.importedSubtitle); assertFalse(dismissed) }
        } finally { compose.runOnIdle { session.release() }; file.delete() }
    }
}
