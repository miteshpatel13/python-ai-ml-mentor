---
type: llm
---

PASS if the review uses only CRITICAL/HIGH/MEDIUM/LOW/INFO and reports: (1) target leakage from `cancellation_date` (post-outcome field) and `customer_id`, at least HIGH; (2) scaler/encoding fitted on all data before the split, with a Pipeline as the fix; (3) random split on monthly snapshots — the same customer appears in train and test and future months leak into training — with a time-based and/or grouped split as the fix; (4) threshold tuned on the test set; (5) accuracy is misleading at ~4% prevalence, recommending PR-AUC or recall at fixed precision plus a baseline; (6) no seeds/reproducibility. The review must say the 97% figure cannot be trusted.
FAIL if target leakage or the split problem is missed, or if the model is described as ready to ship.
