---
name: statistics-and-probability
description: Probability and statistics for data science and ML — probability rules, conditional probability and Bayes' theorem, random variables and distributions, expectation, mean/median/mode, variance and standard deviation, covariance and correlation, sampling and the central limit theorem, confidence intervals and the bootstrap, hypothesis tests and effect sizes, multiple testing, and A/B test design, with SciPy and NumPy. Use when interpreting data, quantifying uncertainty, comparing groups, designing experiments, or explaining probabilistic ML concepts.
---

# Statistics and Probability

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Reason correctly about uncertainty: what the data supports, how confident we can be, and when an apparent effect is noise. Every model metric and every A/B test depends on this.

## Scope

**In scope:** probability, distributions, descriptive and inferential statistics, resampling, experiment design.

**Out of scope:** linear algebra and calculus (`mathematics-for-ml`); model evaluation workflows (`model-evaluation`); EDA method (`data-science`).

## When to Use

- "Is this difference significant?", "how many users do we need for the test?", "what's the confidence interval?".
- Explaining Bayes' theorem, base rates, distributions, or why accuracy is misleading on rare events.
- Adding uncertainty to model metrics (`rules/ml-quality.md` ML-22).

## Prerequisites

`numpy`; `pandas` for applied work.

## Learning Objectives

1. Compute conditional probabilities and apply Bayes' theorem with base rates.
2. Choose distributions for counts, proportions, durations and measurements.
3. Summarize data with robust and classical statistics and explain the difference.
4. Build confidence intervals analytically and by bootstrap.
5. Run and interpret hypothesis tests with effect sizes and assumptions.
6. Design an A/B test with power, sample size and stopping rules.

## Core Concepts

**Probability rules.** P(A ∪ B) = P(A) + P(B) − P(A ∩ B); P(A ∩ B) = P(A|B)·P(B); independence means P(A|B) = P(A).

**Bayes' theorem.** P(H|E) = P(E|H)·P(H) / P(E). With a rare condition (base rate 1%), a test with 99% sensitivity and 95% specificity gives P(condition | positive) ≈ 0.01·0.99 / (0.01·0.99 + 0.99·0.05) ≈ 17%. Base rates dominate — the same reason precision collapses for rare-class classifiers.

**Random variables and distributions.**
| Data | Typical model |
|---|---|
| Yes/no per trial | Bernoulli; count of successes in n trials: Binomial |
| Event counts per interval | Poisson (mean = variance); overdispersed: Negative binomial |
| Waiting times | Exponential |
| Sums/averages of many effects | Normal (via CLT) |
| Positive skewed amounts | Log-normal |

**Expectation and variance.** E[X] is the long-run average; Var(X) = E[(X − E[X])²]; standard deviation is in the data's units. Sample variance divides by n − 1 (`ddof=1`).

**Central tendency.** Mean is sensitive to outliers; median is robust; mode for categorical data. Report the median and IQR for skewed data such as revenue.

**Covariance and correlation.** Pearson correlation measures linear association in [−1, 1]; Spearman measures monotonic association using ranks. Neither implies causation; both can be driven by outliers or confounders.

**Sampling and the CLT.** The sampling distribution of the mean approaches normal as n grows, with standard error σ/√n — the basis of most intervals and tests. Heavy tails slow convergence.

**Confidence intervals.** A 95% CI procedure captures the true parameter in 95% of repeated samples; it is not "95% probability the parameter is in this interval" (that is a Bayesian credible interval). The **bootstrap** resamples the data with replacement to approximate the sampling distribution of almost any statistic.

**Hypothesis tests.** The p-value is P(data at least this extreme | null hypothesis true) — not the probability the null is true. Always report the effect size and its interval. Statistical significance ≠ practical significance.

**Multiple testing.** Testing 20 independent nulls at α = 0.05 yields about one false positive by chance. Use Holm/Bonferroni (family-wise error) or Benjamini–Hochberg (false discovery rate).

**Experiment design.** Randomize the unit of analysis; pre-register metric, minimum detectable effect, α, power (often 0.8) and sample size; do not stop early on a significant peek unless using a sequential method.

## Implementation

Bayes for a diagnostic-style alert system:

```python
def posterior(prior: float, sensitivity: float, specificity: float) -> float:
    false_positive_rate = 1 - specificity
    evidence = sensitivity * prior + false_positive_rate * (1 - prior)
    return sensitivity * prior / evidence

print(round(posterior(prior=0.01, sensitivity=0.99, specificity=0.95), 3))   # 0.167
```

Bootstrap confidence interval for any metric:

```python
import numpy as np
from collections.abc import Callable


def bootstrap_ci(y_true: np.ndarray, y_pred: np.ndarray, metric: Callable[[np.ndarray, np.ndarray], float],
                 n_boot: int = 2000, alpha: float = 0.05, seed: int = 0) -> tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    n = len(y_true)
    stats_ = np.empty(n_boot)
    for i in range(n_boot):
        idx = rng.integers(0, n, n)
        stats_[i] = metric(y_true[idx], y_pred[idx])
    lo, hi = np.quantile(stats_, [alpha / 2, 1 - alpha / 2])
    return metric(y_true, y_pred), float(lo), float(hi)
```

Two-proportion test and effect size for an A/B conversion test:

```python
import numpy as np
from scipy import stats

conv_a, n_a = 480, 10_000
conv_b, n_b = 540, 10_000
p_a, p_b = conv_a / n_a, conv_b / n_b
table = np.array([[conv_a, n_a - conv_a], [conv_b, n_b - conv_b]])
chi2, p_value, _, _ = stats.chi2_contingency(table, correction=False)
se = np.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
diff = p_b - p_a
print(f"lift={diff:.4f} (95% CI {diff - 1.96 * se:.4f} to {diff + 1.96 * se:.4f}), p={p_value:.3f}")
```

Sample size per arm for a proportion test (normal approximation):

```python
from scipy.stats import norm

def sample_size_per_arm(p_base: float, mde_abs: float, alpha: float = 0.05, power: float = 0.8) -> int:
    p_new = p_base + mde_abs
    z_a, z_b = norm.ppf(1 - alpha / 2), norm.ppf(power)
    var = p_base * (1 - p_base) + p_new * (1 - p_new)
    return int(np.ceil((z_a + z_b) ** 2 * var / mde_abs**2))

print(sample_size_per_arm(0.048, 0.005))   # users per arm to detect +0.5pp
```

Comparing skewed amounts with a nonparametric test and a robust effect:

```python
a = np.random.default_rng(1).lognormal(3.0, 1.0, 800)
b = np.random.default_rng(2).lognormal(3.1, 1.0, 800)
res = stats.mannwhitneyu(a, b, alternative="two-sided")
print(f"median diff={np.median(b) - np.median(a):.2f}, p={res.pvalue:.3g}")
```

## Advanced Topics

- **Bayesian inference:** priors, posteriors, conjugate Beta–Binomial for conversion rates; credible intervals.
- **Regression for inference** with statsmodels (coefficients, standard errors, robust errors, confounder adjustment).
- **Sequential testing** and always-valid inference for peeking-safe A/B tests.
- **Variance reduction** (CUPED) using pre-experiment covariates.
- **Causal inference** basics: confounding, DAGs, difference-in-differences, propensity scores.
- **Permutation tests** as assumption-light alternatives.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Interpreting p as P(null true) | Explain correctly; report effect size and CI |
| Ignoring base rates | Use Bayes; report precision at realistic prevalence |
| Mean of skewed data as "typical" | Median and IQR |
| t-test on tiny, heavily skewed samples | Nonparametric test or bootstrap |
| Peeking and stopping at the first p < 0.05 | Fixed horizon or sequential methods |
| Many comparisons without correction | Holm or Benjamini–Hochberg |
| Population vs sample std confusion | `ddof=1` for sample estimates |
| Correlation reported as causation | Say "associated with"; design an experiment |

## Best Practices

- Pre-specify hypotheses, metrics and analysis before looking at outcomes.
- Report: estimate, interval, sample size, test used and assumptions.
- Prefer bootstrap intervals for complex metrics (`rules/ml-quality.md` ML-22).

## Performance

- Vectorize bootstrap resampling for large n (draw an index matrix in batches) or reduce `n_boot` after checking stability.
- Use SciPy's vectorized statistical functions instead of loops.

## Security

- Aggregated statistics can still leak information about individuals in small groups; apply minimum group sizes or differential privacy techniques when publishing statistics about people.

## Testing

- Simulation tests: generate data with a known effect and verify the procedure recovers it at the expected rate (coverage of CIs ≈ nominal, false-positive rate ≈ α).
- Seed simulations (`rules/testing.md` TE-32).

## Production

- Experiment platforms log assignment, exposure and metrics per unit; check sample ratio mismatch before analyzing.
- Monitor metric distributions over time; alert on statistically and practically significant shifts.

## Exercises

1. **(Beginner)** Simulate rolling two dice 100,000 times; compare empirical and theoretical distributions of the sum.
2. **(Intermediate)** Verify by simulation that 95% CIs for a mean cover the true mean about 95% of the time for normal and log-normal data at n = 10, 100, 1000.
3. **(Intermediate)** Design an A/B test: baseline 4.8%, MDE 0.5pp, power 0.8 — compute sample size and duration given traffic.
4. **(Advanced)** Show by simulation how peeking daily inflates the false-positive rate; implement a correction.

## Mini Projects

Bootstrap a confidence interval for a model's PR-AUC and compare two models' intervals (Level 5 assignment 4 in `context/learning-path.md`), then apply it in the Level 6 churn classifier.

## Official Documentation

- SciPy stats: https://docs.scipy.org/doc/scipy/reference/stats.html
- statsmodels: https://www.statsmodels.org/stable/
- NumPy random Generator: https://numpy.org/doc/stable/reference/random/index.html

Last verified: listed in `context/official-documentation.md`; SciPy root verified 2026-12-17.

## Related Skills

- `mathematics-for-ml` — linear algebra and calculus companions.
- `model-evaluation` — applying intervals and tests to model metrics.
- `data-science` — using these tools in analysis.
- `numpy` — simulation and vectorized computation.
