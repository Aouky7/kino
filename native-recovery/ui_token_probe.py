#!/usr/bin/env python3
import sys, json
from pathlib import Path
sys.path.insert(0, '/tmp/rev-kore-stage1/native-worker')
from probe import Probe
from unicorn.arm64_const import UC_ARM64_REG_PC, UC_ARM64_REG_SP

p=Probe()
ui={}
def ui_done():
    ui['ui_entry']=p.cstr(p.uc.reg_read(UC_ARM64_REG_SP)+0x70).decode()
    p.uc.reg_write(UC_ARM64_REG_PC,0x3000000)
p.hooks[0x249e0]=ui_done
p.w(19,p.env)
p.call(0x247dc,[])
print(json.dumps(ui))

p=Probe()
p.hooks[0x249f8]=lambda:p.w(29,0x11ff800)
def finish():
    p.w(0,p.r(27));p.uc.reg_write(UC_ARM64_REG_PC,0x3000000)
p.hooks[0x254b8]=finish
def element():p.ret(p.objects[p.r(1)][p.r(2)])
idx=173;table=int.from_bytes(p.read(p.env,8),'little');addr=0x3001000+idx*4
p.uc.mem_write(addr,b'\xc0\x03\x5f\xd6');p.put64(table+idx*8,addr);p.hooks[addr]=element
args=[p.obj(x) for x in [b'ui',b'arm64-v8a',b'3aebd305c8fa5334b2ea2a618d996b621fdb0b66f25f786598bc4364bf354825']]
p.w(19,p.env);p.w(23,p.obj(args));p.w(28,1)
r=p.call(0x249f8,[])
print('token return',hex(r),p.objects.get(r,b'').hex())
for t in p.trace:print(json.dumps(t))
Path('/tmp/rev-kore-stage1/native-worker/ui-token-trace.json').write_text(json.dumps(dict(ui,token=p.objects.get(r,b'').hex(),hashes=p.trace),indent=2))
