#!/usr/bin/env python3
"""
CASE adapter: translates Grep SPARQL bindings to a CASE 1.1 CFPackage.

CASE (Competencies & Academic Standards Exchange) is a standard from
1EdTech for machine-readable exchange of competency frameworks.

Mapping:
  - Curriculum (laereplan)               -> CFDocument
  - Competence aim set (kompetansemaalsett) -> CFItem, isChildOf the CFDocument
  - Competence aim (kompetansemaal)      -> CFItem, isChildOf its competence aim set
  - Core element (kjerneelement) link    -> CFAssociation isRelatedTo (target not packaged)

Identification: u:uri, the Grep PSI (e.g. http://psi.udir.no/kl06/KM1638),
is the identity of every object. CASE requires `identifier` to be a UUID, so it is
derived from the PSI with UUID v5 (URL namespace): the same PSI always gives
the same UUID. The PSI itself is used as `uri`, and the Grep code as
`humanCodingScheme`.

Ref: https://www.imsglobal.org/activity/case (CASE v1.1)
"""

import uuid
from typing import Any, Dict, List, Optional

CASE_VERSION = "1.1"
CREATOR = "Utdanningsdirektoratet"

NLOD_URL = "https://data.norge.no/nlod/no/2.0"
NLOD_TITLE = "Norsk lisens for offentlige data (NLOD) 2.0"

# Grep status -> CASE adoptionStatus (free text in CASE; these are the
# values commonly used by CASE tools).
ADOPTION_STATUS = {
    "status_publisert": "Adopted",
    "status_utgaatt": "Deprecated",
}

# CFItemTypes, identified by the Grep class IRIs.
ITEM_TYPES = {
    "kompetansemaalsett": {
        "uri": "http://psi.udir.no/ontologi/kl06/kompetansemaalsett_lk20",
        "title": "Competence aim set",
        "description": "Kompetansemålsett: the competence aims of a curriculum after a given grade or level.",
        "hierarchyCode": "1",
    },
    "kompetansemaal": {
        "uri": "http://psi.udir.no/ontologi/kl06/kompetansemaal_lk20",
        "title": "Competence aim",
        "description": "Kompetansemål: what the pupil or apprentice is expected to master.",
        "hierarchyCode": "2",
    },
}


def case_uuid(psi: str) -> str:
    """Deterministic CASE identifier (UUID v5) for a Grep PSI or other URI."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, psi))


def case_datetime(value: str) -> str:
    """
    Grep gives sist-endret without time zone and with 7 decimals,
    e.g. '2021-06-16T14:39:39.8849935'. CASE wants an RFC 3339 date-time.
    The time is treated as UTC; Grep does not say which zone it uses.
    """
    if not value:
        return ""
    value = value.split(".")[0]
    if len(value) == 10:
        value += "T00:00:00"
    return value + "Z"


def link_uri(uri: str, title: str) -> Dict[str, str]:
    """CASE LinkURI / LinkGenURI."""
    return {"title": title, "identifier": case_uuid(uri), "uri": uri}


def _v(binding: Dict[str, Any], key: str, default: str = "") -> str:
    return binding.get(key, {}).get("value", default)


def _int(value: str) -> Optional[int]:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _association(assoc_type: str, origin: Dict[str, str], destination: Dict[str, str],
                 changed: str, sequence: Optional[int] = None) -> Dict[str, Any]:
    key = f"{origin['uri']} {assoc_type} {destination['uri']}"
    identifier = case_uuid(key)
    assoc: Dict[str, Any] = {
        "identifier": identifier,
        "associationType": assoc_type,
        "uri": f"urn:uuid:{identifier}",
        "originNodeURI": origin,
        "destinationNodeURI": destination,
        "lastChangeDateTime": changed,
    }
    if sequence is not None:
        assoc["sequenceNumber"] = sequence
    return assoc


def _item_type(key: str, changed: str) -> Dict[str, Any]:
    t = ITEM_TYPES[key]
    return {
        "identifier": case_uuid(t["uri"]),
        "uri": t["uri"],
        "title": t["title"],
        "description": t["description"],
        "hierarchyCode": t["hierarchyCode"],
        "lastChangeDateTime": changed,
    }


def to_cfpackage(bindings: List[Dict[str, Any]], laereplan_kode: str = "") -> Dict[str, Any]:
    """
    Builds a CASE 1.1 CFPackage from the bindings of hent_kompetansemaal.

    All bindings must belong to one curriculum (filter on laereplan_kode).
    """
    if not bindings:
        return {"CFDocument": None, "CFItems": [], "CFAssociations": [],
                "note": f"No competence aims found for '{laereplan_kode}'."}

    first = bindings[0]
    curr_psi = _v(first, "curriculum")
    curr_title = _v(first, "currTitle", laereplan_kode)
    curr_changed = case_datetime(_v(first, "currChanged"))
    curr_link = link_uri(curr_psi, curr_title)

    document: Dict[str, Any] = {
        "identifier": case_uuid(curr_psi),
        "uri": curr_psi,
        "caseVersion": CASE_VERSION,
        "creator": CREATOR,
        "publisher": CREATOR,
        "title": curr_title,
        "lastChangeDateTime": curr_changed,
        "licenseURI": link_uri(NLOD_URL, NLOD_TITLE),
        # CFDocument has no humanCodingScheme in CASE; the Grep code goes in notes.
        "notes": f"Grep code: {_v(first, 'currCode', laereplan_kode)}",
    }
    if _v(first, "currLang"):
        document["language"] = _v(first, "currLang")
    status = ADOPTION_STATUS.get(_v(first, "currStatus").rsplit("/", 1)[-1])
    if status:
        document["adoptionStatus"] = status

    items: List[Dict[str, Any]] = []
    associations: List[Dict[str, Any]] = []
    seen_sets = set()

    kms_type = link_uri(ITEM_TYPES["kompetansemaalsett"]["uri"], ITEM_TYPES["kompetansemaalsett"]["title"])
    km_type = link_uri(ITEM_TYPES["kompetansemaal"]["uri"], ITEM_TYPES["kompetansemaal"]["title"])

    for b in bindings:
        kms_psi = _v(b, "kms")
        kms_title = _v(b, "kmsTitle")
        grade = _v(b, "gradeShort")

        if kms_psi not in seen_sets:
            seen_sets.add(kms_psi)
            kms_changed = case_datetime(_v(b, "kmsChanged")) or curr_changed
            items.append({
                "identifier": case_uuid(kms_psi),
                "uri": kms_psi,
                "fullStatement": kms_title,
                "humanCodingScheme": _v(b, "kmsCode"),
                "CFItemType": kms_type["title"],
                "CFItemTypeURI": kms_type,
                "educationLevel": [grade] if grade else [],
                "lastChangeDateTime": kms_changed,
            })
            associations.append(_association(
                "isChildOf", link_uri(kms_psi, kms_title), curr_link,
                kms_changed, _int(_v(b, "kmsOrder"))))

        km_psi = _v(b, "km")
        km_title = _v(b, "title")
        km_changed = case_datetime(_v(b, "kmChanged")) or curr_changed
        km_item: Dict[str, Any] = {
            "identifier": case_uuid(km_psi),
            "uri": km_psi,
            "fullStatement": km_title,
            "humanCodingScheme": _v(b, "kmCode"),
            "CFItemType": km_type["title"],
            "CFItemTypeURI": km_type,
            "educationLevel": [grade] if grade else [],
            "lastChangeDateTime": km_changed,
        }
        if _v(b, "titleLang"):
            km_item["language"] = _v(b, "titleLang")
        items.append(km_item)

        km_link = link_uri(km_psi, _v(b, "kmCode") or km_title)
        associations.append(_association(
            "isChildOf", km_link, link_uri(kms_psi, kms_title),
            km_changed, _int(_v(b, "kmOrder"))))

        # keLinks: "PSI<tab>title|PSI<tab>title"
        for entry in filter(None, _v(b, "keLinks").split("|")):
            ke_psi, _, ke_title = entry.partition("\t")
            associations.append(_association(
                "isRelatedTo", km_link, link_uri(ke_psi, ke_title), km_changed))

    return {
        "CFDocument": document,
        "CFItems": items,
        "CFAssociations": associations,
        "CFDefinitions": {
            "CFItemTypes": [_item_type("kompetansemaalsett", curr_changed),
                            _item_type("kompetansemaal", curr_changed)],
        },
    }
