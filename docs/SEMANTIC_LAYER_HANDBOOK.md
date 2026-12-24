# Semantic Layer Handbook

This handbook describes the first customer-authored part of Governed AI Analytics: the semantic catalog. The catalog gives the application a reviewed description of physical data and business meaning. It is metadata, not a database permission system.

## Quick start

From the repository root, copy the sample and validate it:

```powershell
Copy-Item semantic/catalog.json semantic/my-project.json
cd backend
python -m app.semantic validate ../semantic/my-project.json
```

Edit the copied JSON using the sections below. The command reports structural and reference errors without connecting to a database.

## Catalog sections

- `catalog_version`: format version. The first supported version is `1`.
- `project`: stable lowercase `id`, display `name`, and optional description.
- `data_source`: currently `postgres` and the physical database `schema` name.
- `entities`: business concepts mapped to physical relations. Each entity declares its row `grain` and fields.
- `relationships`: candidate joins between entity fields. Set `queryable` to `true` only when `verified` is true and `evidence` describes how the relationship was confirmed.
- `metrics`: named business measures with an allowed aggregation, source entity, optional field, grain, filters, and status. No arbitrary SQL expression is accepted.
- `domains`: groups of entities and metrics that can later scope bot context.

## Authoring guidance

1. Start with one user question and the smallest set of entities and fields needed to answer it.
2. Confirm each physical relation and column against the target database schema before marking fields queryable.
3. Describe what each field means and what it does not establish. Record units, time zone, null handling, and source status-code limitations where relevant.
4. State entity grain precisely. Metric grain must match the intended business count or measure.
5. Keep personal, credential, free-text, or otherwise sensitive fields `restricted` and `queryable: false`. Do not add secrets or real customer rows to the catalog.
6. Leave uncertain relationships unverified and non-queryable. A matching identifier name is not evidence of a valid join.
7. Mark metrics `provisional` and non-queryable until their definitions are reviewed. Promote only reviewed definitions to `approved` and `queryable: true`.
8. Validate the file and review the change before using it with a model or database connector.

## Safe example pattern

The example marks customer names restricted and non-queryable. It records order count as queryable, while gross order value remains provisional and disabled because currency and refund rules need confirmation. This illustrates that a concept can be documented before it is safe to answer questions about it.

## What validation means

The validator checks JSON types and allowed values, identifier format, duplicate IDs, entity/field references, relationship evidence requirements, metric-field references, and domain references. It does not connect to PostgreSQL or prove that the catalog matches a live database. It also does not authorize a query. Runtime enforcement must independently check live schema, user/project access, approved joins and fields, and database read-only permissions.

## Current limitations

- Catalogs are JSON files; there is no visual editor, database introspection, approval workflow, version history UI, or tenant storage yet.
- Only PostgreSQL is described by the current format.
- Authentication and organization/project isolation are not implemented.
- No model receives catalog content yet, and no database query is executed by this iteration.

These limits are deliberate iteration boundaries. The next slice should add a synthetic PostgreSQL example and verify a catalog against live schema using a read-only role.
