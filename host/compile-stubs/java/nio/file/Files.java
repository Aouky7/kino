// Compile-only ABI fixture; never include in a runtime artifact.
package java.nio.file;
public final class Files {
    public static Path move(Path source, Path target, CopyOption... options) { throw new AssertionError(); }
}
