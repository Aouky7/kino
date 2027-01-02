package com.github.tvbox.osc.mobile.ui.player

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class BackgroundPausePolicyTest {

    private fun backgroundAndPause(policy: BackgroundPausePolicy): Boolean = policy.onBackground(
        backgroundPlayback = false,
        inPip = false,
        hasResumableTarget = true,
        keyguardLocked = false,
    )

    @Test fun bufferingHomeMarksBackgroundPauseAndBlocksAutoPlayUntilForeground() {
        val policy = BackgroundPausePolicy()
        assertTrue(backgroundAndPause(policy))
        assertTrue(policy.pausedByBackground)
        assertTrue(policy.holdActive)
        assertFalse(policy.manualHold)

        assertTrue(policy.onForeground(keyguardLocked = false))
        assertFalse(policy.pausedByBackground)
        assertFalse(policy.holdActive)
        assertFalse("Duplicate foreground must not resume twice", policy.onForeground(keyguardLocked = false))
    }

    @Test fun manualPauseBeforeBackgroundDoesNotAutoResumeOnReturn() {
        val policy = BackgroundPausePolicy()
        policy.onUserPause()
        assertFalse(backgroundAndPause(policy))
        assertFalse(policy.pausedByBackground)
        assertTrue(policy.holdActive)

        assertFalse(policy.onForeground(keyguardLocked = false))
        assertTrue(policy.holdActive)

        policy.onUserPlay()
        assertFalse(policy.holdActive)
    }

    @Test fun lockScreenResumeWaitsForUserPresentBeforeResuming() {
        val policy = BackgroundPausePolicy()
        assertTrue(backgroundAndPause(policy))

        // Screen turned on, Activity RESUMED underneath a locked keyguard.
        assertFalse(policy.onForeground(keyguardLocked = true))
        assertTrue(policy.pausedByBackground)
        assertTrue(policy.isWaitingForUnlock())

        assertFalse("Early USER_PRESENT while still locked must not resume", policy.onUserPresent(keyguardLocked = true))
        assertTrue(policy.isWaitingForUnlock())

        assertTrue(policy.onUserPresent(keyguardLocked = false))
        assertFalse(policy.pausedByBackground)
        assertFalse(policy.holdActive)
        assertFalse(policy.onUserPresent(keyguardLocked = false))
    }

    @Test fun userPresentWhileStillInBackgroundDoesNotResumeUntilNextResume() {
        val policy = BackgroundPausePolicy()
        assertTrue(backgroundAndPause(policy))
        assertFalse(policy.onUserPresent(keyguardLocked = false))
        assertTrue(policy.pausedByBackground)
        assertTrue(policy.onForeground(keyguardLocked = false))
    }

    @Test fun backgroundPlaybackAndPipKeepPlaybackRunning() {
        val bg = BackgroundPausePolicy()
        assertFalse(bg.onBackground(backgroundPlayback = true, inPip = false, hasResumableTarget = true, keyguardLocked = true))
        assertFalse(bg.holdActive)
        assertFalse(bg.onForeground(keyguardLocked = false))

        val pip = BackgroundPausePolicy()
        assertFalse(pip.onBackground(backgroundPlayback = false, inPip = true, hasResumableTarget = true, keyguardLocked = false))
        assertFalse(pip.holdActive)
    }

    @Test fun mediaSessionPauseInBackgroundOverridesPendingAutoResume() {
        val policy = BackgroundPausePolicy()
        assertTrue(backgroundAndPause(policy))

        // User swipes the notification / MediaSession pause while in background.
        policy.onUserPause()
        assertFalse(policy.pausedByBackground)
        assertTrue(policy.manualHold)
        assertEquals(false, policy.onForeground(keyguardLocked = false))
        assertTrue(policy.holdActive)
    }

    @Test fun noResumableTargetDoesNotCreateBackgroundResume() {
        val policy = BackgroundPausePolicy()
        assertFalse(policy.onBackground(backgroundPlayback = false, inPip = false, hasResumableTarget = false, keyguardLocked = false))
        assertFalse(policy.pausedByBackground)
        assertFalse(policy.onForeground(keyguardLocked = false))
    }
}
