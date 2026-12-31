package androidx.media3.exoplayer.source;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.fail;

import android.net.Uri;
import androidx.media3.common.C;
import androidx.media3.common.DataReader;
import androidx.media3.common.util.ConditionVariable;
import androidx.media3.datasource.DataSource;
import androidx.media3.datasource.DataSpec;
import androidx.media3.datasource.TransferListener;
import androidx.media3.exoplayer.drm.DrmSessionEventListener;
import androidx.media3.exoplayer.drm.DrmSessionManager;
import androidx.media3.exoplayer.upstream.DefaultAllocator;
import androidx.media3.exoplayer.upstream.DefaultLoadErrorHandlingPolicy;
import androidx.media3.extractor.Extractor;
import androidx.media3.extractor.ExtractorOutput;
import androidx.media3.extractor.PositionHolder;
import androidx.test.platform.app.InstrumentationRegistry;

import org.junit.Test;

import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicReference;

/** Exercises the actual load loop. Android Uri and the period's Handler require instrumentation. */
public final class ProgressiveRetryPositionTest {
    private enum Failure { OPEN, INIT, READ }

    @Test public void failedOpenKeepsTheRequestedSeekPosition() throws IOException {
        verifyRetry(Failure.OPEN, 8);
    }

    @Test public void failedInitKeepsTheRequestedSeekPosition() throws IOException {
        verifyRetry(Failure.INIT, 8);
    }

    @Test public void failedReadAfterInitResumesFromTheNewInput() throws IOException {
        verifyRetry(Failure.READ, 10);
    }

    private static void verifyRetry(Failure failure, long expectedRetry) throws IOException {
        Uri uri = Uri.parse("https://fixture.invalid/video");
        List<Long> opens = new ArrayList<>();
        DataSource source = new DataSource() {
            @Override public long open(DataSpec spec) throws IOException {
                opens.add(spec.position);
                if (opens.size() == 2 && failure == Failure.OPEN) throw new IOException("OPEN");
                return C.LENGTH_UNSET;
            }
            @Override public Uri getUri() { return uri; }
            @Override public int read(byte[] data, int offset, int length) { return C.RESULT_END_OF_INPUT; }
            @Override public void addTransferListener(TransferListener listener) {}
            @Override public void close() {}
        };
        ProgressiveMediaExtractor extractor = new ProgressiveMediaExtractor() {
            private long current;
            @Override public void init(DataReader reader, Uri uri, Map<String, List<String>> headers,
                    long position, long length, ExtractorOutput output) throws IOException {
                if (opens.size() == 2 && failure == Failure.INIT) throw new IOException("INIT");
                current = position;
            }
            @Override public int read(PositionHolder holder) throws IOException {
                if (opens.size() == 1) {
                    current = 2;
                    holder.position = 8;
                    return Extractor.RESULT_SEEK;
                }
                if (opens.size() == 2 && failure == Failure.READ) {
                    current = 10;
                    throw new IOException("READ");
                }
                return Extractor.RESULT_END_OF_INPUT;
            }
            @Override public long getCurrentInputPosition() { return current; }
            @Override public void seek(long position, long timeUs) {}
            @Override public void disableSeekingOnMp3Streams() {}
            @Override public void release() {}
        };
        AtomicReference<ProgressiveMediaPeriod> ref = new AtomicReference<>();
        InstrumentationRegistry.getInstrumentation().runOnMainSync(() -> ref.set(new ProgressiveMediaPeriod(
                uri, source, extractor, DrmSessionManager.DRM_UNSUPPORTED, new DrmSessionEventListener.EventDispatcher(),
                new DefaultLoadErrorHandlingPolicy(), new MediaSourceEventListener.EventDispatcher(),
                (duration, seekable, live) -> {}, new DefaultAllocator(true, 1024), null, 1024, false,
                C.INDEX_UNSET, null, C.TIME_UNSET, null)));
        ProgressiveMediaPeriod period = ref.get();
        try {
            ConditionVariable condition = new ConditionVariable();
            condition.open();
            ProgressiveMediaPeriod.ExtractingLoadable loadable = period.new ExtractingLoadable(
                    uri, source, extractor, period, condition);
            try {
                loadable.load();
                fail("Expected " + failure);
            } catch (IOException expected) {
                assertEquals(failure.name(), expected.getMessage());
            }
            loadable.load();
            assertEquals(Arrays.asList(0L, 8L, expectedRetry), opens);
        } finally {
            InstrumentationRegistry.getInstrumentation().runOnMainSync(period::release);
        }
    }
}
