# Problem 1 - High-Precision Bond Pricing Engine

Candidate Name: Arsh Raj  
Institution & Roll Identifier: VIT Bhopal University | 23BAI10379 (verify against your official roll number)  
GitHub Repository Link: https://github.com/arshraj1020/yubi-challenge  
Target Commit Hash: [Provide the frozen SHA in the coordinator submission; a commit cannot contain its own hash]

## 1. Problem Definition

Price fixed-rate bonds reproducibly from dated term sheets and market yield. Expose full cashflow evidence, accrued interest, clean/dirty values, yield sensitivity, and a separate price-demand scenario.

## 2. Solution Approach with Use Case

1. An analyst supplies dated bond terms and yield in a JSON list.
2. The engine validates each record and generates maturity-anchored coupon dates, including an initial stub.
3. It applies the specified day-count convention to calculate each coupon and accrued interest.
4. It discounts remaining cashflows and reports clean/dirty prices, duration, convexity, and optional demand projection.
5. A failed record returns its own error so other valuations continue.

Decimal arithmetic favors auditability over floating-point speed. Backwards schedule generation anchors cashflows to contractual maturity and preserves month-end. Explicit conventions prevent ambiguous implicit market defaults.

## 3. User Interface Design

`make run` evaluates bundled sample data; `python3 -m src.main path/to/input.json` evaluates other batches. JSON decimal strings avoid binary floating point serialization ambiguity. Outputs include dated per-flow present values.

## 4. System Architecture & Technical Approach

The pure core in `src/engine.py` separates domain math from the CLI. For flow C_i at period exponent t_i, P_dirty = sum(C_i / (1+y/f)^t_i). P_clean = P_dirty - accrued. Modified duration = -P'(y)/P; convexity = P''(y)/P. Annual coupon cash amounts use actual contractual year fractions, while yield discounting uses fractional coupon periods. Optional scenario demand is Q_new = Q_ref(1+delta_price)^(-elasticity). Time and memory are O(N) for N remaining cashflows; Python Decimal uses 34-digit working precision.

## 5. Invariants, Concurrency & Edge Conditions

Tests verify par valuation on a coupon date, analytic zero-coupon price, clean/dirty/accrued consistency within 1e-26, decreasing price under rising yield, positive duration and convexity, duration against a finite difference, leap-year day count, month-end schedule, initial stub, settlement exclusion at maturity, and invalid yield/number rejection. Stateless requests allow independent batch evaluation without shared mutable state.

## 6. Empirical Benchmarks & Performance Metrics

On macOS 27.0 arm64, Python 3.9.6, single process, a 10-year semiannual bond with 8 remaining flows, 100 warmups and 1,000 timed valuations: p50 0.402 ms, p95 0.436 ms, p99 0.506 ms; sum-of-per-call-time throughput approximately 2,445 valuations/s. These are local measurements, not a service-level guarantee. Re-run `make benchmark` on the evaluation machine.

## 7. Trade-Off Analysis & Scalability Limits

Decimal fractional powers and recomputed schedules cost CPU. At 10x volume, cache immutable schedules and coupon amounts by term sheet, then partition independent batches across worker processes. Any compiled/vectorized kernel needs parity testing against Decimal values. No holiday calendar, callable cashflows, floating coupons, or market-calibrated demand is claimed.

## 8. AI Assistance Audit Log

OpenAI Codex assisted with implementation, tests, and documentation. Its first discount exponent incorrectly multiplied the remaining-period fraction by coupon frequency, overstating time to the next payment; inspection of the par-price invariant and formula led to removing that multiplier. A strict Decimal equality test also failed because printed values were re-evaluated at a different default precision; the invariant now uses a documented 1e-26 tolerance.
