import numpy as np
S,N=12000.0,48; h=S/2.0
xs=np.linspace(-h,h,N+1); ys=np.linspace(-h,h,N+1)
X,Y=np.meshgrid(xs,ys)
Z=(1.6*np.sin(X*0.0042)*np.cos(Y*0.0037)+0.9*np.sin(X*0.011+1.3)*np.cos(Y*0.0095)-2.2*np.exp(-(X**2+Y**2)/9.0e7))
# face 2022 is tri 1011 of quad 1011 -> a,b,c
q=2022//2
i,j=q//N, q%N
print("quad",q,"i,j",i,j)
print("a",(X[i,j],Y[i,j],Z[i,j]))
print("b",(X[i+1,j],Y[i,j],Z[i+1,j]))
print("c",(X[i+1,j+1],Y[i+1,j],Z[i+1,j+1]))
print("d",(X[i,j+1],Y[i,j+1],Z[i,j+1]))
print("a==b?",(X[i,j],Y[i,j])==(X[i+1,j],Y[i,j]))
print("xs step",xs[1]-xs[0],"ys step",ys[1]-ys[0])
