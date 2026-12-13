package core.ui.fixture.aggregate;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;

/**
 * The {@code resultOrder} table of the frozen view model, as a HashMap that records lookups.
 *
 * <p>The sliced sorting comparator reads {@code resultOrder[key]} under the map monitor for every
 * comparison it makes, so the keys it asks about are exactly the entries that survived the
 * {@code items.isNotEmpty()} filter. Recording those keys turns "was an empty source filtered out of
 * the merge" into something the replay can observe without loosening any assertion: with the filter
 * intact an entry with no items is never compared, so its key is never looked up.
 */
public final class TracingOrderMap extends HashMap<Object, Object> {

    private static final long serialVersionUID = 1L;

    public final List<String> lookups = new ArrayList<String>();

    @Override
    public Object get(Object key) {
        lookups.add(String.valueOf(key));
        return super.get(key);
    }

    public List<String> since(int index) {
        return new ArrayList<String>(lookups.subList(index, lookups.size()));
    }
}
