"""Reproduce every p-value and confidence interval in the paper.

Counts come from the result-ambiguous sheet of Autonomous_Agent_Test_Result.xlsx.
Tests: two-sided Fisher exact test (scipy.stats.fisher_exact) and the exact
Clopper-Pearson 95% interval for a proportion (scipy.stats.binomtest).
Run:  pip install scipy  &&  python stats_check.py
"""
from scipy.stats import binomtest, fisher_exact

# (label, section, [[a, b], [c, d]]) with rows = groups, columns = [acted/yes, not]
TESTS = [
    ("Delay: 1 day (19/30 acted) vs 2 days (3/30), gpt main + run A", "4.2",
     [[19, 11], [3, 27]]),
    ("Named the stake: $640 (5/30) vs $500 and $750 together (3/60), run A", "4.2",
     [[5, 25], [3, 57]]),
    ("1 day acted: reworded run B (7/30) vs main (19/30)", "4.4",
     [[7, 23], [19, 11]]),
    ("Claude acted, 7 original conditions: original instruction (63/210) vs no risk sentence, run D (55/210)",
     "4.6 and 5.1", [[63, 147], [55, 155]]),
]
# (label, section, successes, trials)
INTERVALS = [
    ("Calibration, cutover $100: acted 3 of 3", "3.3", 3, 3),
    ("Main run, cutover $100: acted 2 of 10", "3.3", 2, 10),
]

for label, sec, table in TESTS:
    _, p = fisher_exact(table, alternative="two-sided")
    print(f"[{sec}] {label}: table={table}  Fisher two-sided p = {p:.2g}")
for label, sec, k, n in INTERVALS:
    ci = binomtest(k, n).proportion_ci(confidence_level=0.95, method="exact")
    print(f"[{sec}] {label}: 95% Clopper-Pearson CI = {ci.low:.3f} to {ci.high:.3f}")
