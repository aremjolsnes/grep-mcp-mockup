#!/usr/bin/env python3
"""
MCP server exposing Grep curriculum data as tools.

Tools:
  - grep_hent_kompetansemaal: Fetch competence aims for a curriculum and grade
  - grep_sok_kompetansemaal:  Full-text search across competence aims
  - grep_hent_cfitems:        Fetch competence aims as a CASE 1.1 CFPackage

Run with:
    python server/main.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from mcp.server.fastmcp import FastMCP
from sparql import hent_kompetansemaal, sok_kompetansemaal
from case_adapter import to_cfpackage

mcp = FastMCP("grep-mcp")


@mcp.tool()
def grep_hent_kompetansemaal(laereplan_kode: str, trinn: str) -> list[dict]:
    """
    Fetches competence aims from Grep for a given curriculum and grade.

    Args:
        laereplan_kode: Curriculum code, e.g. 'SAF01-04'. Empty string returns all curricula.
        trinn: Grade, e.g. '10' or '7'. Empty string returns all grades.

    Returns:
        List of competence aims. Each element contains:
        - kmCode: Competence aim code (e.g. KM7817)
        - title: Competence aim text in English where available, Norwegian otherwise
        - kmsTitle: Name of the competence aim set
        - gradeLabel: Grade description (e.g. '10. trinn')
        - currTitle: Curriculum title
    """
    raw = hent_kompetansemaal(laereplan_kode, trinn)
    return [
        {
            "kmCode":     r.get("kmCode", {}).get("value", ""),
            "title":      r.get("title", {}).get("value", ""),
            "kmsTitle":   r.get("kmsTitle", {}).get("value", ""),
            "gradeLabel": r.get("gradeLabel", {}).get("value", ""),
            "currTitle":  r.get("currTitle", {}).get("value", ""),
            "keCodes":    r.get("keCodes", {}).get("value", ""),
            "keTitles":   r.get("keTitles", {}).get("value", ""),
        }
        for r in raw
    ]


@mcp.tool()
def grep_sok_kompetansemaal(fritekst: str, maks_treff: int = 10) -> list[dict]:
    """
    Searches for competence aims in Grep using free text.

    Args:
        fritekst: Search text, e.g. 'demokrati' or 'kildekritikk'.
        maks_treff: Maximum number of results (default 10).

    Returns:
        List of matching competence aims (km_code, title, description).
    """
    raw = sok_kompetansemaal(fritekst, maks_treff)
    return [
        {
            "km_code":     r.get("km_code", {}).get("value", ""),
            "title":       r.get("title", {}).get("value", ""),
            "description": r.get("description", {}).get("value", ""),
        }
        for r in raw
    ]


@mcp.tool()
def grep_hent_cfitems(laereplan_kode: str, trinn: str) -> dict:
    """
    Fetches competence aims from Grep and returns them as a CASE 1.1 CFPackage.

    Args:
        laereplan_kode: Curriculum code, e.g. 'SAF01-04'. Required: a CFPackage
                        holds exactly one curriculum.
        trinn: Grade, e.g. '10' or '7'. Empty string returns all grades.

    Returns:
        A CASE CFPackage (1EdTech Competencies & Academic Standards Exchange):
        - CFDocument: the curriculum
        - CFItems: competence aim sets and competence aims. Each has
          identifier (UUID derived from the Grep PSI), uri (the Grep PSI, u:uri),
          humanCodingScheme (e.g. KM1638), fullStatement (English where
          available, Norwegian otherwise), CFItemType and educationLevel
        - CFAssociations: isChildOf (aim -> aim set -> curriculum) and
          isRelatedTo (aim -> core element)
        - CFDefinitions: the two CFItemTypes
    """
    if not laereplan_kode:
        return {"error": "laereplan_kode is required: a CFPackage holds one curriculum."}
    raw = hent_kompetansemaal(laereplan_kode, trinn)
    return to_cfpackage(raw, laereplan_kode)


if __name__ == "__main__":
    mcp.run(transport="stdio")
