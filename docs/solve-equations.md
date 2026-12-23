# Solve equations with steps on the TI-84 Plus CE

The TI-84 Plus CE has a numeric solver: it gives one decimal at a time.
[SymCE](../README.md) adds an exact `solve(` command to the home screen, and
`steps(` shows the work, one move per step.

![TI-84 Plus CE screen showing the steps to solve 2X+3=7: subtract 3 from both sides, 2X = 4](images/ti-84-plus-ce-solve-equation-steps.png)

## Step by step

Put the command inside `steps(`. UP and DOWN scroll through the solution, and
CLEAR goes back to the home screen with the answer.

```
steps(solve(2X+3=7,X))
steps(solve(X²-5X+6=0,X))
steps(solve(X²-2X-1=0,X))
```

`steps(` is on **2nd MATH**, in the Algebra tab. It works for linear, quadratic,
absolute value, exponential, logarithmic and trigonometric equations, and for
inequalities.

## Quadratic equations

```
SOLVE(X²-5X+6=0,X)          -> X=2 or X=3
SOLVE(X²=2,X)               -> X=-√(2) or X=√(2)
SOLVE(X²-2X-1=0,X)          -> X=1-√(2) or X=1+√(2)
CSOLVE(X²+2X+5=0,X)         -> X=-1-2i or X=-1+2i
```

`SOLVE` finds the real solutions and `CSOLVE` the complex ones too. With letters,
`SOLVE(AX²+BX+C=0,X)` gives the quadratic formula.

## Systems of equations

Write the equations and the unknowns as two lists:

```
SOLVE({X+Y=3,X-Y=1},{X,Y})            -> X=2 and Y=1
SOLVE({X+Y+Z=6,X-Y=0,Y+Z=5},{X,Y,Z})  -> X=1 and Y=1 and Z=4
SOLVE({XY=6,X+Y=5},{X,Y})             -> X=2 and Y=3 or X=3 and Y=2
```

Linear systems can have up to six unknowns.

## Inequalities

```
SOLVE(2X+3<7,X)             -> X<2
SOLVE(X²-2X-3≤0,X)          -> -1≤X≤3
SOLVE(X²>1 and X<3,X)       -> X<-1 or 1<X<3
```

## Trig, exponential and log equations

```
SOLVE(sin(X)=cos(X),X)      -> X=π/4+πN
SOLVE(2^X=5e^(X),X)         -> X=ln(5)/(ln(2)-1)
```

N is any whole number.

## When there is no exact answer

`NSOLVE` gives one decimal solution. A third argument is a guess, to choose
which one:

```
NSOLVE(X=cos(X),X)          -> X=.7390851332
NSOLVE(X²=2,X,-1)           -> X=-1.414213562
```

## More

- [Install SymCE](install.md)
- [Factor and expand polynomials](factor-polynomials.md)
- [Derivatives, integrals and limits](calculus.md)
- [Every command, with its limits](USAGE.md)
