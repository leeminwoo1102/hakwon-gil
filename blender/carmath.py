def pchip(X, Y, x):
    n = len(X)
    if x <= X[0]: return Y[0]
    if x >= X[-1]: return Y[-1]
    h = [X[i+1]-X[i] for i in range(n-1)]; dl = [(Y[i+1]-Y[i])/h[i] for i in range(n-1)]; m = [0.]*n
    m[0], m[-1] = dl[0], dl[-1]
    for i in range(1, n-1):
        if dl[i-1]*dl[i] <= 0: m[i] = 0.
        else:
            w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]; m[i] = (w1+w2)/(w1/dl[i-1]+w2/dl[i])
    i = next(k for k in range(n-1) if x <= X[k+1]); t = (x-X[i])/h[i]
    return Y[i]*(1+2*t)*(1-t)**2 + h[i]*m[i]*t*(1-t)**2 + Y[i+1]*t*t*(3-2*t) + h[i]*m[i+1]*t*t*(t-1)
