"""Whole-round equivalence for qualified pressure models. Offline, deterministic."""
from fractions import Fraction
from functools import lru_cache

def polynomial(tokens):
    """Exact coefficients for already validated postfix input with scalar divisors."""
    stack=[]
    for token in tokens:
        if token=='a':
            stack.append([Fraction(0),Fraction(1)])
        elif token.isdigit():
            stack.append([Fraction(token)])
        else:
            b,a=stack.pop(),stack.pop()
            if token=='/':
                if len(b)!=1:
                    return None
                c=[v/b[0] for v in a]
            elif token=='*':
                c=[Fraction(0)]*(len(a)+len(b)-1)
                for i,x in enumerate(a):
                    for j,y in enumerate(b):
                        c[i+j]+=x*y
            else:
                c=a+[Fraction(0)]*max(0,len(b)-len(a))
                for j,y in enumerate(b):
                    c[j]+=y if token=='+' else -y
            while len(c)>1 and not c[-1]:
                c.pop()
            stack.append(c)
    return stack[0]

def signature(answers):
    """Normalize polynomials and retain structural matching for rational expressions."""
    shape, values = [], []
    for tokens in answers:
        coeff=polynomial(tokens)
        if coeff is not None:
            shape.append(('poly',len(coeff)))
            values.extend(coeff)
            continue
        line = []
        i = 0
        while i < len(tokens):
            x = tokens[i]
            if x.isdigit():
                value = Fraction(x)
                if i+2 < len(tokens) and tokens[i+1].isdigit() and tokens[i+2]=='/':
                    value /= int(tokens[i+1])
                    i += 2
                values.append(value)
                line.append('#')
            else:
                line.append(x)
            i += 1
        shape.append(tuple(line))
    return tuple(shape), tuple(values)

def precision(values):
    for d in range(10):
        if all(10**d % x.denominator == 0 for x in values):
            return d
    return 10

def representatives(cases, receipts, rounded_matches=None):
    # Only complete, finite prediction vectors can establish a round-wide match.
    sig, vectors, digits = {}, {}, {}
    for k, reply in receipts.items():
        if not reply or not all('predictions' in c['miners'][k] for c in cases):
            continue
        sig[k] = signature(reply['answers'])
        digits[k] = precision(sig[k][1])
        vectors[k] = tuple(x for c in cases for x in c['miners'][k]['predictions'])
    @lru_cache(None)
    def rounded(k,d):
        return tuple(round(x,d) for x in sig[k][1])
    roots, mapping = [], {}
    for k in sorted(vectors,key=lambda n:(-digits[n],vectors[n],n)):
        # Keep all possible finer matches. Never infer authorship from order.
        if rounded_matches is not None:
            rounded_matches[k] = [root for root in roots if digits[k] < digits[root]
                                  and sig[k][0]==sig[root][0]
                                  and rounded(root,digits[k])==sig[k][1]]
        for root in roots:
            if all(abs(a-b)<=.00002*max(a,b)
                   for a,b in zip(vectors[k],vectors[root],strict=True)):
                mapping[k]=root
                break
        else:
            roots.append(k)
            mapping[k]=k
    return mapping

def apply(cases,receipts,owners,allocate):
    matches={}
    roots=representatives(cases,receipts,matches)
    for case in cases:
        rows=case['miners']
        order=sorted(rows,key=lambda n:(-rows[n]['credit'],n))
        for row in rows.values():
            row.update(group=None,share=0.)
            row.pop('allocation',None)
        # Remove redundant rounding before the owner limit so an owner can
        # still qualify with a different, non-redundant submission.
        # Close numerical matches share a budget even if precision differs.
        selected=set()
        clusters={}
        for k in order:
            row=rows[k]
            if row['credit']<=0:
                continue
            if any(roots[parent]!=roots[k] and rows[parent]['credit']>0
                   and rows[parent]['credit']+.005>=row['credit']
                   for parent in matches.get(k,())):
                row['allocation']='redundant rounding'
                continue
            if owners[k] in selected:
                row['allocation']='same coldkey, lower priority'
                continue
            selected.add(owners[k])
            clusters.setdefault(roots.get(k,k),[]).append(k)
        # Each cluster competes once with its best qualified prediction.
        best={keys[0]:dict(rows[keys[0]]) for keys in clusters.values()}
        case['groups']=allocate(best,{k:owners[k] for k in best},families=True)
        for keys in clusters.values():
            rep=best[keys[0]]
            total=sum(rows[k]['credit']**2 for k in keys)
            for k in keys:
                rows[k].update(group=rep['group'],family=rep['family'],
                               representative=keys[0],
                               share=rep['share']*rows[k]['credit']**2/total)
