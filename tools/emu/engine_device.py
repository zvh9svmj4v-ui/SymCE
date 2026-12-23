#!/usr/bin/env python3
"""The shipped engine, run on the real ROM, against its host build.

    python3 engine_device.py [alg|int|ls|side|ds] [N] [SEED] [only=A-B] [ph=MS]

The whole engine and its vectors no longer fit the calculator's RAM, so it runs as
the builds in SPLITS, all but `ds` (too big) unless some are named. only=A-B (with one split
named) runs just those of its vectors as one program; ph=MS waits that
many ms before launching it. The calculator's interrupts land at a different place in
the engine for each phase, so the regression for the symce_umul interrupt race is
`only=764-927 ph=0` (also ph=1,2,3) of the then unsplit set: it hung the program in vector 925 until umul
stopped keeping its carry byte below SP.

engine_check.py proves engine.c on the host. The calculator runs a different
compile of it -- ez80-clang, 24-bit int, libcrt's 32-bit helpers -- so this
links THAT compile (the app's own clang line, plus the split's -D flags) into engtest/, runs it over N entries on the real OS, and requires
the exact bytes the host build gives for every one, refusals included.

Needs the ROM, like the other tests.
"""
import glob, os, random, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import screen
from engine_check import structured, tree, render, ti_real, ALPHABET, MAXLEN, cn, CMDNAMES
import re
from fractions import Fraction
import ez80sim
from ez80sim import engine, Err

TOK = {'+': [0x70], '-': [0x71], '*': [0x82], '/': [0x83], '^': [0xF0],
       '(': [0x10], ')': [0x11], '~': [0xB0], '²': [0x0D], '³': [0x0F],
       'θ': [0x5B], '.': [0x3A], '⁄': [0xEF, 0x2E], '@': [0x72],
       '⁻': [0x0C], '¹': [],                # x⁻¹ is one token
       '√': [0xBC],                         # √( is one token: √8) is √(8)
       '=': [0x6A], '<': [0x6B], '>': [0x6C], '≤': [0x6D], '≥': [0x6E], '≠': [0x6F], ',': [0x2B], "'": [0xAE], 'e': [0xBB, 0x31], 'ᴇ': [0x3B]}
NAMES = {' and ': [0x40], 'logBASE(': [0xEF, 0x34], 'sin(': [0xC2], 'cos(': [0xC4], 'tan(': [0xC6],
         'ln(': [0xBE], 'log(': [0xC0], 'e^(': [0xBF]}     # lower case: no clash with A-Z

# Where a 24-bit int or a wrong 32-bit helper would bite: coefficients at the
# 999999 limit, products past 2^23 and 2^31, gcds of big denominators, the
# term, depth, power and width limits, and the n/d bar.
EDGE = ["999999X+1", "999999X^7-999999X^6", "(999X+1)(999X-1)", "(707X+707)^2",
        "46341X*46341X", "8388607X", "8388608X-8388607X", "16777216X",
        "2147483647X", "123456789X", "(X+1)^6", "((X+1)/(X+2))^3", "(X+1)^7",
        "(X+1)^19", "(X+1)^31",
        "(2X+3)^5", "(X+Y+1)^4", "(X-Y)^3", "X/7+X/11+X/13", "(X/3+1/7)^3",
        "999999/999998X", "999999X/999999", "X/999999+X/999998",
        "(X+1)^7(Y+1)^2", "((((((X))))))", "(((((((X)))))))", "~~~~X",
        "X^0", "X^31", "X²³", "X³²", "1/2X", "2X⁄4", "(X+1)⁄(2)", "X⁄0", "X/0",
        "0X", "0/X", "ABCDEF", "ABCDEFG", "θ+θ", "A+B+C+D+E+F-A-B-C-D-E-F",
        "(A+B)(C+D)(E+F)", "(3X+4Y)^2-(3X-4Y)^2", "X" + "+X" * 31,
        "X" + "+X" * 32, "", "2+2", "X.5",
        "(X²-1)/(X-1)", "(X^7-1)/(X-1)", "(X+1)^7/(X+1)^6", "X^7/X^7", "1/X",
        "X/(X+1)", "(2X+3)^5/(2X+3)^4", "(X³-Y³)/(X-Y)", "(999999X²+X)/X",
        "(X+1)(X+2)(X+3)/(X²+3X+2)", "X/0X",
        # steps( : the answer as without it, and the step log written past the pool (the stack peak is measured with it)
        "STEPS(SOLVE(2X+3=7,X))", "STEPS(SOLVE(X/3-1/2=1,X))", "STEPS(DERIV(X^2*sin(X),X))", "STEPS(DERIV((X+1)/(X-1),X))",
        "STEPS(DERIV(X^6-3X^5+X^4-9X^3+2X^2-7X+4,X))", "STEPS(FACTOR(12))", "STEPS(2+3)", "STEPS(SOLVE(2X+Y=7,X))",
        "STEPS(SOLVE(X^2-5X+6=0,X))", "STEPS(SOLVE(X^2-2X-1=0,X))", "STEPS(SOLVE(X^3-6X^2+11X-6=0,X))", "STEPS(SOLVE(2X^2=8X,X))",
        "STEPS(INTEGRAL(X^2,X,0,2))", "STEPS(INTEGRAL(sin(X)+X,X,0,2))", "STEPS(INTEGRAL(cos(X),X,0,2))", "STEPS(LIMIT(X^2+1,X,3))", "STEPS(LIMIT((3X^2+1)/(X^2+2),X,1E99))", "STEPS(DERIV(INTEGRAL(X,X),X))", "STEPS(DERIV(sin(2X),X))", "STEPS(DERIV(X*ln(X),X))",
        "STEPS(FACTOR(2X^3-8X))", "STEPS(FACTOR(X^3-6X^2+11X-6))", "STEPS(FACTOR(X^2Y-Y))", "STEPS(FACTOR(720720))",
        "(X²-Y²+X-Y)/(X²-Y²)", "(X²-Y²)/(Xθ+Yθ+X+Y)", "(X³-Y³+X²-Y²)/(X²-2XY+Y²)",
        # fractions: Euclid, content and the 24-bit int on the way
        "1/X+1/X", "(X²+5X+6)/(X²-4)", "1/X+1/Y", "X^~7", "X^~8", "(X+Y)/(X-Y)",
        "(999X+1)/(999X²+1000X+1)", "1/(999999X+1)+1/(999998X+1)",
        "(707X²-707)/(707X+707)", "1/(X+1)^3", "(X/(X+1))^~3", "3/(2X)",
        "1/(1-X)", "(X^7-1)/(X^6-1)", "(XY+X)/(Y²-1)", "(X²-Y²)/(X+Y)", "(X+Y)/(X²-Y²)", "1/(X+Y)+1/(X-Y)",
        "(X²Y+XY²)/(X²Y²+XY)", "(X+Y)/(X²+Y²)", "(XY+X+Y+1)/(X+1)", "12/(X+4)+24-X/B",
        "(X²-Y²)/(X²+2XY+Y²)", "(600000X³-600000X²Y-600000XY²+600000Y³)/(600000X+600000Y)",
        "1/X^4+1/X^4", "(X+Y)/(XY+1)+1", "(X+Y²)/(X²Y+XY)", "1/(X-X)", "0^~1X",
        "(2X+1)/(4X²-1)+1/(2X-1)", "(X+1)⁄(X²-1)",
        "(X³-Y³)/(X²-Y²)", "(6X²+XY-Y²)/(4X²-Y²)", "1/(X²-Y²)+1/(X²-2XY+Y²)",
        "(X²+X-Y²+Y)/(X²+2XY+Y²+X+Y)", "(A²-θ²)/(A²-2Aθ+θ²)", "(X^7-Y^7)/(X^6-Y^6)",
        "X⁻¹", "(X+1)⁻¹", "2X⁻¹", "X²⁻¹", "X^2⁻¹", "X⁻¹⁻¹", "(X-X)⁻¹", "0⁻¹X",
        # roots: sqfree, the gcd in rmul, conjugates, near the limit
        "√8)", "√999999)", "√999998X)", "√999999)√999998)", "(1+√999999))^3",
        "√999999X)√999999X)", "√(X³)", "√8X³)", "√(3/4)", "√(Y^4/X)", "√X)√X)",
        "1/(1+√2))", "X/(X+√2))", "1/(√2)+√3))", "1/(X+√X))", "(√2)+√3))²",
        "√12X)+√27X)", "(X+√2))(X-√2))", "√2)+.5", "√X)√Y)", "√(X²)", "√(X+1)",
        "√(~4)", "√(XY)", "(√2)+√3)+√5))^4", "1/(√6)+√10)+√15))",
        # commands: int64 in the root and Kronecker searches, errors included
        "FACTOR(X²-4)", "FACTOR(X^4-1)", "FACTOR(X²+X-1)", "FACTOR(12)", "FACTOR(~12/7)",
        "FACTOR(X^6-1)", "FACTOR(X^4+X²+1)", "FACTOR(6X²-X-2)", "FACTOR(X³-8)",
        "FACTOR(X²-Y²)", "FACTOR(4X³Y-8X²Y²)", "FACTOR(AX+AY+BX+BY)", "FACTOR((X²-1)/(X+2))",
        "FACTOR(X^4-5X²+6)", "FACTOR(999999X²-999999)", "FACTOR(X^7-X)", "FACTOR(0)",
        "FACTOR(X²+1)", "FACTOR(999999X^7+1)", "FACTOR(720X^6-1)", "FACTOR(X²-2X+1-Y²)",
        "SOLVE(X²=4,X)", "SOLVE(X²=2,X)", "SOLVE(X²+X=1,X)", "SOLVE(X³-X=0,X)",
        "SOLVE(6X²-X-2=0,X)", "SOLVE(X²+1=0,X)", "SOLVE(X=X,X)", "SOLVE(X+2Y=3,X)",
        "SOLVE(X+2Y=3,Y)", "SOLVE(AX+B=0,X)", "SOLVE(X³=2,X)", "SOLVE(X√2)=1,X)",
        "SOLVE(X²+2X=1,X)", "SOLVE(999999X²=2,X)", "SOLVE(X+2=4,X)", "SOLVE(Y+4=8,Y)",
        "SOLVE(EXPAND((X+1)^2)=0,X)", "FACTOR(DERIV(X³-3X,X))", "2EXPAND((X+1)^2)", "DERIV(EXPAND((X+1)^3),X)",
        "FACTOR(DERIV(EXPAND(FACTOR(EXPAND((X+1)^3))),X))", "FACTOR(SOLVE(X-1=0,X))", "CFACTOR(EXPAND(X²+1))+1",
        "EXPAND((X+1)^2)+EXPAND((X+2)^2)+EXPAND((X+3)^2)", "3+SUM(X,X,1,3)", "SOLVE(SOLVE(X-1=0,X)=0,X)",
        "SOLVE(X²-4>0,X)", "SOLVE(X²-2X-3≤0,X)", "SOLVE((X+1)/(X-2)≥0,X)", "SOLVE(X²>2,X)",
        "SOLVE((X-1)²≠0,X)", "SOLVE(X³-X<0,X)", "SOLVE(X²+1>0,X)", "CSOLVE(X>1,X)",
        "SOLVE(abs(X-1)<3,X)", "SOLVE(abs(2X+1)≥5,X)", "SOLVE(abs(X-1)≠3,X)", "SOLVE(abs(X-1)<X,X)",
        "PARTFRAC(1/(X²-1),X)", "PARTFRAC((X+3)/(X³-X),X)", "PARTFRAC(X/((X-1)(X²+1)),X)",
        "PARTFRAC(X³/(X²-1))", "PARTFRAC(1/(X²(X+1)),X)",
        "SOLVE(X²-4)", "SOLVE(X²=4)", "SOLVE(X²-4,X)", "SOLVE(X=4,2)", "SOLVE(X=4,",
        "DERIV(X³)", "DERIV(1/X)", "DERIV(√X))", "DERIV(X²Y,Y)", "DERIV(1/(X+1))",
        "DERIV(5)", "DERIV(X^7-X)", "EXPAND((X+1)²)", "EXPAND((X+Y)^3)",
        "EXPAND(X(X-1)(X+1))", "FACTOR(", "SOLVE(,X)", "DERIV(X,2)",
        # the Algebra menu's: lists, i, int64 floats in NROOTS
        "POLYROOTS(X²-2)", "POLYROOTS(2X²-3X+1)", "POLYROOTS(X²+1)", "POLYROOTS(AX+B)",
        "POLYROOTS(0)", "POLYROOTS(1/X)", "CPOLYROOTS(X^4+4)", "CPOLYROOTS(X²+X+1)",
        "CZEROS(X²+2X+5)", "CSOLVE(X²+2X+5=0,X)", "CSOLVE(X²=~4,X)", "CFACTOR(X²+1)",
        "CFACTOR(X²+X+1)", "CFACTOR(X²+Y²)", "NROOTS(X²-2)", "NROOTS(X³-3X+1)",
        "NROOTS(X²+X+1)", "NROOTS(X²-2000X+999999)", "NROOTS((X²+1)²)", "NROOTS(X^5-X-1)",
        "NROOTS(999999X^7+X-1)", "POLYREMAINDER(X³+2X+1,X²+1)", "POLYQUOTIENT(X²,2X+1)",
        "POLYQUOTIENT(X²,0)", "POLYQUOTIENT(X²,AX+1)", "POLYGCD(4X+4,6X+6)", "POLYGCD(12,18)",
        "POLYGCD(X²-Y²,X+Y)", "POLYGCD(X)", "POLYGCD(999999X²-999999,999998X+999998)",
        "POLYCOEFFS(AX²+BX+C)", "POLYCOEFFS(X/Y+1)", "POLYCOEFFS(0)", "POLYDEGREE(XY²,Y)",
        "POLYDEGREE(1/X)", "POLYDEGREE(0)", "COMDENOM(1/X+1/Y)", "COMDENOM(1/(X+1)+1/(X-1))",
        "LEFT(X²+1=3X)", "RIGHT(X²+1=3X)", "LEFT(X²)",
        # Convert Expression and Trigonometry: kernels, letter-cos, the widths
        "TEXPAND(sin(2X))", "TEXPAND(cos(A+B))", "TEXPAND(sin(3θ))", "TEXPAND(tan(2X))",
        "TEXPAND(cos(3X))", "TEXPAND(sin(7X))", "TEXPAND(sin(X/2+1))", "TCOLLECT(sin(X)cos(X))",
        "TCOLLECT(cos(X)²)", "TCOLLECT(sin(A)cos(B))", "TCOLLECT(cos(X)^4)", "TCOLLECT(sin(X)³)",
        "TOSIN(cos(X)²)", "TOCOS(sin(X)^4)", "TOSIN(tan(X))", "TOSIN(cos(X)³)", "TOEXP(sin(X))",
        "TOEXP(tan(X))", "TOEXP(1/sin(X))", "TOLN(log(X))", "TOLN(logBASE(X,3))", "TOLN(log(~2))",
        "TOLN(log(XY))", "TOLOGBASE(ln(X),5)", "TOLOGBASE(logBASE(10,3)-logBASE(5,5),5)",
        "TOLOGBASE(ln(X))", "TOLOGBASE(ln(X),1)", "TOLOGBASE(ln(X),e)", "sin(X)", "2X+sin(X)",
        # the Calculus menu's: kernels' derivatives, substitution, the errors
        "DERIV(sin(X))", "DERIV(tan(X))", "DERIV(log(X))", "DERIV(logBASE(X,2))", "DERIV(e^(2X))",
        "DERIV(sin(X)/X)", "DERIV(X³,X,2)", "DERIV(tan(X),X,7)", "DERIVAT(e^(X),X,1)",
        "DERIVAT(√X),X,4)", "DERIVAT(1/X,X,0)", "TANGENTLINE(X²,X,1)", "NORMALLINE(X²,X,1)",
        "NORMALLINE(X²,X,0)", "TAYLOR(sin(X),X,5)", "TAYLOR(ln(X),X,3,1)", "TAYLOR(√X),X,2,1)",
        "IMPDIF(X³+Y³=6XY,X,Y)", "IMPDIF(X²+Y²=1,X,Y,2)", "CENTRALDIFF(1/X,X,H)", "INTEGRAL(X,X)",
        # its second half: partial fractions, the sums' 32-bit binomials, 1ᴇ99 for ∞
        "INTEGRAL(X²,X,0,3)", "INTEGRAL(1/(X(X+1)²),X)", "INTEGRAL(X/(X²-4),X,0,1)",
        "INTEGRAL(Xsin(2X),X)", "INTEGRAL(e^(X)+1/X,X)", "INTEGRAL(1/X,X,~1,1)", "INTEGRAL(1/(X²+1),X)",
        "LIMIT((sin(X)-X)/X³,X,0)", "LIMIT((X²-1)/(X-1),X,1)", "LIMIT(1/X,X,0,~1)", "LIMIT(1/X,X,0)",
        "LIMIT((2X²+1)/(X²-3),X,1ᴇ99)", "SUM(X²,X,1,N)", "SUM(X,X,1,1000)", "SUM(e^(X),X,1,9)",
        "SUM(1/(X(X+1)),X,1,99)", "SUM(X,X,3,1)", "PRODUCT((X+1)/X,X,1,99)", "PRODUCT(X,X,1,13)",
        "FMIN(X²-2X,X)", "FMAX(X³-3X,X,~3,3)", "FMIN(X³,X)", "ARCLEN(X²,X,0,1)", "ARCLEN(2X√X)/3,X,0,3)",
        "SERIES(1/sin(X),X,3)", "SERIES(tan(X),X,5)", "DOMINANTTERM((2X³+X)/(X-1),X,1ᴇ99)",
        # the Geometry menu's: points parsed and backtracked, lines, Cramer, roots,
        # degrees mod 360 in a 24-bit int, products at the 999999 limit
        "MIDPOINT((1,2),(4,7))", "MIDPOINT((A,B),(C,D))", "DISTANCE((1,2),Y=2X+3)",
        "DISTANCE((999999,0),(0,999999))", "SLOPE(2X+3Y=6)", "LINE((1,2),(1,5))", "LINE((1,2),3)",
        "PERPENDICULAR((1,2),Y=3X+1)", "INTERSECT(2X+3Y=7,X-Y=1)", "INTERSECT(Y=X,2Y=2X)",
        "INTERSECT(Y=X²,Y=1)", "PARTITION((0,0),(10,5),2,3)", "AREA((0,0),(4,0),(4,3),(3,5),(1,5),(0,3))",
        "PERIMETER((0,0),(1,0),(0,1))", "CIRCUMCENTER((0,0),(4,0),(0,6))", "ORTHOCENTER((0,0),(4,0),(1,3))",
        "INCENTER((0,0),(1,0),(0,1))", "HYPOT(999,999)", "LEG(3,5)", "CIRCLE((0,0),(2,0),(0,2))",
        "CIRCLE(X²+Y²-X+Y=1)", "REFLECT((1,0),X+Y=2)", "ROTATE((1,2),60)", "ROTATE((3,4),~450,(1,1))",
        "ROTATE((1,0),20)", "DILATE((2,3),1/2,(1,1))",
        # √ as a kernel: its bits in a 32-bit rad, |X|, the squared SOLVE and its
        # sign checks, INTEGRAL's u = aX+b, a root under a root refused
        "√(X²)", "√(8X²)", "√(999999X+999999)", "√(X²+2X+1)", "1/(√(X+1)+1)", "abs(~X)",
        "√(X+1)^3", "√(√(2)-X)", "DERIV(√(X+1),X)", "DERIV(abs(X),X)", "TAYLOR(√(X+1),X,2)",
        "LIMIT((√(X+4)-2)/X,X,0)", "LIMIT(X*sin(1/X),X,0)", "LIMIT(abs(X)/X,X,0,1)", "LIMIT(X²*e^(~X),X,1ᴇ99)", "LIMIT(ln(X)/X,X,1ᴇ99)",
        "LIMIT(X^X,X,0,1)", "LIMIT((1+1/X)^X,X,1ᴇ99)", "LIMIT(√(X²+X)-X,X,1ᴇ99)", "LIMIT(sin(X),X,1ᴇ99)",
        "SUM(3^X,X,1,5)", "SUM((~1)^X/X,X,1,6)", "SUM(1/X!,X,0,5)", "SUM(2^X,X,0,N)", "SUM(5(0.9)^X,X,0,1ᴇ99)",
        "SUM(1/(X(X+1)),X,1,1ᴇ99)", "SUM(1/X²,X,1,1ᴇ99)", "SUM(1/X,X,1,1ᴇ99)", "SUM((~1)^X,X,0,1ᴇ99)",
        "LIMIT((√(X+1)-2)/(X-3),X,3)", "INTEGRAL(√(3-2X),X,0,1)", "INTEGRAL(1/√(X+1)+X,X)",
        "INTEGRAL(X√(X+1),X)", "SOLVE(√(X+1)=X,X)", "SOLVE(√(X)=~3,X)", "SOLVE(abs(X-1)=2X,X)",
        "SOLVE(abs(X²-4)=5,X)", "SOLVE(√(X²)=X,X)", "DISTANCE((X,0),(1,0))"]
# DESOLVE calls INTEGRAL, and with it the program is 181 KB: `ds` does not fit the RAM and runs
# only when named (to see its size). desolve.py tests DESOLVE on the calculator, through the app.
DESOLVES = ["DESOLVE(Y'=2Y and Y(0)=3,X,Y)", "DESOLVE(Y'=X/Y and Y(0)=2,X,Y)", "DESOLVE(Y'+Y=sin(X) and Y(0)=1,X,Y)", "DESOLVE(Y''+2Y'+5Y=0 and Y(0)=1 and Y'(0)=0,X,Y)", "DESOLVE(Y''+3Y'+2Y=X²+e^(X)+sin(X),X,Y)", "DESOLVE(Y''-Y=Xe^(X),X,Y)"]
DEGREE = ["TOEXP(sin(X))", "TEXPAND(sin(3θ))", "TOLN(log(X))",    # MODE DEGREE, once each
          "DERIV(sin(X))", "DERIV(e^(X))", "CENTRALDIFF(cos(X),X,1)", "INTEGRAL(sin(X),X)"]
SIDE = ['PARTFRAC', 'DISTANCE', 'SLOPE', 'PARALLEL', 'PERPENDICULAR', 'INTERSECT', 'REFLECT', 'MIDPOINT', 'LINE', 'PERPBISECTOR',
        'PARTITION', 'AREA', 'PERIMETER', 'CENTROID', 'CIRCUMCENTER', 'ORTHOCENTER', 'INCENTER', 'HYPOT', 'LEG', 'CIRCLE', 'ROTATE',
        'DILATE', 'MDET', 'MINV', 'MRREF', 'MTRANS', 'DOTP', 'CROSSP', 'NORM']     # the `side` build runs these
LS = ['LIMIT', 'SUM', 'PRODUCT', 'DOMINANTTERM', 'FMIN', 'FMAX', 'ARCLEN']     # the `ls` build runs these
CALC = ['DERIV', 'DERIVAT', 'TANGENTLINE', 'NORMALLINE', 'CENTRALDIFF', 'TAYLOR', 'IMPDIF', 'INTEGRAL', 'SERIES']    # an entry with one of these is tried on `int` first
# name: the engine.c flags of its build, host reference and calculator alike (see engine.c, NOSIDE)
SPLITS = {'alg': '-DNODESOLVE -DNOSIDE -DNOCALC',
          'int': '-DNODESOLVE -DNOSIDE -DNOLS -DNOALG',
          'ls': '-DNODESOLVE -DNOSIDE -DNOINT -DNOALG',
          'side': '-DNODESOLVE -DNOCALC -DNOALG',
          'ds': '-DNOSIDE -DNOLS -DNOALG'}
LIMIT = 150000                        # program bytes: 147 KB ran, 157 KB never started
def inls(t):
    """t starts with one of LS, or is steps( of one"""
    st = cn('STEPS') + b'\x10'
    t = t[len(st):] if t.startswith(st) else t
    return any(t.startswith(cn(c)) for c in LS)


PART = 1200                           # vector bytes per program: see main()
CMDS = [cn('EXPAND') + b'\x10', cn('FACTOR') + b'\x10', cn('SOLVE') + b'\x10', cn('DERIV') + b'\x10', cn('POLYROOTS') + b'\x10', cn('CPOLYROOTS') + b'\x10',
        cn('CFACTOR') + b'\x10', cn('POLYCOEFFS') + b'\x10', cn('POLYDEGREE') + b'\x10', cn('COMDENOM') + b'\x10', cn('TCOLLECT') + b'\x10']

# (entry, what Ans is), @ standing for the Ans token: the answer is substituted
# in, so its width and its own limits meet the entry's. A Fraction is the OS's
# own result, a TI real: the BCD decode is new ez80 code.
EDGE_ANS = [("@*3", "4X"), ("@", "4X"), ("@²", "999999X"), ("@^7", "X+1"),
            ("@(@)", "X/7+1/3"), ("@/999999", "999999X"), ("@+@", ""),
            ("2+2", "4X"), ("@-@", "~X³"), ("3@", "X"), ("@^3", "(X+Y+1)^2"),
            ("@X", Fraction(4)), ("@X", Fraction(-1, 4)), ("@X", Fraction(0)),
            ("@X", Fraction(999999)), ("@X^7", Fraction(123, 100000)),
            ("@X", Fraction(1000000)), ("@X", Fraction(1, 1000000)),
            ("@²X", Fraction(-999, 1000)), ("X/@", Fraction(25, 10)),
            ("@+1", "X/(X+1)"), ("1/@", "X/(X+1)"), ("@²", "1/(2X)"),
            # SymCE's Ans is never the OS's: a number is answered, a list refused
            ("@+1", "POLYDEGREE(X³)"), ("@*3", "√8)"), ("@*3", "POLYROOTS(X²-4)"), ("@", "CZEROS(X²+1)"),
            # a function answer is only for a command: its letter-cos read back
            ("TCOLLECT(@)", "TEXPAND(sin(2X))"), ("@*2", "TEXPAND(sin(2X))"),
            ("TOLOGBASE(@,10)", "TOLN(log(X))"),
            # √ and abs( read back from Ans: the kernel is made again
            ("@²", "√(X+1)"), ("@*@", "DISTANCE((X,0),(1,0))"), ("SOLVE(@=2,X)", "√(4X²)")]


def last(a):
    """What the hook keeps at lastAns for Ans = a: tokens, a real, or nothing."""
    if isinstance(a, Fraction):
        return b'\xff' + ti_real(a)
    return bytes([len(a)]) + a


def tok(s):
    out = []
    while s:
        m = re.match(r'([A-Z]+)\(', s)
        if m and m.group(1) in CMDNAMES:       # a command: its lowercase tokens
            out, s = out + list(cn(m.group(1))), s[len(m.group(1)):]
            continue
        n = next((k for k in NAMES if s.startswith(k)), None)
        if n:
            out, s = out + NAMES[n], s[len(n):]
            continue
        c, s = s[0], s[1:]
        out += TOK.get(c, [ord(c)] if c not in '0123456789' else [0x30 + int(c)])
    return bytes(out)


def cases(n, seed):
    rnd = random.Random(seed)
    out = [(tok(e), last(b'')) for e in EDGE]
    out += [(tok(e), last(a if isinstance(a, Fraction) else engine(tok(a)) if a else b''))
            for e, a in EDGE_ANS]
    while len(out) < n:
        r = rnd.random()
        if r < 0.45:
            t = bytes(render(tree(rnd, rnd.randint(1, 4)), rnd))
        elif r < 0.85:
            t = structured(rnd)
        else:
            t = bytes(rnd.choice(ALPHABET) for _ in range(rnd.randint(1, 12)))
        if rnd.random() < 0.15:                  # a command around it
            t = rnd.choice(CMDS) + t + b'\x11'
        if len(t) > MAXLEN:
            continue
        # A quarter use Ans: one of their variables replaced by it, standing
        # for an earlier answer.
        prev = [a for a in map(lambda v: engine(*v), out[-8:]) if a] \
            if rnd.random() < 0.25 else []
        spots = [k for k, b in enumerate(t) if 0x41 <= b <= 0x5B]
        if prev and spots:
            k = rnd.choice(spots)
            out.append((t[:k] + b'\x72' + t[k + 1:], last(rnd.choice(prev))))
        else:
            out.append((t, last(b'')))
    return out


def host(name, flags):
    """Make engine() the host build of engine.c with these flags."""
    ref = os.path.join(HERE, 'engtest', 'engine_cli_' + name)
    if not os.path.exists(ref) or name not in host.built:
        subprocess.run(['cc', '-O2'] + flags.split() + ['-o', ref, os.path.join(ROOT, 'tools/engine_cli.c')],
                       check=True, capture_output=True)
        host.built.add(name)
    if ez80sim._cli:
        ez80sim._cli.stdin.close()
        ez80sim._cli.wait()
    ez80sim.ENGINE_CLI, ez80sim._cli = ref, None
host.built = set()


def vectors(n, seed):
    """{split: [(entry, Ans, mode, the host's answer)]}. Every vector of the four old sets goes to
    one build whose host reference still gives the old set's answer for it, so a command a build
    leaves out cannot pass as SYMCE LIMIT on both sides."""
    # The edge cases in every mode the hook passes: Classic, MathPrint (wider
    # answers fit), and each with MODE ANSWERS: DEC; the rest take turns.
    modes = (0, 0x20, 0x01, 0x21)
    edge = len(EDGE) + len(EDGE_ANS)
    def old():
        return [(t, p, m) for i, (t, p) in enumerate(cases(n, seed))
                for m in (modes if i < edge else (modes[i % 4],))]
    def answers(vecs):
        return [(t, p, m, engine(t, p, m)) for t, p, m in vecs]
    host('noside', '-DNOSIDE -DNOLS')      # what the main set was generated and answered with
    main_ = answers([v for v in old() if not inls(v[0])] + [(tok(t), last(b''), 0x04) for t in DEGREE])
    host('full', '')
    full = old()
    sets = [('main', main_, None),
            ('ls', answers([v for v in full if inls(v[0])]), ['ls']),
            # NORM matches NORMALLINE, which needs DERIV
            ('side', answers([v for v in full if any(v[0].startswith(cn(c)) for c in SIDE)
                              and not v[0].startswith(cn('NORMALLINE'))]), ['side']),
            ('ds', answers([(tok(t), last(b''), m) for t in DESOLVES for m in modes]), ['ds'])]
    refs = {}
    for name, flags in SPLITS.items():
        host(name, flags)
        refs[name] = {(t, p, m): engine(t, p, m) for _, vecs, to in sets
                      for t, p, m, _ in vecs if name in (to or ('alg', 'int'))}
    out = {name: [] for name in SPLITS}
    for label, vecs, to in sets:
        ran = 0
        for t, p, m, a in vecs:
            order = to or (['int', 'alg'] if any(cn(c) + b'\x10' in t for c in CALC) else ['alg', 'int'])
            for name in order:
                b = refs[name][t, p, m]
                if b == a and isinstance(b, Err) == isinstance(a, Err):
                    out[name].append((t, p, m, a))
                    ran += 1
                    break
            else:
                sys.exit("no build gives the old answer: entry %s mode %02x, old %s, %s"
                         % (t.hex(), m, a.hex() or 'refuse',
                            ', '.join('%s %s' % (k, refs[k][t, p, m].hex() or 'refuse') for k in order)))
        assert ran == len(vecs)
        print("%s set: all %d vectors have a build" % (label, len(vecs)))
    return out


def run(split, vecs, opt):
    # an error screen: FF, then the message's length and bytes
    enc = [p + bytes([m, len(t)]) + t
           + (bytes([0xFF, len(a)]) if isinstance(a, Err) else bytes([len(a)])) + a
           for t, p, m, a in vecs]
    # The engine and its vectors are one program, run from free RAM, so the
    # vectors go in parts of under PART bytes, one program each.
    parts, size = [[]], 0
    for i, e in enumerate(enc):
        if size + len(e) >= PART:
            parts, size = parts + [[]], 0
        parts[-1].append(i)
        size += len(e)

    answered = sum(1 for *_, a in vecs if a and not isinstance(a, Err))
    thrown = sum(1 for *_, a in vecs if isinstance(a, Err))
    with_ans = sum(1 for _, p, _, a in vecs if p[0] and a)
    wide = sum(1 for *_, a in vecs if len(a) > 26)
    print("== %s: %d vectors (%d answered by the host build, %d of them through Ans, %d past 26 tokens, "
          "%d error screens), %d bytes in %d parts" % (split, len(vecs), answered, with_ans, wide, thrown,
                                                       sum(map(len, enc)), len(parts)), flush=True)
    env = dict(os.environ, PATH=os.path.expanduser('~/CEdev/bin') + os.pathsep + os.environ['PATH'])
    mk = subprocess.run(['make', '-C', os.path.join(ROOT, 'symce'), '-n', '-W', 'src/engine.c', 'obj/engine.inc'],
                        capture_output=True, text=True).stdout
    cl = next(l for l in mk.split('\n') if 'ez80-clang' in l and 'engine.s' in l)
    es = 'engine_%s.s' % split              # relative to engtest/, as its makefile wants
    subprocess.run(cl.replace('obj/engine/engine.s', os.path.join(HERE, 'engtest', es))
                   .replace('-Oz', '-Oz -DNOSTEPSX ' + SPLITS[split], 1)
                   .replace('src/engine.c', os.path.join(ROOT, 'symce/src/engine.c')), shell=True, check=True, cwd=os.path.join(ROOT, 'symce'))
    env['ENGINE_S'] = es
    for d in ('bin', 'obj'):                # or a bigger split's extra appvars stay behind
        shutil.rmtree(os.path.join(HERE, 'engtest', d), ignore_errors=True)
    deep = biggest = 0
    if 'only' in opt:
        a, b = map(int, opt['only'].split('-'))
        parts = [list(range(a, b + 1))]
    for part in parts:
        blob = b''.join(enc[i] for i in part) + b'\xfe'
        with open(os.path.join(HERE, 'engtest/src/vectors.h'), 'w') as f:
            f.write('/* Generated by tools/emu/engine_device.py -- do not edit. */\n')
            f.write('static const uint8_t vectors[] = {\n')
            for i in range(0, len(blob), 20):
                f.write('    ' + ','.join('0x%02X' % b for b in blob[i:i + 20]) + ',\n')
            f.write('};\n')
        b = subprocess.run(['make', '-C', os.path.join(HERE, 'engtest')], env=env,
                           capture_output=True, text=True)
        if b.returncode:
            sys.exit(b.stdout[-2000:] + b.stderr[-2000:])
        files = tuple(sorted(glob.glob(os.path.join(HERE, "engtest/bin/ENGTEST.8xp*"))))
        size = sum(map(os.path.getsize, files))
        if size > LIMIT:
            sys.exit("%s: ENGTEST is %d bytes, over %d: the calculator will not start it. "
                     "Leave more out of this build (SPLITS)." % (split, size, LIMIT))
        biggest = max(biggest, size)
        # Each '.' is 2s of emulated time; the report says how far it got if short.
        r = screen.read([("report", 0xD0EE40, 46)],
                        keys="apps down enter . clear . " + ("w%s " % opt['ph'] if 'ph' in opt else "") + "L" + " ." * 150,
                        files=files, launch="ENGTEST", lead=False)["report"]
        magic, ran = r[:4], int.from_bytes(r[4:7], 'little')
        bad, first = int.from_bytes(r[7:10], 'little'), int.from_bytes(r[10:13], 'little')
        if magic != b'DONE':
            sys.exit("calculator did not finish: magic %r after %d vectors" % (magic, ran))
        if ran != len(part):
            sys.exit("calculator ran %d of %d vectors" % (ran, len(part)))
        if bad:
            t, _, _, want = vecs[part[first]]
            got = r[14:14 + min(r[13], 26)]
            sys.exit("%d MISMATCHES; first #%d entry %s host %s calculator %s"
                     % (bad, part[first], t.hex(), want.hex() or 'refuse', got.hex() or 'refuse'))
        if int.from_bytes(r[40:43], 'little') > deep:
            deep, at = int.from_bytes(r[40:43], 'little'), vecs[part[int.from_bytes(r[43:46], 'little')]][0]
    # ENGTEST paints from 3,900 bytes below its frame: all of it gone may be an overflow
    print("program: at most %d bytes" % biggest)
    print("stack: at most %d bytes below the caller's frame%s, for %s"
          % (deep, ' (ALL, so maybe more)' if deep >= 3900 else '', at.hex()))
    print("ALL MATCH: the calculator's engine gives the host's bytes for every entry", flush=True)


def main():
    opt = dict(a.split('=') for a in sys.argv[1:] if '=' in a)
    argv = [a for a in sys.argv[1:] if a not in SPLITS and '=' not in a]
    splits = [s for s in SPLITS if s in sys.argv[1:]] or [s for s in SPLITS if s != 'ds']
    if 'only' in opt and len(splits) != 1:
        sys.exit("only= needs one split named")
    n = int(argv[0]) if argv else 960
    seed = int(argv[1]) if len(argv) > 1 else 20260926
    vecs = vectors(n, seed)
    print(', '.join('%s %d' % (s, len(v)) for s, v in vecs.items()), flush=True)
    if 'ds' not in sys.argv[1:] and splits == [s for s in SPLITS if s != 'ds']:
        print("NOT RUN: ds, %d DESOLVE vectors, too big for the calculator's RAM" % len(vecs['ds']))
    failed = []
    for s in splits:
        try:
            run(s, vecs[s], opt)
        except SystemExit as e:
            print("%s FAILED: %s" % (s, e), flush=True)
            failed.append(s)
    if failed:
        print("FAILED: " + ' '.join(failed))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
