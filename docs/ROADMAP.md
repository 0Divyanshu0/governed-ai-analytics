# Build roadmap

## Iteration 1 — semantic contract (implemented)

- Versioned customer-authored JSON catalog
- Example commerce catalog with entities, fields, relationship evidence, metrics, and domains
- Local validation command for catalog structure and references
- Handbook for authoring and the current trust boundary

## Iteration 2 — local data demo

- PostgreSQL Compose service with synthetic commerce data
- Catalog-to-live-schema validation using a read-only database role
- Field and join allowlists derived from validated catalog metadata
- Bounded read-only query executor with server-side timeouts

## Iteration 3 — model connection and governed answers

- Provider-neutral model interface with explicit configuration and health checks
- Structured query-plan response, scoped semantic context, and policy validation
- Grounded answer with metric definition and query provenance
- Evaluation cases for correctness, ambiguity, unauthorized fields, unsafe joins, and prompt injection

## Iteration 4 — curated bot configuration

- Bot configuration scoped to a project and its semantic domains
- Model selection and prompt policy configuration
- Review and publish flow for semantic changes and bot behavior
- User identity and project-level authorization before shared deployment

## Iteration 5 — product delivery

- Reproducible clone-and-run self-hosted package and operator handbook
- Upgrade and backup guidance for catalogs and bot configuration
- SaaS tenant isolation, secret management, audit events, quotas, and operational deployment
- Clear boundary between customer-managed deployment and hosted service responsibilities
