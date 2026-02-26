# AI-Augmented .NET Legacy Audit Demo

> A working demonstration of how AI-assisted static analysis can compress weeks of legacy .NET codebase review into structured, actionable audit output.

---

## What This Is

This repo demonstrates a real pattern I use for legacy codebase audits: rather than manually reading through code for days, I combine **static analysis tooling** with **Claude-powered semantic analysis pipelines** to produce structured findings fast.

This demo includes:

- **`legacy_app/`** — A mock .NET/C# MVC application with realistic anti-patterns (controllers with raw SQL, hardcoded credentials, N+1 queries, layer violations)
- **`audit_engine/ai_audit_engine.py`** — Python script that analyzes C# files and SQL schema, detects issues, scores complexity, and generates structured reports
- **`sample_output/`** — The actual output the engine produces: JSON report, text summary, and a full Modernization Roadmap

---

## What the Engine Detects

### Code-Level Findings
| Category | What's Detected |
|----------|----------------|
| 🔴 SECURITY | Hardcoded connection strings, SMTP credentials, SQL injection via string interpolation |
| 🔴 ARCHITECTURE | Layer violations (data access in controllers), missing service/repository layers |
| 🟠 PERFORMANCE | N+1 query patterns (SQL calls inside read loops) |
| 🟡 RELIABILITY | Silently swallowed exceptions, non-atomic operations |

### Schema-Level Findings
| Category | What's Detected |
|----------|----------------|
| 🔴 INTEGRITY | Missing foreign key constraints |
| 🟠 PERFORMANCE | Missing indexes on commonly filtered columns |
| 🟡 MAINTENANCE | Duplicate columns, deprecated TEXT types, orphaned artifact columns |
| 🟢 CLEANUP | Duplicate indexes, unmaintained legacy migration columns |

---

## Output

Running the engine produces:

```
sample_output/
├── audit_report.json         # Structured JSON: all findings, class analyses, 
│                             # schema issues, dependency map, complexity scores
├── audit_summary.txt         # Human-readable report with complexity heatmap
└── Modernization_Roadmap.md  # 7-phase modernization plan with estimates
```

---

## How to Run

```bash
# Install (no dependencies beyond stdlib)
python --version  # requires Python 3.10+

# Run audit on the included sample
python audit_engine/ai_audit_engine.py \
  --path ./legacy_app \
  --output ./sample_output \
  --schema ./legacy_app/Data/schema.sql
```

---

## How This Fits Into a Real Engagement

In a real Phase 1 audit, this static analysis is the **first pass**. It surfaces structural patterns automatically. The findings then feed into **Claude prompt pipelines** for deeper semantic analysis:

```
1. Static scan (this engine)
   ↓ produces: class list, SQL patterns, layer map

2. Claude analysis pass
   ↓ prompts: "Given these controller classes and their SQL patterns,
     identify all business rules that are embedded in data access code"
   ↓ produces: business logic inventory

3. Dependency resolution pass
   ↓ prompts: "Given this dependency map, what is the safest extraction
     order for introducing a service layer without breaking existing flows?"
   ↓ produces: refactor sequence plan

4. Schema migration pass
   ↓ prompts: "Given this SQL Server schema and these identified issues,
     generate a PostgreSQL migration script with data transformation steps"
   ↓ produces: migration SQL + validation queries

5. Deliverable assembly
   ↓ produces: full audit report (this demo shows Phase 1 output)
```

This approach typically compresses **2–3 weeks of manual analysis** into **3–5 focused days**.

---

## Sample Output Preview

```
==============================================================
  AI-AUGMENTED LEGACY .NET AUDIT REPORT
==============================================================

EXECUTIVE SUMMARY
----------------------------------------
Files Analyzed:          2
Total Code Findings:     9
Schema Issues:           6
Controllers w/ Raw SQL:  2
Service Layer Present:   False
Hardcoded Credentials:   True
Avg Complexity Score:    90.0 / 100

SEVERITY BREAKDOWN
  CRITICAL     5
  HIGH         3
  MEDIUM       1

COMPLEXITY SCORES
  InvoiceController     ████████████████████░ 94/100  🔴
  CustomerController    █████████████████░░░░ 86/100  🔴
```

---

## About This Demo

This was built to demonstrate AI-augmented legacy audit methodology as part of a proposal for a .NET → Python/React modernization project.

The mock legacy codebase intentionally contains realistic patterns found in production .NET applications from the 2012–2018 era, including:

- Direct ADO.NET SQL calls inside MVC controllers
- Hardcoded credentials (connection strings, SMTP passwords)
- SQL injection vulnerabilities via string interpolation  
- N+1 query patterns
- Exception swallowing
- Schema drift (duplicate columns, missing constraints, deprecated types)

The audit engine demonstrates the **structural analysis layer** of the methodology. The full engagement adds Claude-powered **semantic analysis** on top, enabling the kind of deep architectural understanding that can't be achieved through pattern matching alone.

---

*Stack: Python 3.10+ · No external dependencies · Runs on any OS*
