"""python3 anchors.py desk|mob : recompute only the projected anchors, no rendering"""
import seq
from seq import *
reset(); build('steel'); rig(); camera((0,0,0),0,7,100,W/H); setup_render(W,H,8)
A={}
for i in range(n): frame(i/(n-1)); A[i]=anchors()
old=json.load(open(OUT+'/anchors.json')); print(mode,len(A),max(abs(old[str(i)][k][j]-A[i][k][j]) for i in range(n) for k in A[i] if k!='hands' for j in (0,1)),old['60']['hands'],A[60]['hands'])
json.dump(A,open(OUT+'/anchors.json','w'))
