#!/usr/bin/env python3
"""Offline ARM64 CPU probes; never dlopen the Android library."""
import sys, struct, hashlib, json
from pathlib import Path
sys.path.insert(0, '/tmp/rev-kore-stage1/native-worker/pylibs')
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm64_const import *

LIB = Path('/tmp/rev-kore-stage1/host-selected/lib/arm64-v8a/libmobile_guard.so')
CERT_SHA = bytes.fromhex('ce52c0dd685aca367dfaff9d372de688760a72a38f13e895e9bcbde431326bf9')
REGS = [UC_ARM64_REG_X0+i for i in range(29)] + [UC_ARM64_REG_X29, UC_ARM64_REG_X30]

class Probe:
    def __init__(self):
        self.uc=Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        self.uc.mem_map(0,0x60000)
        with LIB.open('rb') as f:
            elf=ELFFile(f)
            for seg in elf.iter_segments():
                if seg['p_type']=='PT_LOAD':self.uc.mem_write(seg['p_vaddr'],seg.data())
            for sec in elf.iter_sections():
                if sec['sh_type']=='SHT_RELA':
                    for rel in sec.iter_relocations():
                        if rel['r_info_type']==1027:self.put64(rel['r_offset'],rel['r_addend'])
        self.uc.mem_map(0x1000000,0x200000)
        self.uc.mem_map(0x4000000,0x4000000)
        self.hp=0x4000000
        self.uc.mem_map(0x3000000,0x10000)
        self.uc.mem_write(0x3000000,b'\xc0\x03\x5f\xd6')
        self.hooks={}
        self.trace=[]
        self.recent=[]
        self.uc.hook_add(UC_HOOK_CODE,self.step)
        self.hooks[0x4b620]=lambda:self.ret(len(self.cstr(self.r(0))))
        self.hooks[0x4b640]=self.memcpy
        self.hooks[0x4b528]=lambda:self.ret(self.alloc(self.r(0)))
        self.hooks[0x4b7c0]=lambda:self.ret(self.alloc(self.r(1)))
        self.hooks[0x4b7d0]=lambda:self.ret(0)
        self.hooks[0x4b630]=lambda:self.ret(0 if self.read(self.r(0),self.r(2))==self.read(self.r(1),self.r(2)) else 1)
        self.hooks[0x29e74]=lambda:self.ret(0)
        self.hooks[0x256a8]=self.sha
        self.hooks[0x25a68]=self.identity
        self.objects={}
        self.env=self.alloc(8);table=self.alloc(4096);self.put64(self.env,table)
        handlers={171:self.array_length,200:self.array_get,169:self.string_get,170:self.noop,176:self.array_new,208:self.array_set,228:lambda:self.ret(0),17:self.noop}
        for idx,fn in handlers.items():
            addr=0x3001000+idx*4;self.uc.mem_write(addr,b'\xc0\x03\x5f\xd6');self.put64(table+idx*8,addr);self.hooks[addr]=fn
    def obj(self,b):
        a=self.alloc(16);self.objects[a]=b;return a
    def noop(self):self.ret(0)
    def array_length(self):self.ret(len(self.objects[self.r(1)]))
    def array_get(self):
        self.uc.mem_write(self.r(4),self.objects[self.r(1)][self.r(2):self.r(2)+self.r(3)]);self.ret(0)
    def array_set(self):
        a=self.r(1);b=bytearray(self.objects[a]);b[self.r(2):self.r(2)+self.r(3)]=self.read(self.r(4),self.r(3));self.objects[a]=bytes(b);self.ret(0)
    def array_new(self):self.ret(self.obj(bytes(self.r(1))))
    def string_get(self):self.ret(self.data(self.objects[self.r(1)]))
    def r(self,n):return self.uc.reg_read(REGS[n])
    def w(self,n,x):self.uc.reg_write(REGS[n],x & ((1<<64)-1))
    def put64(self,a,x):self.uc.mem_write(a,struct.pack('<Q',x))
    def read(self,a,n):return bytes(self.uc.mem_read(a,n))
    def cstr(self,a):
        out=bytearray()
        while self.read(a+len(out),1)!=b'\0':
            out+=self.read(a+len(out),1)
            if len(out)>65536:raise ValueError('long cstr')
        return bytes(out)
    def alloc(self,n):
        a=self.hp;self.hp=(a+n+15)&~15
        return a
    def data(self,b):
        a=self.alloc(len(b)+1);self.uc.mem_write(a,b+b'\0');return a
    def ret(self,x):
        self.w(0,x);self.uc.reg_write(UC_ARM64_REG_PC,self.r(30))
    def memcpy(self):
        self.uc.mem_write(self.r(0),self.read(self.r(1),self.r(2)));self.ret(self.r(0))
    def identity(self):
        self.uc.mem_write(self.r(2),CERT_SHA);self.ret(1)
    def sha(self):
        b=self.read(self.r(1),self.r(2));out=hashlib.sha256(b).digest()
        self.trace.append({'at':'0x256a8','input_hex':b.hex(),'output_hex':out.hex()})
        self.uc.mem_write(self.r(3),out);self.ret(1)
    def step(self,uc,addr,size,data):
        self.recent.append(hex(addr));self.recent=self.recent[-24:]
        if addr in self.hooks:self.hooks[addr]()
    def call(self,addr,args,count=30000000):
        for i,v in enumerate(args):self.w(i,v)
        self.uc.reg_write(UC_ARM64_REG_SP,0x11ff000)
        self.w(29,0);self.w(30,0x3000000)
        try:self.uc.emu_start(addr,0x3000000,count=count)
        except Exception:
            print('failure pc',hex(self.uc.reg_read(UC_ARM64_REG_PC)),self.recent,[(i,hex(self.r(i))) for i in range(31)],file=sys.stderr);raise
        if self.uc.reg_read(UC_ARM64_REG_PC)!=0x3000000:raise RuntimeError('instruction cap')
        return self.r(0)

if __name__=='__main__':
    p=Probe();out=p.alloc(64)
    print('root return',p.call(0x230c0,[0,1,out]))
    print('root',p.read(out,32).hex())
    for t in p.trace:print(json.dumps(t))
    key=p.read(out,32);message=b'plugin/v2|test|arm64-v8a|digest'
    p.trace=[]
    print('hmac return',p.call(0x23170,[0,p.data(key),p.data(message),len(message),out]))
    print('hmac',p.read(out,32).hex())
    for t in p.trace:print(json.dumps(t))
    Path('/tmp/rev-kore-stage1/native-worker/root-probe.json').write_text(json.dumps({'root':key.hex(),'hmac_traces':p.trace},indent=2))
