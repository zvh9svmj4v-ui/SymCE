#!/usr/bin/env python3
"""python3 tools/extras_check.py [n] [seed]: random entries of the 2.0 extras, each answer checked by number.
Run from the clone root with symce/bin/host/engine_cli built."""
import re, random, subprocess, sys, math, cmath
N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
sys.argv = ['x']; sys.path.insert(0, 'tools')
import engine_check as ec, steps_check as sc

def run(q, mode='C'):
    h = ec.ti(re.sub(r'(^|[(,=])-', r'\1~', q)).hex()
    r = subprocess.run([ec.ENGINE], input=mode + h + '\n', capture_output=True, text=True, timeout=20).stdout.strip()
    assert r, (q, "engine died")
    if r[:1] == 'P': return 'PASS'
    if r[:1] == 'E': return 'ERR ' + bytes.fromhex(r[1:]).split(b'\0')[0].decode('latin-1')
    return sc.dec(bytes.fromhex(r.split(':')[0]))

TOK = re.compile(r'(\d*\.\d+|\d+)|(sin|cos|tan|ln|abs|√|e\^)\(|(π|e|i|[A-Z])|(.)')
F = dict(sin=cmath.sin, cos=cmath.cos, tan=cmath.tan, ln=cmath.log, abs=abs, **{'√': cmath.sqrt, 'e^': cmath.exp})

def ev(t, env={}):
    T = [('n', float(m[1])) if m[1] else ('f', m[2]) if m[2] else ('v', m[3]) if m[3] else ('o', m[4])
         for m in TOK.finditer(t.replace('~', '-').replace('*', ''))]
    p = [0]
    pk = lambda: T[p[0]] if p[0] < len(T) else ('$', '$')
    def nx():
        p[0] += 1
        return T[p[0] - 1]
    def add():
        neg = pk() == ('o', '-') and bool(nx())
        v = -mul() if neg else mul()
        while pk() in (('o', '+'), ('o', '-')):
            v = v + mul() if nx()[1] == '+' else v - mul()
        return v
    def mul():
        v = pw()
        while True:
            k = pk()
            if k == ('o', '/'): nx(); v = v / pw()
            elif k[0] in 'nfv' or k == ('o', '('): v = v * pw()
            else: return v
    def pw():
        v = at()
        while pk()[1] in ('²', '³', '^'):
            o = nx()[1]
            v = v ** (2 if o == '²' else 3 if o == '³' else at())
        return v
    def at():
        k = nx()
        if k == ('o', '-'): return -at()
        if k[0] == 'n': return k[1]
        if k[0] == 'v': return {'π': math.pi, 'e': math.e, 'i': 1j}[k[1]] if k[1] in ('π', 'e', 'i') else env[k[1]]
        v = add()
        assert nx()[1] == ')', t
        return F[k[1]](v) if k[0] == 'f' else v
    v = add()
    assert p[0] == len(T), t
    return v

tally = {}
def note(item, ok, q, a):
    t = tally.setdefault(item, [0, 0, 0])
    t[0 if ok else 2 if ok is False else 1] += 1
    if ok is False: print('WRONG', q, '=>', a)

def refused(a): return a == 'PASS' or a.startswith('ERR')

def two_bases():
    B = ['2', '3', '5', 'e']
    b1, b2 = random.sample(B, 2)
    pw = lambda b, m: ('e^(%sX)' if b == 'e' else b + '^(%sX)') % ('' if m == 1 else m)
    a, b = pw(b1, random.choice([1, 1, 2])), pw(b2, random.choice([1, 1, 2]))
    c, d = random.randint(1, 9), random.choice([-5, 1, 2, 3, 6, 10])
    l, r = random.choice([(a, '%d%s' % (d, b) if d > 0 else '~%d%s' % (-d, b)), ('%s/%s' % (a, b), str(d)),
                          ('%d%s/%s' % (c, a, b), str(d)), ('%s/(%d%s)' % (a, c, b), str(d))])
    q = 'SOLVE(%s=%s,X)' % (l, r.replace('-', '~'))
    ans = run(q)
    if refused(ans):
        return note('two bases', None if d > 0 or 'SYMCE' in ans else True, q, ans)
    ok = ans.startswith('X=')
    if ok:
        x = ev(ans[2:])
        u, v = ev(l, {'X': x}), ev(r, {'X': x})
        ok = abs(u - v) <= 1e-7 * max(1, abs(u))
    note('two bases', ok, q, ans)

def biquad():
    cx = random.random() < .2
    if cx: a, b, c = random.choice([1, 4, 9]), 0, random.choice([1, 9, 25, 49])
    else: a, b, c = random.randint(1, 4), random.randint(-12, 12), random.choice([-1, 1]) * random.randint(1, 12)
    q = '%sOLVE(%dX^4%+dX^2%+d=0,X)' % ('CS' if cx else 'S', a, b, c)
    q = q.replace('+0X^2', '').replace('+-', '-')
    ans = run(q)
    u = [(-b + s * cmath.sqrt(b * b - 4 * a * c)) / (2 * a) for s in (1, -1)]
    want = [s * cmath.sqrt(v) for v in u for s in (1, -1)]
    if not cx: want = [z for z in want if abs(z.imag) < 1e-9]
    if refused(ans):
        return note('biquadratic', False if 'NO SOL' in ans and want else None, q, ans)
    got = [ev(t[2:]) for t in ans.split(' or ')]
    near = lambda x, y: abs(x - y) < 1e-7 * max(1, abs(x))
    note('biquadratic', all(any(near(g, w) for w in want) for g in got) and all(any(near(g, w) for g in got) for w in want), q, ans)

def complexexp():
    num = lambda: random.randint(-5, 5)
    z = lambda: '(%d+%dⅈ)' % (num(), num())
    w = lambda: random.choice([z(), '(X+%d+%dⅈ)' % (num(), num()), '(%dX+%dⅈ)' % (num(), num()), '(√(2)+%dⅈ)' % num()])
    e = random.choice(['%s%s' % (w(), w()), '%s/%s' % (w(), w()), '%s²' % w(), '%s^%d' % (w(), random.randint(3, 4)),
                       '%s/%s+%s' % (w(), w(), w())]).replace('+-', '-')
    q = 'EXPAND(%s)' % e
    ans = run(q)
    if refused(ans): return note('expand i', None, q, ans)
    ok = True
    for x in (0.37, -2.3):
        a, b = ev(ans, {'X': x}), ev(e.replace('ⅈ', 'i'), {'X': x})
        ok = ok and abs(a - b) <= 1e-7 * max(1, abs(b))
    note('expand i', ok, q, ans)

def trigext():
    a, b, c, d = random.choice([1, 2, 3, -1]), random.randint(-4, 4), random.choice([-3, -1, 1, 2, 5]), random.randint(-3, 3)
    fn, cmd = random.choice(['sin', 'cos']), random.choice(['FMIN', 'FMAX'])
    u = '%dX%+d' % (a, b) if b else '%dX' % a
    e = '%d%s(%s)%+d' % (c, fn, u, d)
    q = '%s(%s,X' % (cmd, e)
    lo = hi = None
    if random.random() < .7:
        lo = random.randint(-6, 5); hi = lo + random.choice([1, 2, 3, 5, 8])
        q += ',%d,%d' % (lo, hi)
    q += ')'
    ans = run(q)
    if refused(ans): return note('fmin fmax', None, q, ans)
    f = lambda x: c * getattr(math, fn)(a * x + b) + d
    sg = 1 if cmd == 'FMAX' else -1
    xs = []
    for t in ans.split(' or '):
        t = t[2:]
        xs += [ev(t, {'N': n}).real for n in (-2, 0, 3)] if 'N' in t else [ev(t).real]
    if lo is None:
        best = abs(c) * sg + d
        ok = all(abs(f(x) - best) < 1e-7 for x in xs)
    else:
        n = 4000
        grid = [lo + (hi - lo) * i / n for i in range(n + 1)]
        best = max(sg * f(x) for x in grid)
        ok = all(lo - 1e-9 <= x <= hi + 1e-9 and sg * f(x) >= best - 1e-9 for x in xs)
        ok = ok and all(any(abs(x - g) < 0.01 for x in xs) for g in grid if sg * f(g) > abs(c) * 1 + sg * d - 1e-9)
    note('fmin fmax', ok, q, ans)

def fifteen():
    n, fn = random.randrange(-48, 49), random.choice(['sin', 'cos', 'tan'])
    q = 'LIMIT(X%s(%dπ/12),X,1)' % (fn, n)
    ans = run(q.replace('(-', '(~'))
    if refused(ans): return note('15 degrees', None, q, ans)
    x = n * math.pi / 12
    note('15 degrees', abs(ev(ans) - getattr(math, fn)(x)) < 1e-9, q, ans)

def longtext():
    big = lambda: '%d/%d' % (random.randint(1, 999999), random.randint(1, 999999))
    part = lambda: random.choice([big(), '√(%d)/%d' % (random.choice([2, 3, 7]), random.randint(1, 9999999)), '√(%d)π/%d' % (random.choice([2, 5]), random.randint(1, 9999999))])
    u = '%sX+%s+%s' % (random.choice(['', '3', big()]), part(), part())
    q = '%s(sin(%s),X' % (random.choice(['FMIN', 'FMAX']), u)
    if random.random() < .7: q += ',%s+%s,%d+%s' % (part(), part(), random.randint(20, 99), part())
    a = run(q + ')')
    note('long text', None if refused(a) else True, q, a)      # the point is no overrun (build with asan)

for f in (longtext, two_bases, biquad, complexexp, trigext, fifteen):
    for _ in range(N): f()
for k, (ok, ref, bad) in tally.items():
    print('%s: %d checked, %d refused, %d WRONG' % (k, ok, ref, bad))
sys.exit(any(t[2] for t in tally.values()))
