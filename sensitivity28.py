"""Delete one low-flow row at a time. Keep both high-flow rows fixed."""
import experiment as ex
rows=ex.measurements()
for omit in [None,0,1,2,3]:
    train=[r for i,r in enumerate(rows[:4]) if i!=omit]
    errors=[]
    for power in (False,True):
        a,b=ex.fit(train,power)
        errors.append(ex.metrics(rows,[a*r['Re']**b if power else a+b*r['Re'] for r in rows])['mape'])
    model=ex.report(ex.reference(train))['models']['Candidate']
    passed=ex.score(model['errors'],errors,len(model['tokens']))['qualified']
    print('All' if omit is None else omit+1, *[round(100*x,4) for x in errors+[model['mape']]],passed)
