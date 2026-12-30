package com.github.tvbox.osc.subtitle;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Limits for user-picked text subtitles only; existing source/network loaders keep their policy. */
public final class SubtitleImportPolicy {
    public static final int MAX_FILE_BYTES = 10 * 1024 * 1024;
    public static final int MAX_TEXT_CHARS = 2 * 1024 * 1024;
    public static final int MAX_LINE_CHARS = 4096;
    public static final int MAX_LINES = 40_000;
    public static final int MAX_CUES = 10_000;
    public static final int MAX_CUE_CHARS = 16_384;
    private static final Pattern TIME = Pattern.compile("(\\d{1,2}):(\\d{2}):(\\d{2})[,.](\\d{2,3})");

    private SubtitleImportPolicy() { }

    public static final class Problem extends IOException {
        public Problem(String message) { super(message); }
    }

    public static String extension(String name) throws Problem {
        if (name == null || name.length() > 512) throw new Problem("无法读取有效的字幕文件名");
        int dot = name.lastIndexOf('.');
        String ext = dot < 0 ? "" : name.substring(dot + 1).toLowerCase(Locale.ROOT);
        if (!ext.equals("srt") && !ext.equals("ass") && !ext.equals("ssa") && !ext.equals("vtt")) {
            throw new Problem("请选择 SRT、ASS、SSA 或 VTT 文件");
        }
        return ext;
    }

    public static void checkSize(long size) throws Problem {
        // SAF permits null/unknown sizes. The byte counter remains authoritative.
        if (size > MAX_FILE_BYTES) throw new Problem("字幕文件不能超过 10 MiB");
    }

    public static long copy(InputStream input, OutputStream output, long knownSize, Runnable checkCancelled)
            throws IOException {
        checkSize(knownSize);
        byte[] buffer = new byte[8192];
        long total = 0;
        while (true) {
            checkCancelled.run();
            int count = input.read(buffer);
            if (count < 0) break;
            if (count == 0) {
                // A broken provider must not turn a zero-length read into a busy loop.
                int next = input.read();
                if (next < 0) break;
                buffer[0] = (byte) next;
                count = 1;
            }
            checkCancelled.run();
            total += count;
            checkSize(total);
            output.write(buffer, 0, count);
        }
        if (total == 0) throw new Problem("字幕文件为空");
        return total;
    }

    /** Preflight before the legacy synchronous parsers allocate cues or concatenate warnings. */
    public static void checkText(String text, String extension) throws Problem {
        if (text.length() > MAX_TEXT_CHARS) throw complex();
        int lines = 0;
        int cues = 0;
        int blockChars = 0;
        Map<Long, Integer> starts = new HashMap<>();
        for (int offset = 0; offset < text.length();) {
            int end = text.indexOf('\n', offset);
            if (end < 0) end = text.length();
            if (++lines > MAX_LINES || end - offset > MAX_LINE_CHARS) throw complex();
            String line = text.substring(offset, end).trim();
            if (extension.equals("srt")) {
                blockChars = line.isEmpty() ? 0 : blockChars + line.length();
                if (blockChars > MAX_CUE_CHARS) throw complex();
            }
            if (line.startsWith("Dialogue:") || line.contains("-->")) {
                if (++cues > MAX_CUES) throw complex();
                Matcher time = TIME.matcher(line);
                if (time.find()) {
                    String fraction = time.group(4);
                    long start = Long.parseLong(time.group(1)) * 3_600_000
                            + Long.parseLong(time.group(2)) * 60_000
                            + Long.parseLong(time.group(3)) * 1000
                            + Long.parseLong(fraction) * (fraction.length() == 2 ? 10 : 1);
                    int count = starts.containsKey(start) ? starts.get(start) + 1 : 1;
                    // The legacy ASS/SRT maps find free millisecond keys by linear probing.
                    if (count > 32) throw complex();
                    starts.put(start, count);
                }
            }
            offset = end + 1;
        }
    }

    private static Problem complex() {
        return new Problem("字幕内容过于复杂，请换一个较小的文本字幕文件");
    }
}
