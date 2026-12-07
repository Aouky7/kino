// Compile-only ABI fixture; never include in a runtime artifact.
package okhttp3;
public interface Callback {
    void onFailure(Call call, java.io.IOException failure);
    void onResponse(Call call, Response response);
}
