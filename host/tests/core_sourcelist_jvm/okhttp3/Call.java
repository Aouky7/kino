package okhttp3;

/** Platform double; the replay never opens a socket. */
public class Call {
    private final String url;

    public Call() { this(""); }

    public Call(String url) { this.url = url; }

    public String url() { return url; }

    public void cancel() { }
}
