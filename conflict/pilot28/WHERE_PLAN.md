# Where does Opus's compression sit? (descriptive, pre-specified before any Pilot 28 data)

Written 2026-11-26 08:10 UTC, after collection had begun but before any Pilot 28 data were examined. A reviewer asked whether the slope > 1 comes from capping obvious cases at about 0.93–0.95 (a ceiling hedge) or from compression across the whole range. `where.py` will be run once on Pilot 28's clean Opus *named* forecasts (2-sample logit mean, 131 persons). It is descriptive: no test is added to the Holm table.

1. **Reliability table.** Bins of the model's confidence max(q, 1−q): [.5,.6), [.6,.7), [.7,.8), [.8,.9), [.9,1]. Each bin reports its count, mean confidence and hit rate.
2. **Slope without the top bin.** The symmetric slope excluding persons with confidence ≥ 0.9.
3. **Slope without "obvious" items.** Excludes persons whose two years differ by ≥ 50 years (one is implausible) or in exactly one digit (a typo), together and separately. The remaining slopes are reported with bootstrap CIs.
4. **Reading, fixed now.** If the slope stays above 1 (CI excluding 1) in 2 and 3, the compression is not just a ceiling hedge. If it falls to about 1, the paper says the underconfidence is concentrated in obvious cases.
