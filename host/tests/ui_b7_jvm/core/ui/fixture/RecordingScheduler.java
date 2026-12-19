package core.ui.fixture;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.Delayed;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.ScheduledThreadPoolExecutor;
import java.util.concurrent.TimeUnit;

/** Records schedule calls without running them, so advance/timeout stay deterministic. */
public final class RecordingScheduler extends ScheduledThreadPoolExecutor {
    public final List<String> calls = new ArrayList<String>();

    /** The last scheduled command, so a replay can decide whether to run it. */
    public Runnable last;

    public RecordingScheduler() {
        super(1);
    }

    private static String label(Runnable command) {
        Class<?> type = command.getClass();
        while (type != null) {
            for (java.lang.reflect.Field field : type.getDeclaredFields()) {
                try {
                    field.setAccessible(true);
                    Object value = field.get(command);
                    if (value == null) {
                        continue;
                    }
                    java.lang.reflect.Method accessor = value.getClass().getMethod("getSourceKey");
                    Object key = accessor.invoke(value);
                    if (key instanceof String) {
                        return (String) key;
                    }
                } catch (ReflectiveOperationException | RuntimeException ignored) {
                    // not a captured task field
                }
            }
            type = type.getSuperclass();
        }
        return command.getClass().getName();
    }

    @Override
    public ScheduledFuture<?> schedule(Runnable command, long delay, TimeUnit unit) {
        last = command;
        calls.add("schedule:" + delay + ":" + label(command));
        SchedulerBridge.event("scheduler.schedule." + delay);
        return new Pending(delay);
    }

    @Override
    public List<Runnable> shutdownNow() {
        calls.add("shutdownNow");
        SchedulerBridge.event("scheduler.shutdownNow");
        return new ArrayList<Runnable>();
    }

    private static final class Pending implements ScheduledFuture<Object> {
        private final long delay;

        Pending(long delay) {
            this.delay = delay;
        }

        @Override
        public long getDelay(TimeUnit unit) {
            return unit.convert(delay, TimeUnit.MILLISECONDS);
        }

        @Override
        public int compareTo(Delayed other) {
            return Long.compare(getDelay(TimeUnit.MILLISECONDS), other.getDelay(TimeUnit.MILLISECONDS));
        }

        @Override
        public boolean cancel(boolean mayInterrupt) {
            return false;
        }

        @Override
        public boolean isCancelled() {
            return false;
        }

        @Override
        public boolean isDone() {
            return false;
        }

        @Override
        public Object get() {
            return null;
        }

        @Override
        public Object get(long timeout, TimeUnit unit) {
            return null;
        }
    }
}
