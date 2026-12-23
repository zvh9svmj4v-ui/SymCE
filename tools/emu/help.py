#!/usr/bin/env python3
"""+ on an item of SymCE's tabs in 2nd MATH: its own help screen (menu.c, menu_help,
reached from the raw key hook), not the OS's, which explains the item's key code.

    python3 help.py [on|off]        (the Evo font's half; both when not given)
    python3 help.py formulas        (only the Formulas menu)

For an Algebra, Calculus and Geometry command (Classic, so the entry reads back through
textShadow): the screen under the help is whole again after CLEAR and after ALPHA, with the
same item highlighted (menuSelected); ENTER types the command; 2nd QUIT goes home; a second +
turns to the formulas and back. A submenu item shows its formulas, or eats the + when it has none. Then once with the Evo font off, which arms a different raw key hook body.

Formulas (the last Algebra item): every topic opens, scrolls to its end, CLEAR is back on the same
topic, and closing the menu leaves the home screen as it was; from the 2nd MATH tab too.
"""
import sys
import screen
import e2e
import cmdkeys

VRAM = 0xD40000
BAND = ("vr", VRAM + 30 * 640, 210 * 640)         # everything under the status bar
TAB = {"alg": "left left left", "calc": "left left", "geo": "left"}
FONT_OFF = "apps " + "down " * 16 + "enter . . 3 . clear . "


def run(keys, pre="", lead="2nd math "):
    r = screen.read([("menu", 0xD00824, 3), ("txt", screen.TEXTSHADOW, screen.COLS * screen.ROWS)],
                    keys=e2e.PROLOGUE + pre + lead + keys, step=1, files=e2e.FILES, launch=e2e.LAUNCH,
                    lead=False, settle=1900, crcs=[BAND])
    return r["vr"], r["menu"], "".join(screen.render(r["txt"]))


fails = 0


def check(ok, what):
    global fails
    print(("ok   " if ok else "FAIL ") + what, flush=True)
    fails += not ok


def case(tab, n, cmd, pre="", label=""):
    open_ = TAB[tab] + " . " + "down " * n
    vr0, menu0, _ = run(open_, pre)
    vr1, menu1, _ = run(open_ + " + . .", pre)
    check(vr1 != vr0 and menu1 == menu0, "%s %s: + draws a screen over the menu" % (label, cmd))
    for key in ("clear", "alpha"):
        vr, menu, _ = run(open_ + " + . . %s . ." % key, pre)
        check(vr == vr0 and menu == menu0, "%s %s: %s puts the menu back as it was" % (label, cmd, key))
    _, menu, txt = run(open_ + " + . . enter . .", pre)
    check(menu[0] == 0 and cmd.lower() in txt.lower(), "%s %s: ENTER types it (%r)" % (label, cmd, txt.strip()[:26]))
    _, menu, txt = run(open_ + " + . . 2nd mode . .", pre)
    check(menu[0] == 0 and cmd.lower() not in txt.lower(), "%s %s: 2nd QUIT goes home" % (label, cmd))


def formulas(open_, what, pre, lead="2nd math "):
    """An item whose formulas do not all fit under its help: + turns the page, + turns it back."""
    vr0, menu0, _ = run(open_, pre, lead)
    vr1, _, _ = run(open_ + " + . .", pre, lead)
    vr2, _, _ = run(open_ + " + . . + . .", pre, lead)
    check(len({vr0, vr1, vr2}) == 3, "%s: + again draws the formulas" % what)
    vr3, _, _ = run(open_ + " + . . + . . down . up . .", pre, lead)
    check(vr3 == vr2, "%s: DOWN then UP is the same page" % what)
    vr3, _, _ = run(open_ + " + . . + . . + . .", pre, lead)
    check(vr3 == vr1, "%s: + turns back to the help" % what)
    vr3, menu3, _ = run(open_ + " + . . + . . down . clear . .", pre, lead)
    check(vr3 == vr0 and menu3 == menu0, "%s: CLEAR puts the menu back as it was" % what)


def submenu(open_, what, pre, sheet=True, lead="2nd math "):
    """A submenu's name: + shows its formulas, CLEAR and ENTER go back; nothing when it has none."""
    vr0, menu0, _ = run(open_, pre, lead)
    vr1, menu1, _ = run(open_ + " + . .", pre, lead)
    check((vr1 != vr0) == sheet and menu1 == menu0, "%s: + %s" % (what, "draws formulas" if sheet else "changes nothing"))
    for key in ("clear", "enter") if sheet else ():
        vr, menu, _ = run(open_ + " + . . %s . ." % key, pre, lead)
        check(vr == vr0 and menu == menu0, "%s: %s puts the menu back as it was" % (what, key))


POP = "alpha down "


def popup_case(path, cmd, pre, label):
    """+ in the ALPHA+DOWN popup (path: keys from the open popup to the item)."""
    run0 = lambda k: run(POP + path + k, pre, "")
    vr0, menu0, _ = run0("")
    vr1, menu1, _ = run0(" + . .")
    check(vr1 != vr0, "%s popup %s: + draws the help screen" % (label, cmd))
    vr, menu, _ = run0(" + . . clear . .")
    check(vr == vr0 and menu == menu0, "%s popup %s: CLEAR is back to the popup, same item, no residue" % (label, cmd))
    vr, _, _ = run0(" + . . alpha . .")
    check(vr == vr0, "%s popup %s: ALPHA is back to the popup" % (label, cmd))
    _, _, txt = run0(" + . . clear . . enter . .")
    check(cmd.lower() in txt.lower(), "%s popup %s: CLEAR then ENTER picks the same item (%r)" % (label, cmd, txt.strip()[:26]))
    _, _, txt = run0(" + . . enter . .")
    check(cmd.lower() in txt.lower(), "%s popup %s: ENTER pastes it (%r)" % (label, cmd, txt.strip()[:26]))
    _, _, txt = run0(" + . . 2nd mode . .")
    check(cmd.lower() not in txt.lower(), "%s popup %s: 2nd QUIT pastes nothing" % (label, cmd))
    home, _, _ = run0(" clear . .")           # the same one level up, no detour
    vr, _, _ = run0(" + . . clear . . clear . .")   # help detour + one level up
    check(vr == home, "%s popup %s: closing it after help leaves the home screen clean" % (label, cmd))


def formula_menu():
    topics = [lab for lab, _ in next(items for title, items in cmdkeys._menus() if title == "Formulas")]
    home, _, txt0 = run(POP + "clear . .", lead="")   # not a bare start: the first ALPHA turns the block cursor into the bar
    top = "up enter . "                          # UP wraps to Formulas, the last Algebra item
    for i, name in enumerate(topics):
        at = POP + top + "down " * i
        end = at + " enter . " + "down " * 50    # more than the longest topic has formulas
        vr0, _, _ = run(at, lead="")
        vr1, _, _ = run(end + ".", lead="")
        check(vr1 != vr0, "formulas %s: ENTER draws the page" % name)
        vr, _, _ = run(end + ". down . .", lead="")
        check(vr == vr1, "formulas %s: DOWN stops at the end" % name)
        vr, _, _ = run(end + ". clear . .", lead="")
        check(vr == vr0, "formulas %s: CLEAR is back to the topic, no residue" % name)
        vr, _, txt = run(end + ". clear . clear . clear . .", lead="")
        check(vr == home and txt == txt0, "formulas %s: closed, the home screen is unchanged" % name)
    for key in ("+", "sin"):                     # + as ENTER; SIN is the 15th item's key
        at = POP + top + "down " * 14
        vr1, _, _ = run(at + " enter . .", lead="")
        vr, _, _ = run(at + " + . ." if key == "+" else POP + top + "sin . .", lead="")
        check(vr == vr1, "formulas: %s opens the same page" % key)
    # the 2nd MATH tab's item: + is eaten, ENTER opens the popup at the topics, nothing is typed
    at = "left left left . up . "
    vr0, menu0, _ = run(at)
    vr, menu, _ = run(at + " + . .")
    check(vr == vr0 and menu == menu0, "formulas tab: + changes nothing")
    _, menu, txt = run(at + " enter . enter . clear . clear . clear . .")
    check(menu[0] == 0 and txt == txt0, "formulas tab: a topic and back out types nothing (%r)" % txt.strip()[:26])


if sys.argv[1:] in ([], ["formulas"]):
    formula_menu()
for label, pre in (("Evo on", ""), ("Evo off", FONT_OFF)):
    if sys.argv[1:] and label != "Evo " + sys.argv[1]:
        continue
    if label == "Evo on":
        case("alg", 0, "SOLVE(", pre, label)
        case("calc", 6, "FMIN(", pre, label)
        case("calc", 14, "DESOLVE(", pre, label)
        case("geo", 9, "PARTITION(", pre, label)
        formulas("left left left . ", "Evo on SOLVE(", pre)
        formulas("right ", "Evo on popup DERIVAT(", pre, POP)
        submenu("left left left . " + "down " * 4, "Evo on Polynomial Tools >", pre)
        submenu("left left left . " + "down " * 9, "Evo on Extract >", pre, False)
        submenu("left left left . " + "down " * 10, "Evo on Matrix >", pre)
    else:
        case("calc", 12, "IMPDIF(", pre, label)
    popup_case("", "SOLVE(", pre, label)                                    # Algebra, first item
    popup_case("down " * 4 + "enter . " + "down " * 8, "PARTFRAC(", pre, label)   # Algebra > Polynomial Tools, last
    popup_case("right " + "down " * 6, "FMIN(", pre, label)                  # Calculus tab
    popup_case("down " * 4 + "enter . " + "down " * 5, "POLYGCD(", pre, label)      # Algebra > Polynomial Tools
    popup_case("right " + "down " * 11 + "enter . down", "SERIES(", pre, label)    # Calculus > Series
    popup_case("left " + "down " * 10 + "enter . " + "down " * 3, "CIRCUMCENTER(", pre, label)  # Geometry > Triangle
    popup_case("math ", "MDET(", pre, label)                                  # Algebra > Matrix
    popup_case("math " + "down " * 6, "NORM(", pre, label)                    # the last one
    submenu("down " * 4, "%s popup Polynomial Tools >" % label, pre, True, POP)
print("ALL PASS" if not fails else "%d FAILED" % fails)
sys.exit(1 if fails else 0)
