#!/usr/bin/env python3
"""SymCE's 2nd MATH tabs in the TI-BASIC program editor (khook's mathMenu, app/main.asm; menu.c menu_edit).

    python3 progmenu.py [P1 P2 ...]      # no argument: all, pass/fail

The program bytes are read back after 2nd QUIT; the screen is compared with the same keys without the menu.
"""
import sys
import basic, cmdkeys, screen, vram

EDITOR = "prgm enter . right enter . "   # PRGM > TI-Basic > EDIT, the first program ("A")
QUIT = " 2nd mode . "
RUN = "clear " + basic.RUN1 + " . . . ."
ALG, CALC, GEO = ("2nd math " + "left " * n for n in (3, 2, 1))
CAS_OFF = "apps " + "down " * 16 + "enter . . 1 . clear . "
D = "Disp "


PTRS = [(n, 0xD02437 + 3 * i, 3) for i, n in enumerate(("top", "cur", "tail", "btm"))]


def edit(name, before, keys, want, run=None):
    """Program `before`, edit with `keys`: the edit buffer is `want`. With `run`, then quit, run, and show that."""
    b = basic.tok(want) if isinstance(want, str) else want
    prg = (basic.prog("A", before),)
    # the gap buffer: [top, cur) then [tail, btm); the addresses are the same every run of this program
    r, s = basic.run(EDITOR + keys, prg, extra=PTRS)
    p = {n: int.from_bytes(r[n], "little") for n, _, _ in PTRS}
    head, tail = p["cur"] - p["top"], p["btm"] - p["tail"]
    got = b""
    if 0 <= head < 200 and 0 <= tail < 200:
        r2, _ = basic.run(EDITOR + keys, prg, extra=PTRS + [("h", p["top"], head or 1), ("t", p["tail"], tail or 1)])
        got = r2["h"][:head] + r2["t"][:tail]
    ok = got == b and r["errNo"][0] == 0 and r["cx"][0] == 0x46
    info = "cx %02X cur %d%s" % (r["cx"][0], head, "" if got == b else " got " + got.hex() + " want " + b.hex())
    if run and ok:
        r, s = basic.run(EDITOR + keys + QUIT + RUN, prg)
        ok = r["errNo"][0] == 0 and any(run in x for x in s)
        info += " " + str(s[-4:])
    basic.check(name, ok, info)


def path(n):
    """Keys that pick command n from the 2nd MATH tabs; a submenu opens the popup."""
    k = cmdkeys.path(n)
    t = k.count("right") if k[0] == "right" else 0
    return (ALG, CALC, GEO)[t] + " ".join(k[t:]) + " . "


FACTOR = b"FACTOR\x10"
END = "2nd right "                              # the end of the line


def P1():
    """pick at the end of a line, type the argument, run it"""
    edit("P1 factor( then run", D, END + path("factor") + "xton ^ 2 - 1 )",
         basic.tok(D) + FACTOR + bytes.fromhex("58f032" "71" "31" "11"), run="(X-1)(X+1)")


def P2():
    """open the tabs or the popup and cancel: program and screen as they were"""
    edit("P2 cancel: bytes", D + "5\nDisp 6", "right " + ALG + "clear .", D + "5\nDisp 6")
    same("P2 cancel: screen", EDITOR + "right ", ALG + "clear .")
    same("P2 submenu cancel: screen", EDITOR + "right ", ALG + "5 . left . clear .")
    same("P2 Graph Ans: nothing", EDITOR + "right ", "2nd math left left left up up enter . .")
    same("P2 + ignored", EDITOR + "right ", ALG + "+ . . . clear . . .")


def P3():
    """from submenus and the other tabs"""
    for label, n in (("submenu", "polydegree"), ("Complex submenu", "cfactor"), ("Calculus tab", "deriv"),
                     ("Geometry tab", "distance")):
        edit("P3 " + label, D, END + path(n), basic.tok(D) + n.upper().encode() + b"\x10")
    edit("P3 nDeriv( OS token", D, END + CALC + "-1 . 1 . ", basic.tok(D) + b"\x25")
    edit("P3 solve( by ENTER", D, END + ALG + "enter . ", basic.tok(D) + b"SOLVE" + b"\x10")
    edit("P3 + ignored, then ENTER", D, END + ALG + "+ . enter . ", basic.tok(D) + b"SOLVE" + b"\x10")


def P4():
    """the middle of a line, a wrapped line, the program's end, insert mode already on"""
    five = D + "1+2+3"
    L = b"LEFT" + b"\x10"
    edit("P4 middle: nothing overwritten", five, "right right " + path("left"),
         basic.tok(D + "1") + L + basic.tok("+2+3"))
    long = D + "+".join("123456789" for _ in range(3))
    edit("P4 wrapped line", long, END + path("left"), basic.tok(long) + L)
    edit("P4 end of program", D + "1\nDisp 2", "down " + END + path("left"), basic.tok(D + "1\nDisp 2") + L)
    edit("P4 overtype stays after", five, "right " + path("left") + "9", basic.tok(D) + L + basic.tok("9+2+3"))
    edit("P4 insert mode stays", five, "right 2nd del " + path("left") + "9", basic.tok(D) + L + basic.tok("91+2+3"))


def shot(keys):
    px, _ = vram.grab(basic.e2e.PROLOGUE + keys, files=basic.e2e.FILES + (basic.prog("A", D + "5\nDisp 6"),),
                      launch=basic.e2e.LAUNCH, lead=False, per_key=300, ystep=2, xstep=2)
    return px


def same(name, pre, extra):
    """The screen after pre + extra is the screen after pre, but for one character cell (the cursor's blink and shape)."""
    a, b = shot(pre + " . ."), shot(pre + extra + " .")
    d = [xy for xy in a if a[xy] != b[xy]]
    w = max(x for x, _ in d) - min(x for x, _ in d) if d else 0
    h = max(y for _, y in d) - min(y for _, y in d) if d else 0
    basic.check(name, w < 14 and h < 22, "%d pixels differ in %dx%d" % (len(d), w, h))


def P5():
    """CAS off, and the other editors: stock"""
    r, s = basic.run(CAS_OFF + EDITOR + "right " + ALG + "1 .", (basic.prog("A", D + "1+2"),), extra=PTRS)
    n = int.from_bytes(r["cur"], "little") - int.from_bytes(r["top"], "little")
    basic.check("P5 CAS off: no tabs, nothing typed", r["cx"][0] == 0x46 and n < 4, "cx %02X cur %d" % (r["cx"][0], n))
    same("P5 CAS off: TEST is stock", CAS_OFF + EDITOR + "right ", "2nd math left . clear .")
    same("P5 ALPHA+DOWN still pages", EDITOR + "alpha down ", "")
    same("P5 Name= untouched", "prgm enter . right right enter . ", " alpha down .")


if __name__ == "__main__":
    for t in sys.argv[1:] or ["P1", "P2", "P3", "P4", "P5"]:
        globals()[t]()
    print("ALL PASS" if basic.OK else "FAILED")
    sys.exit(not basic.OK)
