import numpy as np, sympy as sp
y,al,b=sp.symbols('y al b',positive=True)
basis=[sp.exp(-al*y), al*y*sp.exp(-al*y), sp.exp(-al*(b-y)), al*(b-y)*sp.exp(-al*(b-y))]
der=[[sp.lambdify((y,al,b),sp.diff(f,y,k),"numpy") for f in basis] for k in range(4)]
def ev(k,yy,a_,b_): return np.array([fn(yy,a_,b_)*np.ones_like(yy,dtype=float) for fn in der[k]])
def plate(a,bh,t,E=3.1e9,nu=0.37,top="free",M=61,rho=1000,g=9.81,n=81):
    D=E*t**3/(12*(1-nu**2)); q0=rho*g*bh
    xs=np.linspace(0,a,n); ys=np.linspace(0,bh,n); X,Y=np.meshgrid(xs,ys)
    W=np.zeros_like(X); Mx=np.zeros_like(X); My=np.zeros_like(X); Qx=0
    for m in range(1,M+1,2):
        alv=m*np.pi/a; pm=4/(m*np.pi); c0=pm*q0/(D*alv**4); c1=-c0/bh
        z=np.array([0.0]); B=np.array([bh])
        f0=ev(0,z,alv,bh)[:,0]; d20=ev(2,z,alv,bh)[:,0]
        fb=ev(0,B,alv,bh)[:,0]; d1b=ev(1,B,alv,bh)[:,0]; d2b=ev(2,B,alv,bh)[:,0]; d3b=ev(3,B,alv,bh)[:,0]
        R=[f0,d20]; r=[-c0,0.0]
        if top=="free":
            R+= [d2b-nu*alv**2*fb, d3b-(2-nu)*alv**2*d1b]; r+=[nu*alv**2*(c0+c1*bh), (2-nu)*alv**2*c1]
        else:
            R+= [fb,d2b]; r+=[-(c0+c1*bh),0.0]
        co=np.linalg.solve(np.array(R),np.array(r))
        f=np.tensordot(co,ev(0,Y,alv,bh),1)+c0+c1*Y; fyy=np.tensordot(co,ev(2,Y,alv,bh),1)
        s=np.sin(alv*X)
        W+=f*s; wxx=-alv**2*f*s; wyy=fyy*s
        Mx+=-D*(wxx+nu*wyy); My+=-D*(wyy+nu*wxx)
    return W.max(), np.abs(6*Mx/t**2).max(), np.abs(6*My/t**2).max()
if __name__=="__main__":
  for top in ["free","ss"]:
    for name,a in [("long",0.376),("short",0.156)]:
      for h in [0.273,0.20,0.15,0.10,0.05]:
        w,sx,sy=plate(a,h,0.002,top=top)
        print(top,name,h,"w=%.1f mm  sx=%.1f  sy=%.1f MPa"%(w*1e3,sx/1e6,sy/1e6))
