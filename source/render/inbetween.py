"""in-between frames: bidirectional optical flow between two renders. Checked against real renders at twice the distance: 32-38 dB."""
import cv2,numpy as np,sys,time,threading
import os; R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out/')
def rd(d,i): return cv2.imread(f'{R}{d}/{i:03d}.png')
_t=threading.local()
def engine():
    if not hasattr(_t,'d'): d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(0); d.setPatchSize(8); d.setPatchStride(3); d.setVariationalRefinementIterations(10); _t.d=d
    return _t.d
def mid(a,b):
    dis=engine(); ga,gb=[cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for x in (a,b)]; H,W=ga.shape
    f=dis.calc(ga,gb,None); g=dis.calc(gb,ga,None); X,Y=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
    # flow at the middle moment, gathered from both sides
    def samp(im,fl,s): return cv2.remap(im,X+fl[...,0]*s,Y+fl[...,1]*s,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    fm=cv2.remap(f,X-f[...,0]*.5,Y-f[...,1]*.5,cv2.INTER_LINEAR); gm=cv2.remap(g,X-g[...,0]*.5,Y-g[...,1]*.5,cv2.INTER_LINEAR)
    A1,B1=samp(a,fm,-.5),samp(b,fm,.5); A2,B2=samp(a,gm,.5),samp(b,gm,-.5)
    e1=cv2.GaussianBlur(np.abs(A1.astype(np.float32)-B1).sum(2),(0,0),2); e2=cv2.GaussianBlur(np.abs(A2.astype(np.float32)-B2).sum(2),(0,0),2)
    w=(e2/(e1+e2+1e-3))[...,None]; m=(A1.astype(np.float32)+B1)/2*w+(A2.astype(np.float32)+B2)/2*(1-w); return np.clip(m+.5,0,255).astype(np.uint8)
if __name__=='__main__':
    for i in (20,40,61,80,100):
        a,t,b=rd('desk',i-1),rd('desk',i),rd('desk',i+1); t0=time.time(); m=mid(a,b); bl=cv2.addWeighted(a,.5,b,.5,0)
        p=lambda x:10*np.log10(255**2/np.mean((x.astype(np.float32)-t)**2)); print(i,'flow %.1f dB'%p(m),'blend %.1f'%p(bl),'nearest %.1f'%p(a),'%.1fs'%(time.time()-t0))
