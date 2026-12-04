#!/usr/bin/env python3
"""Execute the actual small smali methods with deterministic boundary doubles.

No Android/native execution: this isolates host list/dispatch/revision semantics.
Unsupported instructions fail instead of silently succeeding.
"""
from pathlib import Path
import argparse
import re

PS = 'Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession;'
MPV = 'Lcom/koreplay/player/mpv/MpvPlayer;'
IJK = 'Lcom/github/tvbox/osc/player/IjkMediaPlayer;'
EXO = 'Lcom/github/tvbox/osc/player/ExoPlayer;'
HELPER = 'Lcom/github/tvbox/osc/mobile/ui/player/PlayerSession$MpvTracksChanged;'
KIND = 'Lcom/github/tvbox/osc/mobile/ui/player/TrackKind;'
SFILE = 'com/github/tvbox/osc/mobile/ui/player/PlayerSession.smali'

class Obj:
    def __init__(self, cls, **fields):
        self.cls = cls
        self.fields = fields
    def __repr__(self): return self.cls

class VM:
    def __init__(self, tree):
        self.tree = Path(tree)
        self.calls = []
        self.reads = 0
        self.writes = 0
        self.kinds = {k:Obj(KIND, ordinal=i) for i,k in enumerate(['Audio','Video','Subtitle'])}
        self.capabilities = {'mpv','ijk','media3'}
    def method(self, owner, signature):
        path = self.tree/(owner[1:-1]+'.smali')
        text = path.read_text()
        rows = re.findall(r'^\.method ([^\n]+)\n(.*?)^\.end method', text, re.M|re.S)
        bodies = [body for head,body in rows if head.split()[-1] == signature]
        assert len(bodies)==1,(owner,signature)
        return bodies[0]
    def invoke(self, owner, sig, args, static):
        name = sig.split('(')[0]
        self.calls.append((owner,name,list(args)))
        if owner == 'Ljava/lang/Object;' and name == '<init>': return None
        if owner == 'Ljava/lang/Object;' and name == 'getClass':
            assert args[0] is not None
            return object()
        if owner.endswith('CapabilityBootstrap;'): return args[0] in self.capabilities
        if owner.endswith('CollectionsKt__CollectionsKt;') and name == 'emptyList': return []
        if owner == 'Ljava/lang/Enum;' and name == 'ordinal': return args[0].fields['ordinal']
        if name == 'getIntValue': self.reads+=1;return args[0].fields['value']
        if name == 'setIntValue': self.writes+=1;args[0].fields['value']=args[1];return None
        if owner == PS:
            if name == 'getIjkAvailable': return 'ijk' in self.capabilities
            if name == 'getMedia3Available': return 'media3' in self.capabilities
            if name == 'getVideoView': return args[0].fields['videoView']
            if name == 'updateWatchTime$default' or name == 'updateWatchTime': return None
            if name == 'showSubtitle': args[0].fields['subtitleShown']=args[1];return None
            return self.run(owner,sig,args,static)
        if name == 'getMediaPlayer': return args[0].fields['player']
        if name == 'getCurrentPosition': return 42000
        if name == 'getUrl': return 'fixture'
        if name == 'string2MD5': return 'fixture-hash'
        if name == 'pause': args[0].fields['paused']=True;return None
        if owner == 'Landroid/os/Handler;' and name == 'postDelayed': return True
        if name == 'getTrackInfo': return args[0].fields['info']
        if owner.endswith('/TrackInfo;'):
            return args[0].fields[name[3:].lower()]
        if owner in (MPV,IJK,EXO):
            if name == 'selectTrack' or name == 'setTrack': args[0].fields['selectedCall']=list(args[1:]);return None
            if name == 'setOnTracksChangedListener': args[0].fields['listener']=args[1];return None
        if owner == HELPER: return self.run(owner,sig,args,static)
        if owner.endswith('$$ExternalSynthetic$kp$189c703b895ffca1af674a913f9cde12;') and name=='<init>': return None
        raise AssertionError(('unsupported invoke',owner,sig,args))
    def run(self, owner, sig, args, static=False):
        body=self.method(owner,sig)
        code=[];labels={}
        for row in body.splitlines():
            row=row.strip()
            if not row or row.startswith(('.', '#')): continue
            if row.startswith(':'): labels[row]=len(code);continue
            code.append(row)
        parameter_types = re.findall(r'\[*(?:L[^;]+;|[ZBCSIFJD])', sig.split('(',1)[1].split(')',1)[0])
        incoming = (0 if static else 1) + sum(2 if t in ('J','D') else 1 for t in parameter_types)
        register_count = int(re.search(r'\.registers\s+(\d+)', body).group(1))
        class Registers(dict):
            def key(self, key): return 'v'+str(register_count-incoming+int(key[1:])) if key.startswith('p') else key
            def __contains__(self, key): return super().__contains__(self.key(key))
            def __getitem__(self, key): return super().__getitem__(self.key(key))
            def __setitem__(self, key, value): return super().__setitem__(self.key(key), value)
        regs=Registers()
        for i,value in enumerate(args): regs['p'+str(i)]=value
        pending=None;pc=0;steps=0
        def read(k):
            assert k in regs,('uninitialized',owner,sig,k,pc)
            return regs[k]
        while pc<len(code):
            steps+=1;assert steps<1000
            row=code[pc];pc+=1
            op,_,tail=row.partition(' ')
            parts=[p.strip() for p in tail.split(',')]
            if op.startswith('invoke-'):
                group,target=tail.split('}, ',1);names=group[1:].strip()
                if ' .. ' in names:
                    a,b=names.split(' .. ');names=', '.join(a[0]+str(i) for i in range(int(a[1:]),int(b[1:])+1))
                values=[read(x.strip()) for x in names.split(',') if x.strip()]
                target_owner,target_sig=target.split('->',1)
                pending=self.invoke(target_owner,target_sig,values,op.startswith('invoke-static'))
            elif op.startswith('move-result'):
                regs[parts[0]]=pending
                if op.endswith('wide'): regs['v'+str(int(parts[0][1:])+1)]=0
            elif op.startswith('move'):
                regs[parts[0]]=read(parts[1])
            elif op=='const-string': regs[parts[0]]=tail.split(', ',1)[1][1:-1]
            elif op.startswith('const'):
                value=int(parts[1].split()[0],0);regs[parts[0]]=None if value==0 and op=='const/4' else value
                if 'wide' in op:
                    regs[parts[0]]=value;regs[parts[0][0]+str(int(parts[0][1:])+1)]=0
            elif op=='instance-of': regs[parts[0]]=int(isinstance(read(parts[1]),Obj) and read(parts[1]).cls==parts[2])
            elif op=='check-cast': pass
            elif op.startswith('iget'):
                name=parts[2].split('->')[1].split(':')[0]
                regs[parts[0]]=read(parts[1]).fields[name]
            elif op.startswith('iput'):
                name=parts[2].split('->')[1].split(':')[0]
                read(parts[1]).fields[name]=read(parts[0])
            elif op=='sget-object':
                if 'WhenMappings' in parts[1]:regs[parts[0]]=[1,2,3]
                else:regs[parts[0]]=self.kinds[parts[1].split('->')[1].split(':')[0]]
            elif op=='aget': regs[parts[0]]=read(parts[1])[read(parts[2])]
            elif op=='add-int/lit8':regs[parts[0]]=read(parts[1])+int(parts[2],0)
            elif op=='new-instance':regs[parts[0]]=Obj(parts[1])
            elif op.startswith('goto'):pc=labels[parts[0]]
            elif op.startswith('if-'):
                a=read(parts[0]);a=0 if a is None else a
                if op.endswith('z'):b=0;dest=parts[1];test=op[3:-1]
                else:b=read(parts[1]);b=0 if b is None else b;dest=parts[2];test=op[3:]
                take={'eq':lambda:a==b,'ne':lambda:a!=b,'lt':lambda:a<b,'ge':lambda:a>=b}.get(test)
                assert take,op
                if take():pc=labels[dest]
            elif op=='return-void':return None
            elif op.startswith('return'):return read(parts[0])
            else:raise AssertionError(('unsupported instruction',row))
        raise AssertionError(('fell through',owner,sig))

def fixture(vm, cls=MPV):
    audio=[Obj('TrackInfoBean',trackId=7),Obj('TrackInfoBean',trackId=41)]
    video=[Obj('TrackInfoBean',trackId=23)]
    info=Obj('TrackInfo',audio=audio,video=video,subtitle=[])
    player=Obj(cls,info=info)
    state=Obj('MutableIntState',value=0)
    view=Obj('MyVideoView',player=player)
    session=Obj(PS,videoView=view,main=Obj('Handler'),request=None,**{'mpvTracksRevision$delegate':state})
    return session,player,state,audio,video

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('tree',type=Path,nargs='?')
    parser.add_argument('--expect-red',action='store_true')
    args=parser.parse_args()
    if args.tree is None:
        args.tree=Path(__file__).parent/'fixtures'/('tracks-baseline' if args.expect_red else 'tracks-candidate')
    vm=VM(args.tree);session,player,state,audio,video=fixture(vm)
    tracks='tracks('+KIND+')Ljava/util/List;'
    result=vm.run(PS,tracks,[session,vm.kinds['Audio']])
    if args.expect_red:
        assert result==[]
        print('RED_REPRODUCED actual host tracks(Audio) returned 0 for MPV boundary with 2 known audio tracks')
        return
    checks=0
    def ok(test):
        nonlocal checks;assert test;checks+=1
    ok(result==audio);ok(vm.reads>0)
    ok(vm.run(PS,tracks,[session,vm.kinds['Video']])==video)
    ok(vm.run(PS,tracks,[session,vm.kinds['Subtitle']])==[])
    select='selectTrack('+KIND+'Lcom/github/tvbox/osc/player/TrackInfoBean;)V'
    vm.run(PS,select,[session,vm.kinds['Audio'],audio[1]])
    ok(player.fields['selectedCall']==[1,41]);ok(player.fields['paused'])
    vm.run(PS,select,[session,vm.kinds['Video'],video[0]])
    ok(player.fields['selectedCall']==[2,23])
    n=len(vm.calls);vm.run(PS,select,[session,vm.kinds['Subtitle'],audio[0]])
    ok(not any(x[1] in ('pause','selectTrack','showSubtitle') for x in vm.calls[n:] if x[0]!=PS))
    for cls in [IJK,EXO]:
        old,backend,_,a,v=fixture(vm,cls)
        ok(vm.run(PS,tracks,[old,vm.kinds['Audio']])==a)
        vm.run(PS,select,[old,vm.kinds['Audio'],a[0]])
        ok('selectedCall' in backend.fields)
    vm.run(PS,'bindMpvTracks()V',[session])
    listener=player.fields['listener'];ok(listener.cls==HELPER);ok(state.fields['value']==1)
    before=state.fields['value'];vm.run(HELPER,'run()V',[listener]);ok(state.fields['value']==before+1)
    # No position, play-state or timer writes are involved in direct paused invalidation.
    ok(not any(x[1] in ['setPosition','setPlayState','setPlayToken'] for x in vm.calls))
    session.fields['videoView'].fields['player']=Obj(MPV,info=player.fields['info'])
    before=state.fields['value'];vm.run(HELPER,'run()V',[listener]);ok(state.fields['value']==before)
    session.fields['videoView'].fields['player']=player
    vm.run(PS,'clearMpvTracks()V',[session]);ok(player.fields['listener'] is None);ok(state.fields['value']==before+1)
    for caps in [set(),{'mpv'},{'mpv','ijk'},{'mpv','media3'},{'mpv','ijk','media3'}]:
        vm.capabilities=caps
        r=vm.run(PS,tracks,[session,vm.kinds['Audio']]);ok(r==(audio if 'mpv' in caps else []))
    print('HOST_TRACKS_CHECK_PASS checks='+str(checks)+'; actual-smali boundary execution; native/Android rendering not exercised')
if __name__=='__main__':main()
