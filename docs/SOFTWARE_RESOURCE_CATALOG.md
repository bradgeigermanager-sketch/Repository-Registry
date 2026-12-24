# External Software Resource Catalogue

## U.S. Census Bureau collection

This catalogue records all ten software entries listed by the U.S. Census Bureau on the source page observed on 2026-12-23:

- https://www.census.gov/data/software.html

Machine-readable records: [census-bureau-software.json](../registry/resources/census-bureau-software.json)  
Record contract: [software-resource.schema.json](../schemas/software-resource.schema.json)

## Scope and interpretation

The entries include software applications, spreadsheet collections, assessment toolkits, and statistical programs. They are not all equivalent kinds of software. The catalogue deliberately distinguishes resource type, capabilities, domains, companions, source-displayed release information, license statements, and maintenance status.

The records are source-derived metadata, not independent evaluations. In particular:

- A source page date is not necessarily a release date.
- "Not stated" does not mean proprietary or open source.
- "Public domain" is recorded only where the reviewed Census Bureau page explicitly says so (CSPro and VPLX).
- Older packages such as PAS, RUP, SPToolkit, and VPLX require compatibility and maintenance checks before adoption.
- A listing does not imply that a package is suitable for a particular workflow or safe to execute.

## Initial capability groupings

| Capability area | Resources |
|---|---|
| Census/survey data collection and processing | CSPro |
| Demographic analysis and population projection | DAPPS, PAS, RUP, SPToolkit |
| Fertility analysis | Proximate Determinants of Fertility Estimation Tool |
| Census and statistical capacity assessment | TAPEC, TASC |
| Complex survey variance estimation | VPLX |
| Time-series seasonal adjustment | X-13ARIMA-SEATS |

## Integration opportunities

1. **Canonical Process Library:** model documented census/survey activities as reusable processes, with preconditions, inputs, outputs, quality checks, and provenance. Do not copy proprietary or unclear-license materials.
2. **State Machine and Heuristics Rules Engine:** represent tool lifecycle and workflow stages (discovered, assessed, approved for use, configured, executed, validated, retired). External execution must be mediated by explicit adapters and permission checks.
3. **Statistical Comparison Toolkit:** use X-13, VPLX, DAPPS, and related methods as candidates for comparative methodology research, not as assumed interchangeable implementations.
4. **Research Papers:** connect each tool to methodology documentation and source publications, preserving the distinction between a software package and the statistical method it implements.
5. **Repository Registry / Graph Explorer:** index resource-to-capability, resource-to-method, resource-to-source, resource-to-dependency, and resource-to-project relationships.

## Adoption checklist

Before any package is used in production, verify its current release, source authenticity, integrity/hash, license and redistribution conditions, platform compatibility, dependency chain, maintenance/security status, input/output formats, methodology assumptions, and reproducibility. Record test evidence and limitations separately from source claims.

## Update procedure

On each catalogue refresh, compare the Census Bureau index and each linked detail page. Add newly listed resources; preserve removed entries with a lifecycle status and observation history; record changed release dates or descriptions as new observations; and never infer a license, maintenance status, or compatibility from absence of information.
