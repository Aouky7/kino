package com.github.tvbox.osc.mobile.ui.tmdb

import com.github.tvbox.osc.bean.Movie
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class TmdbEpisodeVisualMetadataTest {
    @Test fun missingJavaMetadataDoesNotRejectTheVideo() {
        val video = Movie.Video()
        assertNull(video.episodeMetaJson)
        assertTrue(parseEpisodeVisualMetadata(video.episodeMetaJson).isEmpty())
    }

    @Test fun absentOrBlankMetadataHasNoVisualOverrides() {
        for (raw in listOf(null, "", " ", "\n\t")) {
            assertEquals(emptyList<List<EpisodeVisualMeta>>(), parseEpisodeVisualMetadata(raw))
        }
    }

    @Test fun malformedMetadataRemainsOptional() {
        for (raw in listOf("not json", "[", "{", "null")) {
            assertTrue(parseEpisodeVisualMetadata(raw).isEmpty())
        }
    }

    @Test fun sourceArrayPreservesAllVisualFieldsAndOrdering() {
        val result = parseEpisodeVisualMetadata(
            """[{"episodes":[{"subtitle":"sub.srt","desc":"简介","pic":"poster.jpg","cover":"cover.jpg"},{}]},{"items":[{"desc":"第二条线路"}]}]""",
        )
        assertEquals(
            listOf(
                listOf(EpisodeVisualMeta("sub.srt", "简介", "poster.jpg", "cover.jpg"), EpisodeVisualMeta()),
                listOf(EpisodeVisualMeta(desc = "第二条线路")),
            ),
            result,
        )
    }

    @Test fun supportedSourceWrappersStillParse() {
        for (key in listOf("sources", "playSources", "vodFlags", "vod_flags")) {
            assertEquals(
                listOf(listOf(EpisodeVisualMeta(subtitle = "sub.vtt"))),
                parseEpisodeVisualMetadata("""{"$key":[{"episodes":[{"subtitle":"sub.vtt"}]}]}"""),
            )
        }
    }

    @Test fun singleSourceAndMissingEpisodeFieldsKeepTheirDefaults() {
        assertEquals(
            listOf(listOf(EpisodeVisualMeta(), EpisodeVisualMeta(desc = "第二集"))),
            parseEpisodeVisualMetadata("""{"episodes":[{}, {"desc":"第二集"}]}"""),
        )
        assertEquals(listOf(emptyList<EpisodeVisualMeta>()), parseEpisodeVisualMetadata("{}"))
        assertTrue(parseEpisodeVisualMetadata("[]").isEmpty())
    }
}
