// B5c1 harness double: only the members ApiConfig's loader calls are modelled.
package android.content;

import java.io.File;

public class Context {
    public static File filesDir;

    public File getFilesDir() {
        return filesDir;
    }
}
