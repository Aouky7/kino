package com.github.tvbox.osc.mobile.ext.zhuiju.recommend

import java.time.LocalDate
import org.junit.Assert.*
import org.junit.Test

class RecommendFiltersTest {
    @Test fun foreignIsAnExplicitOriginCountryListNotAnOriginalLanguageClaim() {
        assertEquals(listOf("US", "GB", "JP", "KR", "TH"), FOREIGN_ORIGIN_COUNTRIES)
        FOREIGN_ORIGIN_COUNTRIES.forEach { country ->
            val filters = foreignTvFilters(country)
            assertEquals(country, filters["with_origin_country"])
            assertEquals(setOf("with_origin_country", "without_genres", "sort_by"), filters.keys)
            assertEquals("16,10764,10767", filters["without_genres"])
            assertEquals("popularity.desc", filters["sort_by"])
        }
    }

    @Test fun upcomingUsesDocumentedMovieOrTvDateFieldsAndGlobalOrigins() {
        val today = LocalDate.of(2028, 2, 29)
        listOf(true to "primary_release_date", false to "first_air_date").forEach { (movie, field) ->
            val filters = upcomingFilters(movie, today)
            assertEquals("2028-02-29", filters["$field.gte"])
            assertEquals("2029-02-28", filters["$field.lte"])
            assertEquals(setOf("$field.gte", "$field.lte", "sort_by"), filters.keys)
        }
    }

    @Test fun directAndDoubanMappedTmdbItemsShareIdentityButMovieAndTvDoNotCollide() {
        fun item(id: String, type: String, tmdbId: Int? = null, doubanId: String? = null) = RecommendItem(
            id = id, type = type, tmdbId = tmdbId, doubanId = doubanId,
            title = "Example", posterPath = "/poster.jpg", backdropPath = "",
        )
        val direct = item("tmdb_m_7", "movie", tmdbId = 7)
        val mapped = item("tmdb_7", "movie", tmdbId = 7, doubanId = "123")
        assertEquals(recommendItemKey(direct), recommendItemKey(mapped))
        assertNotEquals(recommendItemKey(mapped), recommendItemKey(item("tmdb_7", "tv", tmdbId = 7)))
        assertNotEquals(recommendItemKey(mapped), recommendItemKey(item("douban_7", "movie", doubanId = "7")))
    }
}
