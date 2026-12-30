package com.github.tvbox.osc.mobile.ui.player;

import com.github.tvbox.osc.subtitle.SubtitleImportPolicy;
import com.github.tvbox.osc.subtitle.format.FormatASS;
import com.github.tvbox.osc.subtitle.model.TimedTextObject;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.CancellationException;
import org.junit.Test;
import static org.junit.Assert.*;

public class SubtitleImportPolicyTest {
    @Test public void allowsOnlyExplicitTextFormatsWithoutUsingNamesAsPaths() throws Exception {
        assertEquals("srt", SubtitleImportPolicy.extension("../../测试.SRT"));
        assertEquals("ssa", SubtitleImportPolicy.extension("测试.SsA"));
        for (String name : new String[] {"", "subtitle", "x.zip", "x.srt.html", "x.sup"}) {
            rejects(() -> SubtitleImportPolicy.extension(name));
        }
        rejects(() -> SubtitleImportPolicy.extension(null));
    }

    @Test public void knownOversizeIsRejectedBeforeReading() throws Exception {
        InputStream unreadable = new InputStream() {
            @Override public int read() { throw new AssertionError("Must not open/read a declared oversize file"); }
        };
        rejects(() -> SubtitleImportPolicy.copy(unreadable, new ByteArrayOutputStream(),
                SubtitleImportPolicy.MAX_FILE_BYTES + 1L, () -> { }));
    }

    @Test public void actualBytesEnforceLimitForUnknownAndLyingMetadata() throws Exception {
        for (long knownSize : new long[] {-1, 0, 1}) {
            rejects(() -> SubtitleImportPolicy.copy(repeated(SubtitleImportPolicy.MAX_FILE_BYTES + 1),
                    sink(), knownSize, () -> { }));
        }
        assertEquals(SubtitleImportPolicy.MAX_FILE_BYTES,
                SubtitleImportPolicy.copy(repeated(SubtitleImportPolicy.MAX_FILE_BYTES), sink(), -1, () -> { }));
        rejects(() -> SubtitleImportPolicy.copy(repeated(0), sink(), -1, () -> { }));
    }

    @Test public void cancellationPropagatesWithoutWritingTheNextChunk() throws Exception {
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        int[] checks = {0};
        try {
            SubtitleImportPolicy.copy(repeated(100), output, -1, () -> {
                if (++checks[0] == 2) throw new CancellationException("cancelled");
            });
            fail("Expected cancellation");
        } catch (CancellationException expected) {
            assertEquals(0, output.size());
        }
    }

    @Test public void zeroLengthReadsCannotSpinAndDoNotDropBytes() throws Exception {
        InputStream input = new ByteArrayInputStream(new byte[] {1, 2, 3}) {
            @Override public synchronized int read(byte[] bytes, int offset, int length) { return 0; }
        };
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        assertEquals(3L, SubtitleImportPolicy.copy(input, output, -1, () -> { }));
        assertArrayEquals(new byte[] {1, 2, 3}, output.toByteArray());
    }

    @Test public void preflightBoundsLinesTextCueCountAndTimestampDensity() throws Exception {
        rejects(() -> SubtitleImportPolicy.checkText(repeat("a", SubtitleImportPolicy.MAX_LINE_CHARS + 1), "ass"));
        rejects(() -> SubtitleImportPolicy.checkText(repeat("\n", SubtitleImportPolicy.MAX_LINES + 1), "srt"));
        rejects(() -> SubtitleImportPolicy.checkText(repeat("a\n", SubtitleImportPolicy.MAX_TEXT_CHARS / 2 + 1), "srt"));
        rejects(() -> SubtitleImportPolicy.checkText(repeat("a\n", SubtitleImportPolicy.MAX_CUE_CHARS + 1), "srt"));
        rejects(() -> SubtitleImportPolicy.checkText(repeat("Dialogue: x\n", SubtitleImportPolicy.MAX_CUES + 1), "ass"));
        String duplicate = "Dialogue: 0,0:00:01.00,0:00:05.00,Default,,0,0,0,,测试字幕\n";
        SubtitleImportPolicy.checkText(repeat(duplicate, 32), "ass");
        rejects(() -> SubtitleImportPolicy.checkText(repeat(duplicate, 33), "ass"));
    }

    @Test public void assWithoutStylesDoesNotSkipEventsHeader() throws Exception {
        String ass = "[Script Info]\nScriptType: v4.00+\n\n[Events]\n"
                + "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
                + "Dialogue: 0,0:00:01.00,0:00:05.00,Default,,0,0,0,,人工测试字幕\n";
        SubtitleImportPolicy.checkText(ass, "ass");
        TimedTextObject parsed = new FormatASS().parseFile("fixture.ass",
                new ByteArrayInputStream(ass.getBytes(StandardCharsets.UTF_8)));
        assertEquals(1, parsed.captions.size());
        assertEquals("人工测试字幕", parsed.captions.firstEntry().getValue().content);
        assertEquals(1000, parsed.captions.firstEntry().getValue().start.mseconds);
        assertEquals(5000, parsed.captions.firstEntry().getValue().end.mseconds);
    }

    private interface Action { void run() throws Exception; }
    private static void rejects(Action action) throws Exception {
        try { action.run(); fail("Expected a bounded import failure"); }
        catch (SubtitleImportPolicy.Problem expected) { assertFalse(expected.getMessage().isEmpty()); }
    }

    private static String repeat(String text, int count) {
        StringBuilder result = new StringBuilder(text.length() * count);
        for (int i = 0; i < count; i++) result.append(text);
        return result.toString();
    }

    private static InputStream repeated(int length) {
        return new InputStream() {
            int left = length;
            @Override public int read() { return left-- > 0 ? 'a' : -1; }
            @Override public int read(byte[] bytes, int offset, int size) {
                if (left == 0) return -1;
                int count = Math.min(size, left);
                java.util.Arrays.fill(bytes, offset, offset + count, (byte) 'a');
                left -= count;
                return count;
            }
        };
    }

    private static OutputStream sink() {
        return new OutputStream() {
            @Override public void write(int value) { }
            @Override public void write(byte[] bytes, int offset, int size) { }
        };
    }
}
