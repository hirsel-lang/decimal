#!/usr/bin/env python3
"""Harvest the IBM General Decimal Arithmetic cases into checked-in Hirsel fixtures."""
import json, re, sys
from decimal import Decimal, localcontext, ROUND_CEILING, ROUND_DOWN, ROUND_FLOOR, ROUND_HALF_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_UP
from pathlib import Path

MAX_SCALE=38
POSMAX=2**127-1
NEGMAX=2**127
OPS={"add","subtract","multiply","divide","quantize","compare"}
FILES=["add","subtract","multiply","divide","quantize","compare"]
ROOT=Path(__file__).resolve().parents[1]

def parts(text):
    s=text.strip().strip("'")
    if not re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?',s):
        return None
    neg=s.startswith('-')
    if s[0] in '+-': s=s[1:]
    mant,sep,ex=s.partition('e')
    if not sep: mant,sep,ex=s.partition('E')
    exp=int(ex) if sep else 0
    if '.' in mant:
        whole,frac=mant.split('.',1)
    else:
        whole,frac=mant,''
    digits=(whole+frac).lstrip('0') or '0'
    coeff=int(digits)
    scale=len(frac)-exp
    quantum_scale=len(frac)-exp
    if scale<0:
        if digits!='0':
            if -scale>39:
                coeff=POSMAX+2
            else:
                coeff*=10**(-scale)
        scale=0
    return neg and coeff!=0,coeff,scale,quantum_scale

def in_range(v):
    if v is None: return False
    neg,coeff,scale,_=v
    return scale<=MAX_SCALE and coeff <= (NEGMAX if neg else POSMAX)

def fits(neg,coeff,scale):
    return scale<=MAX_SCALE and coeff <= (NEGMAX if neg and coeff else POSMAX)

def value_key(v):
    neg,coeff,scale,_=v
    # Exact numeric key at a common scale. Inputs here have small scales.
    return -coeff if neg else coeff,scale

def same_numeric(a,b):
    sa=a[2]; sb=b[2]
    if sa>1000 or sb>1000: return False
    m=max(sa,sb)
    ca=a[1]*(10**(m-sa)); cb=b[1]*(10**(m-sb))
    if a[0]: ca=-ca
    if b[0]: cb=-cb
    return ca==cb

def canon(neg,coeff,scale):
    if coeff==0: neg=False
    digits=str(coeff)
    if scale==0: out=digits
    elif len(digits)<=scale: out='0.'+'0'*(scale-len(digits))+digits
    else: out=digits[:-scale]+'.'+digits[-scale:]
    return ('-' if neg else '')+out

def exact_add(a,b,sub=False):
    sa=max(a[2],b[2]); ca=a[1]*10**(sa-a[2]); cb=b[1]*10**(sa-b[2])
    if a[0]: ca=-ca
    if b[0]: cb=-cb
    if sub: cb=-cb
    c=ca+cb
    return c<0,abs(c),sa

def exact_mul(a,b):
    return a[0]!=b[0],a[1]*b[1],a[2]+b[2]

def terminating_division(a,b):
    # Least target scale <= MAX_SCALE whose coefficient is integral.
    for st in range(MAX_SCALE+1):
        e=st+b[2]-a[2]
        num=a[1]; den=b[1]
        if e>=0: num*=10**e
        else: den*=10**(-e)
        if den and num%den==0:
            return st,num//den
    return None

def round_quot(q,r,negative,mode):
    if not r: return q
    twice=2*r
    inc=False
    if mode=='half_even': inc=twice>1 or (twice==1 and q%2==1)  # caller scales r/den first
    raise AssertionError('use round_scaled')

def round_scaled(num,den,negative,mode):
    q,r=divmod(num,den)
    if r:
        twice=2*r
        if mode=='up': inc=True
        elif mode=='down': inc=False
        elif mode=='ceiling': inc=not negative
        elif mode=='floor': inc=negative
        elif mode=='half_up': inc=twice>=den
        elif mode=='half_down': inc=twice>den
        elif mode=='half_even': inc=twice>den or (twice==den and q%2==1)
        else: raise ValueError(mode)
        if inc: q+=1
    return q

def exact_rescale(a,target,mode):
    neg,coeff,scale,_=a
    if target>=scale:
        out=coeff*10**(target-scale)
    else:
        out=round_scaled(coeff,10**(scale-target),neg,mode)
    return neg and out!=0,out,target

PY_ROUNDING={
    'half_even': ROUND_HALF_EVEN,
    'half_up': ROUND_HALF_UP,
    'half_down': ROUND_HALF_DOWN,
    'up': ROUND_UP,
    'down': ROUND_DOWN,
    'ceiling': ROUND_CEILING,
    'floor': ROUND_FLOOR,
}

def py_value(v):
    neg,coeff,scale,_=v
    # Tuple construction is exact; arithmetic constructors such as scaleb would
    # otherwise round through the ambient decimal context.
    return Decimal((1 if neg else 0,tuple(int(c) for c in str(coeff)),-scale))

def python_oracle(op,x,y,target,rounding):
    # One hundred digits exceed every exact value admitted by the signed
    # 128-bit/scale-38 contract, including exact multiplication intermediates.
    with localcontext() as ctx:
        ctx.prec=100
        ctx.Emax=999999
        ctx.Emin=-999999
        xd=py_value(x); yd=py_value(y)
        if op=='add': return xd+yd
        if op=='subtract': return xd-yd
        if op=='multiply': return xd*yd
        if op=='divide': return xd/yd
        if op=='quantize': return xd.quantize(Decimal(1).scaleb(-target), rounding=PY_ROUNDING[rounding])
        if op=='compare': return (xd>yd)-(xd<yd)
    raise AssertionError(op)

def oracle_matches_python(op,x,y,oracle,target,rounding):
    try:
        got=python_oracle(op,x,y,target,rounding)
    except Exception:
        return False
    if op=='compare':
        return got==oracle
    return py_value((oracle[0],oracle[1],oracle[2],0))==got

def parse_rows(path):
    rounding='half_even'; rows=[]
    for line in path.read_text(errors='replace').splitlines():
        stripped=line.strip()
        if stripped.startswith('rounding:'):
            rounding=stripped.split(':',1)[1].strip().lower().replace('_','')
            rounding={'halfeven':'half_even','halfup':'half_up','halfdown':'half_down','up':'up','down':'down','ceiling':'ceiling','floor':'floor'}.get(rounding,rounding)
            continue
        row=line.split()
        if len(row)>=6 and row[1] in OPS and '->' in row:
            arrow=row.index('->')
            rows.append((row[0],row[1],row[2:arrow],row[arrow+1],row[arrow+2:],rounding))
    return rows

def quote(s):
    return '"'+s.replace('\\','\\\\').replace('"','\\"')+'"'

def main():
    if len(sys.argv)!=2: raise SystemExit('usage: harvest_dectest.py /tmp/ref-dectest')
    src=Path(sys.argv[1])
    records=[]; included={op:[] for op in OPS}; skipped={}
    def skip(op,ident,reason): skipped.setdefault(reason,[]).append(f'{op}:{ident}')
    for file in FILES:
        for ident,op,args,expected_text,conditions,rounding in parse_rows(src/(file+'.decTest')):
            if len(args)!=2: skip(op,ident,'arity'); continue
            x,y=map(parts,args); z=parts(expected_text)
            if x is None or y is None or z is None: skip(op,ident,'non-finite or grammar'); continue
            if not in_range(x) or not in_range(y): skip(op,ident,'operand outside coefficient or scale range'); continue
            if not in_range(z): skip(op,ident,'expected outside coefficient or scale range'); continue
            mode='half_even'; target=None; exact=None
            if op in ('add','subtract'):
                exact=exact_add(x,y,op=='subtract')
            elif op=='multiply':
                exact=exact_mul(x,y)
            elif op=='divide':
                if y[1]==0: skip(op,ident,'division by zero'); continue
                found=terminating_division(x,y)
                if found is None: skip(op,ident,'quotient does not terminate within scale 38'); continue
                target,q=found; exact=(x[0]!=y[0] and q!=0,q,target)
            elif op=='quantize':
                target=y[3]
                if target<0 or target>MAX_SCALE: skip(op,ident,'quantize target scale outside range'); continue
                exact=exact_rescale(x,target,rounding)
            elif op=='compare':
                exact=None
            if exact is not None:
                neg,coeff,scale=exact
                if not fits(neg,coeff,scale): skip(op,ident,'exact result outside coefficient or scale range'); continue
                oracle=(neg,coeff,scale,0)
                # Keep rows whose IBM expected value equals the exact fixed-point result.
                if not same_numeric(oracle,z): skip(op,ident,'context-rounded or representation-only IBM result'); continue
                if not oracle_matches_python(op,x,y,oracle,target,rounding): skip(op,ident,'Python decimal oracle disagrees'); continue
                canon_expected=canon(neg,coeff,scale)
            else:
                sa=max(x[2],y[2]); ca=x[1]*10**(sa-x[2]); cb=y[1]*10**(sa-y[2])
                if x[0]: ca=-ca
                if y[0]: cb=-cb
                cmp=(ca>cb)-(ca<cb)
                expected_cmp={'-1':-1,'0':0,'1':1}.get(expected_text.strip("'"))
                if expected_cmp is None or expected_cmp!=cmp: skip(op,ident,'IBM comparison differs'); continue
                if not oracle_matches_python(op,x,y,cmp,target,rounding): skip(op,ident,'Python decimal oracle disagrees'); continue
                canon_expected=str(cmp)
            rec=dict(id=ident,op=op,x=args[0].strip("'"),y=args[1].strip("'"),expected=canon_expected,rounding=rounding,target=target)
            included[op].append(rec); records.append(dict(rec,status='run'))
    out=ROOT/'fixtures/dectest'
    out.mkdir(parents=True,exist_ok=True)
    lines=['// Generated by tools/harvest_dectest.py from IBM General Decimal Arithmetic testcases 2.62.',
           '// Do not edit by hand; see fixtures/dectest/README.md.','',
'''fn dec(take text: String) -> decimal.Decimal {
    result.unwrap(decimal.parse(take text))
}

fn expect_result(take name: String, take actual: Result[decimal.Decimal, decimal.DecimalError], expected: String) -> Result[(), String] {
    let Ok(value) = actual else {
        return Error(string.from(take name))
    }
    if decimal.print(value) == expected {
        Ok(())
    } else {
        Error(string.from(take name))
    }
}

fn expect_compare(take name: String, take x: String, take y: String, expected: i64) -> Result[(), String] {
    let got = decimal.compare(dec(take x), dec(take y))
    let numeric: i64 = match got {
        Less => -1,
        Equal => 0,
        Greater => 1,
    }
    if numeric == expected {
        Ok(())
    } else {
        Error(string.from(take name))
    }
}
''']
    for op in ['add','subtract','multiply','divide','quantize','compare']:
        rows=included[op]
        lines += ['', '@test', f'pub fn dectest_{op}() -> Result[(), String] {{']
        for r in rows:
            args=[quote(r['id']),quote(r['x']),quote(r['y'])]
            if op=='compare':
                lines.append(f'    expect_compare({args[0]}, {args[1]}, {args[2]}, {r["expected"]})?')
            elif op=='quantize':
                mode=''.join(part.capitalize() for part in r['rounding'].split('_'))
                lines.append(f'    expect_result({args[0]}, decimal.rescale(dec({args[1]}), {r["target"]}, {mode}), {quote(r["expected"])})?')
            elif op=='divide':
                lines.append(f'    expect_result({args[0]}, decimal.div(dec({args[1]}), dec({args[2]}), {r["target"]}, HalfEven), {quote(r["expected"])})?')
            else:
                fn={'add':'add','subtract':'sub','multiply':'mul'}[op]
                lines.append(f'    expect_result({args[0]}, decimal.{fn}(dec({args[1]}), dec({args[2]})), {quote(r["expected"])})?')
        lines += ['    Ok(())','}']
    (out/'cases.hirsel').write_text('\n'.join(lines)+'\n')
    total=sum(len(v) for v in included.values())+sum(len(v) for v in skipped.values())
    tally={'run':{op:len(included[op]) for op in sorted(included)},'skipped':{reason:len(ids) for reason,ids in sorted(skipped.items())},'total':total}
    (out/'cases.json').write_text(json.dumps({'tally':tally,'rows':records,'skipped':{k:v for k,v in sorted(skipped.items())}},indent=2)+'\n')
    print(json.dumps(tally,indent=2))
if __name__=='__main__': main()
