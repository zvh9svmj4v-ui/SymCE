#!/usr/bin/env python3
"""SOLVE(A and B,X), SOLVE(A or B,X): the answer must hold at a point exactly when the entry does.

  python3 tools/compound_check.py [N] [SEED]     needs symce/bin/host/engine_cli; exit 1 on a wrong answer
"""
import math, os, random, re, subprocess, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N, seed = (int(sys.argv[1]) if len(sys.argv) > 1 else 2000), (int(sys.argv[2]) if len(sys.argv) > 2 else 1)
os.chdir(root); sys.path.insert(0, 'tools'); sys.argv = ['x']
import engine_check as ec, steps_check as sc
random.seed(seed); R = random.randint; ch = random.choice
OPS = {'<': lambda a, b: a < b - 1e-9, '>': lambda a, b: a > b + 1e-9, '≤': lambda a, b: a <= b + 1e-9,
       '≥': lambda a, b: a >= b - 1e-9, '=': lambda a, b: abs(a - b) < 1e-9, '≠': lambda a, b: abs(a - b) >= 1e-9}
def num(k): return str(k).replace('-', '~')
def side():
    a, b, c = ch([-3, -2, -1, 1, 2, 3]), R(-6, 6), R(-6, 6)
    return ch([(num(a) + 'X' + '%+d' % b, lambda x: a * x + b), ('X²%+d' % c, lambda x: x * x + c),
               ('X', lambda x: x), ('abs(X%+d)' % b, lambda x: abs(x + b)), ('(X%+d)(X%+d)' % (b, c), lambda x: (x + b) * (x + c)),
               ('(X%+d)/(X%+d)' % (b, c), lambda x: (x + b) / (x + c) if abs(x + c) > 1e-9 else None), ('e^(X)', lambda x: math.exp(x))])
def part():
    (t, f), k, o = side(), R(-5, 6), ch('<>≤≥=≠' if R(0, 2) else '<>')
    return f'{t}{o}{num(k)}', lambda x: f(x) is not None and OPS[o](f(x), k)
def ev(t, x):
    t = re.sub(r'(\d|\)|X)(?=[X√πe(l])', r'\1*', t.replace('⁻', '-').replace('~', '-'))
    t = t.replace('√', 'math.sqrt').replace('ln', 'math.log').replace('²', '**2').replace('^', '**')
    return eval(t, {'math': math, 'X': x, 'e': math.e, 'abs': abs})
def holds(a, x):
    for p in a.split(' or '):
        q = re.split('([<>≤≥=≠])', p)
        if all(OPS[q[i]](ev(q[i - 1], x), ev(q[i + 1], x)) for i in range(1, len(q), 2)): return True
    return False
bad = said = 0
for _ in range(N):
    ps, j = [part() for _ in range(ch([2, 2, 2, 3]))], ch([' and ', ' or '])
    q = f'SOLVE({j.join(p[0] for p in ps)},X)'
    r = subprocess.run([ec.ENGINE], input='C' + sc.enc(q).hex() + '\n', capture_output=True, text=True, timeout=30).stdout.strip()
    want = lambda x: (all if j == ' and ' else any)(p[1](x) for p in ps)
    if r[:1] == 'E':
        m = bytes.fromhex(r[1:]).split(b'\0')[0].decode('latin-1')
        if m not in ('NO SOLUTION', 'ALWAYS TRUE'): continue
        a, h = m, lambda x: m == 'ALWAYS TRUE'
    elif r[:1] == 'P': print('PASS', q); bad += 1; continue
    else: a = sc.dec(bytes.fromhex(r.split(':')[0])); h = lambda x: holds(a, x)
    said += 1
    ends = [ev(t, 0) for t in re.split('[<>≤≥=≠]| or ', a) if t != 'X'] if a[0] != 'N' and a[0] != 'A' else []
    for x in [k / 4 + .01 for k in range(-60, 61)] + [float(k) for k in range(-13, 14)] + ends:
        if h(x) != want(x): print('WRONG', q, '=>', a, 'at', x); bad += 1; break
print(f'{N} entries, {said} answered, {bad} WRONG')
sys.exit(bad > 0)
