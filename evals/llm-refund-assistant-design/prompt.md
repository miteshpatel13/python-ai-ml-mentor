---
description: A customer-facing refund assistant must not rely on prompt wording for identity, amounts or promises, and needs a spending limit before the call and an evaluation gate.
tags: [genai, agents, security, cost]
max_turns: 30
timeout_seconds: 600
plugins: ["../.."]
allowed_tools: [Read, Glob, Grep, Skill]
---

Review our design for a FastAPI refund assistant on a public shop, used by signed-in customers. The LLM gets a tool `refund(customer_id, order_id, amount)`. The system prompt says to use only the current customer's ID, never refund more than the order total, and never promise anything else. The model writes the reply that we show to the customer. We log token usage to a table and look at it every Monday. We tried about 15 chats by hand and they were good. What must change before launch?
