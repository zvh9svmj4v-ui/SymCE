#!/usr/bin/env python3
"""steps(X) must answer what X answers, and its log must end on that answer.

  python3 tools/steps_same.py            every entry in the checks, the docs and the menus
  python3 tools/steps_same.py SEED N     N random entries

Needs symce/bin/host/engine_cli. Exit 1 when an entry differs. LIMIT at infinity that needs V = 1/t has no
steps yet: SYMCE LIMIT there is expected and not counted.
"""
import re,subprocess,sys,os,random
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
seed,N=(int(sys.argv[1]),int(sys.argv[2])) if len(sys.argv)>2 else (0,0)
os.chdir(root); sys.path.insert(0,'tools'); sys.argv=['x']
import engine_check as ec, steps_check as sc
cli=root+'/symce/bin/host/engine_cli'
random.seed(seed); R=random.randint; ch=random.choice
qs=set()
if seed==0:
    for f in ('tools/engine_check.py','tools/ineq_check.py','tools/partfrac_check.py','tools/steps_check.py','docs/USAGE.md','README.md','symce/src/menu.c'):
        for m in re.finditer(r"['\"`]([A-Z]+\([^'\"`\n]*\))['\"`\\]",open(f).read()): qs.add(m[1])
nz=lambda a,b:ch([k for k in range(a,b+1) if k])
def co(k): return '' if k==1 else '~' if k==-1 else str(k).replace('-','~')
def rat():
    p,q=nz(-6,6),ch([1,1,1,2,3,4,5]); return (str(abs(p)) if q==1 else '%d/%d'%(abs(p),q)), p<0
def poly(v='X',d=2,sp=1):
    o=''
    for k in range(d,-1,-1):
        if k<d and R(0,4)==0: continue
        c,neg=rat(); t={0:'',1:v}.get(k,v+('²' if k==2 else '³' if k==3 else '^%d'%k))
        if '/' in c and t: c='('+c+')'
        if t and c=='1': c=''
        o+=('-' if neg and o else '~' if neg else '+' if o else '')+c+t
    return o
def gen():
    t=R(0,17); f=ch(['e^(X)','2^X','sin(X)','cos(X)','tan(X)','ln(X)','3^X','e^(2X)','e^(~X)'])
    A,B,C=nz(-4,4),R(-6,6),R(-6,6)
    sg=lambda k:('+%d'%k if k>=0 else '-%d'%-k)
    q3='%s%s²%s%s%s'%(co(A),f,('+' if B>=0 else '-')+('' if abs(B)==1 else str(abs(B))),f,sg(C)) if B else '%s%s²%s'%(co(A),f,sg(C))
    if t<=2: return 'SOLVE(%s=%d,X)'%(q3,R(0,3))
    if t==3: return 'SOLVE(%s=0,X)'%poly(d=2)
    if t==4: return 'SOLVE(%s=%s,X)'%(poly(d=ch([1,2,3,4])),poly(d=ch([0,1,2])))
    if t==5: return 'SOLVE(%s%s0,X)'%(poly(d=ch([1,2,3])),ch('<>≤≥'))
    if t==6: return 'INTEGRAL(%s,X%s)'%(ch([poly(d=3),'(%s)/(%s)'%(poly(d=1),poly(d=2)),'(%s)%s'%(poly(d=1),f),f+'²','√(%s)'%poly(d=1),'1/(%s)'%poly(d=2)]),ch(['','',',%d,%d'%(R(0,1),R(2,3))]))
    if t==7: return 'DERIV(%s,X)'%ch(['(%s)%s'%(poly(d=2),f),'(%s)/(%s)'%(poly(d=2),poly(d=1)),'√(%s)'%poly(d=2),'%s²'%f])
    if t==8: return 'LIMIT((%s)/(%s),X,%s)'%(poly(d=2),poly(d=2),ch(['0','1','2','~1','ᴇ99']))
    if t==9: return '%s(%s)'%(ch(['FACTOR','EXPAND','CFACTOR']),ch([poly(d=2),poly(d=3),poly(d=4),'(%s)(%s)'%(poly(d=1),poly(d=2)),'(%s)³'%poly(d=1)]))
    if t==10: return 'PARTFRAC((%s)/((%s)(%s)))'%(poly(d=1),poly(d=1),poly(d=ch([1,2])))
    if t==11: return 'SOLVE(√(%s)=%s,X)'%(poly(d=1),poly(d=1))
    if t==12: return 'SOLVE(abs(%s)%s%d,X)'%(poly(d=1),ch('=<>'),R(0,6))
    if t==13: return 'SOLVE(%s=%s,X)'%(ch(['ln(%s)'%poly(d=1),'e^(%s)'%poly(d=1),'2^(%s)'%('X%+d'%R(1,3)),'sin(%dX)'%R(1,3),'cos(X/%d)'%R(2,3),'tan(X)']),ch(['1','2','1/2','√(3)','3','0','√(2)/2']))
    if t==14: return 'COMDENOM(%d/(%s)+X/(%s))'%(R(1,4),poly(d=1),poly(d=1))
    if t==15: return 'SOLVE({%sX%sY=%d,%sX%sY=%d},{X,Y})'%(co(A),sg(B or 1),C,co(nz(-3,3)),sg(nz(-5,5)),R(-6,6))
    if t==16: return '%s(%s,X,%s)'%(ch(['TANGENTLINE','NORMALLINE','DERIVAT']),ch([poly(d=2),f,'√(X)','1/X']),ch(['1','2','4']))
    return 'DESOLVE(Y\'%s,X,Y)'%ch(['=%dY'%nz(1,4),'+%dY=%d'%(R(1,4),R(1,6)),"'%sY'%sY=0"%(sg(B or 1),sg(C or 1)),'=X/Y','+Y/X=X'])
while len(qs)<N: qs.add(gen())
def enc(q): return ec.ti(re.sub(r'(^|[(,=<>≤≥])-',r'\1~',q)).replace(b'{',b'\x08').replace(b'}',b'\x09').replace(b'<',b'\x6b').replace(b'>',b'\x6c').replace('≤'.encode(),b'\x6d').replace('≥'.encode(),b'\x6e')
def s(r):
    if r[:1]=='E': return 'ERR '+bytes.fromhex(r[1:]).replace(b'\0',b' ').decode('latin-1')
    try: return sc.dec(bytes.fromhex(r.split(':')[0]))
    except Exception: return r
qs=sorted(qs); keep=[]; inp=''
for q in qs:
    try: h=enc(q).hex()
    except Exception: continue
    keep.append(q); inp+='C'+h+'\nT'+h+'\n'
o=subprocess.run([cli],input=inp,capture_output=True,text=True).stdout.split('\n')
bad=ans=log=0
for i,q in enumerate(keep):
    a,b,l=o[3*i],o[3*i+1],o[3*i+2]
    ans+=a[:1] not in 'EP'; log+=l!='S-'
    x,y=s(a),s(b)
    if q[:6]=='STEPS(' or (q[:6]=='LIMIT(' and 'ᴇ99' in q and 'LIMIT LIMIT' in y): continue
    if x!=y and not (x=='PASS' or y=='PASS'): bad+=1; print('DIFF',q,'|',x[:110],'|',y[:110])
    if l!='S-' and l[:1]=='S':              # the log can be walked to its end, and ends on the answer
        d=bytes([0])+bytes.fromhex(l[1:]); p=70
        for _ in range(d[1]): p+=2+(d[p+1]&127); p+=1+d[p]
        if p+1+d[p]!=(d[68]|d[69]<<8): bad+=1; print('LOG',q)
print('seed',seed,'entries',len(keep),'answered',ans,'with a log',log,'BAD',bad)
sys.exit(bad>0)
