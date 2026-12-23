#!/usr/bin/env python3
"""Random nonlinear two-equation systems built round a whole-number solution: every pair printed must
satisfy both equations, and the chosen one must be among them. A refusal is not a failure."""
import math, random, re, subprocess, sys
import engine_check as ec, steps_check as sc


def value(t, x=0):
    t = re.sub(r'√\(([^()]*)\)', r'sqrt(\1)', t)
    t = re.sub(r'(\d)(?=sqrt)', r'\1*', t)
    return eval(t, {'sqrt': math.sqrt, 'X': x})


def term(c, m):
    return '' if not c else ('+' if c > 0 else '-') + ('' if abs(c) == 1 and m else str(abs(c))) + m


def make(rnd):
    x, y = [rnd.choice([-1, 1]) * rnd.randint(1, 7) for _ in 'xy']
    a, b = [rnd.choice([-1, 1]) * rnd.randint(1, 3) for _ in 'ab']
    lin = (term(a, 'X') + term(b, 'Y'), a * x + b * y)
    circ = (term(1, 'X²') + term(abs(b), 'Y²'), x * x + abs(b) * y * y)
    diff = (term(1, 'X²') + term(-1, 'Y²'), x * x - y * y)
    prod = ('XY', x * y)
    par = ('Y' + term(-a, 'X²'), y - a * x * x)
    e = rnd.choice([(circ, lin), (circ, prod), (circ, diff), (prod, lin), (par, lin), (par, circ), (lin, diff)])
    return ['%s=%d' % (l.lstrip('+'), r) for l, r in e], (x, y)


def check(eqs, want, ans):
    pairs = [dict(re.findall(r'([XY])=([^,{}<]+)', p)) for p in re.split(r'\},\{| or ', ans)]
    got = []
    for p in pairs:
        v = {k: value(t, want[0]) for k, t in p.items()}
        v.setdefault('X', want[0])                  # "Y=X": one letter free
        got.append((v['X'], v['Y']))
        for q in eqs:
            left, right = q.split('=')
            left = re.sub(r'(\d)(?=[XY])', r'\1*', left).replace('XY', 'X*Y').replace('²', '**2')
            if abs(eval(left, dict(v)) - int(right)) > 1e-7:
                return 'wrong pair %s' % p
    if not any(abs(a - want[0]) < 1e-9 and abs(b - want[1]) < 1e-9 for a, b in got):
        return 'missing %s' % (want,)


def main():
    rnd = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
    cases = [make(rnd) for _ in range(300)]
    qs = ['SOLVE({%s,%s},{X,Y})' % tuple(e) for e, _ in cases]
    out = subprocess.run([ec.ENGINE], input=''.join('C' + sc.enc(re.sub(r'(?<=[{,=])-', '~', q)).hex() + '\n' for q in qs),
                         capture_output=True, text=True, timeout=600).stdout.split('\n')
    done, bad = 0, []
    for (eqs, want), q, o in zip(cases, qs, out):
        if o[:1] in ('E', 'P', ''):
            if o[:1] == 'E' and b'NO SOL' in bytes.fromhex(o[1:]):
                bad.append((q, 'NO SOLUTION'))
            continue
        done += 1
        ans = sc.dec(bytes.fromhex(o.split(':')[0])).replace('<40>', ',')
        try:
            why = check(eqs, want, ans)
        except (NameError, SyntaxError, KeyError) as x:
            why = "unreadable %r" % x
        if why:
            bad.append((q, ans, why))
    for b in bad[:12]:
        print(*b, sep=' | ')
    print(len(cases), 'systems,', done, 'answered,', len(bad), 'WRONG')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
