from fractions import Fraction as F
def calculate(tokens,d):
    if type(tokens)!=list or not 1<=len(tokens)<=25: raise ValueError('length')
    s=[]
    for x in tokens:
        if type(x)!=str or len(x)>10: raise ValueError('token')
        if x in d: s.append(F(d[x]))
        elif x.isascii() and x.isdigit(): s.append(F(int(x)))
        elif x in ('+','-','*','/') and len(s)>=2:
            v,u=s.pop(),s.pop()
            s.append(u+v if x=='+' else u-v if x=='-' else u*v if x=='*' else u/v)
        else: raise ValueError('invalid expression')
    if len(s)!=1: raise ValueError('stack')
    return s[0]
