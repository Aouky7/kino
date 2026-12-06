package com.github.tvbox.osc.mobile.ui.player;

import android.os.Handler;
import android.os.Looper;
import androidx.compose.runtime.DisposableEffectResult;
import androidx.compose.runtime.DisposableEffectScope;
import androidx.compose.runtime.MutableState;
import androidx.compose.runtime.SnapshotStateKt;
import java.util.Arrays;
import kotlin.Unit;
import kotlin.jvm.functions.Function0;
import kotlin.jvm.functions.Function1;

/** A composition-owned observer; all delay writes still use the existing audio bridge. */
public final class MpvNativeAudioState implements Function1<DisposableEffectScope, DisposableEffectResult>,
        DisposableEffectResult, Runnable {
    private final PlayerSession session;
    private final MpvAudioHost.State binding;
    private final Function0<?> dismiss;
    private final Handler handler = new Handler(Looper.getMainLooper());
    public final MutableState<String[]> snapshot;
    public final Function0<Unit> earlier = () -> adjust(-50, false);
    public final Function0<Unit> later = () -> adjust(50, false);
    public final Function0<Unit> reset = () -> adjust(0, true);
    private boolean active;

    public MpvNativeAudioState(PlayerSession session, Function0<?> dismiss) {
        this.session = session;
        this.dismiss = dismiss;
        binding = MpvAudioHost.state(session);
        snapshot = SnapshotStateKt.mutableStateOf$default(new String[0], null, 2, null);
        publish();
    }

    private Unit adjust(int step, boolean reset) {
        if (active && MpvAudioHost.adjust(session, binding, step, reset)) publish();
        return Unit.INSTANCE;
    }

    private void publish() {
        String[] next = {"未知（等待播放器回读）", "等待播放器回读", "未知", "未知", "未知", ""};
        if (MpvAudioHost.current(session, binding)) {
            String info = MpvAudioHost.info(binding.player);
            next[1] = MpvAudioHost.headline(binding).replace("回读值 · ", "");
            for (String line : info.split("\n")) {
                if (line.startsWith("源音频：")) next[2] = line.substring(4);
                else if (line.startsWith("MPV输出参数：")) next[3] = line.substring(8);
                else if (line.startsWith("音频延迟：")) {
                    String[] parts = line.substring(5).split("；", 2);
                    next[0] = parts[0];
                    if (parts.length == 2) next[4] = parts[1].replace("音调校正（MPV）：", "");
                }
            }
            String error = binding.player.getAudioError();
            if (error != null) next[5] = error;
        }
        if (!Arrays.equals(snapshot.getValue(), next)) snapshot.setValue(next);
    }

    @Override public DisposableEffectResult invoke(DisposableEffectScope scope) {
        if (!active) {
            active = true;
            run();
        }
        return this;
    }

    @Override public void run() {
        if (!active) return;
        if (!MpvAudioHost.current(session, binding)) {
            dispose();
            dismiss.invoke();
            return;
        }
        publish();
        handler.postDelayed(this, 250L);
    }

    @Override public void dispose() {
        active = false;
        handler.removeCallbacks(this);
    }
}
