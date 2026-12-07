// Compile-only ABI fixture; never include in a runtime artifact.
package kotlinx.coroutines;
public interface Job {
 public static final class DefaultImpls {
  public static void cancel$default(Job job,java.util.concurrent.CancellationException cause,int mask,Object marker) { throw new AssertionError(); }
 }
}
