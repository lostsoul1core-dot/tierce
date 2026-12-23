"""PNG renders -> WebP for the site"""
import cv2,os,glob,json
import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__)); R=os.path.join(HERE,'out/'); P=os.path.join(HERE,'../public/')
def put(im,dst,q): os.makedirs(os.path.dirname(dst),exist_ok=True); cv2.imwrite(dst,im,[cv2.IMWRITE_WEBP_QUALITY,q])
LIMIT=3_500_000
def pack(src,dst,n):
    order=[];seen=set()
    for st in (16,8,4,2,1):
        for i in range(0,n,st):
            if i not in seen: seen.add(i); order.append(i)
    order.remove(n-1); order.insert(min(8,len(order)),n-1); names='abcdef'; os.makedirs(dst,exist_ok=True)
    for f in glob.glob(dst+'/*.bin'): os.remove(f)
    parts=[b''];idx=[]
    for i in order:
        x=open(src(i),'rb').read()
        if len(parts[-1])+len(x)>LIMIT: parts.append(b'')
        idx.append([i,len(parts)-1,len(parts[-1]),len(x)]); parts[-1]+=x
    for k,p in enumerate(parts): open(f'{dst}/{names[k]}.bin','wb').write(p)
    json.dump(dict(parts=[f'{names[k]}.bin' for k in range(len(parts))],frames=idx),open(dst+'/pack.json','w'),separators=(',',':')); return sum(map(len,parts))
T=os.path.join(HERE,'out/webp/')
PAPER=np.array((0xEC,0xF1,0xF3),np.int16)
def clean(im):
    """the denoiser sometimes leaves a hairline on the border of the render region: a thin, faint, isolated component"""
    d=np.abs(im.astype(np.int16)-PAPER).max(2); n,lab,st,_=cv2.connectedComponentsWithStats((d>=4).astype(np.uint8),connectivity=8)
    for i in range(1,n):
        x,y,w,h=st[i,:4]
        if min(w,h)<=3 and max(w,h)>=8 and d[y:y+h,x:x+w].max()<=40: im[max(0,y-1):y+h+1,max(0,x-1):x+w+1]=PAPER.astype(np.uint8)
    return im
def seq(d,n,q):
    """n renders become 2n-1 frames: every second one is an in-between, so slow scrolling moves in half the step"""
    import shutil; from inbetween import mid; cv2.setNumThreads(1); N=2*n-1; shutil.rmtree(T+d,ignore_errors=True)
    src=lambda i: clean(cv2.imread(f'{R}{d}/{i:03d}.png'))
    def one(i):
        a=src(i); put(a,f'{T}{d}/{2*i:03d}.webp',q+(8 if i in(0,n-1) else 0))
        if i<n-1: put(clean(mid(a,src(i+1))),f'{T}{d}/{2*i+1:03d}.webp',q-8)
    with ThreadPoolExecutor(2) as ex: list(ex.map(one,range(n)))
    shutil.rmtree(f'{P}seq/{d}',ignore_errors=True); os.makedirs(f'{P}seq/{d}'); sz=pack(lambda i:f'{T}{d}/{i:03d}.webp',f'{P}seq/{d}',N)
    for i in (0,n-1): shutil.copy(f'{T}{d}/{2*i:03d}.webp',f'{P}seq/{d}/{i:03d}.webp')
    A=json.load(open(R+d+'/anchors.json')); D={}
    for i in range(N):
        x,y=A[str(i//2)],A[str((i+1)//2)]; D[i]={k:[round((x[k][j]+y[k][j])/2,4) for j in (0,1)] for k in x}
    json.dump(D,open(f'{P}seq/{d}/anchors.json','w'),separators=(',',':')); print(d,N,'frames %.1f MB'%(sz/1e6),'avg %d KB'%(sz/N/1024))
    h=R+'herobeat_'+d
    if os.path.exists(h+'/meta.json'):
        for f in glob.glob(h+'/??.png'): put(cv2.imread(f,-1),f'{T}hb_{d}/{os.path.basename(f)[:2]}.webp',84)
        pack(lambda i:f'{T}hb_{d}/{i:02d}.webp',f'{P}seq/{d}/beat',16); open(f'{P}seq/{d}/beat/meta.json','w').write(open(h+'/meta.json').read()); print(' herobeat ok')
def still(src,out,w0,sizes,q=82):
    f=f'{R}stills/{src}.png'; im=cv2.imread(f,-1)
    if im is None or im.shape[1]<w0*.95: print(' waiting',src,None if im is None else im.shape); return
    for name,w in sizes:
        r=im if w==im.shape[1] else cv2.resize(im,(w,round(im.shape[0]*w/im.shape[1])),interpolation=cv2.INTER_AREA); put(r,f'{P}img/{name}.webp',q)
    print(' ',out,im.shape,[os.path.getsize(f'{P}img/{n}.webp')//1024 for n,_ in sizes])
import sys
if 'nomob' not in sys.argv: seq('mob',97,80)
seq('desk',121,82)
still('mech','mech',2560,[('mech',2560),('mech-1280',1280)],80); still('dialm','dial',2100,[('dial',2100),('dial-1050',1050)]); still('crown','crown',1440,[('crown',1440),('crown-720',720)]); still('strap','strap',2400,[('strap',2400),('strap-1200',1200)],80)
for v in('steel','graphite','bordeaux'):
    for k in('watch','front'): still(f'{k}-{v}',f'{k}-{v}',1300,[(f'{k}-{v}',1300)],84)
b=R+'stills/beat'
if os.path.exists(b+'/meta.json') and len(glob.glob(b+'/??.png'))==48:
    for f in glob.glob(b+'/??.png'): put(cv2.imread(f),f'{T}beat/{os.path.basename(f)[:2]}.webp',80)
    for f in glob.glob(P+'beat/*'): os.remove(f)
    sz=pack(lambda i:f'{T}beat/{i:02d}.webp',P+'beat',48); open(P+'beat/meta.json','w').write(open(b+'/meta.json').read()); print(' beat %d KB'%(sz//1024))
