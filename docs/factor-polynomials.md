# Factor and expand polynomials on the TI-84 Plus CE

The TI-84 Plus CE has no command that factors a polynomial.
[SymCE](../README.md) adds `factor(` and `expand(` to the home screen, with exact
answers and steps.

![TI-84 Plus CE home screen: factor(X²-5X+6) gives (X-3)(X-2), and solve and integral commands with exact answers](images/ti-84-plus-ce-cas-home-screen.png)

## Factor

```
FACTOR(X²-4)                -> (X-2)(X+2)
FACTOR(X²-5X+6)             -> (X-3)(X-2)
FACTOR(6X²+X-1)             -> (3X-1)(2X+1)
FACTOR(X^4-1)               -> (X-1)(X+1)(X²+1)
FACTOR(X²-Y²)               -> (X-Y)(X+Y)
CFACTOR(X²+1)               -> (X-i)(X+i)
```

`steps(factor(X²-5X+6))` shows how the factors are found, one move per step.

## Expand and simplify

```
EXPAND((X+1)³)              -> X³+3X²+3X+1
(X²+5X+6)/(X²-4)            -> (X+3)/(X-2)
2X+2X                       -> 4X
```

An entry with a variable is simplified without any command: type it and press
ENTER.

## Fractions and long division

```
COMDENOM(1/(X+1)+1/(X-1))   -> 2X/(X²-1)
PARTFRAC(1/(X²-1),X)        -> 1/(2(X-1))-1/(2(X+1))
POLYQUOTIENT(X²,2X+1)       -> X/2-1/4
POLYREMAINDER(X³+2X+1,X²+1) -> X+1
POLYROOTS(X²-2)             -> {-√(2),√(2)}
```

## Prime factors of whole numbers

```
FACTOR(1234567890)          -> 2*3²*5*3607*3803
DIVISORS(12)                -> {1,2,3,4,6,12}
NEXTPRIME(100)              -> 101
```

## More

- [Install SymCE](install.md)
- [Solve equations with steps](solve-equations.md)
- [Derivatives, integrals and limits](calculus.md)
- [Every command, with its limits](USAGE.md)
