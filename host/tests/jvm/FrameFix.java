import java.io.*;
import java.util.*;
import java.util.jar.*;
import org.objectweb.asm.*;

/** Keep JVM verification enabled for dex2jar output, as loader_check does. */
public final class FrameFix {
    public static void main(String[] args) throws Exception {
        final boolean publicOnly = args.length == 3;
        try (JarFile input = new JarFile(args[0]);
             JarOutputStream output = new JarOutputStream(new FileOutputStream(args[1]))) {
            Enumeration<JarEntry> entries = input.entries();
            while (entries.hasMoreElements()) {
                JarEntry entry = entries.nextElement();
                byte[] bytes;
                try (InputStream stream = input.getInputStream(entry);
                     ByteArrayOutputStream buffer = new ByteArrayOutputStream()) {
                    byte[] block = new byte[8192];
                    int count;
                    while ((count = stream.read(block)) != -1) buffer.write(block, 0, count);
                    bytes = buffer.toByteArray();
                }
                if (entry.getName().endsWith(".class")) {
                    ClassWriter writer = new ClassWriter(publicOnly ? 0 : ClassWriter.COMPUTE_MAXS);
                    ClassVisitor visitor = new ClassVisitor(Opcodes.ASM9, writer) {
                        @Override public void visit(int version, int access, String name,
                                String signature, String parent, String[] interfaces) {
                            if (publicOnly) access = (access & ~(Opcodes.ACC_PRIVATE | Opcodes.ACC_PROTECTED)) | Opcodes.ACC_PUBLIC;
                            super.visit(publicOnly ? version : Opcodes.V1_5, access, name, signature, parent, interfaces);
                        }
                    };
                    new ClassReader(bytes).accept(visitor, publicOnly ? 0 : ClassReader.SKIP_FRAMES);
                    bytes = writer.toByteArray();
                }
                output.putNextEntry(new JarEntry(entry.getName()));
                output.write(bytes);
                output.closeEntry();
            }
        }
    }
}
