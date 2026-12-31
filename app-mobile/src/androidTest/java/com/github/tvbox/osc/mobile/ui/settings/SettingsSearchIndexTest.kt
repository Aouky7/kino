package com.github.tvbox.osc.mobile.ui.settings

import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Tune
import androidx.compose.runtime.SideEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.test.junit4.v2.createComposeRule
import com.github.tvbox.osc.mobile.extension.ExtensionSettingsSearchLink
import com.github.tvbox.osc.mobile.extension.SettingsEntry
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotSame
import org.junit.Assert.assertNull
import org.junit.Assert.assertSame
import org.junit.Rule
import org.junit.Test

class SettingsSearchIndexTest {
    @get:Rule val compose = createComposeRule()

    @Test
    fun blankSkipsIndexTypingReusesItAndMetadataOrNavigationChangesInvalidateIt() {
        val extension = SettingsEntry(
            "demo", "扩展", "测试入口", Icons.Rounded.Tune, SettingsTint.Blue, onClick = {},
        )
        var query by mutableStateOf("")
        var opened = ""
        var actions by mutableStateOf(SettingsSearchActions(
            onSearchPage = { _, _ -> }, onExtensionSearch = { _, _ -> }, onExtensionEntry = {},
            onPluginManager = {}, onAbout = { opened = "old" }, onDisclaimer = {},
        ))
        var entries: List<SettingsSearchResult>? = null
        compose.setContent {
            val index = rememberSettingsSearchEntries(query, listOf(extension), actions)
            SideEffect { entries = index }
        }

        compose.runOnIdle { assertNull(entries); query = "　 \t" }
        compose.runOnIdle { assertNull(entries); query = "测" }
        val first = compose.runOnIdle { requireNotNull(entries).also { query = "测试" } }
        compose.runOnIdle {
            assertSame(first, entries)
            extension.searchLinks = listOf(ExtensionSettingsSearchLink("新增子项"))
            query = "新增"
        }
        compose.runOnIdle {
            assertNotSame(first, entries)
            assertEquals(1, requireNotNull(entries).count { it.title == "新增子项" })
            actions = actions.copy(onAbout = { opened = "new" })
        }
        compose.runOnIdle {
            requireNotNull(entries).single { it.title == "关于 Kino" }.open()
            assertEquals("new", opened)
            query = ""
        }
        compose.runOnIdle { assertNull(entries) }
    }
}
