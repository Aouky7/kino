package com.github.tvbox.osc.util;

import org.junit.Test;

import java.io.StringReader;
import java.util.Map;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

public class EpgUtilTest {
    @Test public void aliasesPreserveLogoAndIdOrderAndLastMatchWins() {
        Map<String, String[]> index = EpgUtil.parseIndex(new StringReader("{\"epgs\":["
                + "{\"name\":\" C1, CCTV1, ,\",\"logo\":\"first\",\"epgid\":\"one\"},"
                + "{\"name\":\"CCTV1\",\"logo\":\"second\",\"epgid\":\"two\"}]}"));
        assertEquals(2, index.size());
        assertArrayEquals(new String[]{"first", "one"}, index.get("C1"));
        assertArrayEquals(new String[]{"second", "two"}, index.get("CCTV1"));
    }

    @Test public void missingOrMalformedRecordsDoNotHideValidChannels() {
        for (String data : new String[]{"", "null", "[]", "42", "{}", "{\"epgs\":null}", "{\"epgs\":{}}"}) {
            assertTrue(EpgUtil.parseIndex(new StringReader(data)).isEmpty());
        }
        Map<String, String[]> index = EpgUtil.parseIndex(new StringReader("{\"epgs\":[null,{},[] ,"
                + "{\"name\":\"A\",\"logo\":null,\"epgid\":1},"
                + "{\"name\":\"B\",\"logo\":\"\",\"epgid\":2}]}"));
        assertEquals(1, index.size());
        assertArrayEquals(new String[]{"", "2"}, index.get("B"));
    }
}
