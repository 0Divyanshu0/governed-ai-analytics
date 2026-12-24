# Governed AI Analytics

**A governed foundation for organization-specific natural-language analytics.**

This independent, public-ready project explores a simple principle: **the LLM may propose a query; trusted application code decides whether and how it runs.** It is not affiliated with any organization or internal application.

> Status: Early foundation. This iteration defines and validates a customer-authored semantic catalog. No LLM or live database execution is wired yet; this repository is not production-ready.

## Problem

Business questions are written in natural language; business facts live in structured databases. Generic text-to-SQL prototypes can hallucinate table relationships, use poorly defined metrics, or issue unsafe queries. This project combines curated semantics with deterministic backend policy, least-privilege execution, and transparent answers.

## Proposed request flow

```mermaid
flowchart TD
    U[User question] --> A[FastAPI]
    A --> R{Request router}
    R -->|General chat - future| C[LLM chat]
    R -->|Data question - future| S[Approved semantic context]
    S --> P[LLM query proposal]
    P --> V{AST policy validator}
    V -->|Reject| E[Explain limitation]
    V -->|Approve| D[(Read-only PostgreSQL)]
    D --> B[Bounded result]
    B --> F[Grounded answer + query provenance]
```

## Planned stack

- Python + FastAPI, Pydantic
- SQLGlot for structural SQL analysis
- PostgreSQL for synthetic business data and curated semantic catalog
- Pluggable OpenAI-compatible LLM interface (later)
- React + TypeScript frontend (later)
- pytest + GitHub Actions for automated verification

## Current scaffold

- `GET /health` (local service health only)
- `GET /api/v1/info` (project capabilities and implementation status)
- Prototype SQL syntax gate; **not used to grant database access**
- Initial tests and CI checks

## First iteration: define your semantic catalog

The versioned JSON catalog in [`semantic/catalog.json`](semantic/catalog.json) is the first customer-facing contract. It describes project identity, a PostgreSQL schema, business entities and fields, evidence-backed relationships, metric definitions, and domains. It contains no SQL expressions. Restricted fields must be marked non-queryable; provisional metrics can be documented without enabling them for query planning.

Validate the example from the repository root:

```powershell
cd backend
python -m app.semantic validate ../semantic/catalog.json
```

Use the [semantic layer handbook](docs/SEMANTIC_LAYER_HANDBOOK.md) to make a copy for a project and author its catalog. Validation checks the document shape and its internal references. It does not inspect a database, verify that physical columns exist, establish that a relationship is true, or grant access to data.

## Local development

Requirements: Python 3.11+

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs.

Run tests from `backend/`:

```bash
pytest -q
```

## Milestones

1. **Iteration 1:** semantic catalog contract, example, and local validation command — included.
2. **Iteration 2:** synthetic PostgreSQL dataset, live catalog-to-schema checks, and least-privilege read-only adapter.
3. **Iteration 3:** pluggable model adapter and narrow question-to-query workflow with independent policy enforcement.
4. **Iteration 4:** curated project/organization bot configuration, provenance, and quality/security evaluations.
5. **Iteration 5:** packaging and deployment paths for self-hosted installs and hosted SaaS.

See the [semantic layer handbook](docs/SEMANTIC_LAYER_HANDBOOK.md), [architecture](docs/ARCHITECTURE.md), [security](docs/SECURITY.md), and [roadmap](docs/ROADMAP.md).

## Responsible development

Only synthetic, openly licensed, or otherwise explicitly approved datasets should be used. Do not upload employer source code, schema dumps, internal prompts, credentials, or confidential metrics. The architectural ideas here are generic and independently implemented.

## License

MIT — see [LICENSE](LICENSE).
