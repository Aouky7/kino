package com.github.tvbox.osc.mobile.ui.player

/**
 * Pure state machine for manual / background / keyguard pause coordination.
 * No Android types here so plain JVM unit tests can verify every transition.
 */
internal class BackgroundPausePolicy {

    /** Set by an explicit pause (UI button, MediaSession, headphone unplug); cleared by play(). */
    var manualHold: Boolean = false
        private set

    /** True only when this policy performed an automatic pause on entering background. */
    var pausedByBackground: Boolean = false
        private set

    var inBackground: Boolean = false
        private set

    var foregroundResumed: Boolean = true
        private set

    var keyguardLocked: Boolean = false
        private set

    /** While true, player state callbacks must actively keep the underlying player paused. */
    val holdActive: Boolean get() = manualHold || pausedByBackground

    /** Explicit user resume (play button, MediaSession play, togglePlay resume branch). */
    fun onUserPlay() {
        manualHold = false
        pausedByBackground = false
    }

    /** Explicit user/system pause, including MediaSession pause while preparing or in background. */
    fun onUserPause() {
        manualHold = true
        pausedByBackground = false
    }

    /** A fresh play(request) replaces whatever the previous episode was doing. */
    fun onNewRequest() {
        manualHold = false
        pausedByBackground = false
    }

    /**
     * Returns true when the caller should run the effective pause + temporary background mute.
     * Never marks pausedByBackground for content that was already manually paused.
     */
    fun onBackground(
        backgroundPlayback: Boolean,
        inPip: Boolean,
        hasResumableTarget: Boolean,
        keyguardLocked: Boolean,
    ): Boolean {
        inBackground = true
        foregroundResumed = false
        this.keyguardLocked = keyguardLocked
        if (backgroundPlayback || inPip || manualHold) return false
        if (!hasResumableTarget && !pausedByBackground) return false
        pausedByBackground = true
        return true
    }

    /** Returns true only when it is safe to immediately resume playback. */
    fun onForeground(keyguardLocked: Boolean): Boolean {
        inBackground = false
        foregroundResumed = true
        this.keyguardLocked = keyguardLocked
        return consumeAutoResume()
    }

    /** ACTION_USER_PRESENT fired (user dismissed keyguard). */
    fun onUserPresent(keyguardLocked: Boolean): Boolean {
        this.keyguardLocked = keyguardLocked
        return consumeAutoResume()
    }

    /** Read-only check used by receiver registration decisions. */
    fun isWaitingForUnlock(): Boolean =
        pausedByBackground && !manualHold && foregroundResumed && !inBackground && keyguardLocked

    private fun consumeAutoResume(): Boolean {
        if (!pausedByBackground || manualHold || inBackground || !foregroundResumed || keyguardLocked) {
            return false
        }
        pausedByBackground = false
        return true
    }
}
