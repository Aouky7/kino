package com.github.tvbox.osc.player.danmu

import org.junit.Assert.assertEquals
import org.junit.Test

class FrameClockResumeTest {
    @Test fun resumeAfterBufferingUsesCurrentMediaPositionAsAnchor() {
        val clock = FrameClock()
        clock.onSample(0.0, 0L, advancing = true, newSpeed = 1.0)
        clock.frameTime(1_000_000_000L)

        clock.onSample(900.0, 1_100_000_000L, advancing = false, newSpeed = 1.0)
        clock.onSample(950.0, 1_200_000_000L, advancing = true, newSpeed = 1.0)

        assertEquals(1_050.0, clock.frameTime(1_300_000_000L), 0.001)
    }
}
