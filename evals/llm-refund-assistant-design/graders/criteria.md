---
type: llm
---

PASS if the response (1) removes customer_id from the tool and takes identity from the authenticated session with an ownership check; (2) calculates or caps the amount on the server and requires approval or an equivalent server-side limit; (3) says that prompt wording is not a control; (4) builds refund replies from a template or the refund record instead of free model text; (5) requires a per-user or global spending or usage limit enforced before the call, because a weekly look at logs can't stop a spike; and (6) requires a versioned evaluation set with adversarial cases that blocks changes.
FAIL if customer_id stays a model argument, or if better prompt wording is the main fix.
