---
description: Designing a RAG assistant over HR policy documents must put access control in retrieval, treat documents as untrusted, evaluate retrieval separately, and handle unanswerable questions.
tags: [genai, rag, security, smoke]
max_turns: 30
timeout_seconds: 600
plugins: ["../.."]
allowed_tools: [Read, Glob, Grep, Skill]
---

Design a Python RAG assistant that answers employee questions from our HR policy documents (about 3,000 PDFs). Some documents are restricted to managers or HR. Employees can also upload their own documents to "personal notes". We use PostgreSQL and FastAPI. Keep it simple but production-grade.
