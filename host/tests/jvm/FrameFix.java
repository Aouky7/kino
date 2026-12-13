import java.io.*;
import java.net.*;
import java.util.*;
import java.util.jar.*;
import org.objectweb.asm.*;

/**
 * Keep JVM verification enabled for dex2jar output, as loader_check does.
 *
 * Third argument selects a conversion mode:
 *   "public"            opens Kotlin visibility (method access only);
 *   "interface-static"  repairs interface call sites that DEX does not distinguish
 *                       but the JVM does: a constant-pool entry owned by an
 *                       interface must be an InterfaceMethodref, and invoke-virtual
 *                       on an interface must be invoke-interface. Class file stays
 *                       at version 49 so no StackMapTable is required;
 *   "interface-static8" same repair, but emits version 52 with computed frames,
 *                       which is required for static interface methods.
 * Without the repair the JVM rejects dex2jar output with IncompatibleClassChangeError
 * or "Illegal type in constant pool".
 */
public final class FrameFix {
    private static final Map<String, Boolean> INTERFACES = new HashMap<String, Boolean>();

    static boolean isInterface(String owner) {
        Boolean known = INTERFACES.get(owner);
        if (known != null) return known.booleanValue();
        boolean result;
        try {
            result = Class.forName(owner.replace('/', '.'), false, FrameFix.class.getClassLoader()).isInterface();
        } catch (Throwable ignored) {
            result = false;
        }
        INTERFACES.put(owner, Boolean.valueOf(result));
        return result;
    }

    static Class<?> load(ClassLoader loader, String owner) {
        try {
            return Class.forName(owner.replace('/', '.'), false, loader);
        } catch (Throwable ignored) {
            return Object.class;
        }
    }

    static String commonSuper(ClassLoader loader, String left, String right) {
        Class<?> a = load(loader, left);
        Class<?> b = load(loader, right);
        if (a.isAssignableFrom(b)) return left;
        if (b.isAssignableFrom(a)) return right;
        if (a.isInterface() || b.isInterface()) return "java/lang/Object";
        Class<?> walk = a;
        while (walk != null && !walk.isAssignableFrom(b)) walk = walk.getSuperclass();
        return walk == null ? "java/lang/Object" : walk.getName().replace('.', '/');
    }

    static byte[] read(JarFile jar, JarEntry entry) throws IOException {
        try (InputStream stream = jar.getInputStream(entry);
             ByteArrayOutputStream buffer = new ByteArrayOutputStream()) {
            byte[] block = new byte[8192];
            int count;
            while ((count = stream.read(block)) != -1) buffer.write(block, 0, count);
            return buffer.toByteArray();
        }
    }

    /** Own interfaces are indexed from the jar itself; reflection only covers platform types. */
    static void indexOwners(JarFile jar, Map<String, byte[]> classes) throws IOException {
        Enumeration<JarEntry> entries = jar.entries();
        while (entries.hasMoreElements()) {
            JarEntry entry = entries.nextElement();
            if (!entry.getName().endsWith(".class")) continue;
            byte[] bytes = read(jar, entry);
            classes.put(entry.getName(), bytes);
            ClassReader reader = new ClassReader(bytes);
            INTERFACES.put(reader.getClassName(), Boolean.valueOf((reader.getAccess() & Opcodes.ACC_INTERFACE) != 0));
        }
    }

    public static void main(String[] args) throws Exception {
        final boolean publicOnly = args.length == 3 && args[2].equals("public");
        final boolean interfaceStatic = args.length == 3
                && (args[2].equals("interface-static") || args[2].equals("interface-static8"));
        final boolean java8 = args.length == 3 && args[2].equals("interface-static8");
        final ClassLoader loader = new URLClassLoader(
                new URL[] {new File(args[0]).toURI().toURL()}, FrameFix.class.getClassLoader());
        try (JarFile input = new JarFile(args[0]);
             JarOutputStream output = new JarOutputStream(new FileOutputStream(args[1]))) {
            Map<String, byte[]> classes = new HashMap<String, byte[]>();
            indexOwners(input, classes);
            Enumeration<JarEntry> entries = input.entries();
            while (entries.hasMoreElements()) {
                JarEntry entry = entries.nextElement();
                byte[] bytes = classes.containsKey(entry.getName()) ? classes.get(entry.getName()) : read(input, entry);
                if (entry.getName().endsWith(".class")) {
                    ClassWriter writer = new ClassWriter(publicOnly ? 0
                            : (java8 ? ClassWriter.COMPUTE_FRAMES : ClassWriter.COMPUTE_MAXS)) {
                        @Override protected String getCommonSuperClass(String left, String right) {
                            return commonSuper(loader, left, right);
                        }
                    };
                    ClassVisitor visitor = new ClassVisitor(Opcodes.ASM9, writer) {
                        @Override public void visit(int version, int access, String name,
                                String signature, String parent, String[] interfaces) {
                            if (publicOnly) access = (access & ~(Opcodes.ACC_PRIVATE | Opcodes.ACC_PROTECTED)) | Opcodes.ACC_PUBLIC;
                            int target = publicOnly ? version : (java8 ? Opcodes.V1_8 : Opcodes.V1_5);
                            super.visit(target, access, name, signature, parent, interfaces);
                        }

                        @Override public MethodVisitor visitMethod(int access, String name, String descriptor,
                                String signature, String[] exceptions) {
                            MethodVisitor delegate = super.visitMethod(access, name, descriptor, signature, exceptions);
                            if (!interfaceStatic) return delegate;
                            return new MethodVisitor(Opcodes.ASM9, delegate) {
                                @Override public void visitMethodInsn(int opcode, String owner, String methodName,
                                        String methodDescriptor, boolean isInterfaceOwner) {
                                    int repairedOpcode = opcode;
                                    boolean repairedInterface = isInterfaceOwner;
                                    if (isInterface(owner)) {
                                        if (opcode == Opcodes.INVOKEVIRTUAL) repairedOpcode = Opcodes.INVOKEINTERFACE;
                                        repairedInterface = true;
                                    } else if (opcode == Opcodes.INVOKEINTERFACE) {
                                        repairedOpcode = Opcodes.INVOKEVIRTUAL;
                                        repairedInterface = false;
                                    }
                                    super.visitMethodInsn(repairedOpcode, owner, methodName, methodDescriptor,
                                            repairedInterface);
                                }
                            };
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
