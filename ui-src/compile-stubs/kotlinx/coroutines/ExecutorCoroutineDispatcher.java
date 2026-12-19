// Compile-only declaration; never include in a runtime artifact.
package kotlinx.coroutines;

public abstract class ExecutorCoroutineDispatcher {

    public abstract void close();
}
