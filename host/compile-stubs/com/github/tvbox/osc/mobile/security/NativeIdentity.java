// Compile-only ABI fixture; never include in a runtime artifact.
package com.github.tvbox.osc.mobile.security;
public final class NativeIdentity {
    public static final NativeIdentity INSTANCE = null;
    public boolean verify(android.content.Context context) { throw new AssertionError(); }
    public byte[] keyId(android.content.Context context) { throw new AssertionError(); }
    public String decryptPayloadToFile(android.content.Context context, String id, String abi, String plainHash,
            byte[] iv, byte[] encrypted, String aad, String outputPath, byte[] manifestBytes, byte[] signature) { throw new AssertionError(); }
    public byte[] pluginToken(android.content.Context context, String id, String abi, String manifestHash) { throw new AssertionError(); }
    public byte[] pluginKey(android.content.Context context, String id, String abi, String plainHash,
            byte[] manifestBytes, byte[] signature) { throw new AssertionError(); }
}
