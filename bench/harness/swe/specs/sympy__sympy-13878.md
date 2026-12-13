# stats: precomputed CDFs for continuous distributions where integration fails

- **Status:** approved
- **Date:** 2026-12-10
- **Frozen:** none

## Purpose

Continuous distributions define a PDF and get the CDF by integration, which
often fails: it returns an unevaluated or wrong integral, a float for exact
inputs, raises, or hangs. Like `Normal` and `Uniform` already do, these
distributions need an internal `_cdf` method with the closed-form CDF
(formulas are in the Wikipedia articles the docs link to).

## Scope

- The continuous distributions listed below, in SymPy's continuous random
  variable module.
- Tests built from the examples below, plus a check that the derivative of
  each new CDF matches its PDF numerically at a few points.

**Out:**
- Discrete distributions, and distributions not listed.

## Design

Each example must return the correct exact value (or a closed form that
evaluates to it) quickly:

| Call | Today |
|---|---|
| `cdf(Arcsin("x", 0, 3))(1)` | wrong, non-converging integral; the CDF is an arcsin |
| `cdf(Dagum("x", S(1)/3, S(1)/5, 2))(3)` | hangs; simple closed form |
| `cdf(Erlang("x", 1, 1))(1)` | a float for exact input; CDF uses `lowergamma` |
| `cdf(Frechet("x", S(4)/3, 1, 2))(3)` | hangs; simple closed form |
| `cdf(Gamma("x", 0.1, 2))(3)` | half-evaluated integral; CDF uses `lowergamma` |
| `cdf(GammaInverse("x", S(5)/7, 2))(3)` | hangs; CDF uses `uppergamma` |
| `cdf(Kumaraswamy("x", S(1)/123, 5))(S(1)/3)` | hangs; simple closed form |
| `cdf(Laplace("x", 2, 3))(5)` | unevaluated integral; simple piecewise form |
| `cdf(Logistic("x", 1, 0.1))(2)` | raises; simple closed form |
| `cdf(Nakagami("x", S(7)/3, 1))(2)` | hangs; CDF uses gamma functions |
| `cdf(StudentT("x", 10))(2)` | hangs; CDF uses the hypergeometric function |
| `cdf(UniformSum("x", 5))(2)` | hangs; CDF is a finite sum like the PDF |

Each CDF is a `Piecewise` that is 0 below the support (and 1 above it where
the support is bounded).

## Decisions

- `_cdf` is internal, as for `Normal` and `Uniform`; the public `cdf`
  function is unchanged.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | Each listed example returns the correct CDF value promptly, with tests | test | `swe-test bin/test <test files>` | exit 0 | before merge |
| 2 | The existing tests of the touched areas still pass | test | `swe-test bin/test <test files>` | exit 0 | before merge |
