# Upwork Proposal — AI-Augmented .NET Audit & Modernization

---

## PROPOSAL TEXT

---

You're not looking for someone who "uses AI tools." You're looking for someone who uses them to produce better, faster engineering output than is otherwise possible. That's a meaningful distinction, and I want to address it directly.

I've spent 16+ years inside .NET ecosystems — including large legacy C# MVC applications backed by SQL Server — and the last two years I've rebuilt how I approach audit and migration work by integrating Claude, Cursor, and structured prompt pipelines into my core workflow. Not as autocomplete. As a force multiplier for architectural analysis.

---

**On the audit phase specifically**, here is how I work:

Rather than spending weeks manually reading through code, I run an indexed analysis pipeline that combines static analysis with AI-assisted semantic passes to extract:

- Architectural layer violations (controllers with data access, missing service/repository patterns)
- Dependency graphs and coupling risks
- SQL injection surface area and credential exposure
- Data access pattern inventory (N+1 risks, ad-hoc vs. parameterized queries)
- Schema-level debt (missing FK constraints, duplicate columns, deprecated types, orphaned indexes)
- Business logic distribution map — where are the rules actually living?

The output of Phase 1 is not a vague "the code needs cleanup" memo. It's a structured deliverable:

1. Architecture decomposition diagram
2. Refactor complexity heatmap by component
3. Security findings with file/line references
4. Data layer risk assessment
5. Prioritized 7-phase modernization roadmap
6. Migration feasibility matrix with effort estimates

**Timeline for audit: 7–10 working days** depending on codebase size.

---

**What I'd need from you to start:**

- Read-only repository access
- SQL Server schema dump (or read-only DB access for schema extraction)
- Any existing deployment or architecture notes
- A 30-minute walkthrough of the 2–3 most business-critical user flows

---

**On the rebuild**, my approach is not "rewrite in Python." It's:

- Strangler-fig pattern: expose existing .NET logic as internal APIs first, rebuild each route incrementally in FastAPI behind feature flags
- Parallel run period where both backends serve traffic before cutover
- SQLAlchemy ORM mapped to a modernized schema, with Alembic managing migrations
- SQL Server → PostgreSQL migration with automated validation scripts
- Next.js App Router frontend, decoupled from backend via clean API contracts
- Risk-ordered migration sequence: read-only endpoints first, high-complexity business flows last

---

**I've built a working demo of my audit methodology** — a Python script that ingests legacy C# source files and a SQL schema dump, then produces a structured JSON report, complexity heatmap, and modernization roadmap. It's a simplified version of the pipeline I'd apply to your actual codebase. Happy to walk you through it in an interview.

I work with a small number of clients at a time. If the technical profile of this matches what I described above, I'd like to have a short scoping call.

---

## ANSWER: Proposed approach to audit phase

My audit approach runs in three passes:

**Pass 1 — Structural scan (Day 1–2)**  
Automated analysis of all C# source files: layer detection, SQL call inventory, credential exposure, N+1 pattern detection, dependency graph extraction. Schema analyzed in parallel for constraint gaps, duplicate columns, deprecated types.

**Pass 2 — Semantic analysis with AI assistance (Day 3–6)**  
Findings from Pass 1 feed into Claude prompt pipelines for deeper analysis: business logic inventory (where are the rules embedded?), refactor sequence planning (what's the safest extraction order?), and migration risk classification.

**Pass 3 — Deliverable assembly (Day 7–10)**  
Architecture diagrams, complexity heatmaps, prioritized findings report, and full modernization roadmap with phase estimates.

**From you, I need:**  
Read-only repo access, a schema dump, any deployment notes, and one short workflow walkthrough call.

**Estimated timeline:** 7–10 working days from access grant to full deliverable.
