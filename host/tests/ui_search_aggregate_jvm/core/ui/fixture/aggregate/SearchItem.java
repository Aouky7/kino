package core.ui.fixture.aggregate;

/**
 * Test-only stand-in for a search result row.
 *
 * <p>{@code publishResult} never dereferences the items it carries: the list is stored on the
 * {@code SourceSearchEntry}, tested for emptiness and concatenated into the aggregate. The fixture
 * therefore only has to be identifiable in the replay, which its stable {@code source:id} text is.
 */
public final class SearchItem {

    public final String source;
    public final String id;

    public SearchItem(String source, String id) {
        this.source = source;
        this.id = id;
    }

    @Override
    public String toString() {
        return source + ":" + id;
    }
}
