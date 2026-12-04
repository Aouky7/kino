package xyz.doikki.videoplayer.player;
import android.content.res.AssetFileDescriptor;
import android.view.Surface;
import android.view.SurfaceHolder;
import java.util.Map;
/** Compilation-only ABI stub. Never package this class in the plugin. */
public abstract class AbstractPlayer {
    public static final int MEDIA_INFO_BUFFERING_END=702, MEDIA_INFO_BUFFERING_START=701,
            MEDIA_INFO_RENDERING_START=3, MEDIA_INFO_VIDEO_ROTATION_CHANGED=10001;
    protected PlayerEventListener mPlayerEventListener;
    public interface PlayerEventListener {
        void onCompletion(); void onError(); void onInfo(int what,int extra);
        void onPrepared(); void onVideoSizeChanged(int width,int height);
    }
    public final long getStartPosition() { throw new AssertionError("compile-only"); }
    public final void markStartPositionApplied() { throw new AssertionError("compile-only"); }
    public boolean isLive() { throw new AssertionError("compile-only"); }
    public boolean isSeekable() { throw new AssertionError("compile-only"); }
    public boolean keepRenderViewOnReset() { throw new AssertionError("compile-only"); }
    public abstract int getBufferedPercentage();
    public abstract long getCurrentPosition();
    public abstract long getDuration();
    public abstract float getSpeed();
    public abstract long getTcpSpeed();
    public abstract void initPlayer();
    public abstract boolean isPlaying();
    public abstract void pause();
    public abstract void prepareAsync();
    public abstract void release();
    public abstract void reset();
    public abstract void seekTo(long position);
    public abstract void setDataSource(AssetFileDescriptor descriptor);
    public abstract void setDataSource(String source,Map<String,String> headers);
    public abstract void setDisplay(SurfaceHolder holder);
    public abstract void setLooping(boolean looping);
    public abstract void setOptions();
    public abstract void setSpeed(float speed);
    public abstract void setSurface(Surface surface);
    public abstract void setVolume(float left,float right);
    public abstract void start();
}
