# Mass, length, time, temperature. Scale factors are checked numerically.
Z=(0,0,0,0)
M=(1,0,0,0)
T=(0,0,1,0)
Q=(1,0,-1,0)
P=(1,-1,-2,0)
V=(0,3,0,0)
W=(1,2,-3,0)
SPECS=[
(Q,Z,Z,Q),(Q,Z,Q,Z),(Q,(0,2,-2,-1),(0,0,0,1),W),
((0,3,-1,0),(1,-3,0,0),T,M),(Q,Z,Q,Q),(M,M,Z,M),
(P,(1,1,-2,0),(0,2,0,0),P),(M,Q,T,M),(Q,Q,T,M),
(V,(0,3,-1,0),(0,3,-1,0),T),(M,M,M,Z)]
def dimension(tokens,spec):
    spec=tuple(tuple(d) for d in spec)
    if type(tokens)!=list or not tokens: return 'No expression'
    if len(tokens)>25: return 'Too long'
    inputs=dict(zip('abc',spec))
    stack=[]
    for t in tokens:
        if type(t)!=str or len(t)>10: return 'Invalid token'
        if t in inputs: stack.append(inputs[t])
        elif t.isascii() and t.isdigit(): stack.append(Z)
        elif t in ('+','-','*','/') and len(stack)>=2:
            v,u=stack.pop(),stack.pop()
            if t in ('+','-'):
                if u!=v: return 'Incompatible sum or difference'
                stack.append(u)
            else: stack.append(tuple(x+y if t=='*' else x-y for x,y in zip(u,v)))
        else: return 'Invalid expression'
    return 'Pass' if stack==[spec[-1]] else 'Output dimension mismatch'
