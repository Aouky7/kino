import java.io.*;
import java.util.*;
import java.util.jar.*;
import org.objectweb.asm.*;

/** Restore only dex2jar's renamed empty marker, never executable target code. */
public final class RestoreMarker {
    private static final String FROM="com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap_IA";
    private static final String TO="com/github/tvbox/osc/mobile/bootstrap/CapabilityBootstrap-IA";
    public static void main(String[] args)throws Exception{
        int changed=0;
        try(JarFile input=new JarFile(args[0]);JarOutputStream output=new JarOutputStream(new FileOutputStream(args[1]))){
            Enumeration<JarEntry> entries=input.entries();
            while(entries.hasMoreElements()){
                JarEntry entry=entries.nextElement();byte[] data;
                try(InputStream stream=input.getInputStream(entry);ByteArrayOutputStream buffer=new ByteArrayOutputStream()){
                    byte[] block=new byte[8192];int n;while((n=stream.read(block))!=-1)buffer.write(block,0,n);data=buffer.toByteArray();
                }
                String name=entry.getName();
                if(name.equals(FROM+".class")){
                    ClassReader reader=new ClassReader(data);if(!reader.getClassName().equals(FROM))throw new AssertionError("Marker name drift");
                    ClassWriter writer=new ClassWriter(0);
                    reader.accept(new ClassVisitor(Opcodes.ASM9,writer){
                        public void visit(int version,int access,String n,String signature,String parent,String[] interfaces){
                            super.visit(version,access,TO,signature,parent,interfaces);
                        }
                        public FieldVisitor visitField(int access,String n,String descriptor,String signature,Object value){throw new AssertionError("Marker has field");}
                        public MethodVisitor visitMethod(int access,String n,String descriptor,String signature,String[] exceptions){throw new AssertionError("Marker has method");}
                    },0);
                    data=writer.toByteArray();name=TO+".class";changed++;
                }
                output.putNextEntry(new JarEntry(name));output.write(data);output.closeEntry();
            }
        }
        if(changed!=1)throw new AssertionError("Expected one empty IA marker: "+changed);
        System.out.println("Restored one empty marker; no executable methods changed.");
    }
}
