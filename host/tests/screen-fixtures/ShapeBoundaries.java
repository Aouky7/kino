import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import org.objectweb.asm.*;

/** Type hierarchy only. No Compose method implementation is supplied. */
public final class ShapeBoundaries {
 public static void main(String[] args) throws Exception {
  Path output=Paths.get(args[1]);
  for(String line:Files.readAllLines(Paths.get(args[0]),StandardCharsets.UTF_8)) {
   String[] row=line.split("\t",-1);String name=row[0];boolean face=row[1].equals("interface");
   ClassWriter writer=new ClassWriter(0);
   writer.visit(Opcodes.V1_5,Opcodes.ACC_PUBLIC|Opcodes.ACC_ABSTRACT|(face?Opcodes.ACC_INTERFACE:Opcodes.ACC_SUPER),name,null,row[2],row[3].isEmpty()?null:row[3].split(","));
   String[][] methods=null;
   if(name.equals("androidx/compose/runtime/State")) methods=new String[][]{{"getValue","()Ljava/lang/Object;"}};
   if(name.equals("androidx/compose/runtime/MutableState")) methods=new String[][]{{"setValue","(Ljava/lang/Object;)V"}};
   if(name.equals("androidx/compose/runtime/Composer")) methods=new String[][]{{"shouldExecute","(ZI)Z"},{"skipToGroupEnd","()V"}};
   if(name.equals("androidx/compose/ui/platform/SoftwareKeyboardController")) methods=new String[][]{{"hide","()V"}};
   if(methods!=null) for(String[] method:methods) writer.visitMethod(Opcodes.ACC_PUBLIC|Opcodes.ACC_ABSTRACT,method[0],method[1],null,null).visitEnd();
   writer.visitEnd();Path path=output.resolve(name+".class");Files.createDirectories(path.getParent());Files.write(path,writer.toByteArray());
  }
 }
}
