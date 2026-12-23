# Use a CAS in TI-BASIC programs on the TI-84 Plus CE

With [SymCE](../README.md) installed, a TI-BASIC program can factor, solve,
differentiate and integrate. Write the command straight into the program:

```
FACTOR(X²-1)→Str1
Disp Str1
Disp SOLVE(X²=2,X)
```

- In the program editor, press **2nd MATH**, then LEFT to Alg, Calc or Geo, and
  pick a command. You can also type its name in capitals with ALPHA, then `(`.
- The answer is a string. Store it in a string such as `Str1`, or show it with
  `Disp`.
- Your program is never changed. SymCE runs a hidden copy of it.
- If the last line is a SymCE command, the home screen shows that answer in place
  of `Done`.
- If a command fails, the error screen offers `2:Goto`, which opens the program at
  that command.
- A program over about 8000 bytes, an archived program, or one with very little
  free RAM runs without this feature.

## More

- [Install SymCE](install.md)
- [Every command, with its limits](USAGE.md#ti-basic-programs)
