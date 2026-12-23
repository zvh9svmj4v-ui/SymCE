# Derivatives, integrals and limits on the TI-84 Plus CE

On its own the TI-84 Plus CE does calculus with numbers only: `nDeriv(` and
`fnInt(` give decimals. [SymCE](../README.md) gives the formula, exactly, on the
home screen.

## Derivatives

```
DERIV(X³)                   -> 3X²
DERIV(√(X+1),X)             -> √(X+1)/(2X+2)
```

`steps(deriv(X²sin(X),X))` shows which rule is used at each step.

## Integrals

```
INTEGRAL(X²,X)              -> X³/3
INTEGRAL(X²,X,0,3)          -> 9
INTEGRAL(e^(X)sin(X),X)     -> e^(X)sin(X)/2-e^(X)cos(X)/2
INTEGRAL(1/X²,X,1,1ᴇ99)     -> 1
```

The first form is the antiderivative, without the `+C`. With two ends it is the
definite integral, and `1ᴇ99` stands for infinity. `steps(integral(` shows
u-substitution and integration by parts.

## Limits, sums and series

```
LIMIT(sin(X)/X,X,0)         -> 1
SUM(X²,X,1,N)               -> N³/3+N²/2+N/6
SUM(1/(X(X+1)),X,1,99)      -> 99/100
SERIES(1/sin(X),X,3)        -> 7X³/360+X/6+1/X
```

The Calculus menu also has tangent and normal lines, implicit derivatives, arc
length, Taylor polynomials, and minimum and maximum of a function.

## Differential equations

```
DESOLVE(Y'=2Y,X,Y)          -> Y=Ce^(2X)
```

## Formulas on the calculator

Press **ALPHA**, then **DOWN**, then **UP** and **ENTER** for the Formulas menu.
Its fifteen topics include derivative and integral rules, trig identities and
the unit circle.

![Trig identities on the TI-84 Plus CE: sin²(X)+cos²(X)=1 and three more](images/ti-84-plus-ce-trig-formulas.png)

## More

- [Install SymCE](install.md)
- [Solve equations with steps](solve-equations.md)
- [Factor and expand polynomials](factor-polynomials.md)
- [Every command, with its limits](USAGE.md)
