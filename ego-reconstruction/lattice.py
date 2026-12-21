"""Segment periodic strips and small workpieces separately, then back-project them."""
import numpy as np,cv2

def detail(a,K,C,ob):
    from tracks import hom
    from factory import unproject
    h,s,b=cv2.split(cv2.cvtColor(a,cv2.COLOR_BGR2HSV))
    y,x=np.indices(b.shape)
    dist=y-ob[1]-ob[0]*(x-228)
    white=(b>185)&(s<113)
    context=cv2.boxFilter(white.astype('f'),-1,(11,11))>.40
    ink=(b<165)&(b>32)&(h>99)&(h<148)&(s>44)&context&(dist>11)
    # The backing is often split by a hand. Grow only from repeated dark cells.
    count,lab,stat,cent=cv2.connectedComponentsWithStats(cv2.dilate(ink.astype('uint8'),np.ones((10,10),'uint8')))
    out=[];ink_area=np.zeros(b.shape,'uint8')
    def instance(k,p,l,w,ang):
        c,s=np.cos(ang),np.sin(ang)
        out.append((k,hom(np.array([[c,-s,0],[s,c,0],[0,0,1.]]),[*p,.018 if k=='piece'else .007]),l,w))
    for i in range(1,count):
        X,Y,W,H,N=stat[i]
        if W<30 or N<700 or H<15:continue
        pts=np.c_[x[(lab==i)&ink],y[(lab==i)&ink]]
        if len(pts)<42:continue
        P=unproject(K,C,pts,.006)[:,:2]
        p,(l,w),ang=cv2.minAreaRect(P.astype('f'))
        if l<w:l,w,ang=w,l,ang+90
        ang=(ang+90)%180-90
        if abs(ang)>42:ang=0
        p=np.array(p)
        if l<.55 and X>360:p[0]+=(.76-l)/2
        if l<.61 and 85<X<220:p[0]+=(.67-l)/2
        if w>.34 and Y<60:
            instance('strip',p+[.16,.24],.75,.19,np.deg2rad(ang))
            p[1]-=.08
        instance('strip',p,np.clip(l+.08,.60,.93),np.clip(w+.055,.16,.23),np.deg2rad(ang))
        ink_area[lab==i]=1
    exclude=cv2.dilate(ink_area,np.ones((9,9),'uint8'))>0
    mask=(white|( ((h>=13)&(h<35))&(b>184)&(s<170)))&(~exclude)&(abs(dist)>8)
    m=cv2.morphologyEx(mask.astype('uint8'),cv2.MORPH_OPEN,np.ones((4,4),'uint8'))
    for ct in cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0]:
        if cv2.contourArea(ct)<245:continue
        P=unproject(K,C,ct.reshape(-1,2),.018)[:,:2]
        p,(l,w),ang=cv2.minAreaRect(P.astype('f'))
        if l<w:l,w,ang=w,l,ang+90
        if not (.145<l<.49 and .061<w<.32):continue
        if w>.185 and l>.254:
            for shift in [-.065,.065]:instance('piece',np.array(p)+[shift,0],l,w/2,np.deg2rad(ang))
        elif 1.36<l/w<4.9:instance('piece',p,l,w,np.deg2rad(ang))
    return out
