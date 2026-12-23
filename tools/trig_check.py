"""trig SOLVE( beyond one function: identities, denominators, higher powers, a sin + b cos = c,
f(aX) = f(bX), sin cos, and (f·g)/g where cancelling g must not leave roots it has no value at. Random equations; every answer is put back into the equation, and a scan
of one turn finds the roots the answer must have, no more, each once. SYMCE LIMIT is refused, not
wrong.   python3 tools/trig_check.py [equations per seed] [seeds ...]"""
import math, random, re, subprocess, sys, collections
sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
import engine_check as ec, steps_check as sc
from mpmath import mp, mpf
mp.dps = 25
TAU = 2 * math.pi

TOK = re.compile(r'(\d*\.\d+|\d+)|(sin⁻¹|cos⁻¹|tan⁻¹|asin|acos|atan|sin|cos|tan|√|ln|abs|e\^)\(|(π|N|e)|(.)')


def value(text, N, deg):
    """an answer's right side, mpmath; degrees inside sin⁻¹ and out when deg"""
    T = [('n', mpf(m[1])) if m[1] else ('f', m[2]) if m[2] else ('v', m[3]) if m[3] else ('o', m[4])
         for m in TOK.finditer(text.replace('~', '-').replace('*', ''))] + [('$', '$')]
    p = [0]

    def nx():
        p[0] += 1
        return T[p[0] - 1]

    def add():
        neg = T[p[0]] == ('o', '-')
        p[0] += neg
        v = -mul() if neg else mul()
        while T[p[0]] in (('o', '+'), ('o', '-')):
            v = v + mul() if nx()[1] == '+' else v - mul()
        return v

    def mul():
        v = at()
        while True:
            k = T[p[0]]
            if k == ('o', '/'):
                nx()
                v /= at()
            elif k[0] in 'nfv' or k == ('o', '('):
                v *= at()
            else:
                return v

    def at():
        k = nx()
        if k[0] == 'n':
            return k[1]
        if k[0] == 'v':
            return mp.pi if k[1] == 'π' else mp.e if k[1] == 'e' else mpf(N)
        v = add()
        assert nx()[1] == ')', text
        if k[0] == 'o':
            return v
        if k[1] in ('√', 'ln', 'e^', 'abs'):
            return {'√': mp.sqrt, 'ln': mp.log, 'e^': mp.exp, 'abs': mp.fabs}[k[1]](v)
        if k[1] in ('sin', 'cos', 'tan'):
            return getattr(mp, k[1])(v * mp.pi / 180 if deg else v)
        v = getattr(mp, {'sin⁻¹': 'asin', 'cos⁻¹': 'acos', 'tan⁻¹': 'atan'}.get(k[1], k[1]))(v)
        return v * 180 / mp.pi if deg else v

    v = add()
    assert p[0] == len(T) - 1, text
    return v


def py(text):
    """an equation's side as a Python expression"""
    text = text.replace('²', '**2').replace('³', '**3').replace('^', '**').replace('~', '-').replace('π', 'P')
    text = re.sub(r'√\((\d+)\)', r'R(\1)', text)
    text = re.sub(r'(\d)(?=X|R|sin|cos|tan|P|\()', r'\1*', text)
    text = re.sub(r'\)(?=sin|cos|tan|X)', ')*', text)
    return text


def func(text, deg):
    code = compile(py(text), text, 'eval')

    def f(x, m=math):
        k = m.pi / 180 if deg else 1
        x = x / k                                   # X as the calculator has it
        return eval(code, {'sin': lambda v: m.sin(v * k), 'cos': lambda v: m.cos(v * k), 'tan': lambda v: m.tan(v * k),
                           'R': m.sqrt, 'P': m.pi, 'X': x})
    return f


def roots(F, bars):
    """the roots of F on [0, 2π) off the zeros of bars: a sign change, or a small minimum of |F|"""
    n, h = 2880, TAU / 2880
    off = 0.0123 * h

    def g(x):
        try:
            return F(x)
        except ZeroDivisionError:
            return 1e30
    v = [g(off + i * h) for i in range(-1, n + 2)]
    out = []
    for i in range(1, n + 1):
        a, b = off + (i - 1) * h, off + i * h
        found = []
        if v[i] * v[i + 1] < 0:
            lo, hi, fl = a, b, v[i]
            for _ in range(60):
                md = (lo + hi) / 2
                fm = g(md)
                if fm * fl > 0:
                    lo, fl = md, fm
                else:
                    hi = md
            found.append(lo)
        if abs(v[i]) <= abs(v[i - 1]) and abs(v[i]) <= abs(v[i + 1]) and abs(v[i]) < .2:    # a touching root
            lo, hi = a - h, a + h
            for _ in range(80):
                p, q = lo + (hi - lo) / 3, hi - (hi - lo) / 3
                if abs(g(p)) < abs(g(q)):
                    hi = q
                else:
                    lo = p
            found.append(lo)
        for x in found:
            if abs(g(x)) < 1e-8 and all(abs(b_(x)) > 1e-6 for b_ in bars):
                x %= TAU
                if not any(near(x, y) for y in out):
                    out.append(x)
    return out


def near(a, b):
    d = abs(a - b) % TAU
    return min(d, TAU - d) < 1e-3               # a fourfold root is found no closer


def coef(c, what):
    """c·what as typed"""
    s = {1: '', -1: '~'}.get(c, ('~' if c < 0 else '') + str(abs(c)))
    return s + what


def total(*terms):
    out = ''
    for c, w in terms:
        if not c:
            continue
        out += ('+' if c > 0 else '-') if out else ('~' if c < 0 else '')
        out += ('' if abs(c) == 1 else str(abs(c))) + w if w else str(abs(c))
    return out or '0'


def gen(rnd, kind, deg):
    """(equation, [denominators])"""
    c = lambda k=3: rnd.choice([i for i in range(-k, k + 1) if i])
    z = lambda k=3: rnd.randint(-k, k)
    u = 'X'
    r = rnd.random()
    if kind not in 'EF':
        if r < .1:
            u = '2X'
        elif r < .16:
            u = 'X+30' if deg else 'X+π/6'
        elif r < .2:
            u = '3X'
    S, C, T = 'sin(%s)' % u, 'cos(%s)' % u, 'tan(%s)' % u
    if kind == 'A':
        f, g = rnd.sample([S, C], 2)
        w = rnd.randrange(5)
        if w == 0:
            return '%s=%s' % (total((c(), f + '²'), (c(), g)), z()), []
        if w == 1:
            return '%s=%s' % (total((c(), f + '²'), (z(), g)), total((z(), g + '²'), (z(), ''))), []
        if w == 2:
            return '%s²=%s' % (S, coef(rnd.choice([1, 3]), C + '²')), []
        if w == 3:
            return '%s=%s' % (total((rnd.choice([1, -1]), 'cos(2X)'), (c(2), rnd.choice(['sin(X)', 'cos(X)']))), z(2)), []
        return '%s=%s' % (total((2, f + '²'), (c(), g)), total((c(), ''))), []
    if kind == 'B':
        w = rnd.randrange(9)
        if w == 8:
            f = rnd.choice([S, C])
            return '%s²/%s=%s' % (f, f, rnd.choice(['1', f, '0', '1/2'])), [f]
        if w == 0:
            f = rnd.choice([S, C])
            return '%d/%s=%s' % (rnd.randint(1, 3), f, rnd.choice(['2', '~2', '1', '√(2)', '4', '0', '3', f])), [f]
        if w == 1:
            f = rnd.choice([S, C])
            return '%s=%s' % (T, coef(rnd.choice([1, -1, 2, -2]), f)), [C]
        if w == 2:
            return '%s+%d/%s=%s' % (T, rnd.randint(1, 3), T, rnd.choice(['2', '~2', '4', '0', '4√(3)/3'])), [T, C]
        if w == 3:
            return '(1-%s)/%s=%s' % (C, S, rnd.choice(['0', '1', '√(3)', '~1'])), [S]
        if w == 4:
            return '%s/%s=%s' % (S, C, rnd.choice(['1', '~√(3)', '2', S, C])), [C]
        if w == 5:
            f, g = rnd.sample([S, C], 2)
            return '%s+%d/%s=%s' % (f, rnd.randint(1, 2), g, total((c(2), g))), [g]
        if w == 6:
            return '1+%s=%d/%s' % (T, rnd.choice([1, 2]), C), [C]
        f = rnd.choice([S, C])
        return '%s*%s=%s' % (T, f, rnd.choice(['0', f, '1/2', T])), [C]
    if kind == 'C':
        f = rnd.choice([S, C])
        w = rnd.randrange(5)
        if w == 0:
            return '%s³=%s' % (f, coef(rnd.choice([1, 4]), f) if rnd.random() < .7 else '%s/4' % f), []
        if w == 1:
            return '%s^4=%s' % (f, rnd.choice(['1', '0', f + '²', '1/4', '1/16', '16'])), []
        if w == 2:
            return '%s=%s' % (total((4, f + '³'), (c(4), f + '²'), (c(4), f)), rnd.choice(['0', '1', '~1'])), []
        if w == 3:
            return '%s=0' % total((c(2), f + '^4'), (c(5), f + '²'), (z(4), '')), []
        g = S if f == C else C
        return '%s³=%s' % (f, rnd.choice([f, f + '*' + g, f + '*' + g + '²'])), []
    if kind == 'D':
        nums = ['1', '2', '√(3)', '√(2)']
        a, b = rnd.choice(nums), rnd.choice(nums)
        cc = rnd.choice(['1', '2', '√(2)', '√(3)', '1/2', '3', '√(6)/2'])
        sg = lambda t: '' if t == '1' else t
        eq = '%s%s%s%s%s=%s%s' % (rnd.choice(['', '~']), sg(a), S, rnd.choice('+-'), sg(b) + C, rnd.choice(['', '~']), cc)
        return eq, []
    if kind == 'E':
        a, b = rnd.sample(range(1, 7), 2)
        f = rnd.choice(['sin', 'cos'])
        k = rnd.choice(['', '', '2', '~'])
        a_, b_ = ('X' if a == 1 else '%dX' % a), ('X' if b == 1 else '%dX' % b)
        return '%s%s(%s)=%s%s(%s)' % (k, f, a_, k, f, b_), []
    k = rnd.choice(['1', '2', '4', '~2', '8'])
    a = rnd.choice(['X', '2X', 'X', 'X'])
    lhs = '%ssin(%s)cos(%s)' % ({'1': '', '~2': '~2'}.get(k, k), a, a)
    return '%s=%s' % (lhs, rnd.choice(['1/4', '~1/4', '1/2', '1', '√(3)/4', '√(2)/2', '√(3)', '2', '3', '0', '1/8'])), []


def encode(q):
    b = ec.ti(re.sub(r'(^|[(,=+*/<>≤≥])-', r'\1~', re.sub('[<>≤≥]', '=', q)))
    for c in q:                                 # the relations: ti() has = only
        if c in '<>≤≥':
            b = b.replace(b'j', bytes([0x6B + '<>≤≥'.index(c)]), 1)
    return b


def run(seed, count, tally, bad):
    rnd = random.Random(seed)
    cases = []
    for i in range(count):
        kind = 'ABCDEF'[i % 6]
        deg = rnd.random() < .3
        eq, den = gen(rnd, kind, deg)
        lim = None
        if rnd.random() < .25:
            lim = rnd.choice([('0', '360'), ('~180', '180'), ('90', '450')] if deg
                             else [('0', '2π'), ('~π', 'π'), ('π/2', '5π/2'), ('0', 'π')])
        q = 'SOLVE(%s,X%s)' % (eq, ',%s,%s' % lim if lim else '')
        cases.append((kind, deg, eq, den, lim, q))
    inp = ''.join(('G' if c[1] else '') + 'C' + encode(c[5]).hex() + '\n' for c in cases)
    res = subprocess.run([ec.ENGINE], input=inp, capture_output=True, text=True, timeout=900).stdout.split('\n')
    for (kind, deg, eq, den, lim, q), r in zip(cases, res):
        if r[:1] == 'E':
            msg = bytes.fromhex(r[1:]).replace(b'\0', b' ').decode('latin-1')
            if 'NO SOLUTION' not in msg:
                if 'LIMIT' in msg:
                    tally[kind, 'refused'] += 1
                else:
                    bad.append((q, deg, msg))
                continue
            ans = ''
        elif r[:1] == 'P' or not r:
            tally[kind, 'refused'] += 1
            continue
        else:
            ans = sc.dec(bytes.fromhex(r.split(':')[0]))
        tally[kind, 'answered'] += 1
        why = check(deg, eq, den, lim, ans)
        if why:
            tally[kind, 'wrong'] += 1
            bad.append((q, deg, ans, why))


def check(deg, eq, den, lim, ans):
    l, r = eq.split('=')
    fl, fr = func(l, deg), func(r, deg)
    F = lambda x, m=math: fl(x, m) - fr(x, m)
    bars = [func(d, deg) for d in den]
    want = roots(F, bars)
    rad = (lambda v: v * mp.pi / 180) if deg else (lambda v: v)
    got = []
    for part in ans.split(' or ') if ans else []:
        assert part.startswith('X='), ans
        body = part[2:]
        xs = [rad(value(body, N, deg)) for N in (range(-3, 4) if 'N' in body else [0])]
        for x in xs:
            if any(abs(b(x, mp)) < 1e-12 for b in bars):
                return 'outside the domain: ' + part
            if abs(F(x, mp)) > 1e-14:
                return 'no root: ' + part
        if lim:
            got.append(float(xs[0]))
            continue
        if 'N' not in body:
            return 'no period: ' + part
        seen = []
        for N in range(-40, 41):
            x = float(rad(value(body, N, deg))) % TAU
            if not any(near(x, y) for y in seen):
                seen.append(x)
        got += seen
    if lim:
        lo, hi = (float(rad(value(t.replace('~', '-'), 0, deg))) for t in lim)
        need = [x + k * TAU for x in want for k in range(-3, 4) if lo - 1e-6 <= x + k * TAU <= hi + 1e-6]
        if len(need) != len(got) or any(min([abs(x - y) for y in got] or [9]) > 1e-3 for x in need):
            return 'in the range there are %s' % sorted(round(x, 4) for x in need)
        return None
    for i, x in enumerate(got):
        if any(near(x, y) for y in got[:i]):
            return 'twice: %.5f' % x
    if len(want) != len(got) or any(not any(near(x, y) for y in got) for x in want):
        return 'one turn has %s' % sorted(round(x, 4) for x in want)


FACT = ['X', 'X-1', 'X+2', 'X²-4', '2X-3', 'X²+1', 'ln(X)', 'ln(X)-1', 'e^(X)-1', 'e^(X)-2', '√(X)-2', '√(X)',
        'abs(X)-2', 'abs(X)', 'sin(X)', 'cos(X)', 'tan(X)', 'sin(X)-1/2']
REL = {'=': lambda a: abs(a) < 1e-9, '<': lambda a: a < -1e-9, '>': lambda a: a > 1e-9,
       '≤': lambda a: a < 1e-9, '≥': lambda a: a > -1e-9}


def num(text):
    """an expression in X as a float function; None where it has no value"""
    t = text.replace('²', '**2').replace('e^(', 'exp(').replace('√(', 'sqrt(').replace('ln(', 'log(').replace('^(', '**(')
    t = re.sub(r'(\d)(?=X|\()', r'\1*', t).replace(')(', ')*(')
    code = compile(t, text, 'eval')
    env = {'sin': math.sin, 'cos': math.cos, 'tan': lambda v: math.tan(v) if abs(math.cos(v)) > 1e-9 else math.sqrt(-1), 'exp': math.exp, 'sqrt': math.sqrt,
           'log': math.log, 'abs': abs}

    def f(x):
        try:
            return eval(code, env, {'X': x})
        except (ValueError, ZeroDivisionError, OverflowError):
            return None
    return f


def cancel(rnd):
    """(left, op, right, divisor)"""
    f, g = rnd.choice(FACT), rnd.choice(FACT)
    if rnd.random() < .35:
        f, g = rnd.choice(FACT[:6]), rnd.choice(FACT[:6])
    w = rnd.randrange(4)
    if w == 0:
        g, l = f, '(%s)²/(%s)' % (f, f)
    elif w == 1:
        l = '((%s)*(%s))/(%s)' % (f, g, g)
    elif w == 2:
        l = '((%s)*(%s))/(%s)' % (g, f, g)
    else:
        l = '(%s)/(%s)*(%s)' % (f, g, g)
    op = rnd.choice(['=', '=', '=', '<', '>', '≤', '≥'])
    return l, op, rnd.choice(['0', '0', '1', '2', '-1', f]), g


def pieces(ans, mem):
    """does x = mem belong to the answer?"""
    def v(t):
        return float(value(t, 0, False))
    for part in ans.split(' or '):
        m = re.split(r'(<|>|≤|≥|≠|=)', part)
        ops = {'<': lambda a, b: a < b - 1e-9, '>': lambda a, b: a > b + 1e-9, '≤': lambda a, b: a <= b + 1e-9,
               '≥': lambda a, b: a >= b - 1e-9, '≠': lambda a, b: abs(a - b) > 1e-9, '=': lambda a, b: abs(a - b) < 1e-9}
        side = [mem if t == 'X' else v(t) for t in m[::2]]
        if all(ops[o](side[i], side[i + 1]) for i, o in enumerate(m[1::2])):
            return True
    return False


def check_cancel(left, op, right, g, ans):
    fl, fr, fg = num(left), num(right), num(g)

    def F(x):
        a, b, d = fl(x), fr(x), fg(x)
        return None if a is None or b is None or d is None or abs(d) < 1e-9 else a - b
    xs = [-7 + i * .0137 for i in range(1022)] + [-2, -1, 0, 1, 1.5, 2, 4, math.e, math.log(2), math.pi / 2, math.pi,
                                                  -math.pi, math.pi / 6, 5 * math.pi / 6]
    if ans in ('', 'ALL', 'DEF'):
        roots_, whole = [], ans != ''
    else:
        whole = False
        roots_ = []
        for part in ans.split(' or '):
            body = re.split(r'<|>|≤|≥|≠|=', part)
            for t in body:
                if t != 'X' and t:
                    for N in (range(-4, 5) if 'N' in t else [0]):
                        roots_.append(float(value(t, N, False)))
    for x in xs + roots_:
        a = F(x)
        if a is not None and op != '=' and abs(a) < 1e-7 and x not in roots_:
            continue                            # too close to call
        truth = a is not None and REL[op](a)
        if not ans:
            said = False
        elif whole:                             # DEF: true wherever the entry has a value
            said = a is not None if ans == 'DEF' else True
        elif 'N' in ans:
            said = any(abs(x - r) < 1e-7 for r in roots_)
        else:
            said = pieces(ans, x)
        if truth != said:
            return '%s at %.6f' % ('missing' if truth else 'wrong', x)
    if op == '=' and not whole and not re.search('[<>≤≥≠]', ans):   # a root the scan can see must be listed
        for a, b in zip(xs[:1021], xs[1:1022]):
            u, w = F(a), F(b)
            if u is None or w is None or u * w >= 0 or abs(u - w) > .5:
                continue
            for _ in range(50):
                md = (a + b) / 2
                m = F(md)
                if m is None:
                    break
                if m * u > 0:
                    a, u = md, m
                else:
                    b = md
            else:
                if abs(F(a)) < 1e-6 and not any(abs(a - r) < 1e-6 for r in roots_):
                    return 'not listed: %.6f' % a


POWS = ['e^(X)', 'e^(X)-1', 'e^(X)-3', 'e^(X)+1', 'e^(2X)', 'e^(2X)-4', 'e^(2X)-1', '2^(X)', '2^(X)-4', '2^(X)+1',
        '4^(X)-1', '3^(X)', 'X-1', 'X', 'ln(X)', 'ln(X)-1', '5']


def bottom(rnd):
    """(left, op, right, divisor): an exp or ln fraction, where a bottom that is dropped shows"""
    f, g = rnd.choice(POWS), rnd.choice(POWS)
    return '(%s)/(%s)' % (f, g), '=', rnd.choice(['0', '1', '2', '3', '4', '1/2', '5']), g


def run_cancel(seed, count, tally, bad, make=cancel, kind='G'):
    rnd = random.Random(seed)
    cases = [make(rnd) for _ in range(count)]
    inp = ''.join('C' + encode('SOLVE(%s%s%s,X)' % c[:3]).hex() + '\n' for c in cases)
    res = subprocess.run([ec.ENGINE], input=inp, capture_output=True, text=True, timeout=900).stdout.split('\n')
    for (l, op, r, g), o in zip(cases, res):
        q = 'SOLVE(%s%s%s,X)' % (l, op, r)
        if o[:1] == 'E':
            msg = bytes.fromhex(o[1:]).replace(b'\0', b' ').decode('latin-1')
            if 'NO SOLUTION' in msg:
                ans = ''
            elif 'ALWAYS TRUE' in msg:
                ans = 'ALL' if 'WHERE DEFINED' not in msg else 'DEF'
            elif 'LIMIT' in msg:
                tally[kind, 'refused'] += 1
                continue
            else:
                bad.append((q, msg))
                continue
        elif o[:1] == 'P' or not o:
            tally[kind, 'refused'] += 1
            continue
        else:
            ans = sc.dec(bytes.fromhex(o.split(':')[0]))
        tally[kind, 'answered'] += 1
        why = check_cancel(l, op, r, g, ans)
        if why:
            tally[kind, 'wrong'] += 1
            bad.append((q, ans, why))


def main():
    count = int(ARGS[0]) if ARGS else 800
    seeds = [int(a) for a in ARGS[1:]] or [0, 1, 2]
    tally, bad = collections.Counter(), []
    for s in seeds:
        run(s, count, tally, bad)
        run_cancel(s, count, tally, bad)
        run_cancel(s, count, tally, bad, bottom, 'H')
    for k in 'ABCDEFGH':
        print(k, 'answered', tally[k, 'answered'], 'refused', tally[k, 'refused'], 'wrong', tally[k, 'wrong'])
    for b in bad[:25]:
        print(*b, sep=' | ')
    print(3 * len(seeds) * count, 'equations,', len(bad), 'WRONG')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
