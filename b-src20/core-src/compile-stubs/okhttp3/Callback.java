// Compile-only declaration; never include in a runtime artifact.
package okhttp3;

import java.io.IOException;

public interface Callback {
    void onFailure(Call call, IOException e);
    void onResponse(Call call, Response response) throws IOException;
}
