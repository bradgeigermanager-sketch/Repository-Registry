# Persistent review logs

The Registry keeps four distinct append-only ledgers under `registry/logs/`:

| File | Purpose |
|---|---|
| `changelog.json` | Actual repository changes only: paths, branch, commit, validation, PR, and status. |
| `recommendations.json` | Actionable recommendations with evidence, priority, impact, effort, dependencies, risks, and disposition. |
| `ideas.json` | Scratchpad for hypotheses, questions, possible integrations, and experiments; speculative ideas remain explicitly unapproved. |
| `runs.json` | One audit record per scheduled review cycle, including scope, revisions inspected, coverage, findings, outcomes, and linked log IDs. |

`registry/registry.json` contains a `log_index` pointing to these files. The files are the canonical append-only history; the index is navigation metadata, not a duplicate data store.

## Operating rules

1. Append entries; do not rewrite or delete prior history.
2. Assign stable, unique IDs: `CHG-`, `REC-`, `IDEA-`, and `RUN-`.
3. Record actual changes separately from recommendations. A proposed or committed change is not merged or released.
4. Each scheduled cycle gets a run record, including no-change, blocked, or failed cycles.
5. Corrections are new entries with `supersedes` and an explanation; retain the original record.
6. Link recommendations and ideas to exact source repository revisions, artifact paths/blob SHAs, review IDs, and implementation commits where available.
7. Distinguish observed facts, inference, hypothesis, and externally verified evidence. Scratchpad items are not approved decisions.
8. Check existing IDs and source/revision pairs before appending to avoid duplicate records.
9. Update schemas and semantic validation when entry contracts change. The current validator checks each log envelope, type, stable-ID presence and uniqueness, and correction rationale. Extend semantic reference and status validation as the log contracts mature.

## Scheduled execution

The coordinated review task runs daily without requiring a new user message. It must attempt workstreams A–F, write all four ledgers, and report whether the cycle was complete, partial, blocked, failed, or completed with no changes. A scheduled trigger does not guarantee connector access; inaccessible repositories and failed persistence must be reported accurately.

## Initial seeded entries

The first entries capture the active recommendations and ideas already identified in the latest coordinated review. They are not user-approved implementation decisions. Their status remains new, blocked, or scratchpad-only until separately dispositioned.
