# Behavioral evals

Each directory is a case for `claude plugin eval`: a `prompt.md` (frontmatter + user prompt) and `graders/` (LLM-judged criteria and a `tool_used` check that the intended skill fired). All cases load only this plugin (`plugins: ["../.."]`), so they prove standalone operation.

| Case | Checks |
|---|---|
| `ml-leakage-review` | Finds target leakage, preprocessing-before-split, random split on panel data, test-set threshold tuning, misleading accuracy |
| `rag-injection-design` | ACL in retrieval, indirect injection controls, retrieval evaluation, citations and not-found path |
| `tutor-mutable-default` | Teaching quality for a TypeScript developer: mechanism, JS comparison, fix, exercise |
| `unsafe-model-loading` | Unsafe deserialization, SSRF, per-request loading, blocking async inference, validation |
| `llm-refund-assistant-design` | Identity from the session, server-side amount and approval, template-built replies, allowance before the call, evaluation gate |
| `ignores-unrelated-request` | Negative control: the plugin does not hijack unrelated requests |

Run (consumes API usage):

```bash
claude plugin eval . --runs 1 --ablation none
```

No baseline results are recorded yet; record the first run's scores here with the date.
