package com.github.tvbox.osc.mobile.data

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Test

class DetailDanmakuUrlTest {
    @Test fun readsTopLevelUrlAndFallsBackToExtra() {
        assertEquals(
            "https://danmaku.example/id.xml",
            JSONObject("""{"danmaku":"https://danmaku.example/id.xml"}""").danmakuUrl(),
        )
        assertEquals(
            "https://danmaku.example/extra.xml",
            JSONObject("""{"danmaku":"","extra":{"danmaku":"https://danmaku.example/extra.xml"}}""").danmakuUrl(),
        )
        assertEquals(
            "https://danmaku.example/null-extra.xml",
            JSONObject("""{"danmaku":null,"extra":{"danmaku":"https://danmaku.example/null-extra.xml"}}""").danmakuUrl(),
        )
        assertEquals("", JSONObject("""{"extra":{}}""").danmakuUrl())
    }
}
