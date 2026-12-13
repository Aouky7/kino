package okhttp3;

import java.io.IOException;

/** Platform double: OkGo callbacks implement this interface. */
public interface Callback {
    void onFailure(Call call, IOException failure);

    void onResponse(Call call, Response response) throws IOException;
}
