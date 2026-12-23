"""Portable, printable HTML generated from a verified report."""
from html import escape
from fieldlab import verify, SOURCES

def equation(tokens,variable):
    stack=[]
    for t in tokens:
        if t in ('+','-','*','/'):
            if len(stack)<2:return 'Invalid'
            y,x=stack.pop(),stack.pop()
            stack.append(f'({x} {t} {y})')
        else:stack.append(variable if t=='a' else t)
    return stack[0] if len(stack)==1 else 'Unavailable'

def pct(x):
    return '—' if x is None else f'{100*x:.3f}%'

def html(r):
    verify(r)
    n=r['network']
    scope=f"Embedded testnet roster at block {n['block']} · verify separately against the chain" if n else 'Local sessions'
    parts=['''<!doctype html><html lang=en><meta charset=utf-8><title>AXIOM · Experimental report</title>
<style>body{font:15px/1.55 system-ui;color:#112a34;margin:4% auto;width:92%;max-width:1040px}h2,a{color:#006e59}code{overflow-wrap:anywhere}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ccd;padding:6px;text-align:left}section{break-inside:avoid} @media print{body{font-size:10px}}</style>
<h1>AXIOM 1.1 · Experimental report</h1>''',f'<p>{scope} · {sum(bool(v) for v in r["receipts"].values())} signed replies of {len(r["keys"])}</p>',
        '<code>Round '+r['commit']+'</code>',
        '<p>Public measurements test the scoring pipeline. They cannot establish independent discovery. No weights are submitted. A validator can omit a reply. The JSON contains the signed evidence.</p>',
        '<p>Pipe · K = 2g(Hin − Hout)/V² versus Re. Train four flows, test the highest two. Yacht · residuary resistance per displacement weight versus Froude number, separately for each hull. Train ten speeds, test the four highest. Both quantities are dimensionless.</p>',
        '<p>Beat both ordinary linear and log-log power fits by mean absolute percentage error (MAPE). Require positive predictions throughout and each test error ≤ 5%. Credit = 100 × (1 − fractional MAPE) with a 0.5% discount per token above ten. Invalid models receive zero. Diagnostic MAPE may still be available.</p>',
        '<h2>22 hulls · 88 held-out measurements</h2><table><tr><th>Model<th>Mean MAPE<th>Invalid<th>Qualified']
    for k,m in r['results']['yachts'].items():
        counts='<td>—<td>—' if k in ('Linear','Power law') else f"<td>{m['invalid']}<td>{m['qualified']}"
        parts.append(f"<tr><td>{escape(k)}<td>{pct(m['mape'])}"+counts)
    parts.append('</table><h2>Sources · CC BY 4.0</h2>')
    for source,authors in zip(SOURCES,['Santos-Ruiz et al. (2020), Table 1, transcribed and converted to Re and K','Gerritsma, Onnink & Versluis (1981), UCI, grouped by geometry']):
        link=source['doi']
        parts.append(f'<p>{authors} · <a href="{link}">{link}</a><br><code>SHA-256 {source["sha256"]}</code></p>')
    parts.append('<a href="https://creativecommons.org/licenses/by/4.0/">Licence terms</a>')
    for t in r['results']['cases']:
        var='Re' if t['id']=='pipeline' else 'Fn'
        parts.append(f"<section><h2>{t['id']} · {', '.join(t['winners']) or 'No qualifying model'}</h2>")
        if t['geometry']:parts.append(f"<p>Geometry in UCI column order {t['geometry']}</p>")
        parts.append(f"<p>Test pairs ({var}, target) {t['rows'][t['train']:]}</p><table><tr><th>Model<th>Equation<th>MAPE<th>Credit<th>Outcome")
        for k,m in t['models'].items():
            if 'tokens' in m:
                eq=equation(m['tokens'],var)
                reason=m.get('reason','Qualified' if m['qualified'] else 'Below threshold')
                credit=f"{m['credit']:.2f}"
            else:
                a,b=m['coefficients']
                eq=f'{a:.8g} + ({b:.8g}) × {var}' if k=='Linear' else f'{a:.8g} × {var}^{b:.8g}'
                reason,credit='Baseline','—'
            parts.append(f"<tr><td>{escape(k)}<td>{escape(eq)}<td>{pct(m.get('mape'))}<td>{credit}<td>{reason}")
        parts.append('</table></section>')
    return ''.join(parts)+'</html>'
