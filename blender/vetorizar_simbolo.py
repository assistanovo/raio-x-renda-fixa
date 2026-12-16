import cv2, numpy as np, json, sys
im=cv2.imread(sys.argv[1]); g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
g=cv2.resize(g,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC); g=cv2.GaussianBlur(g,(5,5),0)
_,m=cv2.threshold(g,128,255,cv2.THRESH_BINARY_INV)
cs,h=cv2.findContours(m,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE)
ys,xs=np.nonzero(m); cx,cy=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2; r=max(xs.max()-xs.min(),ys.max()-ys.min())/2
out=[]
for c,hh in zip(cs,h[0]):
    if cv2.contourArea(c)<200: continue
    a=cv2.approxPolyDP(c,1.6,True)[:,0,:]
    out.append({'hole':bool(hh[3]>=0),'pts':[[(x-cx)/r,-(y-cy)/r] for x,y in a]})
print(len(out),[len(o['pts']) for o in out],sum(o['hole'] for o in out))
json.dump(out,open(sys.argv[2],'w'))
