# Yubi Engineering Campus Challenge - Problem 1

Deterministic fixed-rate bond valuation with exact decimal arithmetic, coupon schedules, three day-count methods, accrued interest, yield sensitivity, and optional demand sensitivity.

## One-command run

```sh
make run
```

Requires Python 3.9+ and `make`; uses only the Python standard library. No external dependencies or package downloads. For a container build, `docker build -t yubi-bond . && docker run --rm yubi-bond` (base image tag pinned to Python 3.12.8; for cryptographic image immutability, resolve and pin its platform-specific digest before production deployment).

```sh
make test
make benchmark
python3 -m src.main data/sample.json
```

Input is a JSON array. Each bond has `issue`, `maturity`, `settlement` (ISO dates), `coupon_rate`, `frequency` (1, 2, 4, 12), `ytm` (annual nominal decimal), optional `face` (default 100), `day_count` (`ACT/365F`, `ACT/ACT-ISDA`, `30/360-US`), and optional `demand` with `elasticity`, `reference_quantity`, and `price_change`. The output is a JSON array with clean/dirty price, accrued interest, modified duration, convexity, dated cashflows, and optional projected quantity. Numeric outputs are decimal strings. A malformed record produces an indexed error without hiding valid records.

## Calculation and assumptions

The schedule is generated backwards from maturity with end-of-month preservation. An initial short stub is allowed; no business-day adjustment, holiday calendar, callability, floating coupons, credit/default model, or ex-coupon convention is assumed. Settlement on a coupon date excludes that coupon. Coupon amount is `face * annual_coupon_rate * day_count_fraction(period)`; principal is added at maturity. Dirty price discounts each remaining cashflow at `(1 + ytm/frequency) ** (remaining_fraction_of_current_period + later_period_index)`. Accrued interest is earned coupon from period start to settlement; clean = dirty - accrued. Modified duration and convexity are the first and second derivatives of dirty price with respect to annual nominal yield, normalized by dirty price. The demand scenario uses `Q_new = Q_reference * (1 + price_change)^(-elasticity)`; this is a scenario model, not a learned market estimate.

The implementation retains 34 Decimal digits internally. Decimal fractional powers and output arithmetic have rounding error, so numerical identities use tolerance `1e-26`, not exact string equality. Input is trusted only after finite-number, date, frequency, and yield validation. Each request constructs a bounded schedule (at most 1200 periods); independent requests share no mutable pricing state.

## Architecture

`src/engine.py` is a pure valuation core; `src/main.py` handles JSON input/output; `src/benchmark.py` measures warm single-process latency; `tests/` checks analytic cases and invariants. Complexity is O(N) time and O(N) space per bond for N cashflows. Repeated pricing of the same security could cache immutable schedules and coupon amounts, keyed by term-sheet fields, then parallelize independent records across processes. At 10x scale the dominant cost is repeated Decimal fractional exponentiation and schedule construction; cache schedules and vectorize numerical kernels with carefully tested parity thresholds.

## Submission

See `SUBMISSION.md`. Add the actual public GitHub URL, then send your coordinator your name, roll number, selected Problem 1 title, repository URL, and the exact frozen commit SHA before the specified cutoff. A commit cannot literally contain its own SHA, so the final SHA should be supplied in the coordinator message or release metadata after the repository is frozen.
