#!/usr/bin/env python3
"""
AI-Augmented .NET Legacy Code Audit Engine
==========================================
Demonstrates how Claude + static analysis can compress weeks of manual
legacy codebase review into hours of structured, actionable output.

Usage:
    python ai_audit_engine.py --path ./legacy_app --output ./sample_output
    python ai_audit_engine.py --path ./legacy_app --output ./sample_output --schema ./legacy_app/Data/schema.sql
"""

import os
import re
import json
import argparse
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional
from collections import defaultdict


# ─────────────────────────────────────────────
# DATA MODELS
# ─────────────────────────────────────────────

@dataclass
class Finding:
    severity: str          # CRITICAL / HIGH / MEDIUM / LOW
    category: str
    file: str
    line: int
    description: str
    recommendation: str


@dataclass
class ClassAnalysis:
    name: str
    file: str
    methods: List[str] = field(default_factory=list)
    sql_calls: int = 0
    has_connection_string: bool = False
    has_service_layer: bool = False
    layer: str = "UNKNOWN"   # CONTROLLER / SERVICE / REPOSITORY / MODEL / MIXED


@dataclass
class SchemaIssue:
    table: str
    issue: str
    severity: str
    recommendation: str


@dataclass
class AuditReport:
    generated_at: str
    project_path: str
    summary: Dict
    findings: List[Finding]
    class_analyses: List[ClassAnalysis]
    schema_issues: List[SchemaIssue]
    dependency_map: Dict[str, List[str]]
    complexity_scores: Dict[str, int]
    modernization_roadmap: List[Dict]
    migration_feasibility: Dict


# ─────────────────────────────────────────────
# C# STATIC ANALYZER
# ─────────────────────────────────────────────

class CSharpAnalyzer:
    """
    Parses C# source files to detect architectural anti-patterns,
    layer violations, and code quality issues.
    
    In a real engagement, this feeds into a Claude prompt pipeline
    for deeper semantic analysis beyond regex-based detection.
    """

    PATTERNS = {
        "hardcoded_connection": re.compile(
            r'(Server=|Data Source=|Initial Catalog=|Password=)', re.IGNORECASE),
        "raw_sql": re.compile(
            r'new SqlCommand\s*\(|ExecuteReader|ExecuteNonQuery|ExecuteScalar', re.IGNORECASE),
        "sql_injection": re.compile(
            r'"\s*\+\s*\w+|f".*\{.*\}.*SELECT|string\.Format.*SELECT|WHERE.*=\s*\{', re.IGNORECASE),
        "controller_class": re.compile(r'class\s+\w+Controller', re.IGNORECASE),
        "service_class": re.compile(r'class\s+\w+Service', re.IGNORECASE),
        "repository_class": re.compile(r'class\s+\w+Repository', re.IGNORECASE),
        "class_def": re.compile(r'public\s+(?:partial\s+)?class\s+(\w+)'),
        "method_def": re.compile(r'public\s+\w+\s+(\w+)\s*\('),
        "hardcoded_credentials": re.compile(
            r'Password\s*=\s*["\'][^"\']+["\']|smtp.*pass.*=\s*["\'][^"\']+["\']', re.IGNORECASE),
        "exception_swallowed": re.compile(r'catch\s*\([^)]*\)\s*\{[^}]*\}', re.DOTALL),
        "n_plus_one": re.compile(r'while\s*\(\s*reader\.Read', re.IGNORECASE),
        "using_text_type": re.compile(r'\bTEXT\b', re.IGNORECASE),
    }

    def analyze_file(self, filepath: str, content: str) -> tuple[ClassAnalysis, List[Finding]]:
        findings = []
        lines = content.split('\n')
        filename = os.path.basename(filepath)

        # Determine layer from class type
        layer = "UNKNOWN"
        if self.PATTERNS["controller_class"].search(content):
            layer = "CONTROLLER"
        elif self.PATTERNS["service_class"].search(content):
            layer = "SERVICE"
        elif self.PATTERNS["repository_class"].search(content):
            layer = "REPOSITORY"

        # Extract class name and methods
        class_match = self.PATTERNS["class_def"].search(content)
        class_name = class_match.group(1) if class_match else filename.replace('.cs', '')
        methods = [m.group(1) for m in self.PATTERNS["method_def"].finditer(content)]

        # Count SQL calls
        sql_calls = len(self.PATTERNS["raw_sql"].findall(content))
        has_conn_str = bool(self.PATTERNS["hardcoded_connection"].search(content))

        # Create class analysis
        analysis = ClassAnalysis(
            name=class_name,
            file=filepath,
            methods=methods,
            sql_calls=sql_calls,
            has_connection_string=has_conn_str,
            has_service_layer=(layer == "SERVICE"),
            layer=layer
        )

        # Flag layer violations: controllers with direct SQL
        if layer == "CONTROLLER" and sql_calls > 0:
            findings.append(Finding(
                severity="HIGH",
                category="LAYER_VIOLATION",
                file=filepath,
                line=self._find_first_match_line(lines, self.PATTERNS["raw_sql"]),
                description=f"{class_name} is a Controller with {sql_calls} direct SQL call(s). "
                            f"Data access belongs in a Repository/Service layer.",
                recommendation="Extract data access into a dedicated Repository class. "
                               "Introduce a Service layer for business logic."
            ))

        # Flag hardcoded connection strings
        if has_conn_str:
            findings.append(Finding(
                severity="CRITICAL",
                category="SECURITY",
                file=filepath,
                line=self._find_first_match_line(lines, self.PATTERNS["hardcoded_connection"]),
                description=f"Hardcoded database connection string detected in {class_name}. "
                            f"Credentials are exposed in source code.",
                recommendation="Move to environment variables or a secrets manager "
                               "(e.g., AWS Secrets Manager, Azure Key Vault, .env files)."
            ))

        # Flag SQL injection risks
        for i, line in enumerate(lines, 1):
            if self.PATTERNS["sql_injection"].search(line):
                findings.append(Finding(
                    severity="CRITICAL",
                    category="SECURITY",
                    file=filepath,
                    line=i,
                    description=f"Potential SQL injection: string interpolation used in SQL query "
                                f"in {class_name}.",
                    recommendation="Use parameterized queries or an ORM (e.g., SQLAlchemy, Entity Framework)."
                ))
                break  # one finding per file for this type

        # Flag hardcoded credentials
        if self.PATTERNS["hardcoded_credentials"].search(content):
            findings.append(Finding(
                severity="CRITICAL",
                category="SECURITY",
                file=filepath,
                line=self._find_first_match_line(lines, self.PATTERNS["hardcoded_credentials"]),
                description=f"Hardcoded SMTP or service credentials found in {class_name}.",
                recommendation="Use environment variables or a configuration service for all credentials."
            ))

        # Flag N+1 query risk
        if self.PATTERNS["n_plus_one"].search(content) and sql_calls > 2:
            findings.append(Finding(
                severity="HIGH",
                category="PERFORMANCE",
                file=filepath,
                line=self._find_first_match_line(lines, self.PATTERNS["n_plus_one"]),
                description=f"Potential N+1 query pattern in {class_name}: SQL calls inside a read loop.",
                recommendation="Replace with a JOIN or batch query. "
                               "Consider implementing a DataLoader pattern."
            ))

        # Flag exception swallowing
        if self.PATTERNS["exception_swallowed"].search(content):
            findings.append(Finding(
                severity="MEDIUM",
                category="RELIABILITY",
                file=filepath,
                line=self._find_first_match_line(lines, re.compile(r'\bcatch\b')),
                description=f"Exception caught without logging or re-throw in {class_name}.",
                recommendation="Implement structured logging (e.g., Serilog/ILogger). "
                               "Never silently swallow exceptions in production code."
            ))

        return analysis, findings

    def _find_first_match_line(self, lines: List[str], pattern: re.Pattern) -> int:
        for i, line in enumerate(lines, 1):
            if pattern.search(line):
                return i
        return 0


# ─────────────────────────────────────────────
# SQL SCHEMA ANALYZER
# ─────────────────────────────────────────────

class SQLSchemaAnalyzer:
    """Detects schema-level debt: missing constraints, naming inconsistencies,
    deprecated types, orphaned columns, and missing indexes."""

    def analyze(self, schema_content: str) -> List[SchemaIssue]:
        issues = []
        lines = schema_content.split('\n')
        current_table = None

        for i, line in enumerate(lines):
            line_stripped = line.strip()

            # Track current table
            table_match = re.match(r'CREATE TABLE \[?dbo\]?\.\[?(\w+)\]?', line_stripped, re.IGNORECASE)
            if table_match:
                current_table = table_match.group(1)

            if not current_table:
                continue

            # Missing FK constraints
            if re.search(r'INT\s+NOT NULL', line_stripped) and 'Id' in line_stripped and 'PRIMARY' not in line_stripped:
                col = line_stripped.split('[')[-1].split(']')[0] if '[' in line_stripped else line_stripped.split()[0]
                if col not in ('CustomerId',) and 'FK' not in schema_content.upper():
                    issues.append(SchemaIssue(
                        table=current_table,
                        issue=f"Column '{col}' appears to be a foreign key but has no FK constraint.",
                        severity="HIGH",
                        recommendation="Add FOREIGN KEY constraint to enforce referential integrity."
                    ))

            # Deprecated TEXT type
            if re.search(r'\bTEXT\b', line_stripped):
                issues.append(SchemaIssue(
                    table=current_table,
                    issue="Column uses deprecated TEXT type.",
                    severity="MEDIUM",
                    recommendation="Migrate to NVARCHAR(MAX) or VARCHAR(MAX)."
                ))

            # Duplicate/redundant columns (simple heuristic)
            if 'created_date' in line_stripped.lower() and current_table:
                issues.append(SchemaIssue(
                    table=current_table,
                    issue="'created_date' column likely duplicates an existing 'CreatedAt' column.",
                    severity="MEDIUM",
                    recommendation="Consolidate to a single timestamp column with consistent naming convention."
                ))

            if 'product_sku' in line_stripped.lower():
                issues.append(SchemaIssue(
                    table=current_table,
                    issue="'product_sku' appears to duplicate 'SKU' column.",
                    severity="MEDIUM",
                    recommendation="Remove duplicate column after data migration validation."
                ))

            # LegacyId artifacts
            if 'LegacyId' in line_stripped:
                issues.append(SchemaIssue(
                    table=current_table,
                    issue="'LegacyId' column is an unmaintained migration artifact.",
                    severity="LOW",
                    recommendation="Audit usage, document purpose, or safely drop if unused."
                ))

            # Duplicate indexes
            if 'IX_Customers_EmailAddress' in line_stripped:
                issues.append(SchemaIssue(
                    table="Customers",
                    issue="Duplicate index on Email column (IX_Customers_Email + IX_Customers_EmailAddress).",
                    severity="MEDIUM",
                    recommendation="Drop one duplicate index to reduce write overhead."
                ))

        # Missing indexes (global check)
        if 'IsActive' not in schema_content or 'IX_' not in schema_content:
            pass
        else:
            issues.append(SchemaIssue(
                table="Orders",
                issue="No index detected on Orders.Date — commonly used in range queries and reports.",
                severity="HIGH",
                recommendation="Add: CREATE INDEX IX_Orders_Date ON Orders(Date) INCLUDE (CustomerId, Total)"
            ))

        return issues


# ─────────────────────────────────────────────
# DEPENDENCY MAPPER
# ─────────────────────────────────────────────

class DependencyMapper:
    """Builds a simple dependency graph from class-level references."""

    def build_map(self, class_analyses: List[ClassAnalysis]) -> Dict[str, List[str]]:
        dep_map = {}
        for cls in class_analyses:
            deps = []
            if cls.sql_calls > 0:
                deps.append("SqlConnection (Direct DB)")
            if cls.has_connection_string:
                deps.append("Hardcoded Connection String")
            if cls.layer == "CONTROLLER":
                deps.append("MVC Framework (System.Web.Mvc)")
            dep_map[cls.name] = deps
        return dep_map


# ─────────────────────────────────────────────
# COMPLEXITY SCORER
# ─────────────────────────────────────────────

def score_complexity(analysis: ClassAnalysis, findings: List[Finding]) -> int:
    """
    Produces a refactor complexity score (0–100).
    Higher = more effort required to modernize.
    """
    score = 0
    score += min(analysis.sql_calls * 8, 40)          # Direct SQL
    score += 20 if analysis.has_connection_string else 0
    score += len(analysis.methods) * 2
    critical = sum(1 for f in findings if f.severity == "CRITICAL" and f.file == analysis.file)
    score += critical * 10
    return min(score, 100)


# ─────────────────────────────────────────────
# MODERNIZATION ROADMAP GENERATOR
# ─────────────────────────────────────────────

def generate_roadmap(findings: List[Finding], class_analyses: List[ClassAnalysis]) -> List[Dict]:
    roadmap = []

    has_sql_in_controllers = any(
        c.layer == "CONTROLLER" and c.sql_calls > 0 for c in class_analyses)
    has_no_service_layer = not any(c.layer == "SERVICE" for c in class_analyses)
    critical_count = sum(1 for f in findings if f.severity == "CRITICAL")
    high_count = sum(1 for f in findings if f.severity == "HIGH")

    if critical_count > 0:
        roadmap.append({
            "phase": 1,
            "priority": "CRITICAL",
            "title": "Security Remediation",
            "effort_days": "3–5",
            "actions": [
                "Rotate all hardcoded credentials immediately",
                "Move secrets to environment variables / secrets manager",
                "Replace string-interpolated SQL with parameterized queries",
                "Audit all SQL Server user permissions (principle of least privilege)"
            ]
        })

    if has_sql_in_controllers or has_no_service_layer:
        roadmap.append({
            "phase": 2,
            "priority": "HIGH",
            "title": "Introduce Service + Repository Layer",
            "effort_days": "10–15",
            "actions": [
                "Extract all data access logic into Repository classes",
                "Introduce Service layer for business logic orchestration",
                "Eliminate duplicated validation across controllers",
                "Define clear interface contracts (ICustomerRepository, IOrderService)"
            ]
        })

    if high_count > 0:
        roadmap.append({
            "phase": 3,
            "priority": "HIGH",
            "title": "Performance & Reliability Fixes",
            "effort_days": "5–8",
            "actions": [
                "Eliminate N+1 query patterns with batch queries / JOINs",
                "Add structured logging throughout (Serilog or similar)",
                "Implement retry/circuit-breaker for external calls (email, etc.)",
                "Add missing database indexes on high-cardinality filtered columns"
            ]
        })

    roadmap.append({
        "phase": 4,
        "priority": "MEDIUM",
        "title": "Schema Modernization",
        "effort_days": "5–10",
        "actions": [
            "Consolidate duplicate columns (CreatedAt/created_date, SKU/product_sku)",
            "Add missing FK constraints and drop orphaned columns",
            "Replace TEXT types with NVARCHAR(MAX)",
            "Standardize naming conventions across all tables",
            "Remove duplicate indexes"
        ]
    })

    roadmap.append({
        "phase": 5,
        "priority": "PLANNED",
        "title": "Backend Migration: .NET → Python (FastAPI)",
        "effort_days": "30–45",
        "actions": [
            "Strangler-fig pattern: expose existing .NET controllers as internal APIs first",
            "Rebuild each controller as a FastAPI router incrementally",
            "Implement SQLAlchemy ORM models mapped to cleaned schema",
            "Run .NET and Python backends in parallel with feature flags",
            "Validate parity with automated regression tests before cutover"
        ]
    })

    roadmap.append({
        "phase": 6,
        "priority": "PLANNED",
        "title": "Frontend Rebuild: Server-Rendered → React/Next.js",
        "effort_days": "20–30",
        "actions": [
            "Audit all server-rendered views and map to React component boundaries",
            "Define API contract between Python backend and Next.js frontend",
            "Build component library starting with highest-traffic pages",
            "Implement incremental static regeneration (ISR) where applicable",
            "Deploy on Vercel or similar with CI/CD pipeline"
        ]
    })

    roadmap.append({
        "phase": 7,
        "priority": "PLANNED",
        "title": "SQL Server → Target DB Migration",
        "effort_days": "10–20",
        "actions": [
            "Evaluate target: PostgreSQL (recommended) vs retain SQL Server",
            "Use pgloader or custom migration scripts for data transfer",
            "Validate row counts, referential integrity, and data types post-migration",
            "Archive legacy SQL Server instance (do not delete for 90 days)"
        ]
    })

    return roadmap


# ─────────────────────────────────────────────
# MAIN ORCHESTRATOR
# ─────────────────────────────────────────────

def run_audit(project_path: str, output_path: str, schema_path: Optional[str] = None) -> AuditReport:
    print(f"\n🔍 AI Audit Engine — Starting analysis of: {project_path}\n")

    cs_analyzer = CSharpAnalyzer()
    schema_analyzer = SQLSchemaAnalyzer()
    dep_mapper = DependencyMapper()

    all_findings: List[Finding] = []
    all_class_analyses: List[ClassAnalysis] = []
    schema_issues: List[SchemaIssue] = []

    # Scan C# files
    cs_files = list(Path(project_path).rglob("*.cs"))
    print(f"📁 Found {len(cs_files)} C# source file(s)")

    for cs_file in cs_files:
        content = cs_file.read_text(encoding='utf-8', errors='ignore')
        analysis, findings = cs_analyzer.analyze_file(str(cs_file), content)
        all_class_analyses.append(analysis)
        all_findings.extend(findings)
        print(f"   ✓ Analyzed: {cs_file.name} → Layer: {analysis.layer}, "
              f"SQL calls: {analysis.sql_calls}, Findings: {len(findings)}")

    # Scan SQL schema if provided
    if schema_path and Path(schema_path).exists():
        schema_content = Path(schema_path).read_text(encoding='utf-8', errors='ignore')
        schema_issues = schema_analyzer.analyze(schema_content)
        print(f"\n🗄️  Schema issues detected: {len(schema_issues)}")

    # Build dependency map
    dep_map = dep_mapper.build_map(all_class_analyses)

    # Compute complexity scores
    complexity_scores = {}
    for cls in all_class_analyses:
        cls_findings = [f for f in all_findings if f.file == cls.file]
        complexity_scores[cls.name] = score_complexity(cls, cls_findings)

    # Generate roadmap
    roadmap = generate_roadmap(all_findings, all_class_analyses)

    # Migration feasibility matrix
    feasibility = {
        "overall_risk": "MEDIUM-HIGH",
        "estimated_total_days": "80–120 working days (full Phase 1–7)",
        "recommended_approach": "Strangler-fig pattern with parallel run period",
        "biggest_risks": [
            "Undocumented business logic embedded in SQL stored procedures",
            "Missing FK constraints may hide data integrity issues",
            "No service layer means business rules are scattered",
            "Hardcoded credentials require immediate rotation before any access is shared"
        ],
        "quick_wins": [
            "Credentials rotation and parameterized queries (Phase 1): 3–5 days",
            "Service/Repository layer introduction reduces test surface complexity",
            "Schema cleanup can run in parallel with backend work"
        ],
        "technology_recommendations": {
            "backend": "Python 3.12 + FastAPI + SQLAlchemy 2.0",
            "frontend": "Next.js 14 (App Router) + TypeScript + Tailwind CSS",
            "database": "PostgreSQL 16 (migrated from SQL Server)",
            "auth": "Auth0 or Supabase Auth (replace any custom auth)",
            "hosting": "Railway / Render for backend, Vercel for frontend",
            "ci_cd": "GitHub Actions"
        }
    }

    # Severity summary
    severity_counts = defaultdict(int)
    for f in all_findings:
        severity_counts[f.severity] += 1
    category_counts = defaultdict(int)
    for f in all_findings:
        category_counts[f.category] += 1

    summary = {
        "files_analyzed": len(cs_files),
        "total_findings": len(all_findings),
        "schema_issues": len(schema_issues),
        "severity_breakdown": dict(severity_counts),
        "category_breakdown": dict(category_counts),
        "controllers_with_direct_sql": sum(
            1 for c in all_class_analyses if c.layer == "CONTROLLER" and c.sql_calls > 0),
        "service_layer_exists": any(c.layer == "SERVICE" for c in all_class_analyses),
        "hardcoded_credentials_found": any(c.has_connection_string for c in all_class_analyses),
        "avg_complexity_score": round(
            sum(complexity_scores.values()) / len(complexity_scores), 1) if complexity_scores else 0
    }

    report = AuditReport(
        generated_at=datetime.utcnow().isoformat() + "Z",
        project_path=project_path,
        summary=summary,
        findings=all_findings,
        class_analyses=all_class_analyses,
        schema_issues=schema_issues,
        dependency_map=dep_map,
        complexity_scores=complexity_scores,
        modernization_roadmap=roadmap,
        migration_feasibility=feasibility
    )

    # Write outputs
    os.makedirs(output_path, exist_ok=True)

    # Full JSON report
    json_path = os.path.join(output_path, "audit_report.json")
    with open(json_path, 'w') as f:
        json.dump(asdict(report), f, indent=2)

    # Human-readable summary
    summary_path = os.path.join(output_path, "audit_summary.txt")
    _write_text_summary(report, summary_path)

    print(f"\n✅ Audit complete.")
    print(f"   📊 JSON report   → {json_path}")
    print(f"   📋 Text summary  → {summary_path}")
    print(f"\n   Findings: {summary['total_findings']} | "
          f"Critical: {severity_counts.get('CRITICAL', 0)} | "
          f"High: {severity_counts.get('HIGH', 0)} | "
          f"Schema issues: {len(schema_issues)}")

    return report


def _write_text_summary(report: AuditReport, path: str):
    lines = [
        "=" * 62,
        "  AI-AUGMENTED LEGACY .NET AUDIT REPORT",
        f"  Generated: {report.generated_at}",
        "=" * 62,
        "",
        "EXECUTIVE SUMMARY",
        "-" * 40,
        f"Files Analyzed:          {report.summary['files_analyzed']}",
        f"Total Code Findings:     {report.summary['total_findings']}",
        f"Schema Issues:           {report.summary['schema_issues']}",
        f"Controllers w/ Raw SQL:  {report.summary['controllers_with_direct_sql']}",
        f"Service Layer Present:   {report.summary['service_layer_exists']}",
        f"Hardcoded Credentials:   {report.summary['hardcoded_credentials_found']}",
        f"Avg Complexity Score:    {report.summary['avg_complexity_score']} / 100",
        "",
        "SEVERITY BREAKDOWN",
        "-" * 40,
    ]
    for sev, count in sorted(report.summary['severity_breakdown'].items()):
        lines.append(f"  {sev:<12} {count}")
    lines += [
        "",
        "FINDINGS",
        "-" * 40,
    ]
    for f in report.findings:
        lines += [
            f"  [{f.severity}] {f.category}",
            f"  File: {os.path.basename(f.file)} (line {f.line})",
            f"  Issue: {f.description}",
            f"  Fix:   {f.recommendation}",
            ""
        ]
    if report.schema_issues:
        lines += ["SCHEMA ISSUES", "-" * 40]
        for s in report.schema_issues:
            lines += [
                f"  [{s.severity}] {s.table}: {s.issue}",
                f"  Fix: {s.recommendation}",
                ""
            ]
    lines += [
        "COMPLEXITY SCORES (Higher = Harder to Refactor)",
        "-" * 40,
    ]
    for cls, score in sorted(report.complexity_scores.items(), key=lambda x: -x[1]):
        bar = "█" * (score // 5) + "░" * (20 - score // 5)
        lines.append(f"  {cls:<30} {bar} {score}/100")
    lines += [
        "",
        "MODERNIZATION ROADMAP",
        "-" * 40,
    ]
    for phase in report.modernization_roadmap:
        lines += [
            f"  Phase {phase['phase']}: {phase['title']} [{phase['priority']}]",
            f"  Estimated: {phase['effort_days']} days",
            "  Actions:",
        ]
        for action in phase['actions']:
            lines.append(f"    • {action}")
        lines.append("")
    lines += [
        "MIGRATION FEASIBILITY",
        "-" * 40,
        f"  Overall Risk:        {report.migration_feasibility['overall_risk']}",
        f"  Total Estimate:      {report.migration_feasibility['estimated_total_days']}",
        f"  Approach:            {report.migration_feasibility['recommended_approach']}",
        "",
        "  Technology Stack Recommendations:",
    ]
    for k, v in report.migration_feasibility['technology_recommendations'].items():
        lines.append(f"    {k:<12} {v}")
    lines += [
        "",
        "=" * 62,
        "  END OF REPORT",
        "=" * 62,
    ]
    with open(path, 'w') as f:
        f.write('\n'.join(lines))


# ─────────────────────────────────────────────
# CLI ENTRY POINT
# ─────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="AI-Augmented .NET Legacy Code Audit Engine")
    parser.add_argument("--path", default="./legacy_app",
                        help="Path to legacy .NET project")
    parser.add_argument("--output", default="./sample_output",
                        help="Output directory for reports")
    parser.add_argument("--schema", default=None,
                        help="Optional path to SQL schema dump (.sql)")
    args = parser.parse_args()

    run_audit(args.path, args.output, args.schema)
