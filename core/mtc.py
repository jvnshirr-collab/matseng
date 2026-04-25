"""
Mill Test Certificate (MTC) parser and compliance runner.
"""
from __future__ import annotations
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from core.exceptions import ComplianceError, InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class MTCRecord:
    material_name: str
    heat_number: str
    standard_key: str
    yield_mpa: Optional[float] = None
    tensile_mpa: Optional[float] = None
    elongation_pct: Optional[float] = None
    hardness_hv: Optional[float] = None
    charpy_j: Optional[float] = None
    composition: dict[str, float] = field(default_factory=dict)
    thickness_mm: Optional[float] = None


@dataclass
class ComplianceResult:
    passed: bool
    standard_key: str
    heat_number: str
    failures: list[str]
    warnings: list[str]
    details: dict[str, object]


class MTCParser:
    """Parse MTC data from JSON file or dict."""

    def parse_file(self, path: str | Path) -> MTCRecord:
        p = Path(path)
        if not p.exists():
            raise InvalidInputError(f"MTC file not found: {path}")
        with open(p) as f:
            data = json.load(f)
        return self._parse_dict(data)

    def parse_dict(self, data: dict) -> MTCRecord:
        return self._parse_dict(data)

    def _parse_dict(self, d: dict) -> MTCRecord:
        required = ("material_name", "heat_number", "standard_key")
        for r in required:
            if r not in d:
                raise InvalidInputError(f"MTC missing required field: {r}")
        return MTCRecord(
            material_name=d["material_name"],
            heat_number=d["heat_number"],
            standard_key=d["standard_key"],
            yield_mpa=d.get("yield_mpa"),
            tensile_mpa=d.get("tensile_mpa"),
            elongation_pct=d.get("elongation_pct"),
            hardness_hv=d.get("hardness_hv"),
            charpy_j=d.get("charpy_j"),
            composition=d.get("composition", {}),
            thickness_mm=d.get("thickness_mm"),
        )


class MTCComplianceRunner:
    """Check MTC record against a standards library."""

    def __init__(self, standards_library: dict):
        self._lib = standards_library

    def check(self, record: MTCRecord) -> ComplianceResult:
        failures: list[str] = []
        warnings: list[str] = []
        details: dict = {}

        std = self._lib.get(record.standard_key)
        if std is None:
            raise InvalidInputError(
                f"Standard '{record.standard_key}' not in library. "
                f"Import standards.phase2 for Phase 2 standards."
            )

        # Yield check
        if record.yield_mpa is not None and std.min_yield_mpa is not None:
            details["yield_mpa"] = record.yield_mpa
            if record.yield_mpa < std.min_yield_mpa:
                failures.append(
                    f"Yield {record.yield_mpa} MPa < minimum {std.min_yield_mpa} MPa"
                )

        # Tensile check
        if record.tensile_mpa is not None:
            details["tensile_mpa"] = record.tensile_mpa
            if std.min_tensile_mpa and record.tensile_mpa < std.min_tensile_mpa:
                failures.append(
                    f"Tensile {record.tensile_mpa} MPa < minimum {std.min_tensile_mpa} MPa"
                )
            if std.max_tensile_mpa and record.tensile_mpa > std.max_tensile_mpa:
                failures.append(
                    f"Tensile {record.tensile_mpa} MPa > maximum {std.max_tensile_mpa} MPa"
                )

        # Elongation check
        if record.elongation_pct is not None and std.min_elongation_pct is not None:
            details["elongation_pct"] = record.elongation_pct
            if record.elongation_pct < std.min_elongation_pct:
                failures.append(
                    f"Elongation {record.elongation_pct}% < minimum {std.min_elongation_pct}%"
                )

        # Hardness check
        if record.hardness_hv is not None and std.max_hardness_hv is not None:
            details["hardness_hv"] = record.hardness_hv
            if record.hardness_hv > std.max_hardness_hv:
                failures.append(
                    f"Hardness {record.hardness_hv} HV > maximum {std.max_hardness_hv} HV"
                )

        log.info(
            "MTC compliance check",
            heat=record.heat_number,
            standard=record.standard_key,
            passed=len(failures) == 0,
        )
        return ComplianceResult(
            passed=len(failures) == 0,
            standard_key=record.standard_key,
            heat_number=record.heat_number,
            failures=failures,
            warnings=warnings,
            details=details,
        )
