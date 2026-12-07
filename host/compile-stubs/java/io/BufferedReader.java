// Compile-only ABI fixture; never include in a runtime artifact.
package java.io;
public class BufferedReader extends Reader {
    public BufferedReader(Reader source, int size) { super(source); }
    public String readLine() { throw new AssertionError(); }
    public int read(char[] chars, int offset, int count) { throw new AssertionError(); }
    public void close() { throw new AssertionError(); }
}
