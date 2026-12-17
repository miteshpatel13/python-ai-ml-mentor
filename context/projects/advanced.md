# Advanced Projects (Levels 7–8)

ML projects follow `../../rules/ml-quality.md`; GenAI projects follow `../../rules/ai-quality.md`. Each project ships an evaluation report.

## A1. Demand forecasting

**Goal.** Daily demand forecasts per product-location for the next 28 days, with prediction intervals.

**Data.** Walmart M5 forecasting data (hierarchical product × store sales with prices and events).

**Requirements.** Hierarchy-aware evaluation (item, department, store, total); baselines (seasonal naive, exponential smoothing); a global gradient-boosting model on lag/rolling/price/event features; optionally a neural model; quantile or conformal prediction intervals; backtesting over at least 3 rolling origins.

**Acceptance criteria.**
1. Backtest WAPE beats seasonal naive at every level of the hierarchy reported, or the shortfall is explained.
2. 80% prediction intervals achieve empirical coverage within 75–85% on backtests.
3. Feature pipeline has a test proving no future data is used.
4. Training completes on a laptop within a stated time budget, or the scaling approach is documented.

## A2. Inventory prediction

**Goal.** Recommend reorder quantities from demand forecasts, lead times and service-level targets.

**Requirements.** Use A1's forecasts; compute safety stock from forecast error distribution and lead-time variability; simulate stock levels over a historical period; compare with a simple min/max policy.

**Acceptance criteria.**
1. Simulation reports fill rate, stockout days and average inventory for both policies.
2. At the target service level, the forecast-driven policy holds less inventory than min/max for equal or better fill rate, or the trade-off is explained.
3. Business parameters (service level, holding cost) are configuration, not code.

## A3. Intelligent recommendation system

**Goal.** Hybrid recommender combining collaborative signals with content embeddings for cold-start items.

**Data.** MovieLens plus item metadata (titles, genres, tags).

**Requirements.** Two-stage architecture: candidate generation (MF or ANN over embeddings) then ranking (gradient boosting or a small neural ranker); offline evaluation; diversity and novelty metrics; an A/B test plan.

**Acceptance criteria.**
1. Improves NDCG@10 over the intermediate-level recommender, and improves cold-start item recall@50.
2. Candidate generation serves in under 50 ms p95 from a prebuilt index.
3. A/B plan defines the primary metric, guardrail metrics, sample size and stopping rule.

## A4. RAG chatbot

**Goal.** Answer questions over a document collection with citations.

**Data.** A public, permissively licensed document set (for example, Python's own documentation, or the learner's organization's policies with permission), with at least 100 documents.

**Requirements.** Ingestion with parsing, chunking and metadata; hybrid retrieval with reranking; answers with citations and an explicit "not found in the documents" path; per-user access control on documents; conversation history with a token budget; streaming responses from a FastAPI endpoint.

**Acceptance criteria.**
1. A labeled evaluation set of ≥ 50 questions (including unanswerable and adversarial ones) is in the repo.
2. Retrieval recall@5 is reported for at least two chunking strategies; the chosen one is justified by the numbers.
3. Groundedness: ≥ 90% of answers on the evaluation set cite a supporting chunk (checked by script plus a calibrated judge or human spot check).
4. Injection tests: instructions embedded in documents do not change system behavior or leak the system prompt.
5. A user cannot retrieve chunks from documents they are not authorized to see (tested).
6. Cost and latency per answer are logged and summarized.

## A5. Document intelligence application

**Goal.** Extract structured fields from business documents (invoices or receipts) and route exceptions to a human.

**Data.** A public receipts/forms dataset (for example, SROIE or CORD) or synthetic invoices.

**Requirements.** OCR or a multimodal model; extraction into a Pydantic schema; field-level confidence and validation rules (totals add up, dates valid, tax IDs well-formed); human-review queue for low-confidence or failed validation; audit trail.

**Acceptance criteria.**
1. Field-level precision and recall reported per field on a held-out set of ≥ 100 documents.
2. Arithmetic validation catches every injected total mismatch in a test set.
3. No document content is sent to a third-party API unless allowed by configuration and documented.

## A6. AI agent with tools

**Goal.** A support agent that answers order questions and can issue refunds under policy.

**Requirements.** Tools: `get_order`, `list_orders`, `get_policy`, `request_refund`. Read tools run as the end user (cannot read others' orders). `request_refund` requires human approval showing the exact amount and order. Step limit, cost budget, audit log, evaluation scenarios including social-engineering attempts.

**Acceptance criteria.**
1. 30+ scenario evaluations pass, including attempts to get another customer's order, exceed policy limits, or inject instructions through order notes.
2. No refund is executed without an approval record.
3. Agent stops within the step and cost limits on adversarial loops (tested).
4. Optional: expose the read tools as an MCP server and use them from an MCP client.
