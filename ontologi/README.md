# Ontology

This directory contains ontology files for grep-mcp-mockup. The files are loaded
into the GraphDB repository `grep-mcp-mockup` in the order specified below.

## Files

| File | Contents |
|---|---|
| `grep_ontologi.ttl` | Normative ontology: classes and properties in the Grep model (LK20) |
| `grep_case_mapping.ttl` | CASE mapping: how Grep is exported as a CASE 1.1 CFPackage (annotations, no OWL equivalences) |

## Graph structure in GraphDB

| Graph | Contents |
|---|---|
| Default graph | Grep JSON-LD dump (already loaded) |
| `urn:graph:grep-ontologi` | `grep_ontologi.ttl` |
| `urn:graph:grep-case-mapping` | `grep_case_mapping.ttl` |

Grep data resides in the default graph and is not modified. Ontology files are loaded
as named graphs so they can be updated independently of the data.
Existing SPARQL queries against the default graph continue to work unchanged, since
GraphDB includes all named graphs in the default graph as a union.

## Load order in GraphDB Workbench

1. Load `grep_ontologi.ttl` with target graph `urn:graph:grep-ontologi`
2. Load `grep_case_mapping.ttl` with target graph `urn:graph:grep-case-mapping`

The Grep JSON-LD dump is already loaded in the default graph — no changes needed there.

## Scope

The ontology is intentionally scoped to the classes and properties relevant
to this project:

**Classes:** `Kompetansemaal`, `Kompetansemaal_lk20`, `Laereplan`, `Laereplan_lk20`,
`Kompetansemaalsett`, `Kompetansemaalsett_lk20`, `Kjerneelement`, `Kjerneelement_lk20`, `Aarstrinn`.
The names follow Udir's ontology (capitals). The data uses lower-case class names
(`u:laereplan_lk20` and so on); they are linked with `owl:equivalentClass` and
`rdfs:subClassOf`, as in the Sandkasse's `grep.ttl`.

**Properties:** `kode`, `tittel`, `kortform`, `tilhoerer-laereplan`,
`tilhoerer-kompetansemaalsett`, `etter-aarstrinn`

## The CASE standard

CASE (Competencies & Academic Standards Exchange) is a standard from
1EdTech (formerly IMS Global) for machine-readable exchange of curricula
and competency standards across systems.

- Specification: https://www.imsglobal.org/activity/case
- Version implemented: CASE 1.1 (REST base path `/ims/case/v1p1`)
- Namespace used here: `https://purl.imsglobal.org/spec/case/v1p0/vocab#`. We have
  not found a published RDF vocabulary for 1.1; the attribute names are mostly the same.
- Identification: the Grep PSI (`u:uri`) is used as `uri`, and `identifier` is a
  UUID v5 derived from it, as CASE requires a UUID.
