package fixture;

import com.google.gson.ExclusionStrategy;
import com.google.gson.FieldAttributes;

/** Alternate strategy used to prove getVodInfoGson reads the mutable field. */
public final class AltStrategy implements ExclusionStrategy {
    public boolean shouldSkipClass(Class<?> clazz) {
        return false;
    }

    public boolean shouldSkipField(FieldAttributes field) {
        return false;
    }
}
