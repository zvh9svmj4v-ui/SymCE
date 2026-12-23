#!/usr/bin/env python3
"""The + help texts and formulas of symce/src/menu.c, on the host.

    python3 tools/help_check.py        (make -C symce bin/host/engine_cli first)

H (syntax, what it does, example): the lines fit the screen, and the engine gives the answer each
example shows. F (formulas): every name is a command of H or a submenu of M, a borrowed text exists,
and each formula fits its buffers and closes its brackets, as f_tok and f_draw read them. Every topic
of the Formulas menu has an entry, every entry is some menu item's, and the identities of the topics
are evaluated at random numbers (a formula that is a definition is listed in DEFS).
"""
import cmath, math, os, random, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine_check as ec

SRC = open(os.path.join(ec.ROOT, 'symce/src/menu.c'), encoding='utf-8').read()


def table(name):
    """The strings of a packed table, as latin-1."""
    body = re.search(r'static const char %s\[\] =\n(.*?)";' % name, SRC, re.S).group(1) + '"'
    body = re.sub(r'/\*.*?\*/', '', body, flags=re.S)
    return ''.join(re.sub(r'\\(x[0-9A-Fa-f]{2}|[0-7]{1,3}|.)', lambda m: {'n': '\n', '"': '"', '\\': '\\'}.get(m[1]) or
                          chr(int(m[1][1:], 16) if m[1][0] == 'x' else int(m[1], 8)), s)
                   for s in re.findall(r'"((?:[^"\\]|\\.)*)"', body)).split('\0')


bad = []
h, f, m = table('H'), table('F'), table('M')
H = {h[i]: h[i + 1:i + 4] for i in range(0, len(h) - 3, 4)}
for c, t in H.items():
    lines = '\n'.join(t).split('\n')
    if len(lines) > 9 or max(map(len, lines)) > 26:
        bad.append('%r: %d lines, widest %d' % (c, len(lines), max(map(len, lines))))
F = [(f[i], f[i + 1]) for i in range(0, len(f) - 1, 2)]
if F[-1][1] == '':
    bad.append('F ends on an entry with no text')
titles = {s.upper() for s in m}
n = 0
for c, t in F:
    if c not in H and c not in titles:
        bad.append('F: %r is no command and no submenu' % c)
    if t and (not t.endswith('\n') or t.count('\n') % 2):
        bad.append('F %r: not label, formula pairs' % c)
        continue
    p = t.split('\n')
    for lab, fm in zip(p[::2], p[1::2]):
        n += 1
        if len(lab) > 31 or len(fm) * 2 > 96:
            bad.append('F %r: too long: %r' % (c, fm))
        st = []
        for ch in fm:
            if ch in '($|[':
                st.append(')' if ch != '[' else ']')
            elif ch in ')]' and (not st or st.pop() != ch):
                bad.append('F %r: brackets: %r' % (c, fm))
                break
        if st:
            bad.append('F %r: open bracket: %r' % (c, fm))
# what + can look up (menu.c hkey): a submenu's title, what an item types, else (a topic) its label
keys, topics, i, menus = set(), [], 0, 0
while i < len(m) - 1:
    title, i, menus = m[i], i + 1, menus + 1
    while m[i]:
        lab, typed = m[i], m[i + 1]
        i += 2
        if typed == '~':
            topics.append(lab.upper())
        k = lab if typed in ('', '~') or ord(typed[0]) < ord('A') else typed
        keys.add(re.sub('[a-z]+', lambda x: x[0].upper(), k))                 # hfind folds a-z only
    i += 1
names = [c for c, _ in F]
bad += ['topic %r has no formulas' % t for t in topics if t not in names]
bad += ['F %r: no menu item reaches it' % c for c in names if c not in keys]
if not topics or len(topics) > 15:
    bad.append('%d topics' % len(topics))


# ---- the identities, evaluated: the same reading as s_mx (a/b c is (a/b)c) ----
def parse(src):
    """src (a formula, or one side of it) as a function of {letter: value}; ValueError if it is not arithmetic."""
    tk = re.findall(r'sin|cos|tan|cot|sec|csc|ln|log|\d+(?:\.\d+)?|[A-Za-z][\x80-\x83]?|[\x80-\xff]|\S', src)
    funcs = dict(sin=cmath.sin, cos=cmath.cos, tan=cmath.tan, ln=cmath.log, log=cmath.log10,
                 cot=lambda x: 1 / cmath.tan(x), sec=lambda x: 1 / cmath.cos(x), csc=lambda x: 1 / cmath.sin(x))
    at = [0]

    def peek():
        return tk[at[0]] if at[0] < len(tk) else ''

    def take(want=None):
        t = peek()
        if want and t != want or not t:
            raise ValueError(src)
        at[0] += 1
        return t

    def expr():
        v = term()
        while peek() in ('+', '-', '~'):
            op, a, b = take(), v, term()
            v = (lambda a, b, op: lambda e: a(e) + (1 if op == '+' else -1 if op == '-' else e['~']) * b(e))(a, b, op)
        return v

    def term():
        sign = take() if peek() in ('-', '~') else ''
        v = factor()
        while peek() not in ('', '+', '-', '~', ')', ','):
            op = take() if peek() in ('*', '/') else '*'
            a, b = v, factor()
            v = (lambda a, b, op: lambda e: a(e) / b(e) if op == '/' else a(e) * b(e))(a, b, op)
        if sign:
            v = (lambda a: lambda e: (-1 if sign == '-' else e['~']) * a(e))(v)
        return v

    def power():
        neg = peek() == '-' and take()
        x = primary()
        return (lambda e: -x(e)) if neg else x

    def primary():
        t = take()
        if t[0].isdigit():
            return lambda e: float(t)
        if t == '#':
            return lambda e: math.pi
        if t in ('(', '$', '|'):
            x = expr()
            take(')')
            return x if t == '(' else (lambda e: cmath.sqrt(x(e))) if t == '$' else lambda e: abs(x(e))
        if t in funcs:
            n = take() == '^' and power() if peek() == '^' else None
            take('(')
            x = expr()
            take(')')
            f = funcs[t]
            if not n:
                return lambda e: f(x(e))
            inv = dict(sin=cmath.asin, cos=cmath.acos, tan=cmath.atan).get(t)
            return lambda e: inv(x(e)) if n(e) == -1 else f(x(e)) ** n(e)
        if t[0].isalpha() or t == '@':
            return lambda e: e[t]
        raise ValueError(src)

    def factor():
        x = primary()
        while peek() in ("'", '^', '!'):
            op = take()
            if op == "'":           # d/dX
                x = (lambda f: lambda e: (f(e.at(e['X'] + 1e-5)) - f(e.at(e['X'] - 1e-5))) / 2e-5)(x)
            elif op == '!':
                x = (lambda f: lambda e: math.gamma(f(e).real + 1))(x)
            else:
                x = (lambda f, n: lambda e: f(e) ** n(e))(x, power())
        return x

    v = expr()
    if peek():
        raise ValueError(src)
    return v


class Env(dict):
    """a random value for a letter the first time it is asked for; small for a series"""
    def __init__(self, small, **k):
        super().__init__(k)
        self.small = small

    def __missing__(self, k):
        if k == 'e':
            return math.e
        lo, hi = {'X': (0.3, 0.9), 'a': (1.0, 1.4)}.get(k, (0.3, 1.4))     # |X|<a: sin^-1 and roots stay real
        self[k] = random.uniform(lo, hi) * (0.001 if self.small else 1)
        return self[k]

    def at(self, x):
        """this env with X moved, sharing later letters"""
        return Moved(self, x)


class Moved(Env):
    def __init__(self, base, x):
        dict.__init__(self, X=x)
        self.base = base

    def __missing__(self, k):
        return self.base[k]


def close(a, b, tol):
    return abs(a - b) <= tol * max(1, abs(a), abs(b))


def identity(fm, fixed):
    """True: every '=' of fm holds. False: one does not. ValueError: not arithmetic."""
    series = '...' in fm
    if series:
        fm = re.sub(r'[+-]\.\.\.', '', fm)
    ok = True
    for eq in fm.split(', '):
        sides = eq.split('=')
        if len(sides) < 2:
            raise ValueError(fm)
        if sides[0].startswith('\x08'):               # an integral: its answer's derivative is the integrand
            body = sides[0][1:]
            sides = [body[:body.rindex('dX')], "(%s)'" % sides[1].replace('+C', '')]
        fs = [parse(x) for x in sides]
        for trial in range(5):
            env = Env(series, **fixed)
            held = []
            for sign in (1, -1):
                env['~'] = sign
                v = [f(env) for f in fs]
                held.append(all(close(v[0], x, 1e-8 if series else 1e-5) for x in v[1:]))
            ok &= all(held) if '~' in sides[0] else any(held)
    return ok


def triangle():
    """sides and angles of a random triangle, C in radians"""
    a, b, C = random.uniform(1, 2), random.uniform(1, 2), random.uniform(0.3, 2.8)
    c = math.sqrt(a * a + b * b - 2 * a * b * math.cos(C))
    A = math.acos((b * b + c * c - a * a) / (2 * b * c))
    return dict(a=a, b=b, c=c, C=C, A=A, B=math.pi - A - C, s=(a + b + c) / 2)


# the formulas of these topics that are definitions, rules for any f, or words
DEFS = {
    'X=-b/(2a)', '-a<X<a', 'X<-a or X>a', r'X=(-b~$b^2-4ac))/(2a)',
    'A=P(1+r)^t', 'A=Pe^(rt)', 'ln(X)/(ln(b))',
    '(cos(@), sin(@))', 'radians=degrees*#/180', 'degrees=radians*180/#', 'undefined',
    'sin, cos, tan > 0', 'sin>0; cos, tan<0', 'tan>0; sin, cos<0', 'cos>0; sin, tan<0',
    "f'(X)=(f(X+h)-f(X))/h", "(cf+g)'=cf'+g'", "(fg)'=f'g+fg'", "(f/g)'=(f'g-fg')/(g^2)", "(f(u))'=f'(u)*u'",
    "lim (f/g)=lim (f'/(g'))", "f'(c)=(f(b)-f(a))/(b-a)", "f(a)+f'(a)(X-a)", "X\x82=X\x81-f(X\x81)/(f'(X\x81))",
    '\x08u*dv=uv-\x08v*du', "\x08f(g(X))g'(X)dX=\x08f(u)du", '\x08f(X)dX=F(b)-F(a)', "(\x08f(t)dt)'=f(X)",
    '1/(b-a)\x08f(X)dX', '\x08(f(X)-g(X))dX', 'V=#\x08R(X)^2dX', 'V=#\x08(R^2-r^2)dX', 'V=2#\x08Xf(X)dX',
    "L=\x08$1+f'(X)^2)dX", 'h=(b-a)/n', 'h/2(Y\x80+2Y\x81+2Y\x82+...+Yn)', 'h/3(Y\x80+4Y\x81+2Y\x82+...+Yn)',
    '\xc6ar^k=a(1-r^n)/(1-r)', '\xc6ar^k=a/(1-r)', '\xc6n^-p converges if p>1', 'L=lim |a(n+1)/(a(n)))',
    'L<1 converges, L>1 diverges', 'L=1: no conclusion', 'f(X)=\xc6(f^((n))(a)/(n!)(X-a)^n)',
    '|first term left out)', 'M|X-a)^(n+1)/((n+1)!)', 'M\x19|f^((n+1))(t))',
}
random.seed(1)
nid = 0
for c, t in F:
    if c not in topics:
        continue
    p = t.split('\n')
    for fm in p[1::2]:
        if c in ('ALGEBRA RULES', 'EXPONENTS AND LOGS', 'TRIG IDENTITIES', 'UNIT CIRCLE', 'DERIVATIVES',
                 'INTEGRALS', 'SEQUENCES AND SERIES') and fm not in DEFS:
            fixed = {}
        elif c == 'TRIANGLES' and fm.startswith(('a/(sin', 'c^2=', 'cos(C)', 'Area=', 's=', 'A+B+C')):
            fixed = None
        else:
            continue
        nid += 1
        try:
            if fixed is None:
                for _ in range(5):
                    v = triangle()
                    area = 0.5 * v['a'] * v['b'] * math.sin(v['C'])
                    if fm == 'A+B+C=180':
                        ok = close(v['A'] + v['B'] + v['C'], math.pi, 1e-9)
                    elif fm.startswith('Area='):
                        ok = close(parse(fm[5:].replace('1/2ab', '(1/2)a*b'))(Env(False, **v)), area, 1e-9)
                    else:
                        ok = identity(fm, v)
                    if not ok:
                        break
            else:
                ok = identity(fm, fixed)
            if not ok:
                bad.append('F %r: not true: %r' % (c, fm))
        except (ValueError, ZeroDivisionError, OverflowError) as err:
            bad.append('F %r: cannot check %r (%r)' % (c, fm, err))
# the quadratic formula's two roots are roots
for a, b, cc in ((1, -5, 6), (2, 3, -7), (3, 1, 5)):
    for sign in (1, -1):
        x = parse(r'(-b~$b^2-4ac))/(2a)')({'a': a, 'b': b, 'c': cc, '~': sign})
        if not close(a * x * x + b * x + cc, 0, 1e-9):
            bad.append('quadratic formula')
eng = subprocess.Popen([ec.ENGINE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
OUT = ec.FOUT + [(b'\x08', '{', ''), (b'\x09', '}', ''), (b'\x2b', ',', ''), (b'\x6a', '=', ''), (b'\x40', 'and', ''),
                 (b'\x3c', 'or', ''), (b'\xae', "'", '')]


def shown(o):
    """an answer's tokens as the help text spells them, no spaces"""
    t = ''
    while o:
        k, x = next(((k, x) for k, x, _ in OUT if o.startswith(k)), (o[:1], chr(o[0])))
        t, o = t + x, o[len(k):]
    return t.replace('²', '^2').replace('³', '^3')


for c, (_, _, ex) in H.items():
    if '\n-> ' not in ex or c == 'STEPS(':          # the OS's own four, and a worked solution: no one answer
        continue
    q, want = (x.replace('\n', '').replace('\x10', '√').replace('\xd7', 'i') for x in ex.split('\n-> '))
    q = re.sub(r'(?<=[(,=^{\[])-', '~', q)
    eng.stdin.write('C' + ec.ti(q).replace(b'{', b'\x08').replace(b'}', b'\x09').hex() + '\n')
    eng.stdin.flush()
    r = eng.stdout.readline().strip()
    got = shown(bytes.fromhex(r.split(':')[0])) if r[0] not in 'PE' else r
    if got != want.replace(' ', ''):
        bad.append('%r: the engine says %r' % (ex, got))
if len(sys.argv) > 1:
    for c, t in F:
        print(repr(c), t.encode('latin-1'))
print('\n'.join(bad))
print('help_check: %d commands, %d formula entries, %d formulas, %d topics, %d identities, %d bad'
      % (len(H), len(F), n, len(topics), nid, len(bad)))
sys.exit(bool(bad))
