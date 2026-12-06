package com.github.tvbox.osc.mobile.ui.player;

import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;

/** The same dismiss-then-open ordering as the player's existing settings rows. */
public final class MpvNativeAudioAction implements Function0<Unit> {
    private final Function0<?> dismiss;
    private final Function1<PlayerSheet, ?> onSheet;
    private final boolean back;

    public MpvNativeAudioAction(Function0<?> dismiss, Function1<PlayerSheet, ?> onSheet, boolean back) {
        this.dismiss = dismiss;
        this.onSheet = onSheet;
        this.back = back;
    }

    @Override public Unit invoke() {
        if (!back) dismiss.invoke();
        onSheet.invoke(back ? PlayerSheet.Settings : PlayerSheet.MpvAudioSync);
        return Unit.INSTANCE;
    }
}
