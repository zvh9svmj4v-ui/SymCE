# Install a CAS on the TI-84 Plus CE

[SymCE](../README.md) is a free computer algebra system (CAS) that runs as an app
on the TI-84 Plus CE. It needs **OS 5.8.4**: check yours with `2nd MEM`, then `1`.
On any other version the installer stops and writes nothing.

## Steps

1. Download `SYMCE.8xp` and every `SYMCE#.8xv` from the
   [latest release](https://github.com/zvh9svmj4v-ui/SymCE/releases/latest).
   Version 2.0 has 19 files.
2. Send all of them to the calculator's **Archive**. Together they do not fit in
   RAM.
3. Run `prgmSYMCE` through AsmHook. OS 5.8.4 blocks `Asm(`, and AsmHook is one way
   around that. The calculator should say **SymCE app installed. SymCE is ON**.
4. Press **APPS**, then **SymCE**, for the settings.

Installing needs about 1.3 MB of free archive; the app itself is about 823 KB.
Afterwards you can delete the `SYMCE#` files to get space back.

To upgrade, send all the new files, then press APPS, SymCE, 5.

## First things to try

Press **ALPHA**, then **DOWN**, for the menu. `+` on a command shows its help and
the formulas that go with it.

![The SymCE menu on the TI-84 Plus CE, with Algebra, Calculus and Geometry tabs](images/ti-84-plus-ce-cas-menu.png)

## If the installer stops

It checks everything before it deletes or writes, so the calculator is left as it
was.

| Message | What to do |
|---|---|
| Appvar SYMCE2 is missing. | Send every `SYMCE#.8xv` from the same release. |
| Appvar SYMCE2 is from another SymCE build. | The files come from two releases. Send them all again. |
| A SYMCE appvar is damaged | Delete every `SYMCE#` appvar, send the whole set again, then run `prgmSYMCE`. |
| Not enough RAM | Delete or archive variables, then run it again. |
| No blank flash below the last app | Free some archive (2nd MEM, 2), then run it again. |
| SymCE was built for OS 5.8.4 and does not know this one | SymCE does not run on that OS version. |

After a RAM clear, open APPS, then SymCE, and press `1` to turn it back on.

## More

- [Solve equations with steps](solve-equations.md)
- [Factor and expand polynomials](factor-polynomials.md)
- [Derivatives, integrals and limits](calculus.md)
- [Full-screen graphs](full-screen-graph.md)
- [Every message, command and limit](USAGE.md)
