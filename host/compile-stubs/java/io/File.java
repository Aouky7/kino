// Compile-only ABI fixture; never include in a runtime artifact.
package java.io;
public class File implements Serializable, Comparable<File> {
    public static final String pathSeparator = null;
    public boolean setReadOnly() { throw new AssertionError(); }
    public boolean renameTo(File target) { throw new AssertionError(); }
    public File[] listFiles(FilenameFilter filter) { throw new AssertionError(); }
    public File(String path) { throw new AssertionError(); }
    public File(File parent, String child) { throw new AssertionError(); }
    public File(String parent, String child) { throw new AssertionError(); }
    public static File createTempFile(String prefix, String suffix, File directory) { throw new AssertionError(); }
    public boolean isFile() { throw new AssertionError(); }
    public boolean isDirectory() { throw new AssertionError(); }
    public boolean mkdirs() { throw new AssertionError(); }
    public boolean exists() { throw new AssertionError(); }
    public boolean delete() { throw new AssertionError(); }
    public String getName() { throw new AssertionError(); }
    public String getPath() { throw new AssertionError(); }
    public String getAbsolutePath() { throw new AssertionError(); }
    public String getCanonicalPath() { throw new AssertionError(); }
    public File getParentFile() { throw new AssertionError(); }
    public long length() { throw new AssertionError(); }
    public long lastModified() { throw new AssertionError(); }
    public File[] listFiles() { throw new AssertionError(); }
    public File[] listFiles(FileFilter filter) { throw new AssertionError(); }
    public java.nio.file.Path toPath() { throw new AssertionError(); }
    public int compareTo(File other) { throw new AssertionError(); }
}
