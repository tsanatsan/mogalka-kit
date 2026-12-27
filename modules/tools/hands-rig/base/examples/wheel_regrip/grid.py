import subprocess,itertools,sys,re,os
from concurrent.futures import ThreadPoolExecutor
S=os.getcwd(); P=sys.executable; G='/Applications/Godot.app/Contents/MacOS/Godot'; V=[dict(zip([a.split('=')[0] for a in sys.argv[1:]],v)) for v in itertools.product(*[a.split('=')[1].split(',') for a in sys.argv[1:]])]
TSS=os.environ.get('TSS','.6 .8 1 1.2').split()
def one(z):
    i,v,ts=z; f=f'{S}/w/g{i}_{ts}.json'
    try: subprocess.run([G,'--headless','--path','gt','-s','wheel_run.gd','--',S+'/w',f,'TS='+ts]+[f'{k}={x}' for k,x in v.items()],capture_output=True,timeout=25); o=subprocess.run([P,'chk.py',f],capture_output=True,text=True).stdout; os.remove(f)
    except Exception as e: return (i,999,ts,str(e)[:80])
    q=re.search(r'РУКУ (\S+) мм',o); w=re.findall(r'держит до (\d+).*летит до (\d+)',o); t=list(map(float,re.search(r'ИТОГ (.*)',o)[1].split())); W=max(int(x[0]) for x in w); return (i,round(t[0]+t[1]*.15+t[2]+max(0,W-52)*4+max(0,t[3]-2)*3+max(0,max(int(x[1]) for x in w)-68)*2,1),ts,'рука',q[1],'обод',t[1],'лок',t[3],'зап',W,'летит',max(int(x[1]) for x in w))
with ThreadPoolExecutor(5) as E: R=list(E.map(one,[(i,v,t) for i,v in enumerate(V) for t in TSS]))
for i in sorted(range(len(V)),key=lambda i:sum(r[1] for r in R if r[0]==i))[:int(os.environ.get('TOP','5'))]: print(round(sum(r[1] for r in R if r[0]==i),1),V[i]); [print('   ',*r[1:]) for r in R if r[0]==i]
