"""
Standards RAG — Embedded knowledge base with TF-IDF semantic search and structured Q&A.
No API keys required. All knowledge embedded as structured data.
"""
from __future__ import annotations
import re
import math
from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------------------
# Part 1: StandardChunk dataclass
# ---------------------------------------------------------------------------

@dataclass
class StandardChunk:
    standard: str       # e.g. "ASME VIII Div 1"
    clause: str         # e.g. "UG-27(c)(1)"
    title: str
    text: str           # The requirement text (2-5 sentences)
    keywords: list[str]
    formula: Optional[str] = None
    category: str = ""  # "pressure_vessel", "piping", "fatigue", "welding", "inspection", "corrosion"


# ---------------------------------------------------------------------------
# Part 2: STANDARDS_KB — 63 chunks covering ASME VIII, B31.3, IX, API, NACE, BS
# ---------------------------------------------------------------------------

STANDARDS_KB: list[StandardChunk] = [

    # ------------------------------------------------------------------
    # ASME VIII Div 1  (15 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-16(b)",
        title="Minimum thickness",
        text=(
            "The minimum thickness of shells and heads, after forming and regardless of product form "
            "and material, shall not be less than 1/16 in. (1.6 mm) exclusive of any corrosion "
            "allowance."
        ),
        keywords=["minimum", "thickness", "shell", "head", "1/16", "1.6mm"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-22",
        title="Loadings",
        text=(
            "The following loadings shall be considered in designing a pressure vessel: internal or "
            "external design pressure; weight of the vessel; superimposed static reactions from weight "
            "of attached equipment; wind, snow, and seismic reactions; impact reactions; temperature "
            "gradients and differential thermal expansion; abnormal pressures."
        ),
        keywords=["loading", "pressure", "weight", "wind", "seismic", "temperature", "design"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-27(c)(1)",
        title="Cylindrical shells — circumferential stress",
        text=(
            "The required thickness of a cylindrical shell under internal pressure is: "
            "t = P*R / (S*E - 0.6*P), where t is minimum required thickness (in.), P is design "
            "pressure (psi), R is inside radius (in.), S is maximum allowable stress (psi), E is "
            "joint efficiency."
        ),
        keywords=["cylindrical", "shell", "thickness", "internal", "pressure", "formula", "UG-27", "hoop"],
        formula="t = P·R / (S·E − 0.6·P)",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-27(c)(2)",
        title="Cylindrical shells — outside radius basis",
        text=(
            "When the outside radius is used: t = P*Ro / (S*E + 0.4*P), where Ro is the outside "
            "radius. This form is useful when dimensional drawings specify outside diameter rather "
            "than inside diameter."
        ),
        keywords=["cylindrical", "shell", "outside", "radius", "thickness"],
        formula="t = P·Ro / (S·E + 0.4·P)",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-32(d)",
        title="Ellipsoidal heads",
        text=(
            "For ellipsoidal heads with a 2:1 ratio, the required thickness is: "
            "t = P*D / (2*S*E - 0.2*P). For other ratios, use the factor K from Table UG-37. "
            "The 2:1 head is the most common head geometry in pressure vessel fabrication."
        ),
        keywords=["ellipsoidal", "head", "thickness", "2:1", "formula"],
        formula="t = P·D / (2·S·E − 0.2·P)",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-32(f)",
        title="Hemispherical heads",
        text=(
            "The required thickness for a hemispherical head is: t = P*L / (2*S*E - 0.2*P), "
            "where L is the inside spherical radius. For hemispherical heads with E=1.0, this is "
            "approximately half the thickness required for a cylindrical shell."
        ),
        keywords=["hemispherical", "head", "sphere", "thickness"],
        formula="t = P·L / (2·S·E − 0.2·P)",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-99(b)",
        title="Hydrostatic test pressure",
        text=(
            "Vessels shall be subjected to a hydrostatic test pressure that is 1.3 times the maximum "
            "allowable working pressure (MAWP) multiplied by the ratio of the allowable stress at test "
            "temperature to the allowable stress at design temperature: "
            "P_test = 1.3 × MAWP × (S_test/S_design)."
        ),
        keywords=["hydrostatic", "test", "pressure", "1.3", "MAWP", "proof"],
        formula="P_test = 1.3 × MAWP × (S_test / S_design)",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-99(h)",
        title="Pneumatic test",
        text=(
            "A pneumatic test at 1.1 times the MAWP may be substituted for the hydrostatic test only "
            "when the vessel design or support makes filling with water impractical. Pneumatic testing "
            "carries higher risk; appropriate precautions including a relief valve set at 1.1× MAWP "
            "are required."
        ),
        keywords=["pneumatic", "test", "1.1", "MAWP", "gas", "pressure"],
        formula="P_pneumatic = 1.1 × MAWP",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-37",
        title="Reinforcement of openings",
        text=(
            "Openings in shells and formed heads must be reinforced. The required reinforcement area "
            "= d × t_req × F, where d is the finished diameter of the opening, t_req is the required "
            "shell thickness, and F is a correction factor (0.5 for nozzles at 45° or less). The "
            "available reinforcement area within 2d of the nozzle centreline must equal or exceed the "
            "required area."
        ),
        keywords=["reinforcement", "opening", "nozzle", "area"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-45",
        title="Nozzle neck thickness",
        text=(
            "Nozzle necks shall have a minimum thickness not less than the greater of: (a) the minimum "
            "thickness required for pressure, and (b) the minimum thickness of the run pipe or vessel "
            "shell at the nozzle attachment, but not greater than the minimum required thickness plus "
            "6 mm."
        ),
        keywords=["nozzle", "neck", "thickness", "minimum"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UCS-66",
        title="Impact test requirements",
        text=(
            "Carbon and low-alloy steels in Parts UCS shall be impact tested per UG-84 when the "
            "minimum design metal temperature (MDMT) is below the temperature shown in Fig UCS-66, "
            "or when exemption conditions in UCS-66(b) are not met. MDMT exemptions apply based on "
            "material specification, thickness, and reduced design stress."
        ),
        keywords=["impact", "test", "MDMT", "minimum", "temperature", "Charpy", "UCS-66", "toughness"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UW-11",
        title="Radiographic examination",
        text=(
            "Full radiography (100%) is required for Category A and B butt welds in: all pressure "
            "vessels in lethal service, unfired steam boilers, vessels over 38 mm thickness, and "
            "vessels when E=1.0 is used. Spot radiography (10%) permits E=0.85. No radiography "
            "permits E=0.70."
        ),
        keywords=["radiography", "examination", "weld", "RT", "joint", "efficiency", "E=1.0"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-28",
        title="External pressure — shells",
        text=(
            "Cylindrical shells, spherical shells, and formed heads subject to external pressure shall "
            "be designed per the procedure in UG-28 using the external pressure charts in Section II "
            "Part D, Subpart 3. The design accounts for geometric imperfections and buckling."
        ),
        keywords=["external", "pressure", "buckling", "vacuum", "shell"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-125",
        title="Overpressure protection — general",
        text=(
            "All pressure vessels shall be protected by a pressure-relieving device (PRV, PSV, or "
            "rupture disk) preventing pressure from rising more than 10% (16% for fire case, 21% for "
            "multiple devices) above the MAWP. The required relieving capacity shall be calculated "
            "per API 520."
        ),
        keywords=["PRV", "PSV", "relief", "valve", "overpressure", "protection", "rupture", "disk"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="Appendix-2",
        title="Bolted flange connections",
        text=(
            "Rules for the design of bolted flange connections are given in Appendix 2. The design "
            "requires: gasket seating check, operating condition check, bolt load calculation, flange "
            "moment, and flange stress limits. Allowable flange stress equals the allowable design "
            "stress S."
        ),
        keywords=["flange", "bolted", "gasket", "bolt", "nozzle", "connection", "sealing"],
        category="pressure_vessel",
    ),

    # ------------------------------------------------------------------
    # ASME VIII Div 2  (8 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME VIII Div 2",
        clause="4.3.3",
        title="Cylindrical shells",
        text=(
            "The required thickness for a cylindrical shell under internal pressure is: "
            "t = P*R / (S*E - 0.5*P), where the coefficient 0.5 differs from Div 1's 0.6, providing "
            "slightly different results at high P/S ratios. Corrosion allowance is added explicitly."
        ),
        keywords=["cylindrical", "shell", "div2", "thickness"],
        formula="t = P·R / (S·E − 0.5·P)",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 2",
        clause="5.2.2",
        title="Stress categories and limits",
        text=(
            "Stresses are classified as: Pm (general primary membrane), Pb (primary bending), "
            "PL (local primary membrane), Q (secondary), F (peak). Limits: Pm ≤ S, Pm+Pb ≤ 1.5S, "
            "PL ≤ 1.5S, PL+Pb ≤ 1.5S, PL+Pb+Q ≤ 3S (SPS range)."
        ),
        keywords=["stress", "category", "Pm", "Pb", "Q", "limit", "elastic", "analysis", "SPS"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 2",
        clause="4.4",
        title="Design by analysis — elastic",
        text=(
            "The elastic analysis method requires computing stress components using FEA or closed-form "
            "solutions, classifying stresses into ASME categories (Pm, Pb, Q, F), and comparing "
            "against allowable limits from §5.2.2. Integration paths through the thickness are used "
            "for stress linearization."
        ),
        keywords=["design", "analysis", "elastic", "FEA", "stress", "linearization"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 2",
        clause="Table 3-F.1",
        title="Fatigue design curves",
        text=(
            "Section VIII Div 2 provides polished bar fatigue curves for: carbon/low-alloy steel "
            "(Su ≤ 552 MPa), austenitic stainless steel, and high-alloy steel. These curves incorporate "
            "a factor of 2 on stress and 20 on cycles. The allowable number of cycles is read from the "
            "applicable curve for the computed stress amplitude."
        ),
        keywords=["fatigue", "design", "curve", "cycles", "stress", "amplitude", "polished"],
        category="fatigue",
    ),
    StandardChunk(
        standard="ASME VIII Div 2",
        clause="9.1",
        title="Fracture mechanics",
        text=(
            "Part 9 provides fracture mechanics-based methods for assessing flaws. Equivalent to "
            "Level 2 API 579. Requires material fracture toughness (KIc or J-integral), flaw "
            "characterization, stress intensity factor calculation, and comparison against Kmat."
        ),
        keywords=["fracture", "mechanics", "flaw", "crack", "toughness", "K1c", "API579"],
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="ASME VIII Div 2",
        clause="3.F.4",
        title="Allowable stress basis",
        text=(
            "Allowable stresses in ASME II-D are the minimum of: Su/3, Sy/1.5 (at temperature), "
            "100% of Syt at temperature, 67% of the average stress to 1% creep in 100,000 hr, "
            "80% of the minimum stress to rupture in 100,000 hr."
        ),
        keywords=["allowable", "stress", "basis", "Su", "Sy", "1/3", "safety", "factor"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 2",
        clause="5.5.3",
        title="Ratcheting assessment",
        text=(
            "Ratcheting (progressive incremental plastic deformation) shall be evaluated when "
            "secondary stress range exceeds 3S. The elastic-plastic analysis or 3Sm criterion per "
            "§5.5.3 shall be used. Ratcheting failure is a limit state that must be prevented."
        ),
        keywords=["ratcheting", "secondary", "stress", "3S", "plastic", "elastic"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 2",
        clause="6.4",
        title="Fatigue assessment — welded joints",
        text=(
            "Welded joints shall be assessed using the weld fatigue curves of Annex 3.F or equivalent "
            "BS 7608 / IIW guidelines. The structural stress method or nominal stress method may be "
            "used. Joint classification depends on weld geometry and loading direction."
        ),
        keywords=["weld", "fatigue", "assessment", "structural", "stress", "joint"],
        category="fatigue",
    ),

    # ------------------------------------------------------------------
    # ASME B31.3 Process Piping  (8 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME B31.3",
        clause="304.1.2",
        title="Straight pipe under internal pressure",
        text=(
            "The minimum required wall thickness for straight pipe is: "
            "t = P*D / (2*(S*E*W + P*Y)), where D is outside diameter, S is allowable stress, "
            "E is weld quality factor, W is weld joint strength factor, Y is material coefficient "
            "(0.4 for ferritic steel at T < 482°C)."
        ),
        keywords=["pipe", "wall", "thickness", "B31.3", "internal", "pressure", "formula"],
        formula="t = P·D / (2·(S·E·W + P·Y))",
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="304.2",
        title="Curved pipe and bends",
        text=(
            "The thickness of curved pipe (elbows and bends) shall be not less than the straight pipe "
            "thickness calculated by §304.1.2 multiplied by the applicable intrados/extrados factors. "
            "The bend factor depends on the bend radius ratio R/D."
        ),
        keywords=["elbow", "bend", "curved", "pipe", "intrados", "extrados", "thickness"],
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="319.4.1",
        title="Flexibility analysis",
        text=(
            "A formal flexibility analysis is required if the configuration cannot be judged adequate "
            "by comparison with systems of known adequacy, or if the pipe exceeds 65 mm NPS or 260°C "
            "temperature change. The analysis must demonstrate that SL ≤ SA = f*(1.25*(Sc+Sh) - "
            "SL_sustained)."
        ),
        keywords=["flexibility", "thermal", "expansion", "stress", "analysis", "SA", "allowable", "SL"],
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="323.2",
        title="Material temperature limits",
        text=(
            "Materials shall be selected for use within their published temperature ranges. Carbon steel "
            "SA-106B has a minimum temperature of -29°C without impact testing. Low temperature service "
            "below -29°C requires SA-333 Gr.6 or similar impact-tested pipe. Maximum temperature for "
            "CS is typically 427°C (800°F) before creep governs."
        ),
        keywords=["material", "temperature", "minimum", "maximum", "low", "temperature", "creep", "limit"],
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="331.1",
        title="Heat treatment requirements",
        text=(
            "Preheat, post-weld heat treatment (PWHT), and heat treatment temperatures depend on "
            "material P-number, base metal thickness, and operating temperature. PWHT is mandatory "
            "for P-1 carbon steel welds over 19mm (3/4 in.) nominal thickness and for all P-4, "
            "P-5 Cr-Mo alloy steels."
        ),
        keywords=["PWHT", "preheat", "heat", "treatment", "weld", "P-number", "post"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="341.3",
        title="Examination requirements by service",
        text=(
            "The extent of examination depends on fluid service category: Category D (benign, "
            "non-flammable) — visual only; Normal service — spot RT (5%); Severe cyclic service — "
            "100% RT and liquid penetrant; High-pressure service — 100% radiography."
        ),
        keywords=["examination", "RT", "radiography", "service", "category", "cyclic", "inspection"],
        category="inspection",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="345",
        title="Pressure testing",
        text=(
            "Piping systems shall be pressure tested after assembly. The hydrostatic test pressure is "
            "1.5 times the design pressure at the point of minimum S/Smin ratio. Pneumatic test at "
            "1.1 times design pressure is permitted for Category D service and when hydrostatic is "
            "not practical."
        ),
        keywords=["pressure", "test", "hydrostatic", "pneumatic", "piping", "1.5", "1.1"],
        formula="P_test_hydro = 1.5 × P_design × (S_test/S_design)",
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="302.3.5",
        title="Allowable stress variations",
        text=(
            "The allowable stress may be increased by 33% for occasional loads (wind, earthquake, "
            "pressure surge) provided the stresses in all other combinations do not exceed the basic "
            "allowable. This occasional load allowance shall not be used to justify inadequate design."
        ),
        keywords=["allowable", "stress", "variation", "occasional", "wind", "earthquake", "33%"],
        category="piping",
    ),

    # ------------------------------------------------------------------
    # ASME IX Welding  (5 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME IX",
        clause="QW-200",
        title="Welding procedure qualification",
        text=(
            "A welding procedure specification (WPS) and procedure qualification record (PQR) are "
            "required for all production welds. The PQR documents the actual variables used during "
            "testing. The WPS is the document used in production."
        ),
        keywords=["WPS", "PQR", "welding", "procedure", "qualification", "specification"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-250",
        title="Essential variables for SMAW",
        text=(
            "Essential variables for shielded metal arc welding include: P-number change, filler "
            "metal F-number and A-number change, change in base metal thickness beyond qualification "
            "range, change in electrical characteristics, position changes (for welder performance)."
        ),
        keywords=["essential", "variable", "SMAW", "P-number", "F-number", "qualification"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-403",
        title="P-number grouping",
        text=(
            "Base metals are assigned P-numbers to reduce the number of qualifications needed: "
            "P-1 carbon steel, P-3 alloy steels up to 0.5Mo, P-4 1Cr-0.5Mo, P-5A 5Cr-0.5Mo, "
            "P-5B 9Cr-1Mo (P91), P-6 martensitic SS, P-7 ferritic SS, P-8 austenitic SS, "
            "P-41 copper, P-43 brass."
        ),
        keywords=["P-number", "base", "metal", "group", "qualification", "P-1", "P-8", "carbon", "stainless"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-300",
        title="Welder performance qualification",
        text=(
            "Each welder or welding operator must be qualified for each process to be used. "
            "Qualification range is limited by: position, thickness tested (limited to 2× tested "
            "thickness), P-number, and backing. A welder loses qualification if they have not welded "
            "with that process for 6 months."
        ),
        keywords=["welder", "qualification", "performance", "position", "6-month", "continuity"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-451",
        title="Qualification thickness limits",
        text=(
            "The production weld thickness qualified by a test coupon depends on the coupon thickness: "
            "T < 6 mm qualifies up to 2T; 6 to 38 mm qualifies 6 mm to 2T; T > 38 mm qualifies "
            "5 mm to 2T (or 200 mm max for P-1 to P-6 materials)."
        ),
        keywords=["thickness", "range", "qualification", "coupon", "production", "test"],
        category="welding",
    ),

    # ------------------------------------------------------------------
    # API 579 / BS 7910 Fitness for Service  (10 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="BS 7910",
        clause="7.1",
        title="Level of assessment",
        text=(
            "Three levels of assessment are defined: Level 1 (conservative, no material data needed), "
            "Level 2 (normal engineering assessment using fracture toughness), Level 3 (most detailed, "
            "elastic-plastic or ductile tearing). Higher levels provide less conservatism but require "
            "more data."
        ),
        keywords=["level", "assessment", "1", "2", "3", "conservative", "fracture", "API579"],
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="BS 7910",
        clause="9.3",
        title="Level 1 FAD equation",
        text=(
            "The Level 1 Failure Assessment Diagram (FAD) is defined by: "
            "Kr = 1 - 0.14*Lr^2 * (0.3 + 0.7*exp(-0.65*Lr^6)) for Lr ≤ Lr_max, and Kr = 0 for "
            "Lr > Lr_max. The assessment point (Lr, Kr) must lie within the FAD boundary for the "
            "component to be safe."
        ),
        keywords=["FAD", "failure", "assessment", "diagram", "Level1", "Kr", "Lr", "equation"],
        formula="Kr = (1 - 0.14·Lr²)·(0.3 + 0.7·exp(−0.65·Lr⁶))",
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="BS 7910",
        clause="9.4",
        title="Plastic collapse — Lr_max",
        text=(
            "The maximum load ratio Lr_max limits the FAD to plastic collapse: "
            "Lr_max = (sigma_y + sigma_u) / (2 * sigma_y). For materials where sigma_u/sigma_y > 1.35, "
            "Lr_max may be limited to avoid ductile tearing instability."
        ),
        keywords=["Lr_max", "plastic", "collapse", "limit", "yield", "ultimate", "ratio"],
        formula="Lr_max = (σy + σu) / (2·σy)",
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="BS 7910",
        clause="Annex-B4.3.1",
        title="Surface crack SIF",
        text=(
            "For a semi-elliptical surface crack under tension: K = sigma * F * sqrt(pi*a), "
            "where a is the crack depth, F is a correction factor accounting for crack aspect ratio, "
            "surface, finite width, and stress gradient. For a/2c = 0.5, F ≈ 1.12 at the deepest "
            "point."
        ),
        keywords=["surface", "crack", "SIF", "stress", "intensity", "factor", "semi-elliptical", "K"],
        formula="K = σ·F·√(π·a)",
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="API 579",
        clause="9.4.2",
        title="Level 2 FAD — material specific",
        text=(
            "The Level 2 FAD uses the actual stress-strain curve of the material: "
            "Kr = [1 - 0.14*(Lr^2)] * [0.3 + 0.7*exp(-0.65*Lr^6)] with Lr calculated from "
            "reference stress. For Lr > 1.0, the FAD falls rapidly, indicating plastic collapse "
            "governs."
        ),
        keywords=["Level2", "FAD", "material", "specific", "stress", "strain", "curve"],
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="BS 7910",
        clause="11.3",
        title="Corrosion defect assessment",
        text=(
            "Metal loss from general or local corrosion is assessed by calculating the remaining "
            "ligament and checking against the minimum required thickness. For external corrosion in "
            "pipelines, the RSTRENG or modified API 579 method accounts for the spatial distribution "
            "of wall loss."
        ),
        keywords=["corrosion", "metal", "loss", "assessment", "ligament", "RSTRENG", "pipeline"],
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="BS 7910",
        clause="Annex-F",
        title="Fracture toughness from Charpy",
        text=(
            "When direct K_mat measurements are unavailable, K_mat may be estimated from Charpy impact "
            "energy using the Barsom-Rolfe correlation or the Master Curve approach. For ferritic steels: "
            "K_mat ≈ 12 * sqrt(CVN * 1000) MPa√mm, where CVN is in Joules."
        ),
        keywords=["fracture", "toughness", "Charpy", "CVN", "Barsom", "Rolfe", "correlation", "K_mat"],
        formula="K_mat ≈ 12·√(CVN·1000)",
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="API 579",
        clause="2.4",
        title="Flaw characterization",
        text=(
            "Flaws shall be characterized as planar (cracks, lack of fusion) or volumetric (porosity, "
            "inclusions). Planar flaws are more severe and require fracture mechanics assessment. "
            "Flaw dimensions are measured as: 2c (surface length), a (depth). Interaction rules apply "
            "when multiple flaws are close."
        ),
        keywords=["flaw", "crack", "characterization", "planar", "volumetric", "surface", "depth", "interaction"],
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="API 579",
        clause="12",
        title="Dents and gouges",
        text=(
            "Dent-gouge combinations in pipelines shall be assessed per API 579 Part 12. A dent "
            "combined with a gouge (mechanical damage) is more severe than either alone. The failure "
            "pressure is estimated from the gouge depth and the dent strain."
        ),
        keywords=["dent", "gouge", "pipeline", "mechanical", "damage", "strain", "failure"],
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="BS 7910",
        clause="A.3",
        title="Residual stress",
        text=(
            "Residual stresses from welding shall be included in the stress intensity factor "
            "calculation. In the absence of measurement data, conservative assumptions are: tension "
            "residual stress equal to the yield strength of the weld metal for as-welded joints. "
            "PWHT reduces residual stress to ~30% of yield."
        ),
        keywords=["residual", "stress", "weld", "PWHT", "assumption", "conservative"],
        category="fitness_for_service",
    ),

    # ------------------------------------------------------------------
    # API 510 / 580 / 581 Inspection  (8 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="API 510",
        clause="6.3",
        title="Management of change",
        text=(
            "A documented management of change (MOC) system is required for all modifications to "
            "pressure vessels. MOC review must ensure that: design changes comply with the applicable "
            "construction code, fitness-for-service is maintained, and inspection requirements are "
            "updated."
        ),
        keywords=["MOC", "management", "change", "modification", "documentation", "review"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 510",
        clause="7.3.2",
        title="Internal inspection intervals",
        text=(
            "Internal or on-stream inspection of pressure vessels shall occur at intervals not "
            "exceeding one-half the remaining corrosion allowance life or 10 years, whichever is less. "
            "For unknown corrosion rates, the initial inspection interval shall not exceed 5 years."
        ),
        keywords=["inspection", "interval", "internal", "10-year", "half-life", "API510"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 510",
        clause="8.1.5",
        title="Retirement thickness",
        text=(
            "When measured wall thickness reaches the retirement thickness (minimum required thickness "
            "plus any remaining corrosion allowance needed for the next inspection interval), the "
            "vessel shall be repaired, re-rated, or retired from service."
        ),
        keywords=["retirement", "thickness", "minimum", "required", "repair", "re-rate"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 580",
        clause="7",
        title="Probability of failure",
        text=(
            "PoF is assessed using the generic failure frequency (GFF) from equipment type, adjusted "
            "by a damage factor (DF) reflecting damage mechanism severity and inspection effectiveness, "
            "and a management systems factor (FMS). PoF = GFF × DF × FMS."
        ),
        keywords=["PoF", "probability", "failure", "GFF", "damage", "factor", "API580", "RBI"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 580",
        clause="8",
        title="Consequence of failure categories",
        text=(
            "CoF categories A-E reflect the severity of failure consequences: personnel safety, "
            "environmental impact, and business interruption. Category A (highest) represents toxic "
            "releases or major fires. CoF is typically expressed as affected area (m²) or financial ($)."
        ),
        keywords=["CoF", "consequence", "failure", "category", "API580", "toxic", "fire", "impact"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 581",
        clause="4",
        title="Damage factor calculation",
        text=(
            "The damage factor DF quantifies the likelihood of damage relative to a generic baseline. "
            "DF depends on: damage mechanism (corrosion, cracking, fatigue), inspection history, and "
            "NDE method effectiveness. Higher DF values indicate more likely damage."
        ),
        keywords=["damage", "factor", "DF", "API581", "mechanism", "corrosion", "cracking", "NDE"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 581",
        clause="Table 3.1",
        title="Generic failure frequencies",
        text=(
            "Generic failure frequencies (GFF) per equipment type: pressure vessels 8×10⁻⁶/yr, "
            "heat exchangers 3×10⁻⁵/yr, small bore piping (<75mm) 1×10⁻⁵/yr, large bore piping "
            "3×10⁻⁶/yr, pumps 2×10⁻⁴/yr, tanks 1×10⁻⁵/yr, compressors 1×10⁻⁴/yr."
        ),
        keywords=["GFF", "generic", "failure", "frequency", "equipment", "API581", "baseline"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 581",
        clause="5",
        title="Consequence area estimation",
        text=(
            "The consequence area for a leak is estimated based on: fluid inventory, release rate, "
            "fluid phase (gas/liquid), flash fraction, and ignition probability. Area for toxic "
            "release uses dispersion modelling; area for flammable release uses fire/explosion models."
        ),
        keywords=["consequence", "area", "release", "flammable", "toxic", "ignition", "dispersion"],
        category="inspection",
    ),

    # ------------------------------------------------------------------
    # NACE / ISO Corrosion  (5 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="NACE MR0175/ISO 15156",
        clause="7.1",
        title="Hardness limits for sour service",
        text=(
            "For sour (H2S-containing) service per NACE MR0175/ISO 15156: carbon and low-alloy steels "
            "shall have hardness ≤ 22 HRC (250 HV, 237 HB). This applies to base metal, weld metal, "
            "and heat-affected zone. Higher hardness increases susceptibility to sulfide stress cracking "
            "(SSC)."
        ),
        keywords=["sour", "hardness", "HRC", "HV", "H2S", "SSC", "NACE", "MR0175", "limit"],
        category="corrosion",
    ),
    StandardChunk(
        standard="NACE MR0175/ISO 15156",
        clause="9",
        title="Austenitic stainless steels in H2S",
        text=(
            "Austenitic stainless steels are acceptable for H2S service when: (a) at or below the "
            "hardness limit for the alloy, (b) the chloride level and temperature do not promote SCC "
            "per the applicable regions in the standard. 316L and 317L are acceptable in many sour "
            "conditions."
        ),
        keywords=["austenitic", "stainless", "H2S", "sour", "chloride", "SCC", "316L", "acceptable"],
        category="corrosion",
    ),
    StandardChunk(
        standard="NACE SP0169",
        clause="6.3",
        title="Cathodic protection criteria",
        text=(
            "The criterion for adequate cathodic protection of buried steel structures is a "
            "pipe-to-soil potential of -850 mV (CSE) or more negative (instant-off). Alternatively, "
            "a 100 mV polarisation shift criterion or evidence of polarisation current flowing may "
            "be used."
        ),
        keywords=["cathodic", "protection", "CP", "potential", "850mV", "buried", "pipeline", "soil"],
        category="corrosion",
    ),
    StandardChunk(
        standard="NACE TM0177",
        clause="Method A",
        title="Sulfide stress cracking — tensile test",
        text=(
            "NACE TM0177 Method A tests for resistance to SSC using uniaxial tensile specimens loaded "
            "to 80% or 100% of SMYS in NACE Solution A (5% NaCl + 0.5% acetic acid + H2S). No failure "
            "in 720 hours at ambient temperature qualifies the material."
        ),
        keywords=["SSC", "sulfide", "stress", "cracking", "tensile", "TM0177", "720-hour", "NACE"],
        category="corrosion",
    ),
    StandardChunk(
        standard="ISO 15156",
        clause="Table A.2",
        title="CRA materials for sour service",
        text=(
            "Corrosion-resistant alloys (CRAs) for sour service are qualified based on maximum "
            "temperature, H2S partial pressure, and chloride concentration. 316L SS is acceptable up "
            "to 60°C in mild sour conditions. Duplex 2205 and 2507 extend the envelope to higher "
            "temperatures."
        ),
        keywords=["CRA", "corrosion", "resistant", "alloy", "sour", "temperature", "duplex", "316L", "qualification"],
        category="corrosion",
    ),

    # ------------------------------------------------------------------
    # BS 7608 Fatigue Welded Details  (4 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="BS 7608",
        clause="4",
        title="Joint classification",
        text=(
            "Welded details are classified by fatigue category (Class B through W) based on joint "
            "geometry, weld type, and stress direction relative to the weld. Class B (parent metal) "
            "has the highest fatigue strength; Class W (weld root failure in fillet welds) has the "
            "lowest. Classification tables give the applicable class for each joint type."
        ),
        keywords=["fatigue", "class", "joint", "B", "C", "D", "E", "F", "G", "W", "weld", "classification"],
        category="fatigue",
    ),
    StandardChunk(
        standard="BS 7608",
        clause="Table 2",
        title="Fatigue strength at 2×10⁶ cycles",
        text=(
            "Characteristic fatigue strengths at 2×10⁶ cycles: Class B=100 MPa, Class C=78 MPa, "
            "Class D=53 MPa, Class E=47 MPa, Class F=40 MPa, Class F2=35 MPa, Class G=29 MPa, "
            "Class W=25 MPa. These are 95% survival stress ranges (mean-2σ)."
        ),
        keywords=["fatigue", "strength", "2e6", "cycles", "MPa", "class", "characteristic"],
        category="fatigue",
    ),
    StandardChunk(
        standard="BS 7608",
        clause="8",
        title="Cumulative damage — Miner's rule",
        text=(
            "Miner's rule for cumulative fatigue damage: D = Σ(ni/Ni) where ni is the number of "
            "applied cycles at stress range i, and Ni is the number of cycles to failure at that "
            "stress range from the S-N curve. Failure is predicted when D ≥ 1.0."
        ),
        keywords=["Miner", "cumulative", "damage", "rule", "D", "fatigue", "cycles"],
        formula="D = Σ(ni / Ni) ≤ 1.0",
        category="fatigue",
    ),
    StandardChunk(
        standard="BS 7608",
        clause="9",
        title="Inspection and quality",
        text=(
            "The class of a welded detail may be improved by one class if the weld is dressed by "
            "grinding or TIG dressing to remove stress concentrations. Surface defects shall be "
            "repaired. For weld quality level B (highest), toe grinding to Class D is achievable "
            "in well-controlled fabrication."
        ),
        keywords=["inspection", "quality", "grinding", "TIG", "dressing", "improvement", "class", "weld"],
        category="fatigue",
    ),

    # ------------------------------------------------------------------
    # Additional chunks to bring total well above 60
    # ------------------------------------------------------------------

    # ASME VIII Div 1 — extra
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-84",
        title="Charpy impact testing procedure",
        text=(
            "Charpy V-notch impact tests shall be performed at or below the MDMT using specimens "
            "machined per ASTM A370. The minimum average absorbed energy for full-size 10×10 mm "
            "specimens is 20 J (15 ft-lb) lateral expansion criterion may also apply. Three specimens "
            "per heat are required with no single value below two-thirds of the average."
        ),
        keywords=["Charpy", "impact", "test", "CVN", "MDMT", "energy", "toughness", "ASTM"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-53",
        title="Stiffening rings for external pressure",
        text=(
            "Stiffening rings used to resist external pressure shall be attached to the shell by "
            "continuous or intermittent fillet welds. The required moment of inertia of the combined "
            "ring-shell cross-section is calculated from the external pressure design charts. Rings "
            "must extend around the full circumference."
        ),
        keywords=["stiffening", "ring", "external", "pressure", "moment", "inertia", "buckling"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-141",
        title="Combination of pressure-relieving devices",
        text=(
            "When two or more pressure-relieving devices are used, the set pressures shall not exceed "
            "MAWP for the first device and 1.05× MAWP for additional devices. For fire contingency, "
            "any device may be set up to 1.1× MAWP. The combined capacity of all devices must meet "
            "the maximum required relieving rate."
        ),
        keywords=["PRV", "combination", "set", "pressure", "fire", "contingency", "capacity", "multiple"],
        category="pressure_vessel",
    ),

    # ASME B31.3 — extra
    StandardChunk(
        standard="ASME B31.3",
        clause="306.1",
        title="Pipe flanges — standard pressure-temperature ratings",
        text=(
            "Flanges shall conform to standards listed in Table 326.1. ASME B16.5 flanges are rated "
            "in Class 150, 300, 600, 900, 1500, and 2500. The pressure-temperature rating must be "
            "equal to or greater than the design conditions. Ratings are material-group dependent."
        ),
        keywords=["flange", "rating", "B16.5", "class", "pressure", "temperature", "300", "600"],
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="320.2",
        title="Stress intensification factors",
        text=(
            "Stress intensification factors (SIF or i-factors) account for the stress-raising effect "
            "of fittings compared to straight pipe. SIFs are tabulated in Appendix D for bends, "
            "tees, reducers, and other components. The in-plane and out-of-plane SIFs may differ."
        ),
        keywords=["SIF", "stress", "intensification", "factor", "fitting", "bend", "tee", "piping"],
        category="piping",
    ),

    # ASME IX — extra
    StandardChunk(
        standard="ASME IX",
        clause="QW-100.1",
        title="General weld procedure requirements",
        text=(
            "The purpose of welding procedure qualification is to determine that the weldment "
            "proposed for construction is capable of providing the required properties. It is not "
            "the intent to duplicate the workmanship requirements of the final construction weld. "
            "The WPS must cover all variables for the production weld."
        ),
        keywords=["WPS", "procedure", "qualification", "workmanship", "properties", "construction"],
        category="welding",
    ),

    # API 580 / 581 — extra
    StandardChunk(
        standard="API 580",
        clause="9",
        title="Risk matrix and risk ranking",
        text=(
            "Risk is the product of PoF × CoF and is plotted on a risk matrix. High-risk items "
            "(top-right of matrix) are prioritised for inspection or mitigation. The risk matrix "
            "may be expressed in qualitative (5×5 letter categories) or semi-quantitative terms. "
            "RBI plans shall be reviewed at each turnaround."
        ),
        keywords=["risk", "matrix", "ranking", "RBI", "PoF", "CoF", "inspection", "priority"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 581",
        clause="6",
        title="Thinning damage factor",
        text=(
            "The thinning damage factor accounts for general and local metal loss by corrosion or "
            "erosion. It is calculated from: the corrosion rate (mm/yr), the time to next inspection, "
            "and the current wall thickness. The damage factor increases non-linearly as the "
            "retirement thickness is approached."
        ),
        keywords=["thinning", "corrosion", "damage", "factor", "erosion", "wall", "metal", "loss"],
        category="inspection",
    ),

    # NACE — extra
    StandardChunk(
        standard="NACE SP0502",
        clause="5",
        title="Pipeline external corrosion direct assessment",
        text=(
            "ECDA (External Corrosion Direct Assessment) is a structured process for evaluating "
            "external corrosion on buried pipelines: (1) pre-assessment, (2) indirect examination "
            "(DCVG, CIPS), (3) direct examination at selected excavation sites, (4) post-assessment "
            "and re-assessment interval determination."
        ),
        keywords=["ECDA", "external", "corrosion", "direct", "assessment", "pipeline", "DCVG", "CIPS"],
        category="corrosion",
    ),
    StandardChunk(
        standard="NACE MR0175/ISO 15156",
        clause="8.2",
        title="Low-alloy steel hardness HAZ",
        text=(
            "In the heat-affected zone (HAZ) of welds in carbon and low-alloy steels, hardness shall "
            "not exceed 250 HV10. Controlling heat input, using preheat, and applying PWHT are the "
            "primary methods for achieving this requirement. Micro-alloyed steels require special "
            "attention due to hardenability."
        ),
        keywords=["HAZ", "hardness", "weld", "low-alloy", "PWHT", "250HV", "sour", "heat-affected"],
        category="corrosion",
    ),

    # Fatigue — extra
    StandardChunk(
        standard="ASME VIII Div 2",
        clause="5.5.2",
        title="Fatigue screening criteria",
        text=(
            "A vessel need not be designed for fatigue if it passes the screening criteria of "
            "§5.5.2: total number of pressure cycles < 1000, temperature difference ΔT < 28°C "
            "between connected components, or stress range from mechanical loads < Sa from the "
            "design fatigue curve at 10⁶ cycles. If not exempt, a detailed fatigue analysis is "
            "required."
        ),
        keywords=["fatigue", "screening", "exemption", "cycles", "temperature", "mechanical", "Sa"],
        category="fatigue",
    ),
    StandardChunk(
        standard="BS 7608",
        clause="6",
        title="Variable amplitude loading — rainflow",
        text=(
            "For variable amplitude loading, the stress range histogram shall be derived using "
            "rainflow cycle counting (ASTM E1049). The resulting distribution is used with Miner's "
            "rule and the applicable S-N curve. A cut-off limit at 0.4× the constant amplitude "
            "fatigue limit may be applied."
        ),
        keywords=["variable", "amplitude", "rainflow", "cycle", "counting", "histogram", "Miner", "cut-off"],
        category="fatigue",
    ),

    # Fracture/FFS extra
    StandardChunk(
        standard="API 579",
        clause="3.4",
        title="General metal loss assessment",
        text=(
            "General metal loss (uniform thinning) is assessed at Level 1 by comparing remaining "
            "thickness to the minimum required thickness. At Level 2, the remaining life is "
            "calculated from measured corrosion rate and retirement thickness. The minimum measured "
            "thickness shall include a corrosion allowance for the remaining service life."
        ),
        keywords=["metal", "loss", "thinning", "assessment", "remaining", "thickness", "corrosion", "rate"],
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="API 579",
        clause="6.4",
        title="Pitting corrosion assessment",
        text=(
            "Pitting corrosion is assessed by characterising the pit depth distribution and "
            "comparing the equivalent through-wall flaw to the fracture mechanics acceptance criteria. "
            "The Pitting Damage Factor accounts for the spatial density and depth of pits. "
            "Dense pitting may be treated as general thinning."
        ),
        keywords=["pitting", "corrosion", "pit", "depth", "assessment", "density", "fracture", "FFS"],
        category="fitness_for_service",
    ),

    # ------------------------------------------------------------------
    # API 650 — Welded Steel Tanks for Oil Storage  (10 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="API 650",
        clause="5.6",
        title="Shell design — annular plate method",
        text=(
            "Shell plate thickness for API 650 tanks is calculated by the one-foot method: "
            "t = 4.9D(H-0.3)G / S_d + CA, where D is tank diameter in metres, H is design liquid "
            "height in metres, G is specific gravity of the stored liquid, and S_d is the allowable "
            "design stress (2/3 of yield or 2/5 of tensile, whichever is less). "
            "The one-foot method is applicable to tanks up to 60 m diameter."
        ),
        keywords=["shell", "thickness", "tank", "API650", "one-foot", "design", "stress", "liquid"],
        formula="t = 4.9D(H-0.3)G / S_d + CA",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 650",
        clause="5.4",
        title="Annular plate requirements",
        text=(
            "The bottom annular plate shall have a minimum width of 600 mm beyond the shell. "
            "Annular plates shall not be less than 6 mm thick. "
            "If the first shell course thickness exceeds 13 mm, the annular plate thickness must "
            "increase per API 650 Table 5-1a to match shell load. "
            "Annular plate radial width shall be at least 450 mm inside the shell."
        ),
        keywords=["annular", "plate", "bottom", "width", "thickness", "tank", "API650"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 650",
        clause="5.9",
        title="Wind girder design",
        text=(
            "Open-top tanks shall be provided with a top wind girder to maintain shell roundness. "
            "The required section modulus Z = D²H / 17 (US units) where D is diameter (ft) and "
            "H is the height of the unstiffened shell (ft). "
            "Intermediate wind girders may be required on tall tanks to prevent buckling under "
            "wind-induced external pressure per ASCE 7 wind speed requirements."
        ),
        keywords=["wind", "girder", "stiffener", "buckling", "tank", "API650", "roundness"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 650",
        clause="5.10",
        title="Roof design — cone, dome and floating",
        text=(
            "Fixed cone roofs shall have a minimum slope of 1:16 (approx 3.6°). "
            "Supported cone roofs use rafter framing; self-supporting cones require minimum "
            "thickness of 5 mm. Dome roofs require radius of curvature 0.8D to 1.2D. "
            "Internal floating roofs reduce vapour emissions and shall rest on liquid with "
            "minimum 150 mm freeboard per API 650 Appendix H."
        ),
        keywords=["roof", "cone", "dome", "floating", "tank", "API650", "slope", "vapour"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 650",
        clause="4.2",
        title="Foundation requirements",
        text=(
            "Tank foundations shall be designed to distribute the hydrostatic test load (water-filled "
            "tank) without excessive settlement or differential settlement. "
            "Gravel or sand ring pads are common for smaller tanks; concrete ring walls or slab "
            "foundations for large tanks. Differential settlement shall not exceed 1:500 across "
            "the tank diameter per API 653 operational limits."
        ),
        keywords=["foundation", "settlement", "tank", "API650", "concrete", "gravel", "load"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 650",
        clause="5.7",
        title="Nozzle reinforcement in storage tanks",
        text=(
            "Shell nozzles in API 650 tanks are reinforced per Section 5.7 area replacement "
            "method, similar to ASME UG-37. The required replacement area equals the area removed "
            "from the shell. Reinforcement may be from excess shell thickness, nozzle wall, or a "
            "separate reinforcing pad. Nozzle necks shall project at least 25 mm inside the shell "
            "when used as suction connections."
        ),
        keywords=["nozzle", "reinforcement", "tank", "API650", "area", "replacement", "shell"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 650",
        clause="5.3",
        title="Material requirements for tank shells",
        text=(
            "API 650 permits ASTM A36, A283 Grade C/D, A285 Grade C, A131, A516 Grades 55–70, "
            "and A572 Grade 50 for tank shells. "
            "Higher-strength steels (A537, A633) may be used with purchaser approval. "
            "All materials shall meet minimum Charpy impact requirements when design metal "
            "temperature is below -29°C. Killed, fine-grain practice steel is required for "
            "design temperatures below -18°C."
        ),
        keywords=["material", "A36", "A516", "A283", "A572", "tank", "API650", "Charpy", "impact"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 650",
        clause="12",
        title="Inspection requirements (API 653 reference)",
        text=(
            "New tank inspection per API 650 Section 12 requires hydrostatic test at full design "
            "liquid height with water. Visual inspection of all welds and shell plates. "
            "Magnetic particle or liquid penetrant examination of bottom weld seams. "
            "In-service tanks are inspected per API 653: external inspection every 5 years, "
            "internal inspection on remaining-life basis (max 20 years or based on corrosion rate)."
        ),
        keywords=["inspection", "hydrostatic", "test", "API650", "API653", "weld", "visual"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 650",
        clause="Appendix I",
        title="Cathodic protection for tank bottoms",
        text=(
            "API 650 Appendix I covers cathodic protection (CP) for aboveground storage tank "
            "external bottom surfaces. Impressed current or sacrificial anode systems are used. "
            "Design current density of 10–20 mA/m² is typical for bare steel. "
            "Reference electrodes shall be placed at regular intervals under the tank floor. "
            "Potential criterion: -850 mV vs Cu/CuSO4 reference electrode (instant-off)."
        ),
        keywords=["cathodic", "protection", "CP", "tank", "API650", "anode", "impressed", "current"],
        category="corrosion",
    ),
    StandardChunk(
        standard="API 650",
        clause="5.6.3",
        title="Shell course thickness by liquid level",
        text=(
            "Each shell course is sized for the liquid head at the bottom of that course. "
            "The required design thickness uses design liquid level H from the bottom of the "
            "shell course; the test thickness uses H from the top of the shell. "
            "Minimum shell thickness: 5 mm for tanks ≤15 m diameter, 6 mm for 15–36 m, "
            "8 mm for 36–60 m, 10 mm for >60 m diameter."
        ),
        keywords=["shell", "course", "thickness", "liquid", "level", "API650", "diameter"],
        category="pressure_vessel",
    ),

    # ------------------------------------------------------------------
    # API 620 — Low-Pressure Storage Tanks  (5 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="API 620",
        clause="3.1",
        title="Design pressure limits for low-pressure tanks",
        text=(
            "API 620 covers low-pressure storage tanks with design pressure from 17 kPa (2.5 psig) "
            "to 103 kPa (15 psig) for gases or vapours, or mixed liquid-gas service. "
            "Tanks operating above 103 kPa shall be designed per ASME Section VIII Division 1. "
            "API 620 tanks may be designed for vacuum (external pressure) conditions. "
            "Full-containment LNG tanks per API 620 Appendix Q may operate at cryogenic temperatures."
        ),
        keywords=["API620", "low-pressure", "storage", "tank", "design", "pressure", "15psig"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 620",
        clause="4.2",
        title="Large diameter tank design rules",
        text=(
            "API 620 is used for large field-erected tanks, typically above 36 m diameter, "
            "where field fabrication is required. Shell design uses membrane theory with "
            "full weld joint efficiency E=1.0 for double-welded butt joints. "
            "Roof and bottom plates are designed for the design pressure plus liquid head. "
            "Stiffening rings are required to resist wind and seismic lateral loads."
        ),
        keywords=["API620", "large", "diameter", "tank", "membrane", "weld", "efficiency", "ring"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 620",
        clause="6.3",
        title="Material at low temperature — API 620",
        text=(
            "For design temperatures below -29°C, API 620 requires impact-tested material. "
            "9% Nickel steel (A553 Type I) is acceptable for cryogenic service to -196°C (LNG). "
            "Austenitic stainless steels (304L, 316L) are used for temperatures down to -254°C. "
            "All materials in cryogenic service must demonstrate adequate Charpy CVN impact "
            "energy at the design metal temperature (DMT)."
        ),
        keywords=["cryogenic", "LNG", "low-temperature", "API620", "9Ni", "304L", "impact", "Charpy"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 620",
        clause="7.1",
        title="Pneumatic test requirements",
        text=(
            "API 620 tanks may be pneumatically tested instead of hydrostatically when the "
            "foundation cannot support water weight, or when water contamination is unacceptable. "
            "Pneumatic test pressure = 1.1 × design pressure. "
            "All personnel shall be cleared from the area during pressurisation. "
            "Acoustic emission monitoring is recommended during pneumatic testing."
        ),
        keywords=["pneumatic", "test", "API620", "pressure", "acoustic", "emission", "safety"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 620",
        clause="Appendix Q",
        title="LNG and cryogenic storage — API 620 App Q",
        text=(
            "Appendix Q of API 620 provides additional requirements for storage of liquefied "
            "natural gas (LNG) and other cryogenic fluids. Full-containment tanks have a primary "
            "9% Ni inner tank and a prestressed concrete outer tank. "
            "Insulation systems (perlite, foam glass, expanded perlite) are required between tanks. "
            "Annular space overpressure devices and leak detection are mandatory."
        ),
        keywords=["LNG", "cryogenic", "API620", "AppendixQ", "9Ni", "concrete", "insulation", "LNG-tank"],
        category="pressure_vessel",
    ),

    # ------------------------------------------------------------------
    # ASME B31.1 Power Piping  (8 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME B31.1",
        clause="104.1.2",
        title="Pipe wall thickness formula — Power Piping",
        text=(
            "The required thickness per ASME B31.1 is: t = PD / (2(SE + PY)), "
            "where P is design pressure (MPa), D is outside diameter (mm), S is allowable stress "
            "(MPa), E is weld joint factor, and Y is a temperature coefficient (0.4 for ferritic "
            "below 900°F; 0.5 for austenitic; 0.7 for austenitic above 900°F). "
            "Minimum thickness including mill tolerance (12.5% for pipe) and corrosion allowance."
        ),
        keywords=["B31.1", "thickness", "power", "piping", "wall", "pressure", "formula"],
        formula="t = PD / (2(SE + PY))",
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.1",
        clause="102.3.2",
        title="Allowable stress basis — time-dependent vs independent",
        text=(
            "B31.1 allowable stresses at elevated temperature are the lesser of: "
            "(a) 1/3 of tensile strength at temperature, (b) 2/3 of yield strength at temperature, "
            "(c) stress to produce 1% creep in 100,000 hours, (d) 80% of the stress causing "
            "rupture in 100,000 hours. Above the creep regime, design is time-independent. "
            "Stress values are from ASME Section II Part D Tables 1A/1B."
        ),
        keywords=["allowable", "stress", "B31.1", "creep", "rupture", "temperature", "elevated", "time-dependent"],
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.1",
        clause="119",
        title="Flexibility and stress intensification — B31.1",
        text=(
            "Piping systems shall be designed with sufficient flexibility to prevent excessive "
            "thermal expansion stresses. The allowable expansion stress range SE = f(1.25Sc + 0.25Sh), "
            "where Sc and Sh are cold and hot allowable stresses, and f is a cyclic stress range "
            "reduction factor (f=1.0 for N≤7000 cycles). "
            "Flexibility analysis shall consider all operating modes including start-up, shutdown, "
            "and upset conditions."
        ),
        keywords=["flexibility", "thermal", "expansion", "stress", "B31.1", "SIF", "cyclic"],
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.1",
        clause="104.3",
        title="Branch connection rules — B31.1",
        text=(
            "Branch connections in B31.1 power piping shall be reinforced so that the total "
            "cross-sectional area available for reinforcement equals or exceeds the area of "
            "the opening. Reinforcement may come from excess wall thickness in the header, "
            "branch wall, or a reinforcing pad. Integrally reinforced fittings (weldolets, "
            "sockolets) are acceptable when their ratings meet or exceed the run pipe rating."
        ),
        keywords=["branch", "connection", "reinforcement", "weldolet", "B31.1", "area", "fitting"],
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.1",
        clause="120",
        title="Support spacing for power piping",
        text=(
            "Maximum support spacing for B31.1 piping is given in Table 121.5 and depends on "
            "pipe size, schedule, and fluid weight. For 50 mm NPS pipe at ambient temperature, "
            "span ~4 m; for 200 mm NPS, span ~8 m. Elevated-temperature piping may require "
            "reduced spans due to creep. Hanger design loads shall include deadweight, thermal "
            "expansion forces, and dynamic loads from steam hammer or PSV discharge."
        ),
        keywords=["support", "spacing", "hanger", "span", "B31.1", "deadweight", "steam"],
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.1",
        clause="119.8",
        title="Expansion loop sizing",
        text=(
            "Expansion loops absorb thermal growth: L = sqrt(3·D·delta / (2·S_allow)), "
            "where delta is thermal expansion (mm), D is pipe OD (mm), and S_allow is allowable "
            "displacement stress range (MPa). U-bends and expansion joints are alternatives. "
            "Guided pipe anchors and intermediate supports must be sized for loop reaction forces "
            "transmitted to nozzles and equipment."
        ),
        keywords=["expansion", "loop", "thermal", "U-bend", "B31.1", "anchor", "displacement"],
        formula="L = sqrt(3*D*delta / (2*S_allow))",
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.1",
        clause="132",
        title="PWHT requirements for power piping P-numbers",
        text=(
            "B31.1 requires PWHT for P-1 carbon steel pipe when wall thickness exceeds 19 mm "
            "(3/4 in), or when Cr content > 0.5% (P-4, P-5, P-9, P-91). PWHT temperature "
            "and hold time per ASME Section IX and B31.1 Table 132: P-1 at 595–650°C; "
            "P-4/P-5 at 675–760°C; P-91 at 730–760°C. Heating and cooling rates ≤220°C/h above 425°C."
        ),
        keywords=["PWHT", "B31.1", "P-number", "heat-treatment", "temperature", "hold", "Cr-Mo"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME B31.1",
        clause="137.4",
        title="Hydrostatic test pressure for power piping",
        text=(
            "B31.1 hydrostatic test pressure = 1.5 × design pressure, adjusted to stress level. "
            "The test pressure at any point in the system shall not produce a hoop stress exceeding "
            "90% of yield strength. Test medium is water unless there is risk of freezing or "
            "contamination (then a pneumatic test at 1.2 × design pressure may be used). "
            "System shall hold test pressure for minimum 10 minutes."
        ),
        keywords=["hydrostatic", "test", "pressure", "B31.1", "1.5x", "yield", "pneumatic"],
        category="inspection",
    ),

    # ------------------------------------------------------------------
    # EN 13480 Metallic Industrial Piping  (5 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="EN 13480",
        clause="6.1",
        title="Wall thickness formula — EN 13480",
        text=(
            "EN 13480-3 wall thickness: e = p·d_o / (2·f·z + p), where p is design pressure (MPa), "
            "d_o is outside diameter (mm), f is nominal design stress (MPa), z is weld joint factor "
            "(0.85 or 1.0). An allowance c1 (mill tolerance, typically 12.5% or 0.3 mm) plus "
            "c2 (corrosion) are added: e_req = e + c1 + c2. Similar to ASME B31.3 but European."
        ),
        keywords=["EN13480", "wall", "thickness", "piping", "European", "design", "stress", "formula"],
        formula="e = p*d_o / (2*f*z + p)",
        category="piping",
    ),
    StandardChunk(
        standard="EN 13480",
        clause="4",
        title="Material categories — EN 13480",
        text=(
            "EN 13480 defines material categories based on operating temperature and fluid hazard. "
            "Materials are grouped as Group 1 (non-hazardous fluids) and Group 2 (hazardous: flammable, "
            "toxic or corrosive). Design stresses from EN 13480-2 material standards. "
            "European material equivalents: P265GH ≈ SA-516-60; P295GH ≈ SA-516-65; X10CrMoVNb9-1 ≈ P91."
        ),
        keywords=["EN13480", "material", "category", "group", "hazardous", "P265GH", "P295GH"],
        category="piping",
    ),
    StandardChunk(
        standard="EN 13480",
        clause="6.2",
        title="Weld joint factors — EN 13480",
        text=(
            "EN 13480 weld joint factor z = 1.0 for full volumetric examination (100% RT or UT), "
            "z = 0.85 for spot examination (≥10% RT or UT of all joints), z = 0.7 for visual "
            "examination only. Joint factor applies only to longitudinal and spiral welds. "
            "Girth welds (circumferential) in fatigue service require additional analysis per EN 13445."
        ),
        keywords=["weld", "joint", "factor", "EN13480", "RT", "UT", "examination", "volumetric"],
        category="welding",
    ),
    StandardChunk(
        standard="EN 13480",
        clause="12",
        title="Examination groups — EN 13480",
        text=(
            "EN 13480 classifies piping into Examination Groups 1–4 based on fluid group, "
            "temperature and DN×pressure product. Group 1 requires full volumetric NDE; "
            "Group 4 requires visual only. Examination extent directly determines allowable "
            "weld joint factor z. Pressure testing is required for all groups; test pressure = "
            "1.25 × PS × (f_test/f_design) per EN 13480-5."
        ),
        keywords=["examination", "group", "EN13480", "NDE", "volumetric", "visual", "piping"],
        category="inspection",
    ),
    StandardChunk(
        standard="EN 13480",
        clause="14",
        title="Pressure testing — EN 13480",
        text=(
            "EN 13480-5 pressure testing: hydrostatic test pressure = 1.25 × PS × (f_test/f_design), "
            "but not less than PS + 1 bar (0.1 MPa). Pneumatic testing at 1.1 × PS is permitted "
            "when hydrostatic testing is impractical. Leak testing at PS using soap solution or "
            "tracer gas is acceptable for small bore piping in Group 2 fluid service."
        ),
        keywords=["pressure", "testing", "EN13480", "hydrostatic", "pneumatic", "1.25x", "leak"],
        category="inspection",
    ),

    # ------------------------------------------------------------------
    # ISO 9606 Welder Qualification  (4 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ISO 9606",
        clause="1",
        title="Essential variables for welder qualification",
        text=(
            "ISO 9606-1 (steel) defines essential variables for welder qualification: welding process, "
            "joint type (butt or fillet), material group (1–11), filler metal type and class, "
            "shielding gas, weld position, throat or leg size range. Changing an essential variable "
            "outside the qualified range requires re-qualification. Non-essential variables do not "
            "require a new test but should be documented in the WPS."
        ),
        keywords=["ISO9606", "welder", "qualification", "essential", "variables", "process", "position"],
        category="welding",
    ),
    StandardChunk(
        standard="ISO 9606",
        clause="6",
        title="Test piece dimensions — ISO 9606",
        text=(
            "ISO 9606 butt weld test pieces for pipe: minimum 150 mm long, pipe OD ≥ 25 mm for "
            "qualification up to 73 mm OD; pipe OD ≥ 73 mm for larger diameter qualification. "
            "Plate butt weld test pieces: min 300 × 150 mm each side of weld. "
            "Fillet weld test piece: minimum 150 mm long T-joint. "
            "Test pieces shall be welded without interruption on representative material."
        ),
        keywords=["ISO9606", "test", "piece", "pipe", "plate", "dimensions", "butt", "fillet"],
        category="welding",
    ),
    StandardChunk(
        standard="ISO 9606",
        clause="7",
        title="Examination and testing — ISO 9606",
        text=(
            "ISO 9606 testing includes: visual examination (entire weld), radiographic (RT) or "
            "ultrasonic (UT) examination, and bend tests (face and root bends) or macro examination. "
            "Acceptance criteria per ISO 5817 Level B for butt welds. "
            "A supervising examiner or examination body shall witness and certify the test. "
            "Re-test is permitted once without additional training; further failures require training."
        ),
        keywords=["ISO9606", "examination", "RT", "bend", "test", "visual", "acceptance", "macro"],
        category="welding",
    ),
    StandardChunk(
        standard="ISO 9606",
        clause="9",
        title="Range of qualification — ISO 9606",
        text=(
            "A welder qualified on pipe butt welds is also qualified for plate butt welds. "
            "Pipe OD qualification: tested on ≥25 mm OD qualifies 25 mm to 2× test OD; "
            "tested on ≥73 mm OD qualifies unlimited diameter. "
            "Material group coverage: qualification in Group 1 (unalloyed/low-alloy steel) "
            "does not cover Groups 5–11 (high-alloy, Ni, Cu, Al materials). "
            "Qualification is valid for 2 years if continuity records are maintained."
        ),
        keywords=["ISO9606", "qualification", "range", "diameter", "material", "group", "validity"],
        category="welding",
    ),

    # ------------------------------------------------------------------
    # NACE TM0284 HIC Testing  (4 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="NACE TM0284",
        clause="5",
        title="HIC test solution preparation",
        text=(
            "NACE TM0284 hydrogen-induced cracking (HIC) test uses two standard solutions: "
            "Solution A (5% NaCl + 0.5% acetic acid saturated with H2S at 25°C, pH 2.7–3.3) "
            "for sour crude simulation; Solution B (synthetic seawater saturated with H2S, "
            "pH 4.8–5.4) for offshore applications. Test duration: 96 hours at 25±3°C. "
            "H2S bubbling must produce an overpressure sufficient to maintain saturation."
        ),
        keywords=["HIC", "NACE", "TM0284", "H2S", "solution", "test", "sour", "pH"],
        category="corrosion",
    ),
    StandardChunk(
        standard="NACE TM0284",
        clause="7",
        title="CLR — Crack Length Ratio acceptance criterion",
        text=(
            "CLR (Crack Length Ratio) = (sum of individual crack lengths) / (length of cross-section "
            "examined) × 100%. NACE TM0284 maximum acceptable CLR is typically ≤15% per material "
            "procurement specifications (e.g., NACE MR0175 / ISO 15156). "
            "Three cross-sections per coupon are examined; the average of all sections is reported. "
            "CLR > 15% indicates susceptibility to hydrogen-induced step-wise cracking."
        ),
        keywords=["CLR", "crack", "length", "ratio", "HIC", "NACE", "TM0284", "acceptance", "15%"],
        category="corrosion",
    ),
    StandardChunk(
        standard="NACE TM0284",
        clause="7",
        title="CTR — Crack Thickness Ratio",
        text=(
            "CTR (Crack Thickness Ratio) = (sum of crack height measurements) / (thickness of "
            "cross-section) × 100%. Maximum acceptable CTR = 5% for sour service compliance. "
            "CTR measures the through-thickness extent of cracking, indicating the risk of "
            "blistering and through-wall crack propagation in pipeline steel."
        ),
        keywords=["CTR", "crack", "thickness", "ratio", "HIC", "NACE", "TM0284", "5%", "blister"],
        category="corrosion",
    ),
    StandardChunk(
        standard="NACE TM0284",
        clause="7",
        title="CSR — Crack Sensitivity Ratio",
        text=(
            "CSR (Crack Sensitivity Ratio) = (sum of crack areas on cross-section) / "
            "(total cross-section area) × 100%. Maximum acceptable CSR = 2%. "
            "CSR is the most comprehensive HIC metric as it accounts for both length and "
            "thickness of all cracks. NACE MR0175 / ISO 15156 requires reporting all three "
            "metrics: CLR, CTR and CSR for qualification of sour service steels."
        ),
        keywords=["CSR", "crack", "sensitivity", "ratio", "HIC", "NACE", "TM0284", "2%", "sour"],
        category="corrosion",
    ),

    # ------------------------------------------------------------------
    # NACE TM0177 SSC Testing  (4 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="NACE TM0177",
        clause="4",
        title="SSC test methods A B C D",
        text=(
            "NACE TM0177 defines four methods for sulfide stress cracking (SSC) testing: "
            "Method A: constant-load tensile test (standard round bar in NACE Solution A); "
            "Method B: bent beam test (three or four-point bending); "
            "Method C: C-ring test (tubular specimens under controlled strain); "
            "Method D: double cantilever beam (DCB) fracture mechanics, yields KISSC threshold."
        ),
        keywords=["SSC", "NACE", "TM0177", "methods", "tensile", "bent-beam", "C-ring", "DCB", "KISSC"],
        category="corrosion",
    ),
    StandardChunk(
        standard="NACE TM0177",
        clause="4.2",
        title="Method A acceptance criteria — SSC",
        text=(
            "Method A acceptance: specimens loaded to 80% of actual yield strength (AYS) or "
            "720 MPa minimum (for NACE MR0175 compliant materials, whichever is lower) in "
            "NACE Solution A (5% NaCl + 0.5% HAc, H2S-saturated, pH 2.7–3.3, 24°C). "
            "Test duration: 720 hours. Pass: no cracking, necking, or failure. "
            "HRC ≤22 is the maximum hardness criterion for sour-service carbon/low-alloy steels."
        ),
        keywords=["SSC", "NACE", "TM0177", "acceptance", "720h", "yield", "HRC22", "sour"],
        category="corrosion",
    ),
    StandardChunk(
        standard="NACE TM0177",
        clause="5",
        title="Stress levels for SSC testing",
        text=(
            "Standard stress levels for NACE TM0177 are 80% of minimum specified yield strength "
            "(SMYS) or 80% of AYS. For higher-strength steels (>690 MPa SMYS), the test stress "
            "may be reduced to avoid gross plastic deformation of the specimen. "
            "KISSC from Method D provides a threshold stress intensity factor (MPa√m); typical "
            "acceptance KISSC ≥ 36 MPa√m for SSC-resistant pipeline material."
        ),
        keywords=["SSC", "NACE", "stress", "SMYS", "KISSC", "TM0177", "threshold", "pipeline"],
        category="corrosion",
    ),
    StandardChunk(
        standard="NACE TM0177",
        clause="3",
        title="Environmental conditions for SSC testing",
        text=(
            "NACE TM0177 Solution A: 5% NaCl + 0.5% acetic acid, H2S-saturated at atmospheric "
            "pressure, pH 2.7–3.3, temperature 24±3°C. Solution B (seawater): per ASTM D1141. "
            "H2S gas purity: ≥99% with verified concentration. "
            "Dissolved oxygen must be <10 ppb before introducing H2S (deaerate with N2). "
            "Test vessel made of glass or H2S-resistant polymer; metallic fittings of 316L SS."
        ),
        keywords=["SSC", "NACE", "TM0177", "environment", "H2S", "pH", "temperature", "deaerate"],
        category="corrosion",
    ),

    # ------------------------------------------------------------------
    # API 510 Pressure Vessel Inspection  (6 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="API 510",
        clause="6.4",
        title="Inspection intervals — API 510",
        text=(
            "API 510 specifies maximum inspection intervals: external inspection every 5 years "
            "(or corrosion rate basis); internal inspection at half the remaining life but not "
            "exceeding 10 years for pressure vessels in general service. "
            "On-stream inspection (using UT, WFMT) may substitute for internal inspection if "
            "approved by the inspector. Intervals may be extended by risk-based inspection (RBI) "
            "analysis per API 580/581."
        ),
        keywords=["API510", "inspection", "interval", "internal", "external", "5-year", "10-year", "RBI"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 510",
        clause="7.1",
        title="Remaining life calculation — API 510",
        text=(
            "Remaining life (RL) = (actual thickness - retirement thickness) / corrosion rate. "
            "Long-term corrosion rate = (initial thickness - current thickness) / service years. "
            "Short-term corrosion rate = (previous thickness - current thickness) / interval years. "
            "The more conservative (higher) rate is used for remaining life calculation. "
            "Retirement thickness = MAWP-required thickness + CA for future service."
        ),
        keywords=["remaining", "life", "corrosion", "rate", "API510", "thickness", "retirement", "MAWP"],
        formula="RL = (t_actual - t_retire) / CR",
        category="inspection",
    ),
    StandardChunk(
        standard="API 510",
        clause="6.4.2",
        title="Half-life rule for inspection scheduling",
        text=(
            "The half-life rule per API 510: the next internal inspection shall occur before "
            "the remaining life is reduced by half, but the interval shall not exceed 10 years. "
            "If remaining life > 20 years, a fixed 10-year interval applies. "
            "If remaining life < 4 years, inspection frequency must increase. "
            "This rule ensures that at each inspection the vessel still has at least half its "
            "remaining life before the retirement thickness is reached."
        ),
        keywords=["half-life", "API510", "inspection", "interval", "remaining", "life", "10-year"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 510",
        clause="7.3",
        title="Corrosion rate determination — API 510",
        text=(
            "Corrosion rate (CR) is determined from ultrasonic thickness measurements at designated "
            "corrosion monitoring locations (CMLs). Minimum two data points separated by a known "
            "time interval are required. UT accuracy: ±0.1 mm. "
            "Point thickness measurements may be supplemented by scanning UT or guided-wave UT "
            "for coverage of large areas. Statistical methods (B-scan or C-scan) are used when "
            "corrosion is non-uniform."
        ),
        keywords=["corrosion", "rate", "UT", "CML", "thickness", "API510", "measurement", "guided-wave"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 510",
        clause="8",
        title="Fitness for service reference — API 510 and API 579",
        text=(
            "When inspection reveals damage (thinning, cracking, pitting, blisters), fitness-for-service "
            "assessment per API 579-1/ASME FFS-1 determines whether the vessel can continue in service. "
            "Level 1 assessment uses conservative screening rules. Level 2 uses detailed equations. "
            "Level 3 requires finite element analysis or fracture mechanics. "
            "FFS acceptance does not eliminate the need for corrective action or increased surveillance."
        ),
        keywords=["FFS", "fitness", "service", "API510", "API579", "assessment", "Level1", "Level2", "Level3"],
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="API 510",
        clause="6.6",
        title="Out-of-service inspection criteria",
        text=(
            "All vessels removed from service shall receive an internal inspection within 30 days "
            "unless deferred by the authorised inspector. Cold-wall vessels (refrigerated service) "
            "inspected externally for ice, frost, and condensation patterns indicating insulation "
            "failure. High-pressure equipment (>10 MPa) requires formal internal inspection before "
            "return to service after any unplanned shutdown."
        ),
        keywords=["API510", "out-of-service", "inspection", "internal", "cold-wall", "high-pressure", "shutdown"],
        category="inspection",
    ),

    # ------------------------------------------------------------------
    # API 570 Piping Inspection  (6 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="API 570",
        clause="6.3",
        title="Inspection classes and intervals — API 570",
        text=(
            "API 570 classifies piping circuits into Classes 1, 2, and 3 based on fluid hazard: "
            "Class 1 (highly toxic, hydrogen, flammable > 260°C flash): max 5-year interval. "
            "Class 2 (flammable, Class 1 steam): max 10-year interval. "
            "Class 3 (non-flammable, non-toxic, utilities): max 10-year interval. "
            "External visual inspection annually for Classes 1 and 2; 5 years for Class 3."
        ),
        keywords=["API570", "piping", "inspection", "class", "interval", "hazard", "5-year", "10-year"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 570",
        clause="7.1",
        title="Thickness measurement locations — API 570",
        text=(
            "Corrosion monitoring locations (CMLs) in API 570 piping shall be selected at: "
            "elbows and bends (high erosion/corrosion zones), tees, reducers, inlet piping "
            "to process equipment, and any point where inspection history shows higher than "
            "average corrosion rates. Minimum two CMLs per piping circuit. "
            "Deadlegs and injection points require dedicated CMLs."
        ),
        keywords=["CML", "thickness", "measurement", "API570", "elbow", "tee", "injection", "deadleg"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 570",
        clause="7.4",
        title="Short-term vs long-term corrosion rate",
        text=(
            "Short-term corrosion rate (STCR) uses the two most recent thickness measurements; "
            "long-term corrosion rate (LTCR) uses the initial and current readings. "
            "The rate that gives the shorter remaining life governs inspection planning. "
            "A significant change in CR (>25%) shall trigger investigation of process changes, "
            "inhibitor programme effectiveness, or erosion."
        ),
        keywords=["corrosion", "rate", "API570", "short-term", "long-term", "STCR", "LTCR", "remaining-life"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 570",
        clause="7.5",
        title="Retirement thickness calculation",
        text=(
            "Retirement thickness for piping: t_retire = PD / (2SEW + 2PY) from ASME B31.3/B31.1. "
            "Where t_actual ≤ t_retire, the piping shall be retired, repaired, or re-rated. "
            "Remaining life = (t_actual - t_retire) / CR. "
            "Minimum measurable thickness by contact UT: typically 1.5 mm for carbon steel pipe."
        ),
        keywords=["retirement", "thickness", "API570", "MAWP", "rerate", "repair", "piping"],
        formula="t_retire = PD / (2SEW + 2PY)",
        category="inspection",
    ),
    StandardChunk(
        standard="API 570",
        clause="7.8",
        title="Injection point inspection requirements",
        text=(
            "Injection points in API 570 are classified as high-corrosion risk due to mixing "
            "turbulence and concentration gradients. A 'injection point circuit' extends 12 pipe "
            "diameters upstream and 3 to 12 diameters downstream of the injection quill. "
            "Initial thickness survey at all CMLs within 3 months of commissioning. "
            "Re-inspection within 1,000 hours if corrosion rate exceeds 0.5 mm/yr at injection point."
        ),
        keywords=["injection", "point", "API570", "corrosion", "turbulence", "CML", "upstream", "downstream"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 570",
        clause="7.9",
        title="Dead-leg inspection requirements",
        text=(
            "Dead-legs (stagnant piping sections) in API 570 are prone to settling of corrosives, "
            "solids accumulation, and microbiologically-influenced corrosion (MIC). "
            "Dead-legs shall have dedicated CMLs at the lowest point. "
            "Maximum inspection interval for Class 1 dead-legs is 3 years. "
            "Elimination or periodic flushing of dead-legs is the preferred corrosion mitigation."
        ),
        keywords=["dead-leg", "stagnant", "API570", "MIC", "inspection", "CML", "corrosion", "flushing"],
        category="inspection",
    ),

    # ------------------------------------------------------------------
    # DNV-RP-F101 Pipeline Defect Assessment  (5 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="DNV-RP-F101",
        clause="4",
        title="Corrosion defect assessment method",
        text=(
            "DNV-RP-F101 provides a reliability-based method for assessing corroded pipeline pressure "
            "containment. The failure pressure of a corroded pipeline is: "
            "P_f = (2·t·SMTS / (D-t)) × (1 - d/t) / (1 - d/(t·Q)), "
            "where d is defect depth, t is wall thickness, D is outside diameter, SMTS is specified "
            "minimum tensile strength, and Q is a length correction factor."
        ),
        keywords=["DNV", "F101", "pipeline", "corrosion", "defect", "assessment", "failure", "pressure"],
        formula="P_f = (2t*SMTS/(D-t)) * (1-d/t) / (1-d/(t*Q))",
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="DNV-RP-F101",
        clause="4.2",
        title="Pressure containment criterion",
        text=(
            "The corroded pipeline is acceptable if the predicted failure pressure P_f exceeds "
            "γ_m × MAOP, where MAOP is maximum allowable operating pressure and γ_m is a safety "
            "factor. For safety class Normal (offshore), γ_m = 1.39 (90th percentile corrosion "
            "depth); for High safety class, γ_m = 1.61. "
            "Single defects and interacting defects (colonies) are assessed separately."
        ),
        keywords=["DNV", "F101", "MAOP", "safety", "factor", "pressure", "containment", "offshore"],
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="DNV-RP-F101",
        clause="4.3",
        title="d/t depth ratio limits",
        text=(
            "DNV-RP-F101 limits: corrosion depth d/t must be less than 0.85 (85% of wall thickness) "
            "for assessment to be valid. Defects with d/t > 0.85 shall be treated as through-wall "
            "and the pipeline must be repaired. Depth d is measured as maximum pit depth or "
            "average depth depending on whether point or area method is used."
        ),
        keywords=["depth", "ratio", "d/t", "DNV", "F101", "85%", "wall", "thickness", "pit"],
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="DNV-RP-F101",
        clause="4.4",
        title="Length correction factor Q",
        text=(
            "The length correction factor Q = sqrt(1 + 0.31 (L²/(D·t))), where L is the axial "
            "length of the corrosion defect, D is the pipe outside diameter, t is wall thickness. "
            "Q accounts for the biaxial stress state in the corroded region. For short defects "
            "(L²/(D·t) < 0.8), Q approaches 1.0 (circumferential fracture controls). "
            "For long defects, Q increases reducing the failure pressure significantly."
        ),
        keywords=["length", "correction", "factor", "Q", "DNV", "F101", "defect", "axial"],
        formula="Q = sqrt(1 + 0.31*(L^2/(D*t)))",
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="DNV-RP-F101",
        clause="2",
        title="Safety factor selection — DNV-RP-F101",
        text=(
            "Safety factors in DNV-RP-F101 depend on safety class and measurement method. "
            "Safety class Low (minor consequence): γ_m = 1.08; Normal: γ_m = 1.39; High: γ_m = 1.61. "
            "If ILI (in-line inspection) depth measurement error < 10% wall thickness (80th percentile), "
            "the lower bound safety factor applies. Manual measurement (pit gauge) uses the 90th "
            "percentile depth for defect sizing."
        ),
        keywords=["safety", "factor", "DNV", "F101", "ILI", "inspection", "measurement", "error"],
        category="fitness_for_service",
    ),

    # ------------------------------------------------------------------
    # ASME Section IX Welding — expanded  (8 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME IX",
        clause="QW-253",
        title="Essential variables for SMAW",
        text=(
            "Essential variables for SMAW (shielded metal arc welding) procedure qualification "
            "per ASME IX QW-253: change in P-number, increase in carbon content, change in "
            "filler metal F-number, change in A-number (weld metal composition), change in "
            "electrode diameter by more than 1/8 in, change in position, preheat decrease > 55°C, "
            "addition of PWHT, change in impact test temperature, change in joint design."
        ),
        keywords=["SMAW", "ASME", "Section IX", "essential", "variables", "WPS", "P-number", "F-number"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-256",
        title="Essential variables for GTAW",
        text=(
            "Essential variables for GTAW (TIG welding) procedure qualification per QW-256: "
            "change in P-number or S-number, change in F-number filler, change from single to "
            "multiple pass per side, change in shielding gas type or mixture, change in position, "
            "deletion of backing gas, change in current type (AC/DC) or polarity, "
            "addition of filler metal when none was used (or vice versa)."
        ),
        keywords=["GTAW", "TIG", "ASME", "Section IX", "essential", "variables", "shielding", "gas"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-288",
        title="Essential variables for FCAW",
        text=(
            "Essential variables for FCAW (flux-cored arc welding) per QW-288: change in P-number, "
            "change in F-number of filler, change in shielding gas composition or flow rate by "
            "more than 10%, change from external gas shielding to self-shielding (or vice versa), "
            "change in position, change in current type, change in electrode diameter. "
            "FCAW-G (gas-shielded) and FCAW-S (self-shielded) are separate processes."
        ),
        keywords=["FCAW", "flux-cored", "ASME", "Section IX", "essential", "variables", "gas", "shielding"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-200.2",
        title="WPS qualification test requirements",
        text=(
            "A Welding Procedure Specification (WPS) is supported by a Procedure Qualification "
            "Record (PQR). The PQR documents actual welding conditions during a test weld and "
            "results of mechanical tests. Required mechanical tests per ASME IX QW-150/160: "
            "transverse tensile (failure load ≥ lesser of base metal or deposited weld metal UTS), "
            "guided bend tests (face, root, side), impact tests when required by the construction code."
        ),
        keywords=["WPS", "PQR", "ASME", "Section IX", "qualification", "tensile", "bend", "impact"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-200",
        title="PQR documentation requirements",
        text=(
            "The PQR (Procedure Qualification Record) per ASME IX shall include: actual values "
            "of all essential variables, welding parameters recorded during the test (current, "
            "voltage, travel speed, interpass temperature), identification of test coupons, "
            "results of mechanical tests signed by the examiner. "
            "PQRs may be used to support multiple WPSs if all essential variable ranges are covered."
        ),
        keywords=["PQR", "ASME", "Section IX", "documentation", "essential", "variables", "coupon", "test"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-300",
        title="Welder performance qualification",
        text=(
            "Welder performance qualification (WPQ) per ASME IX QW-300 demonstrates a welder's "
            "ability to make sound welds. The welder must pass mechanical tests (bend tests) or "
            "volumetric NDE (RT or UT) on a test coupon. Continuity: if a welder has not "
            "performed the qualified process for > 6 months, requalification is required. "
            "WPQ is specific to the process, position, and thickness range."
        ),
        keywords=["welder", "performance", "qualification", "WPQ", "ASME", "Section IX", "continuity", "requalification"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-420",
        title="P-number groupings — base metal",
        text=(
            "ASME IX assigns P-numbers to base metals for procedure qualification: "
            "P-1 (carbon steel, Fe<0.35%C); P-3 (alloy steel, 0.5-2%Cr); "
            "P-4 (alloy steel, 2-3%Cr: P22); P-5A (5Cr-0.5Mo: P5/P9); "
            "P-8 (300-series austenitic SS); P-9A (2.25-9Ni low temp steel); "
            "P-10 (duplex SS); P-41 through P-49 (aluminium alloys); "
            "P-51 through P-53 (copper alloys). P-number qualification covers all "
            "lower P-numbers in the same group."
        ),
        keywords=["P-number", "ASME", "Section IX", "base", "metal", "grouping", "carbon", "stainless"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-432",
        title="F-number filler metal groupings",
        text=(
            "F-numbers group filler metals by similar usability characteristics: "
            "F-1 (cellulosic electrodes: E6010, E7010); F-2 (titania: E6012); "
            "F-3 (lime iron powder: E6020); F-4 (low hydrogen: E7016, E7018); "
            "F-5 (austenitic SS: E308, E316); F-6 (bare solid wire: ER70S-3/6); "
            "F-21 through F-45 (Ni alloys: ENiCrFe-2, ERNiCrMo-3). "
            "Qualification with higher F-number does not qualify lower F-numbers."
        ),
        keywords=["F-number", "filler", "metal", "ASME", "Section IX", "grouping", "electrode", "austenitic"],
        category="welding",
    ),

    # ------------------------------------------------------------------
    # AWS D1.1 Structural Welding  (5 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="AWS D1.1",
        clause="4.1",
        title="Prequalified WPS requirements — AWS D1.1",
        text=(
            "AWS D1.1 prequalified WPS status applies when all welding variables are within "
            "the prequalified limits of Clause 4 (joint details, preheat, electrode, position). "
            "Prequalified processes: SMAW, SAW, GMAW (except GMAW-S), FCAW. "
            "A prequalified WPS does not require PQR testing but must be written and signed. "
            "Non-prequalified joints or variables require qualification by test per AWS D1.1 Clause 6."
        ),
        keywords=["AWS", "D1.1", "prequalified", "WPS", "SMAW", "SAW", "GMAW", "FCAW", "structural"],
        category="welding",
    ),
    StandardChunk(
        standard="AWS D1.1",
        clause="3",
        title="Prequalified joint design details",
        text=(
            "AWS D1.1 Table 4.9 provides prequalified joint details: groove angle, root opening, "
            "root face dimensions for butt and T-joints. Minimum root face for single-V groove: "
            "0 to 3 mm. Groove angle: 60° for complete joint penetration (CJP) single V. "
            "Effective throat for partial penetration (PJP) groove welds: depth of penetration "
            "minus 3 mm for groove angles < 60°; at depth for angles ≥ 60°."
        ),
        keywords=["AWS", "D1.1", "joint", "design", "groove", "angle", "root", "throat", "prequalified"],
        category="welding",
    ),
    StandardChunk(
        standard="AWS D1.1",
        clause="8",
        title="Inspection requirements — VT, UT, RT (AWS D1.1)",
        text=(
            "AWS D1.1 inspection requirements: visual examination (VT) of all welds by CWI. "
            "Radiographic testing (RT) or ultrasonic testing (UT) for CJP groove welds in tension "
            "as specified by contract documents or engineer. UT is preferred for thick sections "
            "(>38 mm) where RT sensitivity is reduced. Magnetic particle (MT) or liquid penetrant "
            "(PT) for surface discontinuities on fillet welds."
        ),
        keywords=["AWS", "D1.1", "inspection", "VT", "UT", "RT", "CWI", "CJP", "fillet", "MT", "PT"],
        category="inspection",
    ),
    StandardChunk(
        standard="AWS D1.1",
        clause="8.12",
        title="Acceptance criteria for discontinuities",
        text=(
            "AWS D1.1 visual acceptance criteria: undercut ≤ 1 mm (2 mm for non-tension members), "
            "porosity ≤ 10 mm cumulative in any 25 mm weld length, no cracks. "
            "RT acceptance: porosity pore size ≤ T/3 (max 10 mm); slag ≤ 2/3T for individual "
            "inclusions. UT acceptance per AWS D1.1 Table 8.2 based on discontinuity class and "
            "amplitude relative to reference level."
        ),
        keywords=["AWS", "D1.1", "acceptance", "criteria", "undercut", "porosity", "crack", "UT", "RT"],
        category="inspection",
    ),
    StandardChunk(
        standard="AWS D1.1",
        clause="4.7",
        title="Engineer approval for unlisted base metals",
        text=(
            "Base metals not listed in AWS D1.1 Annex M may be used with written Engineer approval. "
            "The Engineer shall review the weld mechanical properties, preheat requirements, and "
            "compatibility with filler metal. The Engineer may require procedure qualification testing "
            "per Clause 6. Carbon equivalent (CE = C + Mn/6 + (Cr+Mo+V)/5 + (Ni+Cu)/15) "
            "is used to assess weld cracking risk; CE > 0.45 requires preheat."
        ),
        keywords=["AWS", "D1.1", "base", "metal", "unlisted", "engineer", "approval", "carbon", "equivalent", "preheat"],
        formula="CE = C + Mn/6 + (Cr+Mo+V)/5 + (Ni+Cu)/15",
        category="welding",
    ),

    # ------------------------------------------------------------------
    # ASME B31.3 — additional clauses  (4 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME B31.3",
        clause="302.3.4",
        title="Weld joint efficiency and quality factor",
        text=(
            "ASME B31.3 pipe weld quality factor W: furnace butt weld (ASTM A53 Grade A) W=0.60; "
            "electric resistance weld W=0.85; double-welded butt weld W=1.0. "
            "The joint quality factor E applies to seamed pipe; seamless pipe uses E=1.0. "
            "Radiographic examination per Table 302.3.4 allows enhancement of quality factor: "
            "spot RT raises W to 0.90; 100% RT to 1.0 for all weld types."
        ),
        keywords=["B31.3", "weld", "joint", "efficiency", "quality", "factor", "RT", "seamless"],
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="345",
        title="Pressure test requirements — B31.3",
        text=(
            "B31.3 hydrostatic test: 1.5 × design pressure × (allowable stress at test temp / "
            "allowable stress at design temp). Minimum hold time 10 minutes. "
            "Pneumatic test (1.1 × P_design) when water damage would result or piping cannot "
            "support water weight. Leak test at 0 gauge pressure using soap solution or "
            "helium/tracer gas is alternative for Category D fluid service."
        ),
        keywords=["pressure", "test", "B31.3", "hydrostatic", "pneumatic", "leak", "1.5x", "Category-D"],
        category="inspection",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="304.2",
        title="Branch connections and reinforcement — B31.3",
        text=(
            "ASME B31.3 branch connection reinforcement area = d1 × T_h (per unit arc length), "
            "where d1 is the effective length of run pipe removed and T_h is the header minimum "
            "thickness. Integrally-reinforced fittings (weldolets, sockolets, sweepolets) are "
            "acceptable when rated ≥ run pipe. Stress intensification factors (SIFs) for branch "
            "connections are used in flexibility analysis per Appendix D."
        ),
        keywords=["branch", "connection", "reinforcement", "B31.3", "weldolet", "SIF", "area", "replacement"],
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="A",
        title="Category M fluid service — highly hazardous",
        text=(
            "Category M (B31.3 Appendix M) applies to fluids with potential for serious irreversible "
            "harm to persons from a single exposure: HF acid, chlorine, hydrogen cyanide, phosgene. "
            "Requirements: 100% radiographic or ultrasonic examination of all butt welds; "
            "hydrostatic leak test of every joint; no threaded joints in sizes DN50+; "
            "special inspection plans and material traceability."
        ),
        keywords=["Category-M", "B31.3", "hazardous", "HF", "chlorine", "100%RT", "leak", "test"],
        category="piping",
    ),

    # ------------------------------------------------------------------
    # API 580 / 581 — Risk-Based Inspection  (4 chunks)
    # ------------------------------------------------------------------
    StandardChunk(
        standard="API 580",
        clause="4",
        title="RBI methodology overview",
        text=(
            "Risk-Based Inspection (RBI) per API 580 quantifies risk as the combination of "
            "probability of failure (PoF) and consequence of failure (CoF): Risk = PoF × CoF. "
            "PoF is determined from damage mechanisms, inspection effectiveness, and time. "
            "CoF accounts for safety, environmental, and business consequences. "
            "RBI results in inspection intervals tailored to each equipment item's actual risk."
        ),
        keywords=["RBI", "risk-based", "inspection", "API580", "probability", "consequence", "PoF", "CoF"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 581",
        clause="3",
        title="Damage factor calculation — API 581",
        text=(
            "API 581 quantitative RBI calculates a damage factor (DF) for each active damage "
            "mechanism (thinning, SCC, HIC/SOHIC, brittle fracture, mechanical fatigue). "
            "Thinning DF = f(corrosion rate, inspection effectiveness, art factor). "
            "SCC DF depends on susceptibility (high/medium/low) and inspection category. "
            "Combined DF = product of individual DFs; PoF = DF × generic failure frequency."
        ),
        keywords=["API581", "damage", "factor", "thinning", "SCC", "HIC", "RBI", "PoF", "corrosion"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 580",
        clause="9",
        title="Inspection planning from RBI results",
        text=(
            "API 580 inspection planning: high-risk equipment gets highest priority and most "
            "effective inspection methods (AUT, phased array UT, RT). "
            "Inspection effectiveness categories: A (highly effective, >90% POD), "
            "B (usually effective, 70-90% POD), C (fairly effective, 50-70% POD), "
            "D (poorly effective, <50% POD). "
            "RBI re-assessment required after any inspection, process change, or design modification."
        ),
        keywords=["API580", "inspection", "planning", "POD", "effectiveness", "PAUT", "AUT", "priority"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 581",
        clause="5",
        title="Consequence of failure — financial and safety",
        text=(
            "API 581 consequence analysis includes flammable/toxic fluid release modelling "
            "(pool fire, jet fire, vapour cloud explosion, dispersion) using consequence areas. "
            "Financial consequence = equipment damage cost + lost production + cleanup costs. "
            "Risk target: risk matrix with risk = PoF × CoF plotted on 5×5 matrix. "
            "Tolerable risk threshold typically set at company risk tolerance guidelines."
        ),
        keywords=["API581", "consequence", "failure", "fire", "explosion", "financial", "risk-matrix", "RBI"],
        category="inspection",
    ),

    # ==================================================================
    # EXPANSION BLOCK — pushing to 400+ chunks
    # ==================================================================

    # ------------------------------------------------------------------
    # ASME VIII Div 1 — additional clauses
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-27(c)(1)",
        title="Cylindrical shell thickness under internal pressure",
        text=(
            "For cylindrical shells under internal pressure, minimum required thickness t = PR/(SE - 0.6P), "
            "where P = design pressure, R = inside radius, S = allowable stress, E = weld joint efficiency. "
            "When t exceeds 0.5R, the formula for thick shells applies per UG-27(d). "
            "Corrosion allowance is added to the calculated minimum thickness. "
            "All dimensions in consistent units: psi and inches, or MPa and mm."
        ),
        keywords=["cylindrical","shell","thickness","UG-27","pressure","radius","allowable","stress"],
        formula="t = PR / (SE - 0.6P)",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-32",
        title="Formed heads — ellipsoidal, hemispherical, torispherical",
        text=(
            "2:1 Semi-ellipsoidal head: t = PD/(2SE - 0.2P). "
            "Hemispherical head: t = PL/(2SE - 0.2P). "
            "Torispherical (flanged and dished) head with L/r = 16.67: t = 0.885PL/(SE - 0.1P). "
            "Conical sections: t = PD/(2cos(alpha)(SE - 0.6P)) where alpha = half-apex angle. "
            "Flat heads per UG-34 use t = d × SQRT(CP/SE) with factor C from Table UG-34."
        ),
        keywords=["head","ellipsoidal","hemispherical","torispherical","conical","UG-32","formed"],
        formula="t = PD / (2SE - 0.2P)",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-37",
        title="Nozzle reinforcement area replacement",
        text=(
            "Area required A = d × tr × F, where d = finished opening diameter, tr = required shell thickness, "
            "F = correction factor (1.0 for most cases). "
            "Area available in shell A1, in nozzle wall A2, in outward nozzle A3, and in welds A41+A42+A43. "
            "Total available area must equal or exceed required area: A1 + A2 + A3 + A41 + A42 + A43 >= A. "
            "Reinforcing pad area limited to within reinforcement zone, diameter = d + 2(t_s + t_n)."
        ),
        keywords=["nozzle","reinforcement","UG-37","area","opening","pad","shell"],
        formula="A = d × tr × F",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UCS-66",
        title="Impact test requirements for carbon and low-alloy steels",
        text=(
            "UCS-66 governs minimum design metal temperature (MDMT) for carbon steel pressure vessels. "
            "Impact tests per UG-84 required for MDMT below the curve temperature at the governing thickness. "
            "Curves A, B, C, D correspond to increasing toughness; most carbon steels follow Curve B. "
            "MDMT can be reduced without impact testing if coincident ratio of required/actual thickness < 1.0 "
            "per UCS-66(b)(1)(b): MDMT reduction up to 17 degrees F (9.4 degrees C) per the formula."
        ),
        keywords=["MDMT","impact","test","UCS-66","carbon","steel","toughness","curve","low-temperature"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UW-11",
        title="Radiographic examination — full, spot, exempt",
        text=(
            "UW-11(a): Full radiography required for all butt welds in pressure parts when design pressure "
            "exceeds 50 psi and joint efficiency E=1.0 is claimed, and for lethal service (UW-2). "
            "UW-11(b): Spot radiography uses E=0.85 for butt welds; minimum 1 spot per 50 ft (15 m) of weld. "
            "UW-11(c): RT exempt welds use E=0.70 for double-welded or E=0.60 for single-welded butt joints. "
            "Acceptance criteria for RT per UW-51 (full RT) or UW-52 (spot RT)."
        ),
        keywords=["radiography","RT","UW-11","joint","efficiency","spot","full","butt","weld","lethal"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UW-40",
        title="Post-weld heat treatment requirements",
        text=(
            "PWHT mandatory for carbon steel P-1 material when nominal thickness exceeds 1.25 in (32 mm). "
            "PWHT temperature range for P-1: 1100-1200 degrees F (595-650 degrees C). "
            "For P-4 (Cr-Mo) steels: 1300-1400 degrees F (705-760 degrees C). "
            "Heating rate above 800 degrees F: max 200 degrees F/hr per inch of thickness; cooling rate same. "
            "PWHT may be waived per UW-40(f) for P-1 materials with preheat >= 200 degrees F and t <= 1.5 in under certain conditions."
        ),
        keywords=["PWHT","post-weld","heat","treatment","UW-40","temperature","P-1","carbon","Cr-Mo"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-99",
        title="Hydrostatic test requirements",
        text=(
            "Hydrostatic test pressure = 1.3 x MAWP x (S_test / S_design), where S values are allowable stresses "
            "at test temperature and design temperature respectively. "
            "Test shall be performed after all heat treatment and before application of external coatings. "
            "Minimum test duration: hold pressure for sufficient time to examine all joints and connections. "
            "Test medium: water at minimum 60 degrees F (16 degrees C); vent valves required at high points."
        ),
        keywords=["hydrostatic","test","UG-99","1.3","MAWP","pressure","water","hold"],
        formula="P_test = 1.3 x MAWP x (S_test / S_design)",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-125",
        title="Pressure relief devices — general requirements",
        text=(
            "Every pressure vessel shall be provided with pressure relief device(s) set at or below MAWP. "
            "Safety valves for steam service: spring-loaded pop-action; set pressure tolerance +/-2 percent. "
            "Relief valves for liquid service: full-lift at 10 percent overpressure. "
            "Rupture disks per UG-127: stamped with burst pressure and temperature; used alone or in series with valve. "
            "Combined rupture disk and safety valve: disk must not restrict valve flow; disk bursts within 5 percent of set pressure."
        ),
        keywords=["relief","valve","rupture","disk","UG-125","pressure","device","safety","MAWP"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UG-84",
        title="Charpy impact test requirements and acceptance criteria",
        text=(
            "Charpy V-notch impact tests per UG-84 use standard 10x10 mm specimens at specified temperature. "
            "Minimum absorbed energy: carbon/low-alloy steel >= 15 ft-lbf (20 J) average, 12 ft-lbf (16 J) minimum for one. "
            "Lateral expansion >= 15 mils (0.38 mm) is alternative acceptance criterion. "
            "Subsize specimens permitted when material thickness is less than 11 mm with correction factors applied. "
            "Tests required for each heat of material; one set of three specimens per plate/heat/thickness."
        ),
        keywords=["Charpy","impact","UG-84","CVN","absorbed","energy","20J","lateral","expansion","toughness"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UHT-5",
        title="High-alloy steel quenched and tempered requirements",
        text=(
            "UHT materials (Q&T high-strength steels such as SA-517, SA-592) limited to MDMT >= -150 degrees F (-101 degrees C). "
            "Maximum specified minimum yield strength limited to 100 ksi (690 MPa) for pressure-containing parts. "
            "All butt welds require full RT per UHT-57. "
            "PWHT not required but preheat per UHT-82 mandatory for materials thicker than 1.5 in (38 mm). "
            "Repair welds in Q&T steels require re-quench and temper or approved temper-bead technique."
        ),
        keywords=["UHT","high-strength","Q&T","quenched","tempered","SA-517","690MPa","MDMT","preheat"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME VIII Div 1",
        clause="UW-15",
        title="Strength of welded joints — butt weld efficiency",
        text=(
            "UW-15 governs tensile strength of groove (butt) welds in pressure parts. "
            "Tensile strength of weld joint shall meet or exceed minimum tensile strength of base metal. "
            "Weld deposits must be selected from SFA-5 filler metals with UTS >= base metal UTS. "
            "Joint efficiency E accounts for weld quality and examination level: "
            "E=1.0 (full RT), E=0.85 (spot RT), E=0.70 (no RT, double-welded), E=0.60 (single-welded)."
        ),
        keywords=["UW-15","weld","joint","efficiency","tensile","strength","groove","butt","E-factor"],
        category="welding",
    ),

    # ------------------------------------------------------------------
    # ASME B31.3 process piping additional clauses
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME B31.3",
        clause="304.1.2",
        title="Straight pipe wall thickness — internal pressure",
        text=(
            "B31.3 minimum wall thickness: t_m = t + c, where t = PD/(2(SE + PY)), "
            "c = sum of mechanical, corrosion, and erosion allowances. "
            "Y = 0.4 for ferritic steels at T <= 482 degrees C; D = outside diameter; S = allowable stress; E = joint quality factor. "
            "Mill undertolerance subtracted from nominal wall: effective t_min = nominal x (1 - 12.5%) for seamless pipe. "
            "Pressure design thickness t shall not be negative."
        ),
        keywords=["B31.3","wall","thickness","304.1","pressure","formula","mill","tolerance","piping"],
        formula="t = PD / (2(SE + PY))",
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="319.4",
        title="Flexibility analysis — thermal expansion",
        text=(
            "B31.3 requires flexibility analysis when system is not essentially a duplicate of previously analysed system "
            "or when simplified criterion is not satisfied. "
            "Sustained stresses (weight, pressure) must be <= S_h; occasional loads add 1.33 x S_h. "
            "Expansion stress range: S_E = SQRT(S_b**2 + 4S_t**2), must be <= S_A = f(1.25S_c + 0.25S_h). "
            "Formal flexibility analysis required per 119.7 for complex piping configurations."
        ),
        keywords=["B31.3","flexibility","thermal","expansion","319","stress","range","piping","analysis"],
        formula="S_E = SQRT(S_b^2 + 4S_t^2)",
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="341",
        title="Required examination — Normal fluid service",
        text=(
            "B31.3 examination for normal fluid service: visual examination (VT) of all welds mandatory. "
            "Random radiographic or UT examination: 5 percent of all butt welds per line (minimum 1 weld). "
            "When random examination reveals rejectable defects, examine two additional welds for each defect found. "
            "Liquid penetrant (PT) or magnetic particle (MT) for branch connections and socket welds when specified. "
            "All socket welds require minimum fillet size equal to pipe wall thickness or 6 mm, whichever is greater."
        ),
        keywords=["B31.3","examination","RT","VT","random","5%","socket","weld","normal","service"],
        category="inspection",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="331",
        title="Preheat requirements — B31.3",
        text=(
            "B31.3 preheat: P-1 carbon steel t > 25 mm requires 79 degrees C (175 degrees F) minimum. "
            "P-4 Cr-Mo 1.25-3Cr: 177 degrees C (350 degrees F) for t > 13 mm; all thicknesses for Cr > 2.25. "
            "P-5 (5-9Cr-Mo): 204 degrees C (400 degrees F) minimum for all thicknesses. "
            "P-15E (duplex SS 2205): interpass temperature maximum 150 degrees C to control ferrite content. "
            "Preheat maintained throughout welding; monitor with calibrated contact pyrometer or Tempilstik."
        ),
        keywords=["preheat","B31.3","331","P-1","P-4","Cr-Mo","temperature","carbon","duplex"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="303",
        title="Design pressure and temperature definitions — B31.3",
        text=(
            "Design pressure per B31.3 shall not be less than maximum operating pressure including surge effects. "
            "Surge (water hammer) allowance: operating pressure may be exceeded by 33 percent for <= 10 hours per year "
            "or 20 percent if more frequent, provided cyclic and fatigue effects are checked. "
            "Design temperature: maximum sustained operating temperature based on metal temperature from process fluids. "
            "Vacuum service: design at full vacuum plus applicable external pressure."
        ),
        keywords=["B31.3","design","pressure","temperature","surge","water-hammer","vacuum","303"],
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="306",
        title="Fittings — pressure-temperature ratings",
        text=(
            "B31.3 fittings must meet ASME/ANSI standards: flanges per B16.5 (NPS <= 24) or B16.47 (NPS 26-60). "
            "Pressure-temperature ratings per B16.5 Class: 150, 300, 600, 900, 1500, 2500. "
            "Class 150 carbon steel flange: 290 psi at ambient, reducing with temperature. "
            "Butt-welding fittings (elbows, tees, reducers) per ASME B16.9; rating same as matching pipe. "
            "Check valve and globe valve ratings per B16.34 for the applicable material group."
        ),
        keywords=["fittings","B16.5","flange","rating","class","150","300","600","B31.3","306","pressure-temperature"],
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.3",
        clause="321",
        title="Material selection for elevated temperature service",
        text=(
            "B31.3 materials for elevated temperature: allowable stresses are time-dependent above certain temperatures. "
            "Carbon steel (A106 Gr.B): allowable stress reduces significantly above 370 degrees C; creep governs above 427 degrees C. "
            "Austenitic SS (A312 TP316): usable to 815 degrees C; sensitisation risk 425-815 degrees C — use 316L or 321/347. "
            "Cr-Mo alloys (P11, P22, P91): preferred for elevated temperature piping; P91 used to 600 degrees C in power generation. "
            "Dissimilar metal welds (DMW) between ferritic and austenitic: manage differential thermal expansion."
        ),
        keywords=["B31.3","elevated","temperature","creep","321","austenitic","Cr-Mo","P91","DMW","material"],
        category="piping",
    ),

    # ------------------------------------------------------------------
    # API 650 welded steel tanks
    # ------------------------------------------------------------------
    StandardChunk(
        standard="API 650",
        clause="5.6",
        title="Shell design — one-foot method",
        text=(
            "API 650 one-foot method calculates shell course thickness: "
            "t_d = [4.9D(H - 0.3)G] / (S_d x E) + CA, and "
            "t_t = [4.9D(H - 0.3)] / (S_t x E), where D = tank diameter in meters, H = fill height, "
            "G = specific gravity, S_d = allowable design stress, S_t = hydro-test stress. "
            "Required thickness is the greater of t_d or t_t evaluated at 0.3 m above course bottom. "
            "Corrosion allowance CA added to t_d only."
        ),
        keywords=["API650","shell","thickness","one-foot","design","hydrostatic","course","S_d"],
        formula="t = [4.9D(H-0.3)G] / (S_d x E) + CA",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 650",
        clause="5.3",
        title="Bottom plate thickness and minimum requirements",
        text=(
            "API 650 tank bottom: annular bottom plates minimum 6 mm (0.25 in.) nominal thickness before CA. "
            "Sketch bottom plates (non-annular): minimum 6 mm nominal. "
            "Annular plate width: minimum 600 mm for tanks with diameter > 18 m. "
            "Settlement: bottom uniformly supported; differential settlement < L/500 at periphery. "
            "Cathodic protection on underside recommended for soil contact."
        ),
        keywords=["API650","bottom","plate","annular","thickness","6mm","settlement","cathodic","protection"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 650",
        clause="E.6",
        title="Seismic design — API 650 Appendix E",
        text=(
            "API 650 Appendix E seismic design uses spectral acceleration approach. "
            "Impulsive component (rigid liquid moves with tank) determines overturning moment. "
            "Convective component (sloshing) determines freeboard requirement. "
            "Anchor bolts designed for combined overturning and internal pressure uplift. "
            "Soil-structure interaction included via effective peak ground acceleration maps per ASCE 7 or IBC."
        ),
        keywords=["API650","seismic","Appendix-E","sloshing","freeboard","anchor","bolt","overturning"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 650",
        clause="7",
        title="Roof design — fixed and floating roof requirements",
        text=(
            "API 650 fixed cone roof: minimum 4.76 mm (3/16 in.) nominal plates; slope >= 1:16; "
            "designed for 1.2 kPa live load plus self-weight plus design snow and wind. "
            "Floating roofs reduce VOC emissions; single-deck pontoon: rim seal gap <= 9.5 mm. "
            "Secondary seal required for tanks storing crude or light products. "
            "Internal floating roofs per Appendix H: aluminium geodesic or contact decks reduce evaporative losses."
        ),
        keywords=["API650","roof","fixed","floating","cone","internal","pontoon","seal","VOC","live-load"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 650",
        clause="12",
        title="In-service inspection per API 650 and API 653",
        text=(
            "API 650 in-service requirements supplemented by API 653 for tanks in operation. "
            "External inspection: visual every 5 years; check shell, roof, foundation, coating condition. "
            "Internal inspection: interval based on corrosion rate, maximum 10 years for critical tanks. "
            "Floor scan: MFL (magnetic flux leakage) scanning mandatory for API 653 inspections. "
            "Minimum remaining floor thickness: 50 percent of original or 2.5 mm plus corrosion allowance."
        ),
        keywords=["API650","API653","inspection","interval","floor","MFL","corrosion","maintenance","repair"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 650",
        clause="4",
        title="Materials of construction — API 650",
        text=(
            "API 650 shell and roof materials: ASTM A36 (up to 38 mm), A283 Gr.C/D, A285 Gr.C, "
            "A516 Gr.55/60/65/70, A537 Cl.1/2, A573 Gr.58/65/70. "
            "High-strength: A633, A678 for large tanks or seismic zones. "
            "Impact test exemption: plates <= 10 mm need no CVN for MDMT >= -29 degrees C per Table 4-2a. "
            "Stainless steel shells (Appendix F): 304L, 316L with modified design allowable stresses."
        ),
        keywords=["API650","material","A516","A36","A283","shell","impact","CVN","stainless","304L"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 650",
        clause="8",
        title="Weld examination and testing — API 650",
        text=(
            "API 650 weld examination: vertical shell seams — minimum spot RT (1 shot per 30 m). "
            "Horizontal seams — spot RT at 1 per 60 m. All T-joints — RT mandatory. "
            "Floor-to-shell welds: vacuum-box test using soap solution at all lap welds. "
            "Hydro test (water fill): fill to design liquid level; hold 24 hours; inspect for leaks. "
            "Shell settlement survey at quarter points after fill to verify foundation integrity."
        ),
        keywords=["API650","RT","weld","examination","vacuum-box","hydro","test","T-joint","floor","shell"],
        category="inspection",
    ),

    # ------------------------------------------------------------------
    # ASME B31.1 power piping
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME B31.1",
        clause="104.1.2",
        title="Straight pipe minimum wall thickness — B31.1",
        text=(
            "B31.1 minimum pipe wall thickness: t_m = PD/(2(SE + Py)) + A, "
            "where A = additional mechanical/corrosion/erosion allowances, E = weld joint factor, "
            "y = 0.4 for ferritic steels, S = allowable stress at design temperature. "
            "Mill tolerance subtracted: specified minimum wall = nominal minus 12.5% for ASTM seamless pipe. "
            "Nominal wall thickness schedule selected >= t_m including all allowances."
        ),
        keywords=["B31.1","wall","thickness","104","pressure","formula","power","piping","mill","tolerance"],
        formula="t_m = PD / (2(SE + Py)) + A",
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.1",
        clause="102.3.2",
        title="Allowable stress basis — B31.1",
        text=(
            "B31.1 allowable stress S at temperature = min(UTS/4, 2/3 x Sy, creep rupture strength). "
            "B31.1 uses 4:1 safety factor on UTS, more conservative than B31.3 which uses 3:1. "
            "Above creep range, S = min(90 percent x 0.01 percent/hr creep stress, 100 percent x 0.01 percent per 1000h, rupture/1.5). "
            "Weld joint efficiency factors in Table 102.4.3 for different pipe specifications. "
            "Material properties from Appendix A (ferrous) and Appendix B (non-ferrous)."
        ),
        keywords=["B31.1","allowable","stress","102","UTS/4","safety-factor","creep","power-piping"],
        formula="S = min(UTS/4, 2Sy/3)",
        category="piping",
    ),
    StandardChunk(
        standard="ASME B31.1",
        clause="136.4",
        title="Examination — B31.1 mandatory NDE",
        text=(
            "B31.1 mandatory examination: 100 percent RT for Category D (>= 3.45 MPa and T >= 482 degrees C). "
            "Progressive sampling examination for standard service: 5 percent RT; when rejectable defects found, "
            "examine two more; if defects found again, examine all welds of that welder and procedure. "
            "P-91 and P-92 butt welds: 100 percent UT recommended by industry even if code requires only 5 percent RT. "
            "Hardness testing after PWHT: P-91 target 190-265 HV; P-22: 120-220 HV."
        ),
        keywords=["B31.1","examination","RT","136","5%","P91","hardness","PWHT","NDE","progressive"],
        category="inspection",
    ),

    # ------------------------------------------------------------------
    # API 510 pressure vessel inspection
    # ------------------------------------------------------------------
    StandardChunk(
        standard="API 510",
        clause="6",
        title="Inspection intervals — external, internal, on-stream",
        text=(
            "API 510 inspection intervals: external visual every 5 years or half RBI interval. "
            "Internal inspection: maximum 10 years or half remaining life, whichever is less. "
            "RBI assessment per API 580/581 may extend intervals; documented and approved by Owner-User. "
            "Remaining life = (actual thickness - retirement thickness) / corrosion rate. "
            "Retirement thickness = required thickness from design code plus future corrosion allowance."
        ),
        keywords=["API510","inspection","interval","internal","external","RBI","remaining-life","corrosion-rate"],
        formula="Remaining life = (t_actual - t_min) / corrosion_rate",
        category="inspection",
    ),
    StandardChunk(
        standard="API 510",
        clause="7",
        title="Pressure testing during or after repair",
        text=(
            "API 510 pressure testing after repair: hydrostatic test at 1.3 x MAWP x (S_new / S_original) "
            "or pneumatic test at 1.1 x MAWP when hydrostatic test is impractical. "
            "Acoustic emission monitoring may replace hydrostatic test with Owner-User approval. "
            "Post-repair test may be waived by Inspection Engineer for minor repairs of non-pressure parts. "
            "Fitness-for-service per API 579 used to justify re-rating without full hydrostatic test."
        ),
        keywords=["API510","pressure","test","repair","hydrostatic","1.3","MAWP","pneumatic","FFS","API579"],
        formula="P_test = 1.3 x MAWP x (S_new / S_original)",
        category="inspection",
    ),
    StandardChunk(
        standard="API 510",
        clause="8",
        title="Repair and alteration — API 510",
        text=(
            "API 510 repairs: all pressure-boundary repairs require Authorized Inspector (AI) involvement. "
            "Hot-work repairs on active vessels: in-service welding procedures per API 2201. "
            "Weld repair procedures: qualified per ASME IX; same or compatible base metal P-number group. "
            "PWHT after repair: required per original code of construction unless FFS exemption justified. "
            "Alteration: any change to design temperature, pressure, or materials requires stamping update."
        ),
        keywords=["API510","repair","alteration","AI","PWHT","in-service","welding","ASME-IX","re-rating"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 510",
        clause="5.5",
        title="Minimum thickness and fitness-for-service — API 510",
        text=(
            "API 510 minimum acceptable thickness (retirement): t_min = P x R / (S x E - 0.6P) from ASME VIII UG-27. "
            "Corrosion rate: short-term = (t_prev - t_current) / interval; long-term = (original - current) / age. "
            "Use more conservative of short/long-term unless process changes justify otherwise. "
            "Surface pitting per API 579 Level 1: acceptable if minimum pitting depth does not reduce thickness below t_min in CTP area. "
            "CTP (Critical Thickness Profile) per API 579 Level 2 for localised corrosion assessment."
        ),
        keywords=["API510","minimum","thickness","retirement","corrosion","rate","CTP","API579","FFS","pitting"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 510",
        clause="5.8",
        title="High-temperature hydrogen attack (HTHA) — API 510 and API 941",
        text=(
            "HTHA risk: carbon and low-alloy steels exposed to hydrogen at elevated temperature and pressure. "
            "Nelson curves (API 941): define safe operating limits for carbon steel, 0.5Mo, 1Cr-0.5Mo, etc. "
            "HTHA damage: methane bubble formation at grain boundaries, causing blistering and cracking. "
            "API 510 requires HTHA assessment when H2 partial pressure > 50 psia (345 kPa) and T > 200 degrees C. "
            "Detection: TOFD or phased-array UT; visual inspection not reliable for early HTHA damage."
        ),
        keywords=["HTHA","hydrogen-attack","Nelson-curve","API941","API510","methane","grain","boundary","TOFD"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 510",
        clause="5.9",
        title="Stress corrosion cracking (SCC) — API 510",
        text=(
            "API 510 SCC inspection: identify susceptible material-environment combinations in advance. "
            "Common SCC: austenitic SS in chlorides (> 50 ppm Cl at > 60 degrees C); caustic SCC in carbon steel; "
            "amine SCC in MEA/DEA/MDEA systems; wet H2S SCC per NACE MR0175. "
            "Inspection methods for SCC: WFMT, ACFM, phased-array UT, TOFD — NOT conventional UT alone. "
            "Hardness limit for wet H2S service: <= 22 HRC (237 HB) per NACE MR0175 for carbon and low-alloy steels."
        ),
        keywords=["SCC","stress-corrosion","API510","chloride","caustic","amine","wet-H2S","hardness","22HRC","NACE"],
        category="inspection",
    ),

    # ------------------------------------------------------------------
    # API 570 piping inspection
    # ------------------------------------------------------------------
    StandardChunk(
        standard="API 570",
        clause="5",
        title="Inspection planning — CML and circuit classification",
        text=(
            "API 570 piping circuits defined by similar material, service, and damage mechanism. "
            "Injection points, deadlegs, CUI zones, and high-velocity zones are Priority CMLs. "
            "Class 1 piping (flammable / toxic): maximum 5-year external, 10-year internal inspection interval. "
            "Class 2 (less hazardous services): maximum 10-year external, 5-year thinning inspection. "
            "Class 3 (non-hazardous): intervals based on corrosion rate and owner-user risk criteria."
        ),
        keywords=["API570","CML","circuit","injection","deadleg","CUI","class","interval","piping","inspection"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 570",
        clause="7.1",
        title="Minimum thickness and retirement — API 570",
        text=(
            "API 570 retirement thickness = pressure design minimum plus future corrosion allowance remaining. "
            "If below t_min: de-rate, repair, or replace pipe section. "
            "Short-term corrosion rate: (t_prev - t_current) / time between measurements. "
            "Long-term rate: (original nominal x (1 - mill tolerance) - t_current) / total service years. "
            "Use more conservative rate unless justified by process changes or inhibitor dosing."
        ),
        keywords=["API570","retirement","thickness","corrosion","rate","de-rate","piping","minimum"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 570",
        clause="7.5",
        title="Corrosion under insulation (CUI) — API 570",
        text=(
            "CUI susceptibility: carbon steel at -4 to 175 degrees C; austenitic SS at -4 to 175 degrees C (chloride SCC risk). "
            "Highest risk zones: condensate runoff, insulation supports, insulation damage, and steam-traced areas. "
            "Inspection methods: pulsed eddy current (PEC), profile RT, long-range UT (LRUT), insulation removal for visual. "
            "CUI mitigation: coating system (amine-cured epoxy or silicone), jacketing maintenance, low-chloride insulation. "
            "Carbon steel CUI rate: 0.1-1.0 mm/yr typical in wet conditions without protective coating."
        ),
        keywords=["CUI","insulation","corrosion","API570","PEC","LRUT","carbon-steel","chloride","SS","temperature"],
        category="inspection",
    ),
    StandardChunk(
        standard="API 570",
        clause="7.8",
        title="Erosion and erosion-corrosion — API 570",
        text=(
            "API 570 erosion locations: elbows and tees at high-velocity gas/liquid/slurry flows, "
            "reducers, pump discharges, valve outlets. "
            "Allowable erosional velocity: V_e = C / SQRT(rho), where C = 100-250 for clean service; rho = fluid density. "
            "Erosion-corrosion: synergistic damage in CO2/H2S wet gas streams where corrosion product film is stripped. "
            "Monitor using ER probes (electrical resistance) or coupon racks at high-risk locations."
        ),
        keywords=["API570","erosion","velocity","V_e","fluid","density","CO2","H2S","erosion-corrosion","probe"],
        formula="V_e = C / SQRT(rho)",
        category="inspection",
    ),

    # ------------------------------------------------------------------
    # API 579 Fitness-for-Service
    # ------------------------------------------------------------------
    StandardChunk(
        standard="API 579",
        clause="Part 4",
        title="General metal loss — API 579 Level 1 assessment",
        text=(
            "API 579 Part 4 general thinning Level 1: calculate remaining strength factor RSF = t_mm / t_min. "
            "If RSF >= RSF_a (= 0.90 default), component is acceptable at current MAWP. "
            "t_mm = minimum measured thickness; t_min = minimum required thickness from design code. "
            "Apply MAWP downgrade if RSF < RSF_a: MAWP_r = MAWP x RSF / RSF_a. "
            "Level 1 assumes uniform thinning; non-uniform thinning escalates to Level 2."
        ),
        keywords=["API579","FFS","thinning","RSF","Level1","t_mm","t_min","MAWP","general","metal-loss"],
        formula="RSF = t_mm / t_min",
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="API 579",
        clause="Part 5",
        title="Local metal loss — API 579 Level 2 assessment",
        text=(
            "API 579 Part 5 local thin areas (LTA): Level 2 uses critical thickness profile (CTP). "
            "RSTRENG and B31G method for pipe LTAs: remaining strength accounts for parabolic depth profile. "
            "API 579 Level 2 for shells: equivalent thickness approach using membrane plus bending analysis. "
            "Minimum acceptable thickness based on Folias factor M_t = SQRT(1 + 0.48 x lambda^2), "
            "where lambda = L / SQRT(D x t); L = flaw length, D = diameter, t = thickness."
        ),
        keywords=["API579","LTA","RSTRENG","B31G","local","thinning","Folias","CTP","Level2","pipe"],
        formula="M_t = SQRT(1 + 0.48 x lambda^2)",
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="API 579",
        clause="Part 9",
        title="Crack-like flaws — API 579 fracture mechanics",
        text=(
            "API 579 Part 9: fracture assessment for crack-like flaws using failure assessment diagram (FAD). "
            "FAD: Kr = K_I / K_mat vs. Lr = P_ref / P_L (load ratio). "
            "Level 1 (simplified): uses conservative FAD-1 curve. "
            "Level 2 (standard): uses material-specific J-integral curve. "
            "Level 3: full J-integral analysis with residual stress and constraint effects. "
            "Flaw characterisation: recharacterise to worst-case equivalent flaw per API 579 Annex C."
        ),
        keywords=["API579","fracture","FAD","crack","Level2","Kr","Lr","J-integral","K_mat","flaw"],
        formula="Kr = K_I / K_mat",
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="API 579",
        clause="Part 7",
        title="Hydrogen blistering and HIC — API 579 FFS",
        text=(
            "API 579 Part 7: blistering and laminations from HIC (hydrogen-induced cracking). "
            "HIC: hydrogen blisters form at manganese sulphide inclusions in wet H2S service. "
            "Level 1: blister dimensions assessed against limits: d/t <= 0.50 and s/t <= 0.80. "
            "Level 2: fracture mechanics approach; KI from blister pressure and geometry. "
            "Remediation: weld repair with low-hydrogen process; use HIC-resistant steel per NACE TM0284."
        ),
        keywords=["API579","HIC","blistering","hydrogen","MnS","wet-H2S","Part7","Level1","Level2","NACE"],
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="API 579",
        clause="Part 14",
        title="Fatigue damage — API 579 FFS fatigue assessment",
        text=(
            "API 579 Part 14: three-level fatigue FFS for vessels and piping in cyclic service. "
            "Level 1: screening using operational cycles versus permissible number with conservative S-N curves. "
            "Level 2: detailed S-N assessment with local stress SCF and Miner rule D <= 1.0. "
            "Level 3: fracture mechanics fatigue (crack propagation) per Part 9 plus Paris law integration. "
            "Residual stresses from welding must be included in Level 2 and 3; PWHT reduces residual stress."
        ),
        keywords=["API579","fatigue","Part14","S-N","Miner","Level1","Level2","Level3","crack","cyclic","SCF"],
        category="fatigue",
    ),
    StandardChunk(
        standard="API 579",
        clause="Part 13",
        title="Creep damage — API 579 FFS creep assessment",
        text=(
            "API 579 Part 13: creep damage assessment for components in the creep regime. "
            "Creep damage fraction: D_c = sum(t_i / t_r,i) where t_r from Larson-Miller correlation. "
            "Oxidation and carburisation damage considered as separate but concurrent mechanisms. "
            "Level 1: compare operating hours to expected life from Larson-Miller curves. "
            "Level 2: detailed creep-fatigue interaction for components with cyclic thermal loads. "
            "Remnant life assessment triggers inspection or replacement when D_c >= 0.75."
        ),
        keywords=["API579","creep","damage","Part13","Larson-Miller","Level1","life","fraction","oxidation"],
        formula="D_c = sum(t_i / t_r_i)",
        category="fitness_for_service",
    ),

    # ------------------------------------------------------------------
    # NACE MR0175 / ISO 15156 sour service
    # ------------------------------------------------------------------
    StandardChunk(
        standard="NACE MR0175",
        clause="Part 2",
        title="Carbon and low-alloy steels for H2S service",
        text=(
            "NACE MR0175/ISO 15156 Part 2: carbon and low-alloy steels in sour environments (H2S + water). "
            "Maximum hardness: <= 22 HRC (<= 250 HV10) for base metal and weld including HAZ. "
            "Carbon steel: acceptable for H2S service if hardness <= 22 HRC; PWHT mandatory for thick sections. "
            "HSLA/high-strength: yield <= 690 MPa (100 ksi) to control SSC (sulfide stress cracking) risk. "
            "Sour environment defined: H2S partial pressure >= 0.0003 MPa and pH < 7 in liquid phase."
        ),
        keywords=["NACE","MR0175","ISO15156","sour","H2S","hardness","22HRC","SSC","carbon","steel","Part2"],
        category="corrosion",
    ),
    StandardChunk(
        standard="NACE MR0175",
        clause="Part 3",
        title="Corrosion-resistant alloys for H2S service",
        text=(
            "NACE MR0175 Part 3: CRA materials qualification for sour service. "
            "Austenitic SS 316L: qualified for H2S partial pressure <= 0.01 MPa; sensitisation prohibited. "
            "Duplex SS 2205 (S31803): qualified to 232 degrees C in H2S with appropriate heat treatment; ferrite 40-60 percent. "
            "Nickel alloys (Alloy 625, 825, C-276): qualified in sour brine to defined H2S, chloride, and temperature limits. "
            "Titanium alloys: all grades acceptable in H2S environments (no SSC susceptibility). "
            "NACE TM0177 SSC testing: four-point bend or uniaxial tensile in Solution A."
        ),
        keywords=["NACE","MR0175","CRA","316L","duplex","2205","625","C-276","SSC","sour","Part3"],
        category="corrosion",
    ),
    StandardChunk(
        standard="NACE MR0175",
        clause="Part 1",
        title="General principles — NACE MR0175 scope",
        text=(
            "NACE MR0175/ISO 15156 Part 1 defines scope: oil and gas production and downstream equipment "
            "exposed to H2S-containing environments. Does NOT cover downhole tubulars (API 5CT/ISO 11960). "
            "User responsibility: determine sour environment classification; pH and H2S partial pressure measurement. "
            "Damage mechanisms: SSC (sulfide stress cracking), HIC, SOHIC, SWC, and blistering. "
            "Corrosion inhibitors can reduce damage but do not change NACE qualification requirements."
        ),
        keywords=["NACE","MR0175","Part1","scope","SSC","HIC","SOHIC","H2S","sour","pH","damage-mechanism"],
        category="corrosion",
    ),
    StandardChunk(
        standard="NACE TM0284",
        clause="3",
        title="HIC resistance testing procedure — NACE TM0284",
        text=(
            "NACE TM0284 HIC test: specimens immersed in Solution A (5 wt% NaCl + 0.5 wt% acetic acid, H2S saturated). "
            "Duration: 96 hours at 25 degrees C; no applied stress (unlike TM0177 SSC test). "
            "Post-test: section specimen at 3 planes; measure CLR (crack length ratio), CTR (crack thickness ratio), CSR. "
            "Acceptance criteria (typical): CLR <= 15%, CTR <= 5%, CSR <= 2%. "
            "HIC-resistant steel: CEIIW <= 0.43; sulfur <= 0.003%; Ca-treatment or RH degassing required."
        ),
        keywords=["TM0284","HIC","test","CLR","CTR","CSR","96h","Solution-A","acceptance","calcium-treatment"],
        category="corrosion",
    ),

    # ------------------------------------------------------------------
    # ISO 9606-1 welder qualification
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ISO 9606-1",
        clause="9",
        title="Validity period and renewal of welder certificate",
        text=(
            "ISO 9606-1 welder certificate valid 2 years from test date if: "
            "welder has used the process within 6-month periods; "
            "employer confirms continuous satisfactory work in writing; "
            "visual examination of production weld every 6 months is satisfactory. "
            "Renewal after 2-year validity: retest required if qualification conditions not maintained. "
            "Prolongation for 2 additional years: documented confirmation from responsible coordinator."
        ),
        keywords=["ISO9606","certificate","validity","2-year","renewal","welder","extension","qualification"],
        category="welding",
    ),
    StandardChunk(
        standard="ISO 9606-1",
        clause="6",
        title="Essential variables for welder qualification — ISO 9606-1",
        text=(
            "ISO 9606-1 essential variables requiring new welder qualification: "
            "change in welding process (e.g., SMAW to GTAW); "
            "change in weld type (butt to fillet or vice versa); "
            "change in parent material group per ISO/TR 15608; "
            "change in filler material group; change in shielding gas group. "
            "Position 6G (H-L045 inclined fixed pipe): covers all positions for the process and diameter range."
        ),
        keywords=["ISO9606","essential","variables","GTAW","SMAW","position","6G","H-L045","qualification"],
        category="welding",
    ),

    # ------------------------------------------------------------------
    # ASME Section IX
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME IX",
        clause="QW-200",
        title="General requirements for WPS and PQR",
        text=(
            "ASME IX QW-200: WPS (Welding Procedure Specification) documents all essential, supplementary essential, "
            "and non-essential variables. Essential variables require new PQR qualification if changed. "
            "Supplementary essential variables apply when notch toughness testing is required. "
            "WPS supported by PQR (Procedure Qualification Record) documenting actual test weld conditions. "
            "WPS must be available at all times to welders using it."
        ),
        keywords=["ASME-IX","WPS","PQR","QW-200","essential","variable","welding","procedure","toughness"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-300",
        title="Welder performance qualification — ASME IX",
        text=(
            "ASME IX QW-300: welder performance qualification (WPQ) independent of WPS qualification. "
            "WPQ scope: based on process, base metal P-number, filler F-number, position, pipe vs. plate. "
            "Test methods: RT/UT (preferred) or mechanical tests (bend tests) of test coupon. "
            "Qualification period: 6 months if welder not welding with that process requires new test. "
            "6G pipe qualification (45-degree inclined fixed): covers all positions for the process."
        ),
        keywords=["ASME-IX","WPQ","QW-300","welder","performance","6G","position","qualification","P-number"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-404",
        title="Filler metals — F-number and A-number groupings",
        text=(
            "ASME IX filler F-numbers: F-1 (carbon steel SMAW flux-covered); F-3 (austenitic SS GTAW/GMAW); "
            "F-4 (Ni-base alloys); F-6 (bare carbon steel wire GMAW/SAW). "
            "A-numbers: weld metal analysis grouping — A-1 (C-Mn, <0.05C); A-2 (Cr-Mo 0.4-2%Cr); "
            "A-3 (Cr-Mo 2-6%Cr); A-4 (Cr-Mo 6-10.5%Cr); A-8 (Ni-Cr austenitic >12%Ni). "
            "F-number change is an essential variable requiring new PQR."
        ),
        keywords=["ASME-IX","filler","F-number","A-number","QW-404","carbon","stainless","Ni-base","Cr-Mo"],
        category="welding",
    ),
    StandardChunk(
        standard="ASME IX",
        clause="QW-100",
        title="P-number base metal groupings — ASME IX",
        text=(
            "ASME IX P-numbers group base metals with similar weldability: "
            "P-1: carbon steel (A36, A516, A106, SA-105); "
            "P-4: Cr-Mo steels (A335 P11/P12, 1.25-3Cr); P-5A: 2.25Cr (P22); "
            "P-5B: 5-9Cr including P5, P9, P91, P92; "
            "P-8: austenitic SS (A312 TP304/316/321/347); "
            "P-10I: duplex SS 2205 (S31803); P-41 to P-47: Ni-base alloys. "
            "P-1 qualification covers P-1 materials only."
        ),
        keywords=["ASME-IX","P-number","base-metal","QW-100","P-1","P-4","P-5","P-8","P-91","duplex"],
        category="welding",
    ),

    # ------------------------------------------------------------------
    # DNV-RP-F101 corroded pipelines
    # ------------------------------------------------------------------
    StandardChunk(
        standard="DNV-RP-F101",
        clause="Part A",
        title="Corroded pipeline assessment — DNV-RP-F101 Part A",
        text=(
            "DNV-RP-F101 Part A: single or interacting defects in pipelines under internal pressure. "
            "Failure pressure for single defect: based on relative depth d/t, defect length l, diameter D, "
            "wall thickness t, and SMTS with Folias correction factor Q_1. "
            "Interaction criterion: two defects interact if axial spacing < 2 x SQRT(D x t). "
            "Allowable operating pressure fraction of failure pressure depends on partial safety factors."
        ),
        keywords=["DNV","F101","Part-A","corrosion","defect","pipeline","failure","pressure","SMTS","interaction"],
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="DNV-RP-F101",
        clause="Annex C",
        title="Inspection intervals for corroded pipelines",
        text=(
            "DNV-RP-F101 Annex C: re-inspection interval = (d_allow - d_measured) / annual_corrosion_rate. "
            "d_allow = maximum allowable depth per Part A or B assessment. "
            "Annual corrosion rate from: previous ILI runs (preferred), corrosion modelling, or coupon data. "
            "If growth rate unknown: use conservative 0.5 mm/yr (sweet) or 1.0 mm/yr (sour) as default. "
            "ILI accuracy: MFL tool +/- 10% t (1 sigma); UT tool +/- 0.5 mm absolute."
        ),
        keywords=["DNV","F101","Annex-C","inspection","interval","ILI","corrosion","rate","MFL","UT","pipeline"],
        formula="T_insp = (d_allow - d_meas) / growth_rate",
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="DNV-RP-F101",
        clause="4",
        title="Dents and mechanical damage — DNV-RP-F101",
        text=(
            "DNV-RP-F101 Section 4: plain dents acceptable if d/OD <= 0.06 (6 percent) for internal pressure. "
            "Dent at welds or with associated gouge: must assess as dent-gouge combination (more severe). "
            "Dent-gouge failure by fracture: assessed using equivalent crack model. "
            "Pressure reversal from pigging operations reduces allowable dent depth for cyclic service. "
            "Detection: MFL ILI sensitive to metal loss but not deformation; calliper or geometry tool required."
        ),
        keywords=["DNV","F101","dent","gouge","6%","fracture","pigging","geometry-tool","calliper"],
        category="fitness_for_service",
    ),

    # ------------------------------------------------------------------
    # API 5L pipeline steels
    # ------------------------------------------------------------------
    StandardChunk(
        standard="API 5L",
        clause="9",
        title="Chemical composition — API 5L PSL 2 pipeline steel",
        text=(
            "API 5L PSL 2 chemistry limits for X65: C <= 0.12%; Mn <= 1.65%; Si <= 0.45%; P <= 0.020%; S <= 0.008%. "
            "Carbon equivalent Pcm <= 0.19 or CEIIW <= 0.41 for improved weldability. "
            "For sour service SR supplement: S <= 0.003%; Pcm <= 0.17; Ca treatment required. "
            "X80 and above: additional microalloying elements (Nb+Ti+V <= 0.15%) and thermomechanical rolling. "
            "PSL 1: more relaxed chemistry; no impact test required; used for general non-sour service."
        ),
        keywords=["API5L","X65","X80","chemistry","Pcm","CEIIW","sour","SR","carbon-equivalent","pipeline"],
        category="piping",
    ),
    StandardChunk(
        standard="API 5L",
        clause="9.3",
        title="Mechanical properties — SMYS and SMTS for pipeline grades",
        text=(
            "API 5L PSL 2 mechanical requirements: "
            "X52: SMYS 359 MPa, SMTS 455 MPa; X60: 414/517 MPa; X65: 448/531 MPa; "
            "X70: 483/565 MPa; X80: 552/621 MPa; X100: 690/760 MPa. "
            "UTS/YS ratio <= 0.93 for X65-X80 to ensure strain hardening for ECA. "
            "Elongation: minimum 18-22 percent for X52-X65 (200 mm gauge length)."
        ),
        keywords=["API5L","X65","X80","X100","SMYS","SMTS","yield","tensile","UTS/YS","elongation","pipeline"],
        category="piping",
    ),
    StandardChunk(
        standard="API 5L",
        clause="9.5",
        title="CVN impact toughness requirements — API 5L PSL 2",
        text=(
            "API 5L PSL 2 Charpy requirements (full-size transverse specimens): "
            "X52-X65: minimum 27 J average at test temperature specified by project. "
            "DWTT (Drop Weight Tear Test) for pipes D > 508 mm: shear area >= 85 percent at temperature. "
            "X70-X80: DWTT shear area >= 85 percent at 0 degrees C minimum for ductile fracture control. "
            "Fracture control plan: Battelle two-curve method to prevent propagating ductile fracture in large diameter."
        ),
        keywords=["API5L","CVN","Charpy","DWTT","shear","area","85%","fracture-control","Battelle","X70","X80"],
        category="piping",
    ),

    # ------------------------------------------------------------------
    # BS 7910 fracture and fatigue
    # ------------------------------------------------------------------
    StandardChunk(
        standard="BS 7910",
        clause="7",
        title="Fracture assessment — Failure Assessment Diagram BS 7910",
        text=(
            "BS 7910 Section 7: FAD-based fracture assessment for cracks in welded structures. "
            "Option 1 (simplified): Kr = K_I / K_mat vs. Lr = sigma_ref / sigma_y, using yield strength and elastic modulus only. "
            "Option 2 (improved): uses actual stress-strain curve J-based FAD. "
            "Option 3 (advanced): J estimation scheme with detailed stress analysis. "
            "Assessment passes if (Lr, Kr) point lies inside the FAD envelope. "
            "Cut-off at Lr_max = flow stress / yield stress (typically 1.15-1.2 for steels)."
        ),
        keywords=["BS7910","fracture","FAD","Section7","Kr","Lr","Option1","Option2","J-integral","flaw","weld"],
        formula="Kr = K_I / K_mat, Lr = sigma_ref / sigma_y",
        category="fitness_for_service",
    ),
    StandardChunk(
        standard="BS 7910",
        clause="8",
        title="Fatigue crack growth — BS 7910 Paris law constants",
        text=(
            "BS 7910 Section 8: fatigue crack growth by Paris law for welded joints. "
            "da/dN = C_0 x (delta K)^m for free corrosion in air: C_0 = 1.65e-13, m = 3.0 (mean). "
            "Conservative (95 percent upper bound): C_0 = 5.21e-13. "
            "Threshold delta K_th: 63 MPa.sqrt(mm) in air reducing with stress ratio R. "
            "Residual stresses from welding increase effective R; PWHT reduces R ratio toward zero. "
            "Units: da/dN in mm/cycle; delta K in MPa.sqrt(m)."
        ),
        keywords=["BS7910","fatigue","Paris","Section8","crack-growth","C_0","m=3","threshold","residual","weld"],
        formula="da/dN = C_0 x (delta_K)^m",
        category="fatigue",
    ),
    StandardChunk(
        standard="BS 7910",
        clause="Annex M",
        title="Weld toe improvement techniques — BS 7910 Annex M",
        text=(
            "BS 7910 Annex M: weld toe improvement for fatigue life extension. "
            "Toe grinding: removes stress concentration; extends life by 2-3x; grind to 0.5 mm below weld toe. "
            "Hammer peening (pneumatic or ultrasonic): compressive residual stress at toe; life factor 2-4x. "
            "TIG dressing: re-melts weld toe; removes undercut; life factor 2-3x. "
            "Improvement applies to as-welded condition; no benefit if crack already initiated from root. "
            "Post-improvement: MT or PT required to confirm no residual cracks from grinding."
        ),
        keywords=["BS7910","weld-toe","improvement","grinding","peening","TIG","fatigue","Annex-M","compressive"],
        category="fatigue",
    ),

    # ------------------------------------------------------------------
    # ASME VIII Div 2 additional
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME VIII Div 2",
        clause="4.15",
        title="Fatigue analysis — mandatory cyclic service assessment",
        text=(
            "ASME VIII Div 2 Section 4.15: fatigue analysis required when fatigue screening fails. "
            "Design S-N curves per Table 3-F.1 for smooth bar; apply SCF for welds. "
            "Miner rule applied for multiple load cycles: sum(n_i/N_i) <= 1.0. "
            "PWHT reduces residual stresses and improves S-N curve applicability for welds. "
            "Weld quality Level C (ground flush) uses better S-N curve than Level B (as-welded)."
        ),
        keywords=["ASME","Div2","4.15","fatigue","S-N","Miner","cyclic","screening","SCF","PWHT","weld-quality"],
        category="fatigue",
    ),
    StandardChunk(
        standard="ASME VIII Div 2",
        clause="4.2",
        title="Design by rule — allowable stress basis Div 2",
        text=(
            "ASME VIII Div 2 allowable stress S = min(UTS/3, Sy x 2/3) at temperature. "
            "More liberal than Div 1 (which uses UTS/4) but with stricter fabrication requirements. "
            "Weld joint efficiency E = 1.0 (100% RT mandatory); no spot RT exemption. "
            "Maximum operating stress intensity from elastic stress analysis includes primary plus secondary limit. "
            "Material test reports (MTR) required for all pressure parts."
        ),
        keywords=["ASME","Div2","4.2","allowable","stress","UTS/3","100%RT","Sy","design-by-rule","MTR"],
        formula="S = min(UTS/3, 2Sy/3)",
        category="pressure_vessel",
    ),

    # ------------------------------------------------------------------
    # ASME PCC-2 repair
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME PCC-2",
        clause="Article 2.1",
        title="Weld overlay repair — ASME PCC-2",
        text=(
            "ASME PCC-2 Article 2.1: weld overlay (cladding) repair for pressure vessels and piping. "
            "Minimum overlay thickness: 3 mm (1/8 in.) to achieve adequate dilution control. "
            "Procedure qualification: per ASME IX; minimum one tensile, one bend, one macro. "
            "Preheat: same as base metal code requirement; interpass temperature controlled. "
            "Post-repair NDE: UT to confirm overlay bonding; hardness traverse for P-4/P-5 steels."
        ),
        keywords=["PCC-2","weld","overlay","repair","Article2.1","cladding","dilution","NDE","ASME","pressure"],
        category="inspection",
    ),
    StandardChunk(
        standard="ASME PCC-2",
        clause="Article 4.1",
        title="Composite wrap repair — ASME PCC-2",
        text=(
            "ASME PCC-2 Article 4.1: fibre-reinforced polymer (FRP) composite wrap for pressure restoration. "
            "Scope: repair of external corrosion, dents, and through-wall leaks (with inner sleeve). "
            "Design: wrap thickness calculated to carry hoop stress equal to restored operating pressure times design factor. "
            "Laminate shear strength >= 10 MPa; bond strength substrate-to-laminate >= 7 MPa. "
            "Service temperature: most systems rated to 65 degrees C; high-temp versions to 120 degrees C require qualification."
        ),
        keywords=["PCC-2","composite","wrap","Article4.1","FRP","hoop","stress","bond","temperature","repair"],
        category="inspection",
    ),
    StandardChunk(
        standard="ASME PCC-2",
        clause="Article 3.4",
        title="Full encirclement steel sleeve — ASME PCC-2",
        text=(
            "ASME PCC-2 Article 3.4: full encirclement steel sleeves for pipe body and girth weld defects. "
            "Type A (non-pressure carrying): fillet-welded; carries pressure only via carrier pipe; for metal-loss defects. "
            "Type B (pressure carrying): butt-welded ends; sleeve becomes pressure boundary; for through-wall defects. "
            "Sleeve thickness calculated per B31.3/B31.4/B31.8 for full design pressure. "
            "Installation: no isolation required (hot repair); annulus grouted with epoxy or cement."
        ),
        keywords=["PCC-2","sleeve","Article3.4","Type-A","Type-B","full-encirclement","hot-repair","grouted","pipeline"],
        category="inspection",
    ),

    # ------------------------------------------------------------------
    # ASME B16.5 and B16.34 flanges and valves
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME B16.5",
        clause="2",
        title="Pressure-temperature ratings — ASME B16.5",
        text=(
            "ASME B16.5 pressure-temperature ratings for pipe flanges NPS 1/2 to 24. "
            "Rating classes: 150, 300, 600, 900, 1500, 2500. "
            "Class 150 Group 1.1 (A105 carbon steel): 285 psi (19.6 bar) at ambient; "
            "decreasing to 200 psi at 260 degrees C and 50 psi at 538 degrees C. "
            "Group 1.1 vs Group 2.1 (A182 F316 alloy): Group 2.1 has similar high-temperature rating."
        ),
        keywords=["B16.5","flange","rating","class","150","300","600","pressure-temperature","A105","A182"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="ASME B16.34",
        clause="6",
        title="Valve body wall thickness — ASME B16.34",
        text=(
            "ASME B16.34 valve body minimum wall thickness: t_min = P x D_i / (2 x S_a x E + P) + C, "
            "where S_a = allowable stress at temperature, C = 1.5 mm manufacturing allowance. "
            "Shell hydrostatic test: 1.5 x rated cold working pressure at ambient temperature for 1 minute minimum. "
            "Seat test: rated cold working pressure or rated working pressure at test temperature. "
            "Back seat test: fully open position, 110 percent of rated pressure for 1 minute."
        ),
        keywords=["B16.34","valve","body","wall","thickness","hydrostatic","seat","test","rated","shell"],
        formula="t = P x D_i / (2 x S_a x E + P) + C",
        category="pressure_vessel",
    ),

    # ------------------------------------------------------------------
    # EN 1591 bolted flanges
    # ------------------------------------------------------------------
    StandardChunk(
        standard="EN 1591-1",
        clause="all",
        title="Bolted flange joint calculations — EN 1591-1",
        text=(
            "EN 1591-1: analytical method for bolted flange joint integrity. "
            "Calculates required bolt load for gasket seating, operating leak-tightness, and flange strength. "
            "Required bolt force W_b = max(W_req_seating, W_req_operating). "
            "Flange rotation limited to 1.5 degrees; key parameters: gasket m and y factors, bolt stiffness, flange stiffness. "
            "Governing criterion: minimum of bolt yield, flange yield, and gasket crush load."
        ),
        keywords=["EN1591","flange","bolt","gasket","m-factor","y-factor","rotation","stiffness","operating","seating"],
        formula="W_b = max(W_seating, W_operating)",
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="EN 1591-1",
        clause="gasket",
        title="Gasket selection and seating stress requirements",
        text=(
            "EN 1591-1 gasket parameters: m (maintenance factor) and y (seating stress in MPa). "
            "Spiral-wound with SS winding and graphite filler (SWG): m = 3.0; y = 69 MPa. "
            "Ring joint (oval or octagonal): m = 6.5; y = 207 MPa; suitable for high-pressure gas. "
            "PTFE envelope: m = 2.0; y = 14 MPa; limited to -200 to 260 degrees C; excellent chemical resistance. "
            "Compressed fibre (CAF): m = 2.75; y = 41 MPa; not suitable for hydrocarbon service above 230 degrees C."
        ),
        keywords=["EN1591","gasket","m-factor","y-factor","spiral-wound","ring-joint","PTFE","SWG","seating-stress"],
        category="pressure_vessel",
    ),

    # ------------------------------------------------------------------
    # ASME PCC-1 bolted joints
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ASME PCC-1",
        clause="10",
        title="Bolt tightening procedure — ASME PCC-1",
        text=(
            "ASME PCC-1 sequential bolt tightening using cross-bolt pattern. "
            "Initial pass: 20-30 percent of target torque in cross-sequence; second pass: 60-70 percent; third pass: 100 percent. "
            "Minimum four sequential passes required for ASME B16.5 flanges; eight for large-diameter or critical joints. "
            "Torque targets from gasket manufacturer or PCC-1 table based on bolt grade and size. "
            "Hydraulic tensioning: target bolt stress = 40-70 percent of bolt yield stress; relaxation factor applied."
        ),
        keywords=["PCC-1","flange","bolt","tightening","torque","sequential","cross-bolt","tensioning","gasket"],
        category="pressure_vessel",
    ),

    # ------------------------------------------------------------------
    # ISO 15614-1 welding procedure qualification
    # ------------------------------------------------------------------
    StandardChunk(
        standard="ISO 15614-1",
        clause="7",
        title="Test piece dimensions — ISO 15614-1",
        text=(
            "ISO 15614-1 procedure qualification test pieces: butt weld on plate or pipe. "
            "Plate dimensions: minimum 150 x 300 mm; thickness = nominal production thickness. "
            "Qualification range for thickness: t test covers 0.5t to 2t for t <= 12 mm. "
            "Any qualified position covers others within the position group. "
            "Pipe diameter ranges qualified depend on test diameter and wall thickness groups."
        ),
        keywords=["ISO15614","procedure","qualification","test-piece","thickness","range","position","plate","pipe"],
        category="welding",
    ),
    StandardChunk(
        standard="ISO 15614-1",
        clause="8",
        title="Examination and test methods — ISO 15614-1",
        text=(
            "ISO 15614-1 required tests: VT (all welds); RT or UT (all butt welds); transverse tensile (2 specimens); "
            "bend tests (2 face + 2 root, or 4 side bends if t > 12 mm); impact tests if required; hardness survey. "
            "Acceptance: VT and RT per ISO 5817 Level B; tensile: fracture in base metal or weld >= base metal minimum. "
            "Bends: no open defect > 3 mm after 180 degree bend; hardness: P-1 max 380 HV10. "
            "Macro-examination: one cross-section, etched, showing full fusion and penetration."
        ),
        keywords=["ISO15614","examination","tensile","bend","impact","hardness","macro","ISO5817","Level-B"],
        category="welding",
    ),
    StandardChunk(
        standard="ISO 15614-1",
        clause="6",
        title="Range of qualification — essential variables ISO 15614-1",
        text=(
            "ISO 15614-1 essential variables requiring new qualification: "
            "change of welding process; change of material group per EN ISO 15608; "
            "change of type of weld (butt or fillet); change of shielding gas group per ISO 14175; "
            "change in filler material group; adding or deleting PWHT. "
            "Non-essential variables: electrode diameter, interpass temperature within qualified range."
        ),
        keywords=["ISO15614","essential","variable","range","qualification","material-group","shielding-gas","PWHT"],
        category="welding",
    ),

    # ------------------------------------------------------------------
    # API 2000 venting
    # ------------------------------------------------------------------
    StandardChunk(
        standard="API 2000",
        clause="4",
        title="Normal venting requirements — API 2000",
        text=(
            "API 2000 normal venting for atmospheric storage tanks: "
            "inbreathing (vacuum) caused by outpumping and thermal contraction. "
            "Outbreathing (pressure) from filling and thermal expansion. "
            "P/V vent setting: typically +3.5 kPa pressure and -0.25 kPa vacuum for atmospheric tanks. "
            "Flash suppression screen required for flammable vapour service. "
            "Vent capacity sized for maximum transfer rate per Table 3 of API 2000."
        ),
        keywords=["API2000","venting","atmospheric","inbreathing","outbreathing","PV-vent","flash","screen","thermal"],
        category="pressure_vessel",
    ),
    StandardChunk(
        standard="API 2000",
        clause="5",
        title="Emergency venting — fire case — API 2000",
        text=(
            "API 2000 emergency venting required for fire-case heat input to atmospheric tanks. "
            "Heat absorbed Q_fire = 4.12 x F x A^0.82 (SI, kW), where F = fire exposure factor and A = wetted area in m^2. "
            "F = 1.0 for uninsulated tanks; F = 0.15 for approved insulation system. "
            "Vapour generation rate from heat input determines emergency vent capacity. "
            "Emergency vent devices: weak seam roof (fixed roof), floating roof drain, or open vent on fixed roof."
        ),
        keywords=["API2000","emergency","vent","fire","heat-input","wetted-area","vapour","fixed-roof"],
        formula="Q_fire = 4.12 x F x A^0.82",
        category="pressure_vessel",
    ),
    # ==================================================================
    # BATCH 2 EXPANSION — to 400+ chunks
    # ==================================================================

    StandardChunk(standard="API 653",clause="4",title="Inspection intervals — API 653 in-service tanks",text=("API 653 external inspection interval: maximum 5 years; check shell, roof, nozzles, foundation, and external coating. ""Internal inspection: based on corrosion rate; maximum 10 years; sooner if corrosion rate indicates. ""RBI assessment per API 580 may extend intervals with documented Owner-User approval. ""Remaining life = (actual thickness - retirement thickness) / corrosion rate. ""Next inspection date must be determined and documented after each inspection."),keywords=["API653","inspection","interval","internal","external","RBI","remaining-life","storage-tank"],formula="Remaining life = (t_actual - t_min) / corrosion_rate",category="inspection",),
    StandardChunk(standard="API 653",clause="6",title="Shell minimum thickness — API 653",text=("API 653 shell minimum thickness uses one-foot method per API 650; retirement thickness = design minimum + future CA. ""Corrosion rate: long-term from (original - current) / service years; short-term between measurements. ""Re-rating: if current thickness insufficient, reduce liquid level or operating pressure. ""Shell plate with pitting: acceptable per API 653 Annex B using minimum of point measurements. ""RSF >= 0.9 required for structural adequacy of shell with general thinning."),keywords=["API653","shell","thickness","retirement","corrosion","rate","re-rating","RSF","pitting"],category="inspection",),
    StandardChunk(standard="API 653",clause="9",title="Floor minimum thickness — API 653",text=("API 653 tank floor minimum acceptable thickness: 2.5 mm (0.1 in.) for product contact side. ""MFL scan mandatory at each internal inspection for tanks > 10 m diameter. ""Pitted floor acceptable if pits do not reduce thickness below 2.5 mm across > 7 cm^2 area. ""Repair methods: weld overlay patch, insert plate, or full floor replacement. ""Cathodic protection required for soil-side protection when new floor is installed."),keywords=["API653","floor","thickness","2.5mm","MFL","pitting","repair","cathodic","protection"],category="inspection",),
    StandardChunk(standard="API 653",clause="12",title="Repair welding — API 653",text=("API 653 repair welds: all welding on in-service tanks requires qualified procedures per ASME IX or API 650. ""Hot work on in-service tank: API 2009 safe practices; gas-free certification before any ignition source. ""Weld repairs on shell: full penetration for through-wall defects; partial penetration for surface defects. ""Insert plates (flush patches): minimum diameter 150 mm; full-penetration butt weld; RT after welding required. ""Lap patches: not permitted on shell plates."),keywords=["API653","repair","welding","hot-work","insert-plate","patch","full-penetration","shell"],category="welding",),
    StandardChunk(standard="EN 13445",clause="7",title="Cylindrical shell thickness — EN 13445",text=("EN 13445-3 Section 7.4.2: required wall thickness e_s = P x D_i / (2 x f x z - P), ""where f = nominal design stress at temperature = min(R_p0.2/1.5, R_m/2.4), z = joint coefficient. ""z = 1.0 for full RT; z = 0.85 for spot RT; z = 0.7 for no RT in certain material groups. ""Minimum wall thickness not less than 3 mm for shells; 1.5 mm for heat exchanger tubes. ""Outer pressure: check shell buckling per EN 13445-3 Section 8 external pressure."),keywords=["EN13445","shell","thickness","design-stress","joint-coefficient","pressure","vessel","European"],formula="e_s = P x D_i / (2 x f x z - P)",category="pressure_vessel",),
    StandardChunk(standard="EN 13445",clause="Annex B",title="Fatigue design — EN 13445-3 Annex B",text=("EN 13445-3 Annex B: fatigue assessment for cyclic pressure vessels. ""Simplified method 1: number of full-pressure cycles N compared to tabulated values for material group. ""Detailed method 2: design S-N curves per Table B.9-1 for different weld quality classes (from 16 to 100). ""Damage accumulation: Miner rule D = sum(n_i / N_i) <= 1.0 at all critical locations. ""Fatigue enhancement: grinding weld toe reduces stress concentration from Kw=1.5 to Kw=1.0, improving S-N class."),keywords=["EN13445","fatigue","Annex-B","S-N","Miner","weld-quality","cyclic","Kw"],category="fatigue",),
    StandardChunk(standard="EN 13445",clause="8",title="Pressure testing — EN 13445",text=("EN 13445-5 pressure test: P_T = 1.25 x P_S x (f_20 / f_T); minimum 30 minutes hold. ""Pneumatic test at 1.10 x P_S when hydrostatic test impractical; acoustic monitoring required. ""Leak test: DN <= 25 mm and P <= 0.05 MPa in Group 3 (non-hazardous) fluid may use inspection only. ""Test medium: water at >= 10 degrees C; verify material not susceptible to brittle fracture at test temperature. ""Post-test: vent and drain immediately after test; dry if corrosion-sensitive material used."),keywords=["EN13445","pressure-test","1.25","hydrostatic","pneumatic","30-min","leak","test"],formula="P_T = 1.25 x P_S x (f_20 / f_T)",category="inspection",),
    StandardChunk(standard="API 571",clause="3.1",title="High-temperature oxidation — API 571",text=("API 571: carbon and low-alloy steels form non-protective iron oxide above 480 degrees C (900 degrees F). ""Parabolic oxidation rate decreases over time as oxide thickens. ""Alloy steels with Cr >= 5%: form protective Cr2O3 scale; P91 usable to 650 degrees C in air. ""Stainless steels: protective Cr2O3 scale up to 870 degrees C for 304/316; RA330 up to 1100 degrees C. ""Scale spalling on thermal cycling: repeated heating and cooling cracks brittle oxide layer."),keywords=["API571","high-temperature","oxidation","Cr2O3","P91","stainless","scale","spalling","480C"],category="corrosion",),
    StandardChunk(standard="API 571",clause="3.2",title="CO2 (sweet) corrosion — API 571",text=("API 571: CO2 + H2O forms carbonic acid attacking carbon steel at pH 4-6. ""de Waard-Milliams model: log10(CR) = 5.8 - 1710/T + 0.67 x log10(p_CO2), where T = Kelvin, CR = mm/yr. ""Corrosion rate peaks at 60-80 degrees C; drops above due to protective FeCO3 film. ""Mesa attack: localised pitting at weld toes and turbulent zones; most damaging morphology. ""Mitigation: 13Cr or duplex SS, corrosion inhibitor injection, or dehydration to remove water phase."),keywords=["API571","CO2","sweet-corrosion","de-Waard","carbonic-acid","corrosion-rate","mesa","inhibitor"],formula="log10(CR) = 5.8 - 1710/T + 0.67 x log10(p_CO2)",category="corrosion",),
    StandardChunk(standard="API 571",clause="3.3",title="Wet H2S damage — API 571",text=("API 571 wet H2S damage: SSC, HIC, SOHIC, and blister cracking in carbon and low-alloy steels. ""SSC: hardened steels > 22 HRC crack under applied stress in wet H2S (atomic hydrogen embrittlement). ""HIC: occurs in steels with MnS inclusions; no applied stress required; forms internal blisters and step cracks. ""SOHIC: at weld HAZ where residual stress and HIC combine; step-wise crack morphology. ""Prevention: harden limit 22 HRC; Ca-treated low-S HIC-resistant steel per NACE TM0284; PWHT."),keywords=["API571","wet-H2S","SSC","HIC","SOHIC","blister","hardness","22HRC","Ca-treatment","PWHT"],category="corrosion",),
    StandardChunk(standard="API 571",clause="3.4",title="Chloride SCC — API 571",text=("API 571: austenitic SS (304, 316) susceptible to chloride SCC above 60 degrees C. ""Threshold: > 50 ppm Cl at > 60 degrees C; cracking risk increases sharply with temperature. ""Transgranular branching cracks; rapid propagation with little visible external corrosion product. ""Prevention: duplex SS (2205, 2507), Ni-base alloys (Alloy 825, 625), or maintain surface < 60 degrees C. ""Insulation blanket under wet conditions concentrates chlorides: common CUI + SCC combination on SS."),keywords=["API571","chloride-SCC","austenitic","304","316","60C","50ppm","transgranular","duplex","CUI"],category="corrosion",),
    StandardChunk(standard="API 571",clause="3.5",title="Amine SCC — API 571",text=("API 571 amine SCC (ASCC): carbon steel at residual stress > 20% yield in hot amine > 80 degrees C. ""Transgranular cracking at weld HAZ, nozzle corners, and thread roots. ""PWHT mandatory for carbon steel vessels in MEA/DEA/MDEA service per API RP 945. ""Lean amine: 0.1-0.5 mm/yr corrosion on bare CS; heat-stable salt contamination increases rate significantly. ""Rich amine more corrosive; erosion-corrosion at inlets and high-velocity return sections."),keywords=["API571","amine","MEA","DEA","MDEA","ASCC","SCC","PWHT","RP945","lean-rich","corrosion"],category="corrosion",),
    StandardChunk(standard="API 571",clause="3.6",title="Caustic SCC — API 571",text=("API 571 caustic SCC: carbon steel susceptible at NaOH > 5% and T > 60 degrees C. ""Risk increases sharply above 10% NaOH and above 80 degrees C. ""Transgranular cracking at welds and stressed zones; historically called caustic embrittlement in boilers. ""PWHT eliminates residual stress and prevents CSCC; mandatory above caustic limit curve. ""Nickel alloys (Alloy 200, 201) resistant to caustic SCC; used above carbon steel safe operating limit."),keywords=["API571","caustic","SCC","NaOH","10%","PWHT","Alloy-200","boiler","embrittlement","limit-curve"],category="corrosion",),
    StandardChunk(standard="ASME B31.4",clause="402.3",title="Hoop stress — B31.4 liquid pipelines",text=("ASME B31.4 design: hoop stress S_H = P x D / (2 x t) must satisfy S_H <= F x S_y. ""Design factor F = 0.72 standard; 0.60 near populated areas per Table 403.3.1-1. ""Longitudinal stress from Poisson effect for restrained buried pipe: S_L = v x S_H - alpha x E x delta_T. ""Combined stress check per von Mises criterion at bends, tees, and fittings. ""Hydrostatic test: minimum 1.25 x design pressure; hold 4 hours minimum."),keywords=["B31.4","hoop","stress","design-factor","0.72","liquid","pipeline","hydrostatic","Poisson"],formula="S_H = P x D / (2 x t)",category="piping",),
    StandardChunk(standard="ASME B31.8",clause="841.11",title="Hoop stress design — B31.8 gas pipelines",text=("ASME B31.8: P = 2 x t x S x F x E x T / D. ""Location class F: Class 1 Div 2 F=0.72; Class 2 F=0.60; Class 3 F=0.50; Class 4 F=0.40. ""Weld joint factor E: 1.0 (seamless, SAW); 0.80 (ERW); 0.60 (furnace lap-welded). ""Temperature derating T: 1.0 for T <= 250 degrees F; 0.97 at 300 degrees F; 0.93 at 350 degrees F. ""Class 4 locations: highest population density; most conservative design factor; additional requirements."),keywords=["B31.8","gas","pipeline","hoop","stress","location-class","F-factor","design","ERW","SAW"],formula="P = 2 x t x S x F x E x T / D",category="piping",),
    StandardChunk(standard="ASME B31.8",clause="862",title="Corrosion control — B31.8 gas pipeline",text=("B31.8: all buried or submerged steel pipelines require cathodic protection (CP). ""CP commissioning within 1 year of installation; potential -0.85 V vs Cu/CuSO4 at pipe surface. ""External coating + CP: FBE, 3LPE, or coal tar enamel; damaged coating must be repaired before CP commission. ""Internal corrosion: inhibitor injection for wet gas or sour service; monitor with coupons and ER probes. ""CIPS (close-interval potential survey): maximum 5-year interval for Class 3 and 4 location pipelines."),keywords=["B31.8","cathodic-protection","CP","corrosion","buried","FBE","3LPE","CIPS","-0.85V","internal"],category="corrosion",),
    StandardChunk(standard="NORSOK M-001",clause="all",title="Materials selection — NORSOK M-001 offshore",text=("NORSOK M-001: carbon steel with 3-6 mm CA for 20-year design life; standard for most process equipment. ""Duplex SS 2205/2507: seawater piping and subsea manifolds; PREN >= 35 for 2205, >= 41 for 2507. ""6Mo austenitic (254SMO, AL6XN): oxygen-containing seawater or concentrated chlorides; PREN >= 40. ""Titanium Gr 2: seawater cooler tubes, riser clamps, and subsea bolting; zero corrosion in seawater. ""CRA selection for sour service: H2S and Cl- partial pressure matrix per NACE MR0175 Part 3."),keywords=["NORSOK","M-001","materials","duplex","2205","6Mo","titanium","PREN","offshore","selection"],category="corrosion",),
    StandardChunk(standard="NORSOK M-001",clause="Table A-1",title="Corrosion allowances — NORSOK M-001",text=("NORSOK M-001 internal CA for carbon steel: sweet crude 3 mm; sour crude 6 mm; "    "seawater injection 0 mm (CRA-lined mandatory); process gas wet 3 mm; produced water 6 mm. ""External CA: topside uninsulated 3 mm; topside insulated 5 mm (CUI risk). ""Basis: 20-year Norwegian NCS design life; scale proportionally for other service lives. ""All CA defined before applying mill undertolerance; nominal wall = calculated t + CA + mill tol."),keywords=["NORSOK","M-001","corrosion-allowance","sweet","sour","seawater","CUI","20-year"],category="corrosion",),
    StandardChunk(standard="NORSOK M-001",clause="Appendix A",title="Galvanic corrosion — NORSOK M-001",text=("NORSOK M-001 galvanic corrosion prevention between dissimilar metals in seawater. ""Noble metals (Ti, 316SS) coupled to active metals (CS, Al): small anode / large cathode = severe attack. ""Isolation flanges mandatory between carbon steel and CRA in seawater piping systems. ""Coating both metals preferred; if only one metal coated, coat the cathodic (noble) surface. ""Zinc and aluminium anodes: sacrificial; protect carbon steel subsea; replace when 50% consumed."),keywords=["NORSOK","M-001","galvanic","dissimilar","seawater","isolation-flange","coating","anode","cathodic"],category="corrosion",),
    StandardChunk(standard="EN 1993-1-9",clause="5",title="Fatigue detail categories — EN 1993-1-9 Eurocode 3",text=("EN 1993-1-9: fatigue detail category Delta_sigma_c = characteristic strength at 2x10^6 cycles. ""Categories: FAT 36 (root weld, high notch) to FAT 160 (unwelded base plate in tension). ""S-N curve slope m = 3 for N <= 5x10^6; constant amplitude fatigue limit at 5x10^6 cycles. ""Constant amplitude fatigue limit = 0.549 x Delta_sigma_c (73% of category value). ""Variable amplitude cut-off at 10^8 cycles: Delta_sigma = 0.405 x Delta_sigma_c."),keywords=["EN1993","Eurocode3","fatigue","detail-category","FAT","S-N","slope","m=3","structural-steel"],category="fatigue",),
    StandardChunk(standard="EN 1993-1-9",clause="7",title="Variable amplitude fatigue — EN 1993-1-9 Miner rule",text=("EN 1993-1-9 Palmgren-Miner rule: D_d = sum(n_i / N_Ri) <= 1.0. ""Partial factors gamma_Mf: fail-safe accessible 1.0; damage-tolerant non-accessible 1.15; safe-life 1.35. ""Stress range spectrum from measurement or EN 1991 load models (wind, traffic, crane). ""High-cycle range below constant amplitude limit still contributes to damage in variable amplitude loading. ""Rainflow counting: extract stress ranges from time history; bin into histogram for damage sum calculation."),keywords=["EN1993-1-9","Miner","damage","gamma_Mf","variable-amplitude","rainflow","safe-life","fail-safe"],formula="D_d = sum(n_i / N_Ri) <= 1.0",category="fatigue",),
    StandardChunk(standard="ISO 3834",clause="2",title="ISO 3834-2 Comprehensive welding quality requirements",text=("ISO 3834-2: highest level welding quality for safety-critical constructions (nuclear, pressure vessels, bridges). ""Requires: qualified WPS per ISO 15614; welder qualifications per ISO 9606; IWE/IWT welding coordinator. ""Material traceability from mill cert to finished joint; calibration records for all welding equipment. ""NDE personnel qualification: SNT-TC-1A or PCN/CSWIP Level 2 minimum for production inspection. ""Annual management review of welding quality system; corrective action process for non-conformances."),keywords=["ISO3834","3834-2","comprehensive","IWE","WPS","WPQ","NDE","traceability","calibration","quality"],category="welding",),
    StandardChunk(standard="IEC 61511",clause="3",title="Safety Integrity Level (SIL) — IEC 61511",text=("IEC 61511 (ISA 84): Safety Instrumented Systems for process industry. ""SIL 1: PFDavg 0.1-0.01 (risk reduction 10-100x); SIL 2: 0.01-0.001 (100-1000x). ""SIL 3: 0.001-0.0001; SIL 4: < 0.0001 (> 10,000x risk reduction). ""SIL determination: LOPA (layer of protection analysis) or risk graph / matrix from hazard study. ""Hardware fault tolerance: SIL 2 requires HFT=1; SIL 3 requires HFT=2 for Type B (complex) subsystems."),keywords=["IEC61511","SIL","SIS","PFDavg","LOPA","safety","instrumented","HFT","risk-reduction"],category="inspection",),
    StandardChunk(standard="IEC 61511",clause="11",title="Proof testing — IEC 61511",text=("IEC 61511 proof test interval (PTI): typically 1-3 years SIL 2; 6-12 months SIL 3. ""PFDavg = lambda_DU x T_i / 2 for 1oo1 architecture (lambda_DU = dangerous undetected failure rate). ""Partial stroke testing (PST) of final elements: tests 10-15% stroke during operation; detects most dangerous failures. ""Full proof test coverage required at PTI: all initiators, logic solver, and final elements tested. ""Documentation: proof test procedure, as-found and as-left results signed by competent person."),keywords=["IEC61511","proof-test","PFDavg","lambda_DU","partial-stroke","PST","PTI","SIL"],formula="PFDavg = lambda_DU x T_i / 2",category="inspection",),
    StandardChunk(standard="API 520",clause="Part I Section 3",title="Relief valve sizing — gas/vapour API 520",text=("API 520 Part I gas/vapour relief: A = W / (C x K_d x P_1 x K_b x K_c) x SQRT(T x Z / M). ""K_d = 0.975 (theoretical); K_b = back-pressure correction factor (< 1.0 for superimposed back-pressure). ""K_c = 0.9 when rupture disk installed upstream; 1.0 without disk. ""C = 520 x SQRT(k x (2/(k+1))^((k+1)/(k-1))) where k = Cp/Cv (specific heat ratio). ""Multiple valves: first valve at MAWP; staggered set-point if second valve required."),keywords=["API520","relief","valve","sizing","gas","K_d","K_b","K_c","orifice","area"],formula="A = W / (C x K_d x P_1 x K_b x K_c) x SQRT(T x Z / M)",category="pressure_vessel",),
    StandardChunk(standard="API 521",clause="5.15",title="Fire case heat input — API 521",text=("API 521 fire case: Q_fire = 43,200 x F x A_ws^0.82 (SI, watts). ""F factor: 1.0 no protection; 0.5 prompt fire fighting with drainage; 0.15 adequate insulation and drainage. ""A_ws = wetted surface area up to 7.6 m above grade for elevated equipment. ""Vapour generation = Q_fire / latent heat of vaporisation at relieving pressure. ""Two-phase flow: if vessel contains subcooled liquid, omega method or homogeneous equilibrium model required."),keywords=["API521","fire","heat-input","wetted-surface","F-factor","5.15","relief","vapour","two-phase"],formula="Q_fire = 43200 x F x A_ws^0.82",category="pressure_vessel",),
    StandardChunk(standard="API 521",clause="4",title="Set pressure and accumulation — API 521",text=("API 521: single valve set pressure <= MAWP; maximum accumulated 110% MAWP (10% accumulation). ""Multiple valves: up to 105% MAWP for additional valves; maximum accumulated 116% MAWP. ""Fire case accumulation: 121% MAWP for single or multiple valves. ""Back pressure limits: conventional valve <= 10% set; balanced bellows 30-50%; pilot-operated up to 80%. ""ASME code overpressure designations: fire case uses separate 21% accumulation allowance above design pressure."),keywords=["API521","set-pressure","accumulation","MAWP","10%","21%","back-pressure","conventional","balanced","pilot"],category="pressure_vessel",),
    StandardChunk(standard="ASME V",clause="Article 2",title="Radiographic examination — ASME V Article 2",text=("ASME V Article 2: RT using X-ray or gamma-ray (Ir-192, Se-75, Co-60). ""IQI sensitivity: wire type per SE-747 or plaque type; 2-2T sensitivity required (2% of thickness, wire 2 visible). ""Film density: 2.0-4.0 for Ir-192 and Co-60; read with calibrated densitometer. ""Geometric unsharpness Ug = Fd/D <= t/20; controls source-to-film distance. ""Digital radiography (DR/CR): allowed per Article 2 Appendix A; equivalent sensitivity to film required."),keywords=["ASME-V","RT","radiographic","Article-2","IQI","density","Ir-192","X-ray","film","DR","CR"],category="inspection",),
    StandardChunk(standard="ASME V",clause="Article 4",title="Ultrasonic examination — ASME V Article 4",text=("ASME V Article 4: UT using contact, immersion, phased-array, or TOFD technique. ""DAC calibration: distance-amplitude correction using side-drilled holes (SDH) in calibration block. ""Scanning coverage: 100% of weld volume from one surface; scan increment <= 10% beam width. ""TOFD: highly accurate for flaw height sizing from diffraction tip signals; good for P91 and P92 welds. ""Phased-array UT (PAUT): electronic beam steering for complete weld cross-section coverage in one scan."),keywords=["ASME-V","UT","ultrasonic","Article-4","DAC","TOFD","phased-array","PAUT","calibration","SDH"],category="inspection",),
    StandardChunk(standard="ASME V",clause="Article 7",title="Magnetic particle examination — ASME V Article 7",text=("ASME V Article 7: MT for ferromagnetic materials; detects surface and near-surface discontinuities. ""Wet fluorescent MT (WFMT): highest sensitivity; minimum 1000 microW/cm^2 UV at 365 nm. ""Field strength: minimum 30 Oersteds (2.4 kA/m) tangential field at surface; verify with Hall-effect meter. ""Two magnetization directions at 90 degrees to each other to detect all orientations of discontinuities. ""Prod spacing: 75-200 mm; current density 3-4 A/mm prod spacing; overlap adjacent prods by 25%."),keywords=["ASME-V","MT","magnetic-particle","Article-7","WFMT","prod","fluorescent","UV","field-strength"],category="inspection",),
    StandardChunk(standard="ASME V",clause="Article 6",title="Liquid penetrant examination — ASME V Article 6",text=("ASME V Article 6: PT for surface-open discontinuities on all materials. ""Types: Type 1 fluorescent (high sensitivity); Type 2 visible (dye penetrant red/white). ""Dwell time: minimum 5 minutes for castings/forgings; 10 minutes for weld examination at ambient temperature. ""Developer application: dry powder or non-aqueous wet developer; 7-60 minutes development before reading. ""Surface temperature: 10-52 degrees C for standard penetrant systems; special penetrants for elevated temperature."),keywords=["ASME-V","PT","liquid-penetrant","Article-6","fluorescent","dwell-time","developer","Type-1","Type-2"],category="inspection",),
    StandardChunk(standard="ASTM E23",clause="all",title="Charpy and Izod impact testing — ASTM E23",text=("ASTM E23: notched bar impact testing (Charpy V-notch and Izod). ""Charpy V-notch: 10 x 10 x 55 mm specimen; notch depth 2 mm; notch root radius 0.25 mm. ""Test temperature: cooled in bath; specimen transfer to machine <= 5 seconds maximum. ""Measurements: absorbed energy (J or ft-lbf), lateral expansion (mm), percent shear fracture area. ""Subsize specimens: 10 x 7.5 mm (75% full-size), 10 x 5 mm (50%); correction factors in ASME and API codes."),keywords=["ASTM-E23","Charpy","CVN","impact","10x10","V-notch","lateral-expansion","shear-fracture","subsize"],category="inspection",),
    StandardChunk(standard="ASTM E10",clause="all",title="Brinell hardness testing — ASTM E10",text=("ASTM E10: Brinell hardness test using 10 mm tungsten carbide ball. ""Standard loads: 3000 kgf for steel (HBW 3000); 500 kgf for copper alloys; 100 kgf for aluminium. ""HBW = 2F / (pi x D x (D - SQRT(D^2 - d^2))), F = force kgf, D = ball diameter mm, d = indent diameter mm. ""UTS (MPa) approximately = 3.45 x HBW for carbon and low-alloy steels (empirical). ""Minimum test piece thickness: 10 x indentation depth; surface finish Ra <= 1.6 micrometers."),keywords=["ASTM-E10","Brinell","hardness","HBW","3000kgf","UTS","conversion","ferrous","tungsten-carbide"],formula="HBW = 2F / (pi x D x (D - SQRT(D^2 - d^2)))",category="inspection",),
    StandardChunk(standard="ASTM E384",clause="all",title="Vickers microhardness testing — ASTM E384",text=("ASTM E384: Vickers hardness (HV) using square-based diamond pyramid with 136-degree included angle. ""HV = 1.854 x F / d^2, where F = load in kgf, d = mean diagonal of indentation in mm. ""Loads HV0.025 to HV10; small loads for coatings, case depth, and HAZ traverses at 0.5 mm spacing. ""Weld HAZ traverses: series of HV5 or HV10 readings identify HAZ hardness peaks; NACE limit HV <= 250. ""Minimum spacing: 3x indentation diagonal between adjacent measurements to avoid strain field interaction."),keywords=["ASTM-E384","Vickers","HV","microhardness","HAZ","traverse","diamond","coating","NACE","250HV"],formula="HV = 1.854 x F / d^2",category="inspection",),
    StandardChunk(standard="ISO 3834",clause="3",title="ISO 3834-3 Standard quality requirements for welding",text=("ISO 3834-3 standard quality requirements: covers most industrial pressure and structural welding. ""WPS qualification required: ISO 15614 or ISO 15613 depending on applicable product standard. ""Welder qualifications: current and documented per ISO 9606; records checked by Third Party Inspector. ""Joint design verification: drawings reviewed before fabrication; weld maps and fit-up tolerances defined. ""Inspection records retained minimum 5 years; longer for pressure equipment, structural, or nuclear applications."),keywords=["ISO3834","3834-3","standard","WPS","welder","inspection","records","5-years","pressure","structural"],category="welding",),
    StandardChunk(standard="MSS SP-97",clause="all",title="Branch outlet fittings — MSS SP-97 weldolets",text=("MSS SP-97: weldolets, sockolets, threadolets, and elbolets for integrally reinforced branch connections. ""Pressure ratings: manufacturer-rated based on burst testing and FEA; typically equals or exceeds matching pipe. ""Weldolet: butt-welding branch; NPS >= 2 branches on NPS 2-60 run pipe; full-penetration weld required. ""Sockolet: socket welding; limited to NPS <= 2 branch; not above Class 3000 (300 lb class). ""Installation: bevel end per ASME B16.25 for butt welding; perform MT or PT after fit-up before welding."),keywords=["MSS-SP97","weldolet","sockolet","branch","fitting","integrally-reinforced","pressure-rating","butt-welding"],category="piping",),
    StandardChunk(standard="ASME B16.9",clause="all",title="Butt-welding fittings — ASME B16.9",text=("ASME B16.9: wrought steel butt-welding fittings NPS 1/2 to 72 (elbows, tees, reducers, caps). ""Wall thickness: same schedule as matching pipe; pressure rating equals pipe at same schedule and material. ""Dimensional tolerances: OD +/-1.6 mm for NPS <= 12; centre-to-face dims +/-1.6 mm. ""Hydrotest: each fitting at 1.5 x rated cold working pressure. ""Long radius elbow: centre-line radius = 1.5D (standard); short radius = 1.0D."),keywords=["B16.9","butt-welding","fitting","elbow","tee","reducer","schedule","pressure-rating","1.5D","NPS"],category="piping",),
    StandardChunk(standard="API RP 945",clause="all",title="Stress relief for amine service — API RP 945",text=("API RP 945: mandatory PWHT for carbon steel vessels and piping in MEA/DEA/MDEA amine service. ""PWHT temperature: 620 degrees C minimum (1150 degrees F) for carbon steel; hold time 1 hour per 25 mm thickness. ""All thicknesses require PWHT for amine service (no thin-wall waiver unlike standard code practice). ""Re-PWHT mandatory after any welding repairs on amine service vessels; local PWHT not acceptable for vessels. ""Documentation: PWHT chart records (time, temperature, heating and cooling rates) retained with vessel history."),keywords=["API-RP945","amine","PWHT","stress-relief","carbon-steel","620C","MEA","DEA","MDEA","SCC"],category="welding",),
    StandardChunk(standard="ASME B16.5",clause="6",title="Flange facing and gasket selection — B16.5",text=("ASME B16.5: raised face (RF) standard for Class 150 and 300; face height 1.6 mm (1/16 in.). ""Ring-type joint (RTJ): Class 600 and above for high-pressure, high-temperature, or toxic service. ""Full face (FF): cast iron flanges only to prevent cracking from bolt-up stress. ""Tongue and groove (T&G): confined gasket; better leak tightness; used in Class 600+ for critical service. ""Lap joint (LJ) flange: back-to-back flanges with stub end; allows alignment adjustment; rated same as slip-on."),keywords=["B16.5","raised-face","RTJ","ring-joint","full-face","tongue-groove","LJ","gasket","facing","class"],category="pressure_vessel",),
    StandardChunk(standard="ASME B16.34",clause="5",title="Pressure-temperature ratings — B16.34 valves",text=("ASME B16.34 valve P-T ratings by material group: "    "Group 1 (A216 WCB carbon steel): 285 psi at ambient, 50 psi at 538 degrees C for Class 150. "    "Group 2 (A217 WC6 1.25Cr-0.5Mo): higher allowable at elevated temperature. ""Group 3 (A217 WC9 2.25Cr-1Mo): further improved high-temperature rating. ""Group 9 (CF8M 316 SS): lower ambient rating but excellent corrosion resistance. ""Special class valves: no standard P-T table; rated per user specification and manufacturer test."),keywords=["B16.34","valve","P-T","rating","class","WCB","WC6","WC9","CF8M","316SS","Group"],category="pressure_vessel",),
    StandardChunk(standard="EN 1591-1",clause="all",title="Bolted flange calculations — EN 1591-1",text=("EN 1591-1: analytical calculation method for bolted flange joint integrity assessment. ""Required bolt force W_b = max(W_req_seating, W_req_operating) for each assembly condition. ""Gasket parameters m and y determine seating and operating requirements; SWG graphite: m=3.0, y=69 MPa. ""Flange rotation limited to 1.5 degrees; flange stress checked for longitudinal, hoop, and radial categories. ""Verification: demonstrates joint integrity at all conditions including thermal cycling and bolt relaxation."),keywords=["EN1591","flange","bolt","gasket","m-factor","y-factor","rotation","seating","operating"],formula="W_b = max(W_seating, W_operating)",category="pressure_vessel",),
    StandardChunk(standard="ASME PCC-1",clause="10",title="Bolt tightening procedure — ASME PCC-1",text=("ASME PCC-1 sequential bolt tightening: cross-bolt pattern to achieve uniform gasket load. ""Pass 1: 20-30% target torque; Pass 2: 60-70%; Pass 3: 100%. Minimum 4 passes for B16.5 flanges. ""Large-diameter flanges (> NPS 24) or high-pressure (Class 900+): minimum 8 tightening passes. ""Torque values: from gasket manufacturer or PCC-1 tables based on bolt grade, size, and lubrication state. ""Hydraulic tensioning: target bolt stress 40-70% yield; apply relaxation factor 10-15% for nut turn-down."),keywords=["PCC-1","flange","bolt","tightening","torque","sequential","cross-bolt","tensioning","passes"],category="pressure_vessel",),
    StandardChunk(standard="ASME B16.20",clause="all",title="Ring-type joint gaskets — ASME B16.20",text=("ASME B16.20: metallic ring-type joint (RTJ) gaskets for B16.5 and B16.47 flanges. ""Types: R (oval and octagonal), RX (pressure-energised), BX (subsea high-pressure rated). ""Materials: soft iron, low-carbon steel, 304SS, 316SS, Monel, Inconel 625 (for CRA flanges). ""Hardness: gasket must be softer than flange groove material; soft iron max 90 HRB; 316SS max 160 HBW. ""Octagonal seating stress y = 179 MPa (26,000 psi); preferred over oval for better contact uniformity."),keywords=["B16.20","RTJ","ring-joint","gasket","oval","octagonal","RX","BX","hardness","316SS","Inconel"],category="pressure_vessel",),
    StandardChunk(standard="API 580",clause="8",title="Probability of failure (PoF) — API 580 RBI",text=("API 580 PoF = gff x DF_total x F_ms, "    "where gff = generic failure frequency (per API 581 Table 3-1), "    "DF_total = product of all damage factor components (thinning, SCC, HIC, HTHA, fatigue), "    "F_ms = management systems factor 0.1-10 based on quality of inspection and maintenance programs. ""PoF units: failures per year; target < 1e-4/yr for critical equipment in high-consequence service. ""Highest DF drivers: active SCC without PWHT, thinning below minimum thickness, active HTHA above Nelson curve."),keywords=["API580","PoF","probability-failure","gff","DF_total","F_ms","damage-factor","RBI","management"],formula="PoF = gff x DF_total x F_ms",category="inspection",),
    StandardChunk(standard="API 581",clause="Part 2",title="Thinning damage factor — API 581",text=("API 581 thinning DF: Art = (t_meas - t_min) / (original CA); remaining life fraction. ""DF_thin from Table 7-2 based on Art and inspection category (A = best, E = no inspection). ""Inspection categories: A (UT grid + corrosion mapping); B (random UT); C (visual only); E (none). ""DF can be reduced 10x by upgrading inspection category from C to A at same Art fraction. ""Short inspection intervals: preferred when Art < 0.3 (< 30% remaining life); RBI may justify extension with Category A."),keywords=["API581","thinning","DF_thin","Art","inspection-category","corrosion","remaining-life"],category="inspection",),
    StandardChunk(standard="ISO 15649",clause="all",title="Piping systems for petroleum industry — ISO 15649",text=("ISO 15649: general requirements for piping systems in petroleum and natural gas industries (supplements B31.3). ""Material: requirements consistent with ASME B31.3 but with additional offshore material requirements. ""Inspection and testing: enhanced requirements for hydrogen service and sour service piping. ""Documentation: as-built isometrics, material certificates, weld records, and NDE results maintained as QA package. ""Pressure testing: supplemental leak test requirements for critical systems (Category M equivalent per B31.3)."),keywords=["ISO15649","piping","petroleum","offshore","B31.3","material","inspection","QA","isometric","test"],category="piping",),
    StandardChunk(standard="API RP 574",clause="5",title="Piping inspection methods — API RP 574",text=("API RP 574: inspection methods for refinery and chemical plant piping. ""External visual: check insulation, supports, vibration, external corrosion, leaks, and flange bolt condition. ""Thickness measurement: contact UT (single element or PAUT); EMAT for high-temperature in-service scanning. ""Profile RT: measures wall at bends, tees, and small-bore connections where UT access is limited. ""LRUT (guided wave): screening for buried and insulated piping; 10-50 m range; requires confirmation UT."),keywords=["API-RP574","piping","inspection","UT","RT","EMAT","LRUT","guided-wave","external","visual"],category="inspection",),
    StandardChunk(standard="API RP 574",clause="7",title="Vibration-induced fatigue — API RP 574",text=("API RP 574: vibration-induced fatigue (VIF) is major cause of small-bore piping leaks. ""Sources: pump/compressor pulsation, flow-induced turbulence, acoustic resonance at control valves and relief valves. ""Energy Institute screening: calculate vibration severity; flag if > 100 mm/s RMS at any small-bore connection. ""High-priority locations: nipples, drains, instrument connections, and cantilevered valve assemblies. ""Mitigation: gusseted attachments, additional supports, rerouting SBP, pulsation dampeners, and acoustic filters."),keywords=["API-RP574","vibration","fatigue","VIF","pulsation","acoustic","SBC","gusset","EI-screening","small-bore"],category="fatigue",),


    StandardChunk(standard="ASME B31.3",clause="308.2",title="Fillet welds minimum size — B31.3",text=("B31.3 fillet welds: minimum leg size = lesser of base material thickness or 6 mm (1/4 in.). ""Effective throat = 0.707 x leg for equal-leg fillets; shear stress on throat = 0.6 x lower of base or filler S. ""Socket weld minimum gap: 1.6 mm (1/16 in.) before welding to allow for differential thermal expansion. ""Seal welds on threaded joints not relied upon for pressure; minimum 3 full thread engagements required. ""Fillet weld minimum size from Table 328.5.2B: t <= 6 mm requires 3 mm min; t = 6-13 mm requires 5 mm min."),keywords=["fillet","weld","B31.3","308","throat","leg","socket","thread","engagement","minimum"],category="welding",),
    StandardChunk(standard="ASME B31.3",clause="A328",title="Pipe bending requirements — B31.3",text=("B31.3 bent pipe: minimum bend radius 5D for cold bends unless otherwise qualified. ""Wall thinning on extrados: maximum 12.5% reduction from nominal wall thickness. ""Ovality (out-of-roundness) at bend: maximum 8% of nominal OD. ""Hot bends in P-1 carbon steel: normalise if t > 19 mm or bend radius < 3D. ""P-4 and P-5 Cr-Mo hot bends: full PWHT required after bending regardless of thickness."),keywords=["bending","B31.3","A328","radius","thinning","ovality","hot","cold","Cr-Mo","PWHT"],category="piping",),
    StandardChunk(standard="ASME B31.3",clause="326.1",title="Allowable stress basis — B31.3",text=("B31.3 allowable stresses at temperature: S = min(UTS/3, 2/3 x Sy, creep rupture/1.5 or 1.67). ""Above time-dependent temperature: S = min(0.9 x 0.01%/hr creep stress, rupture/1.5). ""Weld strength reduction factors applied to autogenous welds and high-temperature ERW pipe. ""Material specifications referenced in Table A-1 (ferrous) and Table A-2 (non-ferrous). ""Use of unlisted materials requires engineering analysis and Authorized Inspector approval."),keywords=["B31.3","allowable","stress","326","UTS/3","Sy","creep","listed","material"],formula="S = min(UTS/3, 2Sy/3)",category="piping",),
    StandardChunk(standard="ASME VIII Div 1",clause="UW-15",title="Weld joint efficiency — B&PV Code",text=("ASME VIII Div 1 UW-15: tensile strength of weld joint >= base metal minimum tensile strength. ""Filler metals from SFA-5 must have UTS >= base metal UTS for butt welds. ""E = 1.0 (full RT); E = 0.85 (spot RT); E = 0.70 (no RT, double-welded butt); E = 0.60 (single-welded butt). ""Category A welds (longitudinal seams) and Category B (circumferential) defined per Fig UW-3. ""Weld joint efficiency directly multiplied by allowable stress in shell thickness formula."),keywords=["UW-15","weld","joint","efficiency","E-factor","RT","category-A","category-B","tensile","SFA-5"],category="welding",),
    StandardChunk(standard="ASME IX",clause="QW-202",title="PQR mechanical test requirements — ASME IX",text=("ASME IX PQR mechanical tests: transverse tensile (2 specimens) — UTS >= minimum base metal UTS. ""Guided bend tests: face and root bends (or side bends if t > 10 mm); 180 degrees over former diameter. ""Bend former diameter: 4t for P-1 carbon steel; 6t for austenitic SS and Ni alloys. ""No open defect > 3 mm after bending; break in base metal acceptable if strength requirement met. ""Charpy impact testing (supplementary essential): 3 specimens; average >= 27 J; individual >= 2/3 average."),keywords=["ASME-IX","PQR","QW-202","tensile","bend","Charpy","27J","mechanical","test","face-root"],category="welding",),
    StandardChunk(standard="ASME IX",clause="QW-216",title="Temper bead welding — ASME IX",text=("ASME IX QW-216: temper bead technique for in-service repairs without PWHT. ""Each weld layer tempers the previous HAZ to restore toughness; final layer removed by grinding to OD. ""Maximum interpass temperature: 200 degrees C; heat input controlled within +/-10% of qualified value. ""Hardness testing: Vickers 15N or HV10 traverse through HAZ; hardness <= code limit at all points. ""Code acceptance: ASME VIII Appendix R; B31.3 331.1.3; applicable to P-1 through P-5 steels."),keywords=["ASME-IX","temper-bead","QW-216","in-service","repair","PWHT","interpass","hardness","Appendix-R"],category="welding",),
    StandardChunk(standard="BS 7910",clause="Annex C",title="Stress intensity factor solutions — BS 7910",text=("BS 7910 Annex C: SIF solutions for surface, embedded, and through-thickness cracks. ""Surface semi-elliptical crack: K_I = sigma x SQRT(pi x a) x F(a/c, a/t, phi). ""F = geometry factor combining Mk (weld magnification), Fw (finite width correction), Phi (elliptical integral). ""Weld toe magnification factor Mk: accounts for SCF at weld toe; Mk = f(a/t, l/t) from Annex N tables. ""Conservative screening: assume crack aspect ratio a/2c = 0.1 (shallow, long crack)."),keywords=["BS7910","SIF","stress-intensity","Annex-C","surface-crack","Mk","weld-toe","elliptical","geometry"],formula="K_I = sigma x SQRT(pi x a) x F",category="fitness_for_service",),
    StandardChunk(standard="DNV-RP-F101",clause="5",title="Girth weld ECA — DNV-RP-F101",text=("DNV-RP-F101 Section 5: girth weld planar defect assessment using Engineering Critical Assessment (ECA). ""ECA per BS 7910 or API 579 FAD applied to AUT (automated UT) inspection acceptance criteria. ""Standard acceptance (non-ECA): subsurface flaw height <= 3 mm and length <= 50 mm per DNV-OS-F101. ""ECA allows larger flaws if toughness is higher or stress is lower than standard criteria assume. ""AUT provides accurate flaw sizing for ECA; phased-array AUT used on all pipeline girth welds offshore."),keywords=["DNV","F101","girth-weld","ECA","AUT","flaw","FAD","BS7910","acceptance","phased-array"],category="fitness_for_service",),
    StandardChunk(standard="API 5L",clause="Annex H",title="Offshore service supplement — API 5L Annex H",text=("API 5L Annex H offshore requirements: stricter for subsea pipeline applications. ""Additional CVN testing at weld seam plus HAZ at project-specified temperature (typically -10 to -20 degrees C). ""Elongation >= 22% for pipe subjected to bending and reeling during installation. ""OD tolerance tightened: +/-0.5% from nominal; wall thickness -5% to +15% of nominal. ""Surface condition: no sharp notches; all surface defects ground smooth; coating adhesion test required."),keywords=["API5L","offshore","Annex-H","CVN","reeling","elongation","OD","tolerance","subsea","pipeline"],category="piping",),
    StandardChunk(standard="API 620",clause="Appendix Q",title="Cryogenic tank design — API 620 Appendix Q",text=("API 620 Appendix Q: low-temperature and cryogenic service from -50 to -196 degrees C. ""Double-wall tanks: inner shell of 9% Ni steel (A553 Type I) or 5083-O aluminium alloy; outer carbon steel shell. ""Annular space between shells filled with perlite or foam glass insulation. ""9% Ni steel CVN at -196 degrees C: minimum 34 J (25 ft-lbf) average. ""LNG/LPG tanks: pressure relief sized for rollover and rapid pressure excursion events."),keywords=["API620","cryogenic","Appendix-Q","9Ni","5083","double-wall","perlite","LNG","LPG","inner-shell"],category="pressure_vessel",),
    StandardChunk(standard="NORSOK M-630",clause="all",title="Material data sheets — NORSOK M-630",text=("NORSOK M-630 MDS (material data sheets) for Norwegian NCS piping and pressure equipment. ""Carbon steel MDS Y01-Y08: covers SA-105, SA-106 Gr.B, A516 Gr.70 with supplementary requirements. ""Cr-Mo MDS P15-P25: SA-335 P11, P22, P91 with additional chemistry and PWHT requirements. ""Stainless MDS D44 (A312 TP316L), D54 (S31803 duplex), D57 (S32750 super-duplex). ""MDS requirements: additional chemistry restrictions, supplementary NDE, heat treatment documentation."),keywords=["NORSOK","M-630","MDS","SA-106","316L","duplex","S31803","P91","Norwegian-NCS","data-sheet"],category="piping",),
    StandardChunk(standard="ISO 15614-1",clause="10",title="Impact test requirements — ISO 15614-1",text=("ISO 15614-1 impact tests: three CVN specimens from weld metal centre, HAZ FL+1 mm, FL+3 mm, and base metal. ""Test temperature per product standard or -20 degrees C default for low-temperature service. ""Acceptance: individual value >= 27 J; average >= specified minimum (typically 40 J structural). ""Ferrite content in austenitic SS welds: 3-8 FN (Feritscope measurement); prevents hot cracking. ""Hardness limits: P-1 max 380 HV10; P-4 max 350 HV10; P-5 max 350 HV10; P-8 SS max 280 HV10."),keywords=["ISO15614","impact","Charpy","CVN","HAZ","temperature","ferrite","hardness","P-4","P-5"],category="welding",),
    StandardChunk(standard="API 510",clause="4",title="Corrosion monitoring locations — API 510",text=("API 510 CML (corrosion monitoring location) selection: vulnerable zones at inlet nozzles, deadlegs, "    "phase change regions, low-flow areas, and areas of previous high corrosion. ""CML spacing: 75-150 mm grid for general corrosion; tighter at known hot-spots or injection points. ""UT measurement: calibrated to +/-0.1 mm; contact or EMAT transducer for elevated-temperature scanning. ""Profile RT: for small-bore piping and nozzles where UT access is limited. ""CML data entered into tracking database; trends plotted to identify accelerating corrosion rates."),keywords=["API510","CML","corrosion","monitoring","UT","nozzle","deadleg","injection","profile-RT","trending"],category="inspection",),
    StandardChunk(standard="API 570",clause="8",title="Repairs and alterations — API 570",text=("API 570 repairs: temporary (composite wrap, clamp) or permanent (weld repair, spool replacement). ""Composite wraps per ISO 24817 or ASME PCC-2 Article 4.1: restores hoop stress capacity. ""Clock spring and similar sleeves: load-sharing; rated for hoop stress recovery; not axial loads. ""Permanent repairs: same material, WPS, and qualification as original construction per B31.3. ""Re-inspection after repair: within next scheduled inspection or as risk assessment determines."),keywords=["API570","repair","alteration","composite","wrap","ISO24817","PCC-2","clamp","sleeve","weld"],category="inspection",),
    StandardChunk(standard="API 510",clause="9",title="Documentation requirements — API 510",text=("API 510 documentation: permanent record for each vessel including nameplate data, design conditions, ""original fabrication documents, all inspection reports, thickness measurements and repairs. ""Corrosion tracking: isometric or sketch with UT readings plotted; trend analysis for rate confirmation. ""Inspection summary report prepared by Authorized Inspector after each inspection event. ""Deferrals: documented risk justification if inspection due date cannot be met; maximum 1-year deferral."),keywords=["API510","records","documentation","isometric","thickness","trend","report","AI","deferral"],category="inspection",),
    StandardChunk(standard="ASME B31.1",clause="132",title="Pipe supports and hangers — B31.1",text=("B31.1 pipe supports: designed to carry weight of pipe, insulation, fluid, snow, and ice. ""Variable spring hangers: support variation <= 25% travel range; minimum 3 spring types checked. ""Rigid rods: use when load variation < 100 N or < 25% of load; suitable for stiff systems. ""Support spacing: carbon steel water-filled max span from Table A-9 based on allowable bending stress. ""Anchor points: zero-movement points in flexibility analysis; forces from thermal expansion transferred to structure."),keywords=["B31.1","support","hanger","spring","rod","weight","132","pipe","span","anchor"],category="piping",),
    StandardChunk(standard="ASME B31.1",clause="104.3",title="Pipe bends and miter bends — B31.1",text=("B31.1 pipe bends: wall thinning on extrados shall not reduce thickness below t_m. ""Intrados thickening: not a pressure concern but bulging creates stress concentration at ovality. ""Miter bends: single miter limited to 22.5 degree half-angle; multiple miter (>= 3 cuts) no angle limit. ""Single miter bend pressure rating reduced by miter correction factor. ""Miter bends not permitted for cryogenic service or P > 35 bar with T >= 120 degrees C."),keywords=["B31.1","miter","bend","104.3","thinning","angle","pressure","cryogenic","correction-factor"],category="piping",),
    StandardChunk(standard="API 580",clause="6",title="Consequence of failure — API 580 RBI",text=("API 580 consequence of failure (CoF): assessed in financial, safety, and environmental categories. ""Equipment consequence area: from fluid inventory, release rate, and dispersion modelling. ""Financial CoF: equipment damage + production loss + cleanup + environmental fines. ""Safety CoF: fatality risk or injury probability from flammable or toxic release consequence. ""Risk matrix: 5x5 or finer matrix with PoF vs CoF; risk = PoF x CoF; target below company risk tolerance."),keywords=["API580","consequence","CoF","financial","safety","environmental","risk-matrix","dispersion","PoF"],category="inspection",),
    StandardChunk(standard="EN 1993-1-9",clause="Table B.1",title="Hollow section fatigue — EN 1993-1-9",text=("EN 1993-1-9 Table B.1: fatigue categories for hollow sections (CHS and RHS). ""Chord butt weld end: FAT 71 for CHS; FAT 56 for RHS (lower due to square corner stress concentration). ""Weld toe on chord face at brace-chord intersection: FAT 45-71 depending on geometry ratio gamma and tau. ""Multiplanar joints: apply stress influence factor for load interaction between planes. ""Reference should be made to CIDECT guide for more detailed CHS connection fatigue assessment."),keywords=["EN1993-1-9","hollow-section","CHS","RHS","FAT71","FAT56","weld-toe","chord","brace"],category="fatigue",),
    StandardChunk(standard="IEC 61511",clause="10",title="Safety Requirements Specification — IEC 61511",text=("IEC 61511 SRS documents all SIS functions, SIL targets, process demands, and response actions. ""SRS content: SIL per SIF; initiating cause; final element action; process design limits; proof test intervals. ""SRS reviewed by independent functional safety assessment (FSA) engineer before installation. ""Variations from SRS: require Management of Change (MOC) review and re-verification before implementation. ""SRS version control: all changes tracked; previous versions retained; change history documented."),keywords=["IEC61511","SRS","SIF","safety-requirements","FSA","MOC","SIL","transmitter","logic-solver"],category="inspection",),
    StandardChunk(standard="ASME PCC-2",clause="Article 3.6",title="In-service leak sealing — ASME PCC-2",text=("ASME PCC-2 Article 3.6: mechanical clamps and sealant injection for in-service leak repair. ""Structural clamp: machined carbon or SS body; PTFE or injected sealant; pressure-rated to design pressure. ""Sealant injection: limited to non-toxic, non-hazardous, non-cryogenic services; sealant qualified by testing. ""Clamping procedure per ISO 11124 or equivalent; torque-controlled bolts; leak test after installation. ""Temporary repair only: 12-month maximum duration before permanent repair; re-inspection at 6 months."),keywords=["PCC-2","clamp","sealant","Article3.6","leak","in-service","temporary","PTFE","structural"],category="inspection",),
    StandardChunk(standard="ASME PCC-2",clause="Article 2.3",title="Weld patch repair — ASME PCC-2",text=("ASME PCC-2 Article 2.3: insert patches (flush) and overlay patches (reinforcing pad) for corrosion repair. ""Flush insert patch: full-penetration butt weld; RT + UT or PT/MT required; treated as new construction. ""Overlay patch: limited to defect depth < 80% wall; not for through-wall defects. ""Minimum patch size: 50 mm + 2 x defect diameter in each direction; round corners radius >= 50 mm. ""Overlay patch welded with minimum 3 passes; final pass MT or PT examined."),keywords=["PCC-2","patch","Article2.3","insert","overlay","reinforcing","pad","full-penetration","corner"],category="inspection",),
    StandardChunk(standard="ISO 15614-1",clause="6",title="Range of qualification — ISO 15614-1",text=("ISO 15614-1 essential variables requiring new qualification: change of welding process; ""change of material group per EN ISO 15608; change of weld type (butt/fillet); ""change of shielding gas group per ISO 14175; change in filler material group; adding or deleting PWHT. ""Non-essential variables: electrode diameter, interpass temperature within qualified range, current within range. ""Non-essential variable changes must be documented in WPS revision but do not require new PQR."),keywords=["ISO15614","essential","variable","range","qualification","material-group","shielding-gas","PWHT","non-essential"],category="welding",),
    StandardChunk(standard="ASME IX",clause="QW-251",title="Essential variables SMAW — ASME IX",text=("ASME IX QW-251 SMAW essential variables requiring new PQR: change of P-number (e.g., P-1 to P-4); ""change of electrode F-number (e.g., F-3 to F-4); change of filler A-number; ""change from groove to fillet or vice versa; change in PWHT requirement. ""Preheat and interpass temperature: supplementary essential for notch toughness only. ""Electrode classification per AWS A5.1 (mild steel) or A5.5 (low-alloy) determines F-number grouping."),keywords=["ASME-IX","SMAW","essential","variable","QW-251","P-number","F-number","A-number","PWHT","electrode"],category="welding",),
    StandardChunk(standard="ISO 9606-1",clause="5",title="Test piece dimensions — ISO 9606-1",text=("ISO 9606-1 welder qualification test pieces: plate butt or pipe butt weld. ""Pipe diameter groups: group 1 (OD < 25 mm), group 2 (25-63 mm), group 3 (> 63 mm). ""Test on pipe OD >= 25 mm covers all pipes OD >= 25 mm; smaller pipes only cover own size +/-25%. ""Thickness qualification: test on t covers 3 mm to 2t for t <= 12 mm; 3 mm to (1.1 x t) for t > 40 mm. ""6G (H-L045 inclined fixed position): qualifies welder for all positions (PA, PF, PC, PE, PH, PG)."),keywords=["ISO9606","welder","test-piece","pipe","diameter","group","position","6G","thickness","qualification"],category="welding",),
    StandardChunk(standard="ISO 9606-1",clause="8",title="Examination and testing — ISO 9606-1",text=("ISO 9606-1 welder qualification examination: visual inspection (VT) first on all test pieces. ""RT or UT for groove welds: acceptance per ISO 5817 Level B (no cracks, porosity <= 2.5% area). ""Bend tests (face and root) when RT not specified: 2 face + 2 root bends; no open defect > 3 mm. ""Fillet welds: macrosection (2 cross-sections) + VT + fracture test. ""Undercut: <= 0.5 mm for Level B; measured with gauge not visual estimate alone."),keywords=["ISO9606","examination","RT","UT","bend","test","ISO5817","Level-B","porosity","fillet","VT"],category="welding",),
    StandardChunk(standard="API 579",clause="Part 3",title="Brittle fracture assessment — API 579",text=("API 579 Part 3: brittle fracture FFS for vessels and tanks operating below MDMT or original design temperature. ""Level 1: CET (Controlling Exposure Temperature) vs. exemption curves approach (similar to ASME UCS-66). ""Level 2: Charpy impact test results converted to fracture toughness via CV-Kic correlations. ""Level 3: K_Ic linear elastic fracture mechanics assessment at operating flaw population. ""Low-temperature upset: if MDMT falls below Level 1 limit, perform Level 2 analysis or heat vessel above limit."),keywords=["API579","brittle","fracture","Part3","MDMT","CET","Charpy","toughness","Level2","fracture-mechanics"],category="fitness_for_service",),
    StandardChunk(standard="API 579",clause="Part 8",title="Weld misalignment — API 579",text=("API 579 Part 8: peaking (angular misalignment) and offset at seam welds in shells. ""Hoop stress concentration factor from offset e: K = 1 + 1.8e/t for butt welds (thin shell approximation). ""Peaking acceptability: f_delta = 0.85 x (1 - e/t) >= 0.5; otherwise pressure re-rate or repair required. ""Ovality: acceptable per fabrication code; Level 2 for large ovality in high-cycle fatigue service. ""High-cycle fatigue from misalignment: additional bending stress evaluated per Part 14."),keywords=["API579","misalignment","peaking","offset","ovality","weld","bending","stress","Part8","K-factor"],formula="K = 1 + 1.8e / t",category="fitness_for_service",),
    StandardChunk(standard="API 579",clause="Part 6",title="Pitting corrosion assessment — API 579",text=("API 579 Part 6: pitting damage in pressure vessels and piping. ""Level 1 widespread pitting: RSF = 1 - rho_w x d/t, where rho_w = pit area fraction and d = average pit depth. ""Critical pitting: pit depth > 80% wall or pit diameter > 50 mm — escalate to Level 2. ""Level 2: treat pitting as local thin area per Part 5; critical thickness profile (CTP) method. ""Pit measurement: depth gauge (pin probe) or pitting meter; scan on 25 mm grid minimum."),keywords=["API579","pitting","Part6","Level1","Level2","RSF","pit-depth","pit-area","widespread","CTP"],formula="RSF = 1 - rho_w x d/t",category="fitness_for_service",),
    StandardChunk(standard="API 579",clause="Annex A",title="Material properties — API 579 Annex A",text=("API 579 Annex A: material properties database for FFS calculations including yield, tensile, toughness, creep. ""Yield and tensile strength vs. temperature for: A516, A285, P11, P22, P91, 304, 316, 321, 347, 625, 825, C-276. ""Fracture toughness: K_Ic master curve approach; T_0 reference temperature from small specimen testing. ""Charpy to K_Ic: K_Ic = 36.5 x (CVN - 0.05 x sigma_y x A_e)^0.5 (empirical correlation for carbon steel). ""Larson-Miller curves for standard alloys when plant-specific creep data not available."),keywords=["API579","Annex-A","material","properties","K_IC","CVN","fracture-toughness","master-curve","Larson-Miller","temperature"],formula="K_IC = 36.5 x (CVN - 0.05 x sigma_y x A_e)^0.5",category="fitness_for_service",),


    StandardChunk(standard="EN 13445",clause="6",title="Weld joint categories — EN 13445",text=("EN 13445-4 weld categories A, B, C, D same convention as ASME VIII. ""Category A longitudinal joints: full penetration required; NDE per Table 6.6-1 for examination group. ""Examination groups 1, 2, 3, 4: Group 1 most stringent with 100% RT for all Cat A+B butt welds. ""Undercut: max 0.5 mm Groups 1/2; 1.0 mm Groups 3/4. ""All weld surfaces in examination group 1 require MT or PT after post-weld heat treatment."),keywords=["EN13445","weld","category","joint","RT","UT","examination-group","undercut","Category-A"],category="welding",),
    StandardChunk(standard="EN 13445",clause="10",title="Flat ends and bolted flanges — EN 13445",text=("EN 13445-3 Section 10: flat end thickness e_f = D_c x C_3 x SQRT(P / f). ""C_3 factor: 0.45 fully fixed; 0.55 simply supported (depends on edge constraint). ""Bolted flanges: EN 1591-1 calculation or tabulated flanges per EN 1092-1. ""EN 1092-1 flange classes: PN 6 through PN 250; from EN 10222 (forged) or EN 10216 (seamless). ""Blind flanges per EN 1092-1 Type 05; gaskets selected per EN 1092-1 Table F-1."),keywords=["EN13445","flat-end","flange","thickness","C3","PN-class","EN1092","bolted","blind"],formula="e_f = D_c x C_3 x SQRT(P / f)",category="pressure_vessel",),
    StandardChunk(standard="EN 13445",clause="13",title="Heat exchanger tubesheets — EN 13445",text=("EN 13445-3 Section 13: fixed tubesheet HX design. ""Effective ligament efficiency mu = (p_t^2 - d_0^2) / p_t^2 corrects plate stiffness. ""Differential thermal expansion creates axial force on tubesheet; expansion bellows relieve this force. ""Tubesheet minimum thickness based on effective pressure and bending from differential pressure. ""U-tube bundle per Section 13.5; floating head per Section 13.6 with different boundary conditions."),keywords=["EN13445","heat-exchanger","tubesheet","13","mu","differential-pressure","thermal-expansion","bellows"],category="pressure_vessel",),
    StandardChunk(standard="API 650",clause="9",title="Shell nozzles and reinforcement — API 650",text=("API 650 shell nozzles: reinforcement per 5.7.3 for openings under hoop stress. ""Flush-type nozzles (manways >= 24 in.): require reinforcing pad if opening > limit. ""Minimum nozzle neck thickness: max(t_shell, t_min_nozzle per Table 5-4a). ""Reinforcing pad thickness = t_shell minimum; material compatible with shell plate. ""Vent nozzle on fixed roof: minimum 4 in. NPS; emergency vent per API 2000."),keywords=["API650","nozzle","reinforcement","manway","opening","shell","vent","API2000","pad","flush"],category="pressure_vessel",),
    StandardChunk(standard="API 650",clause="F",title="Stainless steel tanks — API 650 Appendix F",text=("API 650 Appendix F stainless steel tanks: S_d = min(2/3 Fy, UTS/3.5) at temperature. ""304L: S_d = 114 MPa at ambient; 316L: S_d = 115 MPa. ""Delta-ferrite in austenitic SS welds: minimum 3 FN required to prevent hot cracking. ""Ferrite measurement per AWS A4.2 or magnetic Feritscope method after welding. ""Sensitisation prevented by using 304L / 316L (low carbon grades) for all tank shell welding."),keywords=["API650","stainless","304L","316L","allowable","stress","ferrite","sensitisation","Appendix-F","FN"],category="pressure_vessel",),
    StandardChunk(standard="ASME B31.3",clause="310",title="Threaded pipe pressure limitations — B31.3",text=("B31.3 threaded joints: NPT threads per ASME B1.20.1; maximum pressure 2.07 MPa (300 psi) for NPS > 2. ""Above 260 degrees C: threaded joints allowed only in Class D or NPS <= 1.5. ""Couplings and unions: matching thread form; unions limited to NPS <= 2. ""Category M fluid service: threaded joints not permitted for NPS >= 2. ""Seal weld over NPT: not relied upon for pressure containment; threads provide full mechanical seal."),keywords=["threaded","pipe","B31.3","NPT","pressure","310","union","coupling","Category-M"],category="piping",),
    StandardChunk(standard="ASME VIII Div 1",clause="UG-125",title="Pressure relief devices — ASME VIII Div 1",text=("ASME VIII UG-125: every vessel shall have pressure relief device set at or below MAWP. ""Safety valve for compressible fluids: pop action; set tolerance +/-2% for set <= 69 kPa, +/-3% above. ""Relief valve for liquid: full flow at 10% overpressure; not used for steam service. ""Rupture disk per UG-127: stamped with burst pressure at temperature; used alone or in series with valve. ""Combined rupture disk + valve: disk bursts within 5% of valve set pressure; system tested as combination."),keywords=["UG-125","relief","valve","rupture","disk","safety","MAWP","pop-action","set-pressure"],category="pressure_vessel",),
    StandardChunk(standard="ASME VIII Div 1",clause="UG-99",title="Standard hydrostatic test — ASME VIII",text=("ASME VIII Div 1 standard hydrostatic test: P_T = 1.3 x MAWP x (S_test / S_design). ""Water temperature minimum 16 degrees C (60 degrees F) to prevent brittle fracture during test. ""All joints and connections visible during test at full test pressure. ""Vent at high points to evacuate air completely before pressurising. ""Duration: no specified hold time in UG-99; sufficient time for inspection of all welds and joints."),keywords=["UG-99","hydrostatic","test","1.3","MAWP","water","temperature","vent","brittle-fracture"],formula="P_T = 1.3 x MAWP x (S_test / S_design)",category="pressure_vessel",),
    StandardChunk(standard="NACE MR0175",clause="Annex A",title="Hardness testing — NACE MR0175",text=("NACE MR0175 hardness test: Vickers HV10 or HRC on cross-sections of base metal, weld, and HAZ. ""HAZ traverse: from weld centreline across HAZ into base metal; minimum 3 readings at 0.5 mm spacing. ""Conversion: HRC 22 = HV 250 approximately; confirm with ASTM E140 hardness conversion table. ""Sampling: one weld from each WPS; minimum 10% of production welds for sour service piping. ""Flange bolting A193 B7M: hardness limited to 237 HB (22 HRC) per NACE MR0175 Part 2."),keywords=["NACE","MR0175","hardness","HV10","HRC","HAZ","weld","traverse","B7M","flange"],category="corrosion",),
    StandardChunk(standard="API 580",clause="all",title="RBI planning overview — API 580",text=("API 580: risk-based inspection (RBI) planning for fixed equipment in the petroleum industry. ""Five-step RBI process: (1) define scope and data requirements; (2) gather data and assess quality; ""(3) calculate PoF and CoF; (4) determine risk and prioritise; (5) plan inspection and reassess. ""Risk ranking: high risk equipment receives frequent inspection; low risk may extend intervals. ""Integration with mechanical integrity (MI) management system; RBI re-assessment after each inspection event."),keywords=["API580","RBI","planning","PoF","CoF","risk","inspection","MI","five-step","prioritise"],category="inspection",),
    StandardChunk(standard="ASME B31.3",clause="K300",title="High-pressure piping Chapter IX — B31.3",text=("ASME B31.3 Chapter IX high-pressure (Category K): P exceeds Class 600 rated pressure for material/temperature. ""Design uses thick-wall formula with iterative solution; safety factor higher than standard B31.3. ""All butt welds: 100% RT or UT; MT or PT after each pass for P > 70 MPa (10,000 psi). ""All branch connection welds: 100% examined; progressive examination mandatory. ""Hydrostatic test: 1.5 x design pressure for Category K; pneumatic not permitted."),keywords=["B31.3","Chapter-IX","K300","high-pressure","thick-wall","100%RT","1.5x","progressive"],category="piping",),
    StandardChunk(standard="EN 1993-1-9",clause="4",title="Partial factors — EN 1993-1-9",text=("EN 1993-1-9 Section 4: partial factor gamma_Ff = 1.0 for fatigue loads from traffic and wind. ""gamma_Mf for resistance: 1.0 fail-safe accessible; 1.15 damage-tolerant non-accessible; 1.35 safe-life. ""Design fatigue life = operational fatigue life x safety factors combination. ""Inspection-based strategy: reduce gamma_Mf with planned inspection intervals and crack-size limits. ""National Annex may adjust gamma_Mf values for specific structure types."),keywords=["EN1993-1-9","partial-factor","gamma_Mf","fail-safe","damage-tolerant","safe-life","inspection","gamma_Ff"],category="fatigue",),
    StandardChunk(standard="ISO 3834",clause="4",title="ISO 3834-4 Elementary quality requirements",text=("ISO 3834-4 elementary quality requirements: low-risk fabrication (furniture, HVAC, non-structural). ""Minimum: standard welding procedures per ISO 15612; welders with demonstrated competence. ""Basic visual inspection only; no formal WPS qualification or written welder certs required. ""Not suitable for: pressure equipment, load-bearing structures, safety-critical applications. ""ISO 3834-4 compliance demonstrated by manufacturer's self-declaration; no third-party certification."),keywords=["ISO3834","3834-4","elementary","standard-procedures","ISO15612","non-critical","HVAC","self-declaration"],category="welding",),
    StandardChunk(standard="ASME V",clause="Article 9",title="Visual examination — ASME V Article 9",text=("ASME V Article 9: visual examination (VT) of welds, base material, and surfaces. ""Illumination: minimum 1000 lux (100 fc) at examination surface for direct VT. ""Remote VT: mirrors, borescopes, cameras; resolution equivalent to direct VT required. ""VT for welds: check for cracks, undercut, overlap, porosity, incomplete fill, and arc strikes. ""Acceptance criteria for welds: per applicable code (ASME VIII UW-35, B31.3 Table 341.3.2, etc.)."),keywords=["ASME-V","VT","visual","Article-9","illumination","borescope","cracks","undercut","acceptance"],category="inspection",),
    StandardChunk(standard="ASME V",clause="Article 10",title="Leak testing — ASME V Article 10",text=("ASME V Article 10: leak testing including bubble, pressure change, halogen, helium, and mass spectrometer. ""Bubble test: immerse in water and pressurize with air/gas; or soap solution on pressurised surface. ""Pressure change method: monitor system pressure or vacuum over time; detect leaks by pressure drop. ""Halogen or helium tracer: introduce tracer gas; sniff for leaks with detector probe; very sensitive. ""Minimum leak test pressure: 25% of MAWP or per applicable code; hold time per procedure."),keywords=["ASME-V","leak-test","Article-10","bubble","halogen","helium","pressure-change","tracer","MAWP"],category="inspection",),
    StandardChunk(standard="API RP 582",clause="all",title="Welding guidelines for CRA — API RP 582",text=("API RP 582: welding guidelines for corrosion-resistant alloys in oil and gas equipment. ""Stainless SS: interpass temperature max 175 degrees C for 304/316; 150 degrees C for 304L/316L; 100 degrees C for duplex. ""Duplex SS 2205: ferrite content 35-65% in weld; verify Feritscope or metallographic section. ""Ni-alloys (625, C-276): full-penetration; preheat not required; interpass < 200 degrees C; no PWHT typically. ""Dissimilar metal welds (carbon steel to 316): Alloy 82/182 or 625 filler; butter layer technique preferred."),keywords=["API-RP582","CRA","welding","stainless","duplex","interpass","ferrite","nickel","625","dissimilar"],category="welding",),
    StandardChunk(standard="API RP 582",clause="preheat",title="Preheat for CRA welds — API RP 582",text=("API RP 582 preheat requirements for CRA: austenitic SS (304, 316) — no preheat required. ""Duplex SS (2205, 2507): no preheat; interpass 100-150 degrees C maximum; dry conditions only. ""Ni-alloys (625, 825, C-276, Alloy 59): no preheat required; clean base metal mandatory. ""Titanium alloys: no preheat; inert gas purge (Ar or He) required inside and outside weld zone. ""CRA cladding repair on carbon steel: carbon steel base preheat per original metal group; overlay not preheated."),keywords=["API-RP582","preheat","CRA","austenitic","duplex","nickel","titanium","interpass","inert-gas","cladding"],category="welding",),
    StandardChunk(standard="ASME VIII Div 1",clause="UCS-57",title="Radiography exemptions — UCS-57",text=("ASME VIII UCS-57: RT exemptions for carbon and low-alloy steel vessels. ""Exemption from full RT: vessel MAWP <= 1.03 MPa (150 psi) with acceptable wall thickness and service. ""Category A and B butt welds exempt from RT if shell thickness <= 13 mm and design temperature > -29 degrees C. ""Vessels for lethal service (UW-2): no RT exemption; full RT mandatory regardless of pressure or thickness. ""Post-weld heat treatment may be waived if RT exemption qualifies under UCS-57."),keywords=["UCS-57","radiography","exemption","RT","MAWP","150psi","lethal","service","13mm","PWHT"],category="pressure_vessel",),
    StandardChunk(standard="ASME VIII Div 1",clause="UG-45",title="Nozzle neck minimum thickness — UG-45",text=("UG-45: nozzle neck minimum thickness shall not be less than the greater of: ""(a) minimum required thickness of connected piping per B31; ""(b) minimum required thickness t_r plus corrosion allowance for internal pressure per UG-27. ""Nozzle neck taper required if thickness changes more than 30 degrees from axis. ""Slip-on flanges: neck thickness per Table UG-45 based on NPS and pressure class. ""Long-weld-neck (LWN) flanges: integral nozzle; minimum neck thickness from table."),keywords=["UG-45","nozzle","neck","thickness","minimum","B31","flange","slip-on","LWN","taper"],category="pressure_vessel",),
    StandardChunk(standard="ISO 15649",clause="all",title="Piping for petroleum industry — ISO 15649",text=("ISO 15649: general requirements for piping in petroleum and natural gas processing. ""Supplements ASME B31.3 with additional offshore and sour service requirements. ""Material requirements: consistent with ASME B31.3 plus NORSOK M-001 for offshore service. ""NDE requirements: enhanced for hydrogen service, sour service, and cryogenic piping. ""Documentation: as-built isometrics, material certificates, weld records, and NDE results as QA package."),keywords=["ISO15649","piping","petroleum","offshore","B31.3","NORSOK","NDE","isometric","QA","sour"],category="piping",),
    StandardChunk(standard="ASME B16.5",clause="2",title="Class 150-2500 pressure ratings — B16.5",text=("ASME B16.5 Class 150 carbon steel (A105/WCB Group 1.1): 290 psi (20 bar) at ambient; drops to 50 psi at 538 degrees C. ""Class 300: 740 psi at ambient; Class 600: 1480 psi; Class 900: 2220 psi; Class 1500: 3705 psi; Class 2500: 6170 psi. ""Group 1.2 (A350 LF2 low-temp): same P-T rating as Group 1.1 but impact tested to -46 degrees C. ""Group 2.2 (F316 stainless): lower ambient rating than carbon steel Group 1.1 but better high-temp. ""Class 900+ flanges: RTJ ring-type joint facing standard for high-pressure service."),keywords=["B16.5","class","150","300","600","900","1500","2500","pressure","rating","temperature"],category="pressure_vessel",),
    StandardChunk(standard="ASME B31.4",clause="403",title="Restrained pipe thermal stress — B31.4",text=("B31.4 restrained pipeline: S_T = E x alpha x (T2 - T1) (compressive if T2 > T1 installation to operating). ""Net longitudinal stress: S_L = nu x S_H - S_T must not exceed 0.9 x SMYS in tension or compression. ""Pressure end-cap: at elbows, tees, and fittings where pipe is unrestrained longitudinally. ""Upheaval buckling: compressive longitudinal force must not exceed Euler buckling resistance for buried pipe. ""Virtual anchor: point of zero thermal movement; pipe on each side expands toward anchor from each direction."),keywords=["B31.4","thermal","stress","restrained","buried","compression","upheaval","buckling","virtual-anchor","403"],formula="S_T = E x alpha x (T2 - T1)",category="piping",),
    StandardChunk(standard="ASME B31.8",clause="850",title="Hydrostatic test — B31.8 gas pipelines",text=("ASME B31.8 strength test: 1.25 x design pressure Class 1; 1.40 x Class 2; 1.50 x Class 3/4. ""Test medium: water preferred; air or gas allowed for Class 1/2 with risk assessment. ""Hold time: minimum 8 hours at test pressure; chart recorder required. ""Leak test at end: check all pipe, fittings, valves, and equipment connections. ""Pressure testing done after burial and before tie-in welding for pig traps and mainline sections."),keywords=["B31.8","test","hydrotest","1.25","1.40","1.50","class","hold-time","gas","pipeline","850"],category="inspection",),
    StandardChunk(standard="API 521",clause="5.3",title="Blocked outlet scenarios — API 521",text=("API 521 blocked outlet: maximum flow from upstream source delivered to blocked downstream. ""Fired heaters: tube failure or maximum burner firing; relief sized for maximum heat absorbed. ""Centrifugal pumps: runout condition or maximum head at zero flow; minimum flow bypass checked. ""Compressors: recycle valve failure; relief capacity = full recycle flow to suction header. ""Heat exchangers: cooling water failure; full process duty vaporises shell-side fluid."),keywords=["API521","blocked-outlet","fired-heater","pump","compressor","heat-exchanger","relief","valve-failure","5.3"],category="pressure_vessel",),
    StandardChunk(standard="IEC 61511",clause="16",title="Management of change — IEC 61511",text=("IEC 61511 MOC for SIS: any change to hardware, software, or configuration requires formal review. ""Steps: identify change; assess impact on SIL and safety function; re-verify if SIL target affected. ""Software changes in SIS logic solver: full functional test of affected SIFs after any change. ""Bypass management: formal written procedure; compensating measures required during SIS bypass. ""Temporary deferrals > 72 hours: management written approval required; document risk acceptance basis."),keywords=["IEC61511","MOC","change-management","SIS","bypass","software","SIL","functional-test","deferral"],category="inspection",),
    StandardChunk(standard="API 580",clause="9",title="Risk assessment methods — API 580",text=("API 580 Section 9: risk assessment methods and risk targets. ""Qualitative: risk matrix (5x5 or 4x4); probability and consequence categories; subjective assessment. ""Semi-quantitative: API 581 numerical DF and CoF calculation; risk in financial or area units. ""Quantitative: full probabilistic (Monte Carlo); used for high-consequence equipment only. ""Risk tolerance: company-specific; typically ALARP (as low as reasonably practicable) basis. ""Risk target: individual risk to plant personnel < 1e-4/year; societal risk ALARP below 1e-3/year."),keywords=["API580","risk-assessment","qualitative","semi-quantitative","ALARP","1e-4","risk-matrix","probability"],category="inspection",),
    StandardChunk(standard="ASME IX",clause="QW-290",title="Friction welding qualification — ASME IX",text=("ASME IX QW-290: rotary or linear friction welding procedure qualification. ""Essential variables: material, rotational speed, friction pressure, forge pressure, upset (shortening), and time. ""Test coupons: transverse tensile and notch impact tests same as fusion welding procedures. ""Flash (expelled upset material) removed before sectioning for tests. ""Used for dissimilar metal joints: P-1 to P-8 (carbon steel to stainless), aluminium to steel."),keywords=["ASME-IX","friction","welding","QW-290","rotary","pressure","speed","upset","dissimilar","flash"],category="welding",),
    StandardChunk(standard="BS 7910",clause="9",title="Misalignment and distortion — BS 7910",text=("BS 7910 Section 9: additional bending stress from weld misalignment and angular distortion. ""Axial misalignment (offset e): km = 1 + 3e/t (bending magnification factor for thin plates). ""Angular distortion angle theta: bending stress = E x t x theta / (2 x L) for fixed-end beam model. ""Both misalignment and distortion included in fracture and fatigue assessments at flaw location. ""Inspection measurement: e measured with straight edge; theta from gap/span ratio."),keywords=["BS7910","misalignment","distortion","Section9","offset","km","angular","bending","stress"],formula="km = 1 + 3e/t",category="fitness_for_service",),
    StandardChunk(standard="API 579",clause="Part 10",title="HTHA assessment — API 579",text=("API 579 Part 10: HTHA assessment for vessels exceeding Nelson curve (API 941). ""HTHA damage: grain boundary decarburisation and methane bubble formation at temperatures above Nelson curve. ""Level 1: screen against Nelson curve using H2 partial pressure and metal temperature. ""Level 2: metallurgical investigation; micro-examination for grain boundary damage; Thermo-Calc modelling. ""Repair/mitigation: reduce H2 partial pressure, lower temperature, aluminise shell, or replace with Cr-Mo per Nelson curve."),keywords=["API579","HTHA","Nelson-curve","Part10","hydrogen","decarburisation","methane","grain","Level2","API941"],category="fitness_for_service",),
    StandardChunk(standard="DNV-RP-F101",clause="Part B",title="Allowable corrosion depth — DNV-RP-F101 Part B",text=("DNV-RP-F101 Part B: simplified safe operating pressure approach for corroded pipelines. ""Allowable corrosion depth calculated to maintain MAOP at required safety factor. ""Partial safety factors calibrated for MAOP x 1.1 test pressure with defined ILI inspection uncertainty. ""Depth measurement: UT-ILI accuracy +/-0.5 mm absolute; MFL-ILI accuracy +/-10% t (1 sigma). ""Interaction rules: circumferential spacing < t; axial spacing < 2 x SQRT(D x t) — combine defects."),keywords=["DNV","F101","Part-B","depth","MAOP","safety-factor","ILI","MFL","allowable","corrosion"],category="fitness_for_service",),
    StandardChunk(standard="API 571",clause="3.7",title="Hydrogen embrittlement — API 571",text=("API 571 hydrogen embrittlement (HE): absorbed hydrogen reduces fracture toughness and ductility. ""Reversible HE: removed by de-gassing above 150 degrees C; common in electroplated or acid-cleaned fasteners. ""Irreversible HE: occurs in high-strength steels after prolonged hydrogen exposure; permanent damage. ""Risk factors: electroplating, cathodic protection overprotection, acid pickling, and high-pressure H2 service. ""SMYS limitation: steels with Sy > 1000 MPa susceptible; avoid in high-pressure H2 without qualification."),keywords=["API571","hydrogen","embrittlement","HE","ductility","electroplating","cathodic-protection","SMYS","reversible"],category="corrosion",),
    StandardChunk(standard="API 571",clause="3.8",title="Microbiologically influenced corrosion (MIC) — API 571",text=("API 571 MIC: bacteria (sulphate-reducing bacteria SRB, acid-producing bacteria APB) cause localised corrosion. ""Common locations: deadlegs, low-flow areas, mud accumulations, buried pipe with coating holiday. ""SRB: anaerobic; produce H2S as metabolic product; accelerates corrosion under anaerobic conditions. ""APB: aerobic or anaerobic; produce organic acids (formic, acetic) lowering pH locally to < 2. ""Mitigation: biocide injection (quarterly minimum), physical cleaning (pigging), coating improvement, draining deadlegs."),keywords=["API571","MIC","SRB","APB","bacteria","biocide","deadleg","H2S","anaerobic","pigging"],category="corrosion",),
    StandardChunk(standard="API 571",clause="3.9",title="Erosion-corrosion — API 571",text=("API 571 erosion-corrosion: flow removes protective surface film, exposing fresh metal to corrosion attack. ""CO2 and H2S wet service: FeCO3 or FeS film formed; high velocity strips film; accelerated attack. ""Characteristic: horseshoe-shaped or grooved pattern; directional attack following flow; common at elbows. ""Critical velocity for carbon steel in CO2 service: approximately 3 m/s (10 ft/s) for no erosion. ""Mitigation: reduce velocity (larger diameter pipe), CRA lining, or corrosion inhibitor at injection point."),keywords=["API571","erosion-corrosion","film","velocity","CO2","H2S","FeCO3","FeS","elbow","3m/s"],category="corrosion",),
    StandardChunk(standard="ASME VIII Div 1",clause="UCS-79",title="Cold forming of pressure parts — UCS-79",text=("UCS-79: cold-forming of carbon steel pressure parts (heads, cones, nozzle necks). ""Extreme fibre elongation > 5%: PWHT required for P-1 materials unless impact properties demonstrated. ""Elongation = 50t/R_f x (1 - R_f/R_o) for cylindrical forming; R_f = final radius, R_o = original radius. ""For plates: e% = 75t/R where R = formed radius; if e > 5%, normalise or anneal per UCS-79(d). ""Carbon content > 0.35%: normalise after any cold forming regardless of elongation."),keywords=["UCS-79","cold-forming","elongation","PWHT","normalise","head","carbon-steel","5%","P-1"],formula="e% = 75t/R",category="pressure_vessel",),
    StandardChunk(standard="ASME B16.5",clause="flanges",title="Flange material groups — B16.5",text=("ASME B16.5 material groups determine P-T rating: Group 1.1 (A105, WCB carbon steel); ""Group 1.2 (A350 LF2 low temp carbon); Group 1.7 (A516 Gr.70, P-1 alloy); ""Group 2.1 (A182 F11, P-4 1.25Cr-0.5Mo); Group 2.2 (A182 F316 stainless SS); ""Group 3.1 (A182 F6 13Cr martensitic); Group 3.2 (A182 F22 P22 2.25Cr). ""Each group has separate P-T table in B16.5 Appendix; correct group must be identified from material spec."),keywords=["B16.5","material-group","A105","WCB","F316","F22","P-T-table","flanges","group","1.1","2.2"],category="pressure_vessel",),
    StandardChunk(standard="API 653",clause="Annex C",title="Service change evaluation — API 653",text=("API 653 Annex C: evaluation when changing tank service (new product, different temperature or vapour pressure). ""Steps: determine design conditions for new service; check shell thickness; check foundation, nozzle, and seismic adequacy. ""Check roof design for new vapour pressure; verify vent adequacy per API 2000. ""If new service is flammable or higher vapour pressure: review fire protection and emergency venting. ""Documentation: formal engineering evaluation signed by responsible engineer; update tank data sheet."),keywords=["API653","service-change","Annex-C","evaluation","seismic","foundation","vent","roof","shell","engineering"],category="inspection",),
    StandardChunk(standard="ASME B31.3",clause="M300",title="Category M highly hazardous service — B31.3",text=("ASME B31.3 Category M: highly hazardous fluids causing irreversible harm on escape (toxic, lethal). ""100% examination of all welds; no socket welds or threaded joints NPS >= 2. ""Material qualification: stricter impact test requirements at design temperature. ""Two independent pressure relief devices required; no shared connections between them. ""Leak testing: Category M requires leak test at design pressure before commissioning to verify zero leakage."),keywords=["B31.3","Category-M","highly-hazardous","toxic","lethal","100%","socket-weld","leak-test","relief"],category="piping",),
    StandardChunk(standard="EN 13480",clause="12",title="Pressure testing — EN 13480",text=("EN 13480 hydrostatic test: P_test = 1.25 x P_design x (R_p0.2_test / R_p0.2_design). ""Test duration: minimum 30 minutes hold time for all piping systems. ""Pneumatic test alternative at 1.1 x design pressure; requires acoustic emission monitoring and safety precautions. ""Leak test at design pressure for Category I fluid (most hazardous) with appropriate detection medium. ""Exemption: DN <= 25 and P <= 0.5 MPa in non-hazardous Category III fluid may use leak test only."),keywords=["EN13480","pressure-test","12","1.25","hydrostatic","pneumatic","leak","30-minutes","Category-I"],formula="P_test = 1.25 x P_design x (R_test / R_design)",category="inspection",),
    StandardChunk(standard="EN 13480",clause="5",title="Materials for EN 13480 piping",text=("EN 13480-2 materials: European grade equivalents for common industrial pipe materials. ""P265GH equivalent to A106 Gr.A; P295GH higher strength carbon steel. ""16Mo3: 0.5Mo alloyed, equivalent to A335 P1; used to 480 degrees C. ""10CrMo9-10: 2.25Cr-1Mo (P22 equivalent); used to 580 degrees C in power generation. ""X10CrMoVNb9-1: P91 equivalent; used to 600 degrees C in ultra-supercritical power plants."),keywords=["EN13480","material","P265GH","16Mo3","10CrMo9-10","P22","P91","European","PED","EN-10216"],category="piping",),
    StandardChunk(standard="API 581",clause="Part 3",title="SCC damage factor — API 581",text=("API 581 SCC damage factors for each mechanism (chloride SCC, caustic SCC, amine SCC). ""SCC susceptibility categories 1, 2, 3: based on environment severity and material susceptibility. ""DF_SCC increases with: susceptibility category, higher operating temperature, lack of PWHT. ""Mitigation: PWHT reduces DF_SCC for amine and caustic service; CRA change removes susceptibility. ""Inspection credit: WFMT or ACFM with no indication reduces DF_SCC by factor of 10 (one inspection cycle)."),keywords=["API581","SCC","DF_SCC","susceptibility","chloride","caustic","amine","PWHT","mitigation","inspection-credit"],category="inspection",),
    StandardChunk(standard="ISO 3834",clause="certification",title="ISO 3834 certification schemes",text=("ISO 3834 certification: third-party assessment of manufacturer welding quality system level. ""Certification bodies: TWI (ICSWAS), DVS-PersZert, TUV, Bureau Veritas, and other IIW-authorised bodies. ""Annual surveillance: audit of key welding activities; check WPS/PQR validity; witness welding. ""Scope of certification: specific welding processes, materials, and product groups; stated on certificate. ""ISO 3834 often required by customer specifications for pressure equipment, structural, and offshore fabricators."),keywords=["ISO3834","certification","TWI","DVS","TUV","audit","surveillance","IIW","manufacturer","welding"],category="welding",),


    StandardChunk(standard="API 571",clause="3.10",title="Graphitization — API 571",text=("API 571 graphitization: carbon and carbon-molybdenum steels exposed to elevated temperature (480-595 degrees C) long-term. ""Iron carbide (Fe3C/cementite) decomposes to graphite nodules at grain boundaries over decades. ""Random graphitization: scattered graphite nodules; reduces strength marginally; widely accepted. ""Chain graphitization: aligned graphite along weld HAZ; creates weak plane for ductile fracture. ""Susceptible materials: C-Si and C-0.5Mo steels; alloying with Cr > 0.5% prevents graphitization. ""Detection: metallographic cross-section examination under optical microscope at 100-200x."),keywords=["API571","graphitization","C-Mo","cementite","Fe3C","chain","HAZ","chromium","metallography"],category="corrosion",),
    StandardChunk(standard="API 571",clause="3.11",title="Temper embrittlement — API 571",text=("API 571 temper embrittlement: shift in DBTT for 2.25Cr-1Mo (P22) and similar steels at 370-565 degrees C. ""Impurity segregation (P, Sb, Sn, As) to prior austenite grain boundaries reduces toughness. ""Reversible: re-austenitize and quench restores toughness; re-exposure re-embrittles. ""Step-cooling test (API RP 934): measures susceptibility; J-factor and X-bar trace element limits. ""Detection: CVN testing of ex-service material at 10 degrees C and -30 degrees C; DBTT shift quantified."),keywords=["API571","temper-embrittlement","P22","Cr-Mo","DBTT","impurity","grain-boundary","step-cooling","J-factor"],category="corrosion",),
    StandardChunk(standard="API 571",clause="3.12",title="Spheroidization (softening) — API 571",text=("API 571 spheroidization: carbide plates in steel transform to spherical carbides at 425-700 degrees C. ""Reduces tensile strength (5-15%) and creep strength; increases ductility. ""Progressive: Stage 1 (partial) to Stage 5 (complete spheroidization) per API 571 Figure 3.12-3. ""Carbon steel strength loss: Stage 4-5 may reduce yield strength 10-20% vs original condition. ""Detected by metallographic section (optical or SEM); remediate by re-normalising at 870-940 degrees C."),keywords=["API571","spheroidization","carbide","softening","stage","creep","strength","metallographic","normalising"],category="corrosion",),
    StandardChunk(standard="API 571",clause="3.13",title="885F embrittlement — API 571",text=("API 571 885 degrees F (475 degrees C) embrittlement: ferritic and duplex SS in range 370-540 degrees C. ""Alpha-prime precipitate (Fe-Cr phase separation) in Cr-rich ferrite; causes severe embrittlement. ""Impact: DBTT shift > 100 degrees C possible; ductile-to-brittle transition can reach room temperature. ""Susceptible alloys: 430 (17Cr), 446 (25Cr), duplex 2205, super-duplex 2507 if thermally aged. ""Recovery: anneal at > 600 degrees C followed by rapid quench; dissolves alpha-prime precipitate."),keywords=["API571","885F","475C","embrittlement","alpha-prime","ferrite","duplex","DBTT","annealing","Cr-rich"],category="corrosion",),
    StandardChunk(standard="API 571",clause="3.14",title="Sigma phase embrittlement — API 571",text=("API 571 sigma phase: brittle FeCr intermetallic forms in austenitic and duplex SS at 540-900 degrees C. ""Duplex SS: ferrite phase transforms to sigma much faster than austenite; forms in 1-10 hours. ""Impact: room temperature impact energy drops from > 100 J to < 5 J with sigma phase. ""Detection: etching with Murakami's reagent; optical metallography; sigma phase appears orange-brown. ""Prevention: avoid 540-900 degrees C; rapid quench after welding; control ferrite content in duplex SS."),keywords=["API571","sigma-phase","embrittlement","duplex","austenitic","ferrite","FeCr","Murakami","540-900C"],category="corrosion",),
    StandardChunk(standard="API 571",clause="3.15",title="Dealloying (selective leaching) — API 571",text=("API 571 dealloying: preferential dissolution of one component from an alloy in corrosive environment. ""Dezincification (brass in water): zinc selectively removed; leaves porous copper; common in yellow brass valves. ""Dealuminification (Al-bronze in seawater): aluminium removed; porous copper residue; loss of strength. ""Graphitic corrosion (gray cast iron in soil): iron matrix dissolves; graphite network remains; dimensional but brittle. ""Prevention: inhibited brass (As or Sb addition 0.02-0.06%); Naval brass for water service; use alternative alloys."),keywords=["API571","dealloying","dezincification","brass","zinc","dealuminification","graphitic","selective-leaching","inhibited"],category="corrosion",),
    StandardChunk(standard="ASME V",clause="Article 25",title="Acoustic emission testing — ASME V Article 25",text=("ASME V Article 25: acoustic emission (AE) testing for pressure vessels and piping. ""AE: transient elastic waves generated by crack growth, yielding, leakage, or phase change under stress. ""Sensor placement: triangulate source location using arrival time differences at multiple sensors. ""Pressure hold during AE: load to 110% MAWP; monitor emissions continuously; identify active sources. ""AE acceptance: Class A (no emissions), Class B (minor), Class C (significant) per SE-1316 interpretation. ""Used for: vessel proof test substitute, leak detection, and fatigue crack monitoring in service."),keywords=["ASME-V","acoustic-emission","AE","Article-25","crack-growth","triangulation","pressure-hold","Class-A","SE-1316"],category="inspection",),
    StandardChunk(standard="ASME V",clause="Article 22",title="Eddy current examination — ASME V Article 22",text=("ASME V Article 22: eddy current testing (ET) for heat exchanger tubes and surface examination. ""ET principle: induced eddy currents in conductive material; flaws disrupt current; detected by coil impedance change. ""Heat exchanger tube ET: rotating pancake coil or bobbin coil; detects pitting, wall loss, and cracking. ""Sensitivity: > 20% wall loss typically detectable with standard bobbin probe; IRIS UT confirms sizing. ""Pulsed eddy current (PEC): through insulation and coating; measures average wall thickness over spot diameter. ""Calibration: reference standard with EDM notches and through-holes of defined sizes."),keywords=["ASME-V","eddy-current","ET","Article-22","heat-exchanger","tube","bobbin","pulsed","PEC","IRIS"],category="inspection",),
    StandardChunk(standard="ASME VIII Div 1",clause="Appendix 2",title="Bolted flange design — ASME Appendix 2",text=("ASME VIII Div 1 Appendix 2: design of bolted flanges using m and y gasket factors. ""Required bolt load: W_m1 = H + H_p = pi/4 x G^2 x P + 2b x pi x G x m x P (operating). ""Seating condition: W_m2 = pi x b x G x y (seating load; gasket seating stress y MPa). ""Flange stresses: longitudinal hub stress S_H <= 1.5 S_f; radial flange stress S_R <= S_f; tangential S_T <= S_f. ""Bolt spacing: maximum 2 x bolt diameter + 6t / (m+0.5) to maintain uniform gasket load."),keywords=["ASME","Appendix-2","flange","bolt","m-factor","y-factor","W_m1","W_m2","gasket","hub-stress"],formula="W_m2 = pi x b x G x y",category="pressure_vessel",),
    StandardChunk(standard="ASME VIII Div 1",clause="UG-53",title="Vessel support and attachment welds — UG-53",text=("ASME VIII Div 1 UG-53: supports, lugs, and lifting attachments welded to pressure vessels. ""Support skirt: butt welded to bottom head tangent line; fillet weld minimum if shell stress < S/2. ""Lifting lugs: designed for weight x dynamic factor; weld throat area times 0.6 x S_allowable for shear. ""Leg supports: minimum 3 legs for large vessels; pad plates under leg base to distribute load to shell. ""Nozzle load limits: API 610 or NEMA SM23 limits for equipment nozzle loads; exceed by engineering analysis."),keywords=["UG-53","support","skirt","lifting-lug","leg","pad-plate","weld","attachment","pressure-vessel"],category="pressure_vessel",),
    StandardChunk(standard="ASME VIII Div 1",clause="Part UHX",title="Heat exchanger tubesheet rules — UHX",text=("ASME VIII Part UHX: mandatory design rules for heat exchanger tubesheets (U-tube, fixed, floating). ""UHX-12: U-tube tubesheets; thickness based on equivalent solid plate approach with ligament correction. ""UHX-13: fixed tubesheets; considers differential pressure plus differential thermal expansion load combination. ""UHX-14: floating head; gasketed floating tubesheet; pressure on both sides analysed separately. ""Effective tube-bundle rigidity E* and ligament efficiency mu reduce apparent tubesheet loading."),keywords=["UHX","tubesheet","heat-exchanger","U-tube","fixed","floating","ligament","differential-thermal","ASME"],category="pressure_vessel",),
    StandardChunk(standard="API 671",clause="all",title="Special-purpose couplings — API 671",text=("API 671: special-purpose couplings for rotating equipment in petroleum and gas service. ""Flexible disc couplings: no lubrication required; accommodate angular and axial misalignment. ""Gear couplings: high torque capacity; require lubrication; not suitable for continuous misalignment. ""Rated torque: normal operating torque x service factor (1.5 minimum for reciprocating drives). ""Critical speed: coupling mass moment of inertia affects torsional natural frequency of shaft system. ""Balance: API 671 Appendix A; Grade G2.5 per ISO 1940; residual unbalance <= 4W/N (oz-in) where N = RPM."),keywords=["API671","coupling","flexible-disc","gear","torque","misalignment","torsional","balance","G2.5","ISO1940"],category="piping",),
    StandardChunk(standard="ISO 5817",clause="all",title="Weld quality levels — ISO 5817",text=("ISO 5817: quality levels for imperfections in fusion welds of steel (and aluminium per ISO 10042). ""Quality levels B (stringent), C (intermediate), D (moderate) — Level B is highest quality. ""Imperfections assessed: cracks (all prohibited in all levels), pores, slag inclusions, undercut, overlap, misalignment. ""Undercut: Level B <= 0.5 mm; Level C <= 1 mm for t > 3 mm; Level D <= 1.5 mm. ""Pore limit: Level B <= 1.5% of weld length projected area; Level D <= 4.5%. ""Used by: ISO 15614 (acceptance for PQR), ISO 9606 (welder qualification), EN 1090, AWS D1.1."),keywords=["ISO5817","weld-quality","Level-B","Level-C","Level-D","porosity","undercut","imperfection","crack","acceptance"],category="welding",),
    StandardChunk(standard="AWS D1.1",clause="3",title="WPS documentation requirements — AWS D1.1",text=("AWS D1.1 WPS documentation: base metal specification, filler metal AWS classification, shielding gas, ""joint geometry (groove angle, root opening, backing), positions, preheat and interpass temperature, ""PWHT (if applicable), electrical parameters (voltage, amperage, wire speed), technique and progression. ""PQR signed by welding engineer or supervisor; accessible at work station with WPS. ""Revision history: WPS changes documented with revision number; old versions retained minimum 6 years."),keywords=["AWS","D1.1","WPS","PQR","documentation","Clause3","prequalified","joint","preheat","revision"],category="welding",),
    StandardChunk(standard="AWS D1.1",clause="4.4",title="Prequalified WPS limits — AWS D1.1",text=("AWS D1.1 prequalified WPS: no procedure qualification test required if within Clause 4 limits. ""Prequalified base metals: Groups I-IV (A36, A572 Gr.50, A588, A992); excludes A514, A517 Q&T steels. ""Prequalified processes: SMAW, SAW, GMAW (except short-circuit), FCAW. ""Prequalified joint details: single/double bevel, V, U, J grooves per Tables 4.2a/4.2b. ""Preheat per Table 4.5: carbon equivalent based; A572 Gr.50 t > 50 mm requires 66 degrees C minimum preheat."),keywords=["AWS","D1.1","prequalified","WPS","4.4","SMAW","GMAW","FCAW","SAW","A36","joint","preheat"],category="welding",),
    StandardChunk(standard="ASME IX",clause="QW-404",title="Filler metal F and A numbers — ASME IX",text=("ASME IX filler metal groupings: F-1 to F-45 (welding rods, electrodes), F-6 (bare solid wire GMAW/SAW). ""F-3: austenitic SS GTAW/GMAW/SMAW (E308, E316, E347); F-4: austenitic SS with fast-freeze slag. ""F-43: Ni-Cr-Mo solid wire (ERNiCrMo-3 = IN625); F-45: Ni-Cr-Fe (ERNiCrFe-7 = IN82). ""A-numbers: weld metal composition: A-1 (C-Mn), A-2 (Cr-Mo 0.4-2Cr), A-8 (Ni-Cr austenitic). ""F-number change is an essential variable in ASME IX requiring new PQR."),keywords=["ASME-IX","filler","F-number","A-number","QW-404","IN625","IN82","ERNiCrMo","E308","E316"],category="welding",),
    StandardChunk(standard="API 650",clause="X",title="API 650 Appendix X low-pressure tanks",text=("API 650 Appendix X: tanks with internal vapour pressure 3.4-6.9 kPa (0.5-1.0 lbf/in2). ""Design: roof-to-shell junction designed as compression ring for vapour pressure plus dead load. ""Annular plate thickness recalculated for uplift from vapour pressure combined with wind or seismic. ""Anchor bolts: required when overturning from vapour pressure or wind exceeds tank dead weight. ""Emergency venting per API 2000 for flash-fire prevention at maximum vapour accumulation."),keywords=["API650","Appendix-X","vapour-pressure","6.9kPa","anchor-bolt","compression-ring","uplift","roof"],category="pressure_vessel",),
    StandardChunk(standard="ASME B31.3",clause="K304",title="High-pressure piping thickness — B31.3 Chapter IX",text=("B31.3 Chapter IX wall thickness for Category K: t_m = PD_o / (2 (SE + PY)) using thick-wall correction. ""For D_o/t < 6: use Lame equation: S = P(r_o^2 + r_i^2) / (r_o^2 - r_i^2) (Lame hoop stress). ""All materials: minimum S_m = min(UTS/4, Sy/1.5) at temperature per code. ""Allowable stress in Chapter IX: same tables as Chapter I but joint efficiency E = 1.0 always required. ""RT/UT for all butt welds; PWHT for P-4 and P-5 mandatory regardless of thickness."),keywords=["B31.3","Chapter-IX","K304","Lame","thick-wall","high-pressure","hoop","S_m","joint-efficiency"],formula="S = P(r_o^2 + r_i^2) / (r_o^2 - r_i^2)",category="piping",),
    StandardChunk(standard="NORSOK M-630",clause="D44",title="MDS D44 — 316L stainless steel piping",text=("NORSOK M-630 MDS D44: supplementary requirements for ASTM A312 TP316L pipe and fittings. ""Additional restrictions: C <= 0.020% (tighter than ASTM A312 0.030%); N <= 0.10%. ""Corrosion testing: IGC test per ASTM A262 Practice E required for each heat. ""PWHT: solution annealing at 1040-1120 degrees C followed by rapid water quench. ""Weld procedure: qualified WPS per ASME IX or ISO 15614; interpass temperature <= 150 degrees C."),keywords=["NORSOK","M-630","D44","316L","A312","IGC","ASTM-A262","solution-anneal","carbon","nitrogen"],category="piping",),
    StandardChunk(standard="EN 1092-1",clause="all",title="European flanges PN rated — EN 1092-1",text=("EN 1092-1: steel flanges (plate, weld-neck, slip-on, blind, threaded) PN 2.5 to PN 400. ""PN rating: nominal pressure in bar at 20 degrees C for the specific material group. ""Material groups per EN 1759: Group 1 (P250GH carbon steel), Group 13 (X6CrNiMoTi17-12-2 = 316Ti). ""Face types: Type A (plane), B (raised face), C (tongue), D (groove), E (full face). ""Bolting: metric (M16 to M56); stud bolt and hex nut per EN 24033; torque per EN 1591-1 calculation."),keywords=["EN1092","flange","PN","European","material-group","weld-neck","blind","bolting","raised-face","metric"],category="pressure_vessel",),
    StandardChunk(standard="ASME PCC-2",clause="Article 2.2",title="Weld deposit buildup repair — ASME PCC-2",text=("ASME PCC-2 Article 2.2: weld metal buildup (butter) for restoration of corroded or eroded surfaces. ""Minimum deposit thickness: 3 mm per layer; multi-pass to achieve required restoration thickness. ""Procedure qualification: per ASME IX; minimum tensile test and bend test. ""NDE after repair: UT verify bond; MT or PT on weld surface to detect surface cracks. ""Dimensional check: profile measurement to confirm restored surface meets drawing dimensions."),keywords=["PCC-2","weld-buildup","butter","Article2.2","restoration","corrosion","erosion","multi-pass","bond"],category="inspection",),
    StandardChunk(standard="API 580",clause="7",title="Consequence of failure analysis — API 580",text=("API 580 CoF (consequence of failure): area-based or financial-based consequence calculation. ""Area-based: release modelling gives flammable or toxic consequence area in m^2; from API 581 tables. ""Financial: equipment replacement + lost production (downtime cost) + injury/fatality + environmental fines. ""Affected area and downtime depend on: release fluid inventory, detection time, and isolation capability. ""CoF level 1-5: from negligible to catastrophic; assigned to each failure scenario in the risk assessment."),keywords=["API580","CoF","consequence","area-based","financial","release-modelling","downtime","isolation","CoF-level"],category="inspection",),
    StandardChunk(standard="ASME V",clause="Article 23",title="Ultrasonic standards and equipment — ASME V Article 23",text=("ASME V Article 23: ultrasonic examination standards and general requirements. ""Instrument: A-scan display; frequency range 1-6 MHz for weld examination; 5 MHz typical for steel. ""Probe types: normal beam (0 degrees) for thickness; shear wave (45, 60, 70 degrees) for weld volumetric. ""Couplant: glycerine, oil, or gel; consistent type throughout inspection; remove before PT if combined. ""Calibration frequency: at start, end, and every 2 hours during examination; recalibrate if drift detected."),keywords=["ASME-V","UT","Article-23","A-scan","frequency","shear-wave","couplant","calibration","probe","glycerine"],category="inspection",),
    StandardChunk(standard="ASME VIII Div 1",clause="UHX-12",title="U-tube tubesheet — ASME UHX-12",text=("ASME VIII UHX-12: U-tube tubesheet design (both sides gasketed or one side integral to shell or channel). ""Effective pressure loading: tubesheet sees differential pressure P_s - P_t or maximum of each side. ""Effective ligament efficiency mu from tube pattern and pitch. ""Minimum tubesheet thickness: 3/4 in. (19 mm) plus corrosion allowance in practice; formula may give less. ""Tube-to-tubesheet weld or expansion joint: strength welded joints must carry tube tensile load; expanded only for low-pressure."),keywords=["UHX-12","U-tube","tubesheet","heat-exchanger","differential-pressure","ligament","expansion","weld","tube"],category="pressure_vessel",),
    StandardChunk(standard="ASME B31.3",clause="319",title="Stress analysis flexibility — B31.3",text=("B31.3 piping flexibility: expansion stress range S_E = SQRT(S_b^2 + 4S_t^2) <= S_A = f(1.25S_c + 0.25S_h). ""S_b = resultant bending stress; S_t = torsional stress; f = stress range reduction factor. ""f factor: 1.0 for <= 7000 cycles; 0.9 for 7-14k cycles; 0.8 for 14-22k; 0.7 for 22-45k; 0.6 for > 45k cycles. ""Stress intensification factors (SIF) i per Appendix D: bends i_i = 0.9/h^(2/3) (in-plane); bends i_o = 0.75/h^(2/3) (out-of-plane). ""h = tR/(r^2) flexibility characteristic; R = bend radius; r = pipe radius; T = wall thickness."),keywords=["B31.3","flexibility","thermal","stress","319","S_E","S_A","SIF","i-factor","bends","torsion"],formula="S_E = SQRT(S_b^2 + 4S_t^2)",category="piping",),
    StandardChunk(standard="ISO 15156",clause="Part 2",title="Carbon steel limits in H2S — ISO 15156 Part 2",text=("ISO 15156/NACE MR0175 Part 2: environment and material limits for carbon and low-alloy steels. ""H2S partial pressure threshold: >= 0.0003 MPa (0.05 psia) in aqueous phase defines sour service. ""Yield strength limit: <= 862 MPa (125 ksi) SMYS for most carbon steels without qualification testing. ""Hardness limit: <= 22 HRC (250 HV10) base metal, weld metal, and HAZ all locations. ""Cold work: if cold-worked > 5% permanent strain, re-heat treat or qualify by SSC test per TM0177."),keywords=["ISO15156","Part2","H2S","sour","0.0003MPa","yield","hardness","22HRC","cold-work","carbon-steel"],category="corrosion",),
    StandardChunk(standard="API 571",clause="3.16",title="Liquid metal embrittlement — API 571",text=("API 571 LME (liquid metal embrittlement): liquid metal contaminates stressed solid metal, causing cracking. ""Zinc on steel: hot-dip galvanized fittings or zinc primer on steel; catastrophic cracking during heat or fire. ""Copper on stainless: copper contamination at high temperature; transgranular cracking. ""Mercury on aluminium: rapid LME in cryogenic service if mercury contamination in feedstock. ""Prevention: eliminate liquid metal contact with stressed components; de-zinc before welding galvanized steel; use mercury-free feed for cryogenic aluminium systems."),keywords=["API571","LME","liquid-metal","zinc","copper","mercury","aluminium","cracking","galvanized","cryogenic"],category="corrosion",),
    StandardChunk(standard="API 571",clause="3.17",title="Fuel ash corrosion — API 571",text=("API 571 fuel ash corrosion: molten vanadium and sodium compounds attack refractory and metal surfaces. ""V2O5 (vanadium pentoxide) melts at 690 degrees C; forms low-melting eutectic with sodium sulfate at 550-700 degrees C. ""Attacks austenitic SS (304, 316) and Ni alloys at 600-800 degrees C in residual fuel boilers and gas turbines. ""Carbon steel: rapid oxidation above 480 degrees C in oxidising atmosphere. ""Mitigation: vanadium inhibitors (Mg and Ca additives to fuel); operate below eutectic melt point; alloys with >25% Cr."),keywords=["API571","fuel-ash","vanadium","V2O5","sodium","sulfate","eutectic","boiler","turbine","550-700C"],category="corrosion",),
    StandardChunk(standard="ASME VIII Div 1",clause="UW-16",title="Weld attachment to pressure parts — UW-16",text=("ASME VIII UW-16: minimum weld sizes for attachments to pressure-retaining shells and heads. ""Nozzle-to-shell full-penetration groove weld: complete joint penetration (CJP) for all pressure welds. ""Set-in nozzles: minimum weld size = 0.7 x minimum of nozzle or shell wall thickness. ""Set-through nozzles: groove weld throat >= 0.7 x thinner part; fillet reinforcement additional. ""Attachment welds to non-pressure parts: 3/16 in (5 mm) minimum fillet leg; checked by VT only."),keywords=["UW-16","weld","attachment","nozzle","shell","CJP","groove","fillet","set-in","set-through"],category="welding",),
    StandardChunk(standard="ASME B31.8",clause="841.3",title="Pipeline appurtenances — B31.8",text=("ASME B31.8 pig/scraper traps: designed for internal pressure plus dynamic pig launch/receive force. ""Mainline isolation valves: maximum spacing 16 km Class 1; 11 km Class 2; 8 km Class 3/4. ""Emergency actuated valves: remote-operated for pipelines >= NPS 16 and Class 3/4. ""Kicker and drain connections: minimum schedule 80 for NPS <= 2; full-bore valves for pigging. ""Road/railroad crossings: casing pipe design per Part 832; carrier pipe isolated from casing with spacers."),keywords=["B31.8","pig-trap","valve","spacing","16km","11km","remote-actuated","crossing","casing","841.3"],category="piping",),
    StandardChunk(standard="EN 13480",clause="8",title="Support design — EN 13480",text=("EN 13480-3 Section 8: pipe support loads from deadweight, pressure thrust, and occasional loads. ""Span guidance: Table B.2 for carbon steel; DN50 water max span 3.5 m; DN200 max span 7 m. ""Variable spring hangers: maximum load variation 25%; constant-effort for critical lines. ""Seismic restraints per EN 1998-4: Category I critical piping requires dynamic analysis. ""Guide loads: 5% of pipe axial load for friction guides; snubbers for seismic isolation of critical lines."),keywords=["EN13480","support","span","8","seismic","EN1998","constant-effort","guide","snubber","deadweight"],category="piping",),
    StandardChunk(standard="ASME VIII Div 1",clause="UG-22",title="Loadings to be considered — UG-22",text=("ASME VIII UG-22: all loadings must be considered in pressure vessel design. ""Internal and external design pressure; static head of contained liquid; weight of vessel and contents. ""Superimposed static and dynamic reactions from piping, other vessels, or equipment. ""Cyclic loadings, seismic, wind, and snow loads per applicable building code. ""Temperature differentials within vessel (thermal stresses) and between vessel and attached piping."),keywords=["UG-22","loading","internal","external","pressure","static-head","seismic","wind","thermal","cyclic"],category="pressure_vessel",),
    StandardChunk(standard="ASME B31.1",clause="122.1",title="Steam traps and drains — B31.1",text=("B31.1 steam traps required on all steam lines where water accumulation can occur. ""Low-point drains, valve bodies downstream of reducing valves, and turbine inlets require traps. ""Drain lines minimum NPS 3/4 to prevent clogging with scale; discharge to safe atmospheric location. ""Condensate return piping: design P = 1.25 x return pressure + static head; flash steam accounted for. ""Steam line vents: required before steam introduction to purge air and prevent water hammer."),keywords=["B31.1","steam","trap","drain","vent","condensate","122","water-hammer","power-piping"],category="piping",),
    StandardChunk(standard="ASME IX",clause="QW-300",title="Welder performance qualification — ASME IX",text=("ASME IX QW-300: WPQ independent of WPS qualification. ""Scope based on: process, base metal P-number, filler F-number, position, pipe vs plate, diameter/thickness. ""Test methods: RT/UT of test coupon or mechanical tests (bend tests). ""6G (45-degree inclined fixed pipe): covers all positions (1G, 2G, 5G, 6G) for the process and diameter. ""Qualification expires if welder has not welded with that process for 6 months; new test required."),keywords=["ASME-IX","WPQ","QW-300","welder","performance","6G","position","P-number","F-number","expire"],category="welding",),
    StandardChunk(standard="ISO 9606-1",clause="9",title="Certificate validity — ISO 9606-1",text=("ISO 9606-1 certificate valid 2 years from test date; maintained by: ""(1) welder used process within every 6-month period; ""(2) employer confirms continuous satisfactory work in writing; ""(3) visual examination of recent production weld every 6 months satisfactory. ""Prolongation for 2 more years: responsible welding coordinator documents continued activity; no retest. ""Certificate lapses if conditions not met; full retest required to regain qualification."),keywords=["ISO9606","certificate","validity","2-year","renewal","employer","production-weld","prolongation","welder"],category="welding",),
    StandardChunk(standard="API RP 574",clause="4",title="Damage mechanisms in process piping — API RP 574",text=("API RP 574: common damage mechanisms in refinery and chemical plant piping. ""Carbon steel: general corrosion, CO2, wet H2S (SSC/HIC), CUI, erosion at high-velocity zones. ""Austenitic SS: chloride SCC, sensitisation, pitting, erosion-corrosion in condensate service. ""Duplex SS: intermetallic phase embrittlement (sigma, chi) if exposed to 300-1000 degrees C. ""HDPE and FRP: immune to corrosion; temperature limited; not for hydrocarbon above 60 degrees C in standard grades."),keywords=["API-RP574","damage","carbon-steel","austenitic","duplex","HDPE","FRP","CUI","chloride","erosion"],category="piping",),
    StandardChunk(standard="DNV-RP-F101",clause="3",title="Defect interaction criteria — DNV-RP-F101",text=("DNV-RP-F101 Section 3: criteria for combining interacting corrosion defects. ""Circumferential (transverse) interaction: defects within one wall thickness (< 1t) in circumference treated as combined. ""Axial interaction: defects within 2 x SQRT(D x t) in axial spacing combined into single effective defect. ""Combined defect dimensions: total axial length = L1 + gap + L2; depth = maximum of individual depths. ""Non-interacting defects: assessed individually; highest utilization ratio governs."),keywords=["DNV","F101","interaction","defect","circumferential","axial","2sqrt(Dt)","combined","spacing","Section3"],formula="Interaction if axial gap < 2 x SQRT(D x t)",category="fitness_for_service",),
    StandardChunk(standard="ASME V",clause="Article 12",title="Acoustic emission for storage tanks — ASME V Article 12",text=("ASME V Article 12: AE examination of metallic storage tanks (above-ground, flat-bottom). ""AE monitoring during water fill test: sensors on tank shell; source location triangulated. ""Corrosion at tank bottom generates AE as pitting grows; severe corrosion shows as high-activity clusters. ""AE classification per Annex II: Class A (no damage), B (possible), C (likely corrosion), D (severe). ""Used for screening before internal inspection; Class C/D triggers priority internal inspection with MFL scan."),keywords=["ASME-V","AE","acoustic-emission","Article-12","storage-tank","bottom","corrosion","Class-A","D","MFL"],category="inspection",),
    StandardChunk(standard="ASME VIII Div 1",clause="UG-28",title="External pressure design — UG-28",text=("ASME VIII UG-28: cylindrical shells under external pressure (vacuum service or jacketed vessels). ""Design uses geometric ratios L/Do and Do/t to determine allowable external pressure from Fig. G + material chart. ""Stiffening rings: reduce effective unsupported length L; ring spacing determines design point on curves. ""Minimum Do/t for plain shell (no rings): typically 10-50 for standard pressure classes. ""Hemispherical heads under external pressure: t = P x L / (2 x S x E - 0.2P); L = crown radius."),keywords=["UG-28","external-pressure","vacuum","cylindrical","stiffening-ring","Fig-G","L/Do","Do/t","buckling"],category="pressure_vessel",),
    StandardChunk(standard="BS 7910",clause="Annex P",title="Probabilistic fracture mechanics — BS 7910 Annex P",text=("BS 7910 Annex P: probabilistic fracture assessment for pipeline and pressure vessel components. ""Monte Carlo simulation: input parameter distributions (flaw size, toughness, stress) sampled randomly. ""Failure probability P_f calculated from fraction of simulations where (Kr, Lr) exceeds FAD boundary. ""Target P_f: typically < 1e-4 per year for primary pipelines; < 1e-6 for nuclear pressure boundaries. ""Sensitivity analysis: identify dominant uncertainty sources; focus inspection to reduce uncertainty of key parameters."),keywords=["BS7910","probabilistic","Annex-P","Monte-Carlo","failure-probability","P_f","pipeline","uncertainty","FAD"],category="fitness_for_service",),
    StandardChunk(standard="API 579",clause="Part 11",title="Fire damage assessment — API 579",text=("API 579 Part 11: assessment of pressure equipment exposed to fire. ""Step 1: visual inspection — identify deformed, discoloured, and cracked areas; map fire zone. ""Step 2: material property degradation — CS above 600 degrees C may lose temper; P91 above 900 degrees C loses hardness sharply. ""Step 3: structural assessment — check shell buckling if vessel was pressurised during fire. ""Step 4: NDE — WFMT or ACFM for SCC from quench; UT for internal cracks from thermal shock. ""Acceptance: demonstrate original properties retained or perform physical re-testing to confirm."),keywords=["API579","fire","damage","Part11","deformation","degradation","P91","buckling","NDE","thermal-shock"],category="fitness_for_service",),
    StandardChunk(standard="ISO 15156",clause="Part 3 Annex A",title="CRA qualification tables — ISO 15156/NACE MR0175",text=("ISO 15156 Part 3 Annex A: qualification tables for CRA in H2S service by H2S partial pressure and temperature. ""316L (S31603): qualified to T <= 60 degrees C and H2S <= 0.01 MPa without testing; higher requires qualification. ""Duplex 2205 (S31803): qualified to T <= 232 degrees C in Table A.2 conditions; ferrite 35-65% mandatory. ""Inconel 625 (N06625): qualified in Table A.3 for higher H2S and Cl- concentrations. ""Hastelloy C-276 (N10276): very broad qualification range including H2S + chlorides at elevated temperature."),keywords=["ISO15156","Part3","Annex-A","CRA","316L","duplex","2205","625","C-276","H2S","chloride","temperature"],category="corrosion",),
    StandardChunk(standard="ASME VIII Div 1",clause="Appendix 4",title="Mandatory design rules for openings — Appendix 4",text=("ASME VIII Appendix 4: rules for large openings and openings in heads with special geometry. ""Ligament between adjacent openings: minimum efficiency = (pitch - hole diameter) / pitch. ""Multiple openings: combined area replacement required if total opening area exceeds 80% of shell area in zone. ""Unreinforced openings: maximum diameter d_0 per UG-36(c)(3)(a); exempt from area replacement if small enough. ""Tube holes in tubesheets: ligament efficiency from App. 13; used in UHX tubesheet calculations."),keywords=["ASME","Appendix-4","openings","ligament","multiple","efficiency","large-openings","heads","tubesheet"],category="pressure_vessel",),


    StandardChunk(standard="API 571",clause="3.18",title="Corrosion fatigue — API 571",text=("API 571 corrosion fatigue: synergistic damage combining cyclic stress and corrosive environment. ""Reduces fatigue life vs. air: corrosive medium accelerates crack initiation and growth. ""Affected systems: compressor piping with pulsation (pressure cycles), heat exchanger tubes (thermal cycling), rotating equipment nozzles. ""Corrosion fatigue crack growth rate da/dN higher than air because anodic dissolution ahead of crack tip. ""Mitigation: reduce cyclic stress (better support, pulsation dampeners), corrosion inhibitors, cathodic protection, material upgrade to CRA."),keywords=["API571","corrosion-fatigue","cyclic","stress","crack-growth","pulsation","heat-exchanger","CRA","inhibitor"],category="fatigue",),
    StandardChunk(standard="ASME B31.3",clause="304.4",title="Curved pipe and bends — B31.3 internal pressure",text=("B31.3 curved pipe under internal pressure: t_min = P x D_o / (2 x (S x E + P x Y)). ""Bends subjected to bending moment: additional check for combined pressure and bending stresses. ""Long-radius bends (R > 3D): same pressure thickness as straight pipe. ""Short-radius bends: wall thinning on extrados requires verification of minimum thickness. ""Elbow SIF i applies in flexibility analysis; conservative i = 0.9/h^(2/3) for smooth bends (h = tR/r^2)."),keywords=["B31.3","curved-pipe","bend","304.4","pressure","thickness","elbow","SIF","long-radius","short-radius"],formula="t = P x D_o / (2 x (S x E + P x Y))",category="piping",),
    StandardChunk(standard="ISO 14175",clause="all",title="Shielding gases for welding — ISO 14175",text=("ISO 14175: classification of shielding gases and gas mixtures for fusion welding and allied processes. ""Gas groups: I (inert: Ar, He, ArHe mixtures); M (oxidising: ArO2, ArCO2, ArO2CO2); C (CO2 and CO mixtures). ""M21: ArCO2 (typical 75-80% Ar / 20-25% CO2) — most common for GMAW carbon steel; good penetration. ""M13: ArO2 (1-5% O2) — for austenitic SS GMAW; minimises burn-through; better bead appearance. ""R1: He/H2 for plasma or GTAW root pass; improves fusion in austenitic SS and Ni alloys."),keywords=["ISO14175","shielding-gas","welding","ArCO2","M21","M13","GMAW","GTAW","inert","oxidising","Ar","He"],category="welding",),
    StandardChunk(standard="ASME V",clause="Article 5",title="Ultrasonic for thickness and corrosion — ASME V Article 5",text=("ASME V Article 5: UT for thickness measurement and corrosion monitoring. ""Contact method: straight beam; A-scan display; echo from back-wall measured as time-of-flight. ""t = (V x T) / 2, where V = ultrasonic velocity (~5940 m/s for steel), T = time-of-flight in seconds. ""Accuracy: calibrated instruments achieve +/-0.1 mm; verified against known-thickness block before use. ""EMAT (electromagnetic acoustic transducer): non-contact; no couplant; suitable for hot surfaces up to 500 degrees C. ""Corrosion mapping: UT C-scan; colour-coded thickness map of inspected area."),keywords=["ASME-V","UT","thickness","Article-5","time-of-flight","velocity","EMAT","corrosion-mapping","C-scan"],formula="t = (V x T) / 2",category="inspection",),
    StandardChunk(standard="ASME VIII Div 1",clause="Appendix 9",title="Jacketed vessels — Appendix 9",text=("ASME VIII Appendix 9: rules for jacketed pressure vessels (heating or cooling jackets). ""Jacket design pressure: maximum pressure differential between jacket and inner vessel side. ""Half-pipe jacket: half-pipe welded to outer shell; p/2 = D x t / (2 x S x E) for half-pipe. ""Conventional full jacket: clearance between inner and outer shell; closure rings and stay welds. ""Penetration nozzles: through jacket and inner shell; expansion joint or bellows at jacket-to-nozzle interface if thermal differential exists."),keywords=["ASME","Appendix-9","jacketed","vessel","jacket","half-pipe","heating","cooling","stay-weld","differential"],category="pressure_vessel",),
    StandardChunk(standard="ASME B31.3",clause="323",title="Limitations on materials — B31.3",text=("B31.3 material limitations: cast iron not permitted above 450 degrees C or below -29 degrees C or above 1.4 MPa in hazardous service. ""Ductile iron limited to non-flammable, non-toxic, non-hazardous service at moderate pressure. ""High-silicon cast iron (>= 14.5% Si): brittle; for acid service only at < 150 degrees C and low shock. ""Unalloyed titanium: not for dry chlorine gas service above 60 degrees C (risk of spontaneous ignition). ""Lead: not permitted for temperatures above 120 degrees C or for flammable fluids under any pressure."),keywords=["B31.3","material-limitations","323","cast-iron","ductile-iron","titanium","lead","chlorine","temperature"],category="piping",),
    StandardChunk(standard="API 571",clause="3.19",title="Ammonia SCC — API 571",text=("API 571 ammonia SCC: alpha brass (Cu-Zn > 15% Zn) susceptible to SCC in moist ammonia (as low as 1 ppm NH3). ""Carbon steel: SCC in anhydrous ammonia with water > 200 ppm or in aqueous ammonia solutions. ""Mitigation for carbon steel: keep water < 200 ppm in anhydrous ammonia systems; PWHT to reduce residual stress. ""Inhibited brass: arsenic-inhibited (0.02-0.04% As) resists dezincification but not ammonia SCC; use Cu-Ni instead. ""Detection: dye penetrant (PT) or wet fluorescent MT (WFMT) for surface cracks."),keywords=["API571","ammonia-SCC","brass","Cu-Zn","carbon-steel","anhydrous","PWHT","inhibited","dezincification","ppm"],category="corrosion",),
    StandardChunk(standard="ASME VIII Div 1",clause="UCS-58",title="Hydrostatic test and impact test exemption interaction",text=("ASME VIII UCS-58: exemptions and interaction between PWHT, impact test, and hydrostatic test. ""If vessel has full RT (E=1.0) and PWHT: MDMT may be reduced by 17 degrees F (9.4 degrees C) per UCS-68. ""If vessel has PWHT but no RT: MDMT per curves A-D from UCS-66 without reduction. ""If vessel has neither PWHT nor RT: MDMT from curve A; no reduction permitted. ""Hydrostatic test is not PWHT equivalent; does not substitute for PWHT requirements under UCS-56."),keywords=["UCS-58","hydrostatic","PWHT","impact","RT","MDMT","reduction","17F","exemption","interaction"],category="pressure_vessel",),

]


# ---------------------------------------------------------------------------
# Part 3: TF-IDF Search Engine
# ---------------------------------------------------------------------------

class StandardsSearchEngine:
    """TF-IDF based search engine over the STANDARDS_KB."""

    def __init__(self, chunks: list[StandardChunk]):
        self.chunks = chunks
        self._index: dict[str, dict[int, float]] = {}  # term -> {doc_idx: tf-idf}
        self._doc_vectors: list[dict[str, float]] = []
        self._build_index()

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    def _tokenize(self, text: str) -> list[str]:
        """Lowercase, strip punctuation, split on whitespace."""
        text = text.lower()
        text = re.sub(r"[^a-z0-9\s]", " ", text)
        return [t for t in text.split() if len(t) > 1]

    def _doc_text(self, chunk: StandardChunk) -> str:
        """Concatenate all searchable fields of a chunk."""
        parts = [
            chunk.standard,
            chunk.clause,
            chunk.title,
            chunk.text,
            " ".join(chunk.keywords),
            chunk.formula or "",
            chunk.category,
        ]
        return " ".join(parts)

    # ------------------------------------------------------------------
    # index building
    # ------------------------------------------------------------------

    def _build_index(self):
        N = len(self.chunks)
        # document frequencies per term
        df: dict[str, int] = {}
        raw_tf: list[dict[str, int]] = []

        for chunk in self.chunks:
            tokens = self._tokenize(self._doc_text(chunk))
            tf_raw: dict[str, int] = {}
            for t in tokens:
                tf_raw[t] = tf_raw.get(t, 0) + 1
            raw_tf.append(tf_raw)
            for t in tf_raw:
                df[t] = df.get(t, 0) + 1

        # compute TF-IDF for each document
        self._doc_vectors = []
        for i, chunk in enumerate(self.chunks):
            total = sum(raw_tf[i].values()) or 1
            vec: dict[str, float] = {}
            for term, cnt in raw_tf[i].items():
                tf = cnt / total
                idf = math.log((N + 1) / (df[term] + 1)) + 1
                vec[term] = tf * idf
            self._doc_vectors.append(vec)

        # inverted index: term -> {doc_idx: score}
        self._index = {}
        for idx, vec in enumerate(self._doc_vectors):
            for term, score in vec.items():
                if term not in self._index:
                    self._index[term] = {}
                self._index[term][idx] = score

    # ------------------------------------------------------------------
    # public API
    # ------------------------------------------------------------------

    def search(self, query: str, top_k: int = 5, category: str = "") -> list[dict]:
        """
        Return top_k results as dicts with keys:
          rank, score, standard, clause, title, snippet, formula, category
        """
        tokens = self._tokenize(query)
        if not tokens:
            return []

        N = len(self.chunks)
        df_query: dict[str, int] = {}
        for t in tokens:
            df_query[t] = df_query.get(t, 0) + 1

        # build query TF-IDF vector
        total_q = len(tokens)
        q_vec: dict[str, float] = {}
        for term, cnt in df_query.items():
            tf = cnt / total_q
            idf_val = math.log((N + 1) / (self._index.get(term, {}).__len__() + 1)) + 1
            q_vec[term] = tf * idf_val

        # cosine similarity
        scores: dict[int, float] = {}
        for term, q_score in q_vec.items():
            if term in self._index:
                for doc_idx, d_score in self._index[term].items():
                    scores[doc_idx] = scores.get(doc_idx, 0.0) + q_score * d_score

        # normalise by document vector magnitude
        for doc_idx in scores:
            mag = math.sqrt(sum(v * v for v in self._doc_vectors[doc_idx].values()))
            if mag > 0:
                scores[doc_idx] /= mag

        # filter by category if requested
        if category:
            scores = {
                idx: s
                for idx, s in scores.items()
                if self.chunks[idx].category == category
            }

        # sort and return top_k
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]

        results = []
        for rank, (idx, score) in enumerate(ranked, start=1):
            chunk = self.chunks[idx]
            snippet = chunk.text[:200].rstrip() + ("…" if len(chunk.text) > 200 else "")
            results.append(
                {
                    "rank": rank,
                    "score": round(score, 4),
                    "standard": chunk.standard,
                    "clause": chunk.clause,
                    "title": chunk.title,
                    "snippet": snippet,
                    "formula": chunk.formula,
                    "category": chunk.category,
                }
            )
        return results

    def get_clause(self, standard: str, clause: str) -> Optional[StandardChunk]:
        """Exact lookup by standard name and clause ID (case-insensitive)."""
        std_lower = standard.strip().lower()
        clause_lower = clause.strip().lower()
        for chunk in self.chunks:
            if chunk.standard.lower() == std_lower and chunk.clause.lower() == clause_lower:
                return chunk
        return None


# ---------------------------------------------------------------------------
# Part 4: StandardsQA
# ---------------------------------------------------------------------------

class StandardsQA:
    """
    Simple Q&A engine that uses StandardsSearchEngine to answer engineering questions.
    """

    def __init__(self, kb: Optional[list[StandardChunk]] = None):
        self.engine = StandardsSearchEngine(kb or STANDARDS_KB)

    # ------------------------------------------------------------------
    # internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _detect_intent(question: str) -> str:
        """Classify question intent into broad categories."""
        q = question.lower()
        if any(w in q for w in ["formula", "equation", "calculate", "how to calculate", "expression"]):
            return "formula"
        if any(w in q for w in ["limit", "maximum", "minimum", "allowed", "allowable", "exceed"]):
            return "limit"
        if any(w in q for w in ["test", "testing", "pressure test", "hydrostatic", "pneumatic"]):
            return "test"
        if any(w in q for w in ["inspect", "inspection", "interval", "frequency"]):
            return "inspection"
        if any(w in q for w in ["weld", "welding", "procedure", "qualification"]):
            return "welding"
        if any(w in q for w in ["comply", "compliant", "compliance", "requirement"]):
            return "compliance"
        return "general"

    @staticmethod
    def _confidence(score: float) -> str:
        if score > 0.15:
            return "high"
        if score > 0.07:
            return "medium"
        return "low"

    # ------------------------------------------------------------------
    # public API
    # ------------------------------------------------------------------

    def answer(self, question: str) -> dict:
        """
        Returns:
          question, answer, references, formula, confidence
        """
        intent = self._detect_intent(question)
        results = self.engine.search(question, top_k=5)

        if not results:
            return {
                "question": question,
                "answer": "No relevant standards found for this query.",
                "references": [],
                "formula": None,
                "confidence": "low",
            }

        top = results[0]
        top_chunk = self.engine.chunks[
            next(
                i
                for i, c in enumerate(self.engine.chunks)
                if c.clause == top["clause"] and c.standard == top["standard"]
            )
        ]

        # Build answer text
        if intent == "formula" and top_chunk.formula:
            answer_text = (
                f"Per {top_chunk.standard} §{top_chunk.clause} ({top_chunk.title}):\n"
                f"{top_chunk.text}\n\nFormula: {top_chunk.formula}"
            )
        else:
            answer_text = (
                f"Per {top_chunk.standard} §{top_chunk.clause} ({top_chunk.title}):\n"
                f"{top_chunk.text}"
            )

        # prefer result that has a formula if intent is 'formula'
        best_formula = top_chunk.formula
        if intent == "formula" and best_formula is None:
            for r in results[1:]:
                chunk = next(
                    (c for c in self.engine.chunks if c.clause == r["clause"] and c.standard == r["standard"]),
                    None,
                )
                if chunk and chunk.formula:
                    best_formula = chunk.formula
                    break

        references = [
            {"standard": r["standard"], "clause": r["clause"], "title": r["title"]}
            for r in results
        ]

        return {
            "question": question,
            "answer": answer_text,
            "references": references,
            "formula": best_formula,
            "confidence": self._confidence(top["score"]),
        }

    def check_compliance(
        self,
        parameter: str,
        value: float,
        unit: str = "",
        service: str = "",
    ) -> dict:
        """
        Rule-based compliance checker for common engineering parameters.
        Returns: parameter, value, unit, service, compliant (bool), limit, reference, note
        """
        param = parameter.lower().replace("-", "_")
        svc = service.lower()

        # ---- hardness checks (sour / H2S service) ----
        if "hardness" in param:
            if "hv" in param or unit.lower() in ("hv", "hv10"):
                limit = 250.0
                limit_str = "250 HV"
                ref = "NACE MR0175/ISO 15156 §7.1"
                note = "Maximum hardness for C/LA steel in sour H2S service."
            elif "hrc" in param or unit.lower() == "hrc":
                limit = 22.0
                limit_str = "22 HRC"
                ref = "NACE MR0175/ISO 15156 §7.1"
                note = "Maximum hardness for C/LA steel in sour H2S service."
            elif "hb" in param or unit.lower() == "hb":
                limit = 237.0
                limit_str = "237 HB"
                ref = "NACE MR0175/ISO 15156 §7.1"
                note = "Maximum hardness for C/LA steel in sour H2S service."
            else:
                limit = 250.0
                limit_str = "250 HV (assumed)"
                ref = "NACE MR0175/ISO 15156 §7.1"
                note = "Assuming HV units; specify unit for precise check."
            compliant = value <= limit
            return {
                "parameter": parameter,
                "value": value,
                "unit": unit or "HV",
                "service": service or "sour_h2s",
                "compliant": compliant,
                "limit": limit_str,
                "reference": ref,
                "note": note,
            }

        # ---- wall thickness / minimum thickness ----
        if "thickness" in param or "wall" in param:
            # generic check: value must be >= 1.6 mm (ASME UG-16(b))
            limit = 1.6
            compliant = value >= limit
            return {
                "parameter": parameter,
                "value": value,
                "unit": unit or "mm",
                "service": service,
                "compliant": compliant,
                "limit": "1.6 mm minimum",
                "reference": "ASME VIII Div 1 §UG-16(b)",
                "note": "Minimum shell/head thickness exclusive of corrosion allowance.",
            }

        # ---- test pressure ----
        if "test_pressure" in param or "test pressure" in param:
            note = "Hydrostatic test pressure must be ≥ 1.3× MAWP (ASME) or ≥ 1.5× design (B31.3)."
            return {
                "parameter": parameter,
                "value": value,
                "unit": unit or "psi",
                "service": service,
                "compliant": None,
                "limit": "1.3× MAWP (vessels) / 1.5× P_design (piping)",
                "reference": "ASME VIII Div 1 §UG-99(b); ASME B31.3 §345",
                "note": note,
            }

        # ---- joint efficiency / weld efficiency ----
        if "joint" in param or "efficiency" in param:
            if value > 1.0:
                compliant = False
                limit_str = "≤ 1.0"
                note = "Joint efficiency E cannot exceed 1.0."
            elif value >= 1.0:
                compliant = True
                limit_str = "1.0 (full RT required)"
                note = "E=1.0 requires 100% radiography per ASME UW-11."
            elif value >= 0.85:
                compliant = True
                limit_str = "0.85 (spot RT)"
                note = "E=0.85 requires spot radiography per ASME UW-11."
            else:
                compliant = True
                limit_str = "0.70 (no RT)"
                note = "E=0.70 applies when no radiographic examination is performed."
            return {
                "parameter": parameter,
                "value": value,
                "unit": unit or "-",
                "service": service,
                "compliant": compliant,
                "limit": limit_str,
                "reference": "ASME VIII Div 1 §UW-11",
                "note": note,
            }

        # ---- Miner's damage sum ----
        if "miner" in param or "damage" in param or "fatigue_damage" in param:
            limit = 1.0
            compliant = value <= limit
            return {
                "parameter": parameter,
                "value": value,
                "unit": unit or "-",
                "service": service or "fatigue",
                "compliant": compliant,
                "limit": "D ≤ 1.0",
                "reference": "BS 7608 §8",
                "note": "Cumulative fatigue damage per Miner's rule must not exceed 1.0.",
            }

        # ---- fallback: search-based ----
        query = f"{parameter} {service} limit requirement"
        results = self.engine.search(query, top_k=3)
        ref_list = [f"{r['standard']} §{r['clause']}" for r in results]
        return {
            "parameter": parameter,
            "value": value,
            "unit": unit,
            "service": service,
            "compliant": None,
            "limit": "See referenced clauses",
            "reference": "; ".join(ref_list) if ref_list else "N/A",
            "note": (
                f"No built-in rule for '{parameter}'. "
                "Consult the referenced clauses for applicable limits."
            ),
        }


# ---------------------------------------------------------------------------
# Part 5: Module-level convenience functions
# ---------------------------------------------------------------------------

_qa_engine: Optional[StandardsQA] = None


def get_qa_engine() -> StandardsQA:
    global _qa_engine
    if _qa_engine is None:
        _qa_engine = StandardsQA()
    return _qa_engine


def ask(question: str) -> dict:
    """Ask a free-form engineering standards question."""
    return get_qa_engine().answer(question)


def search_standards(query: str, top_k: int = 5) -> list[dict]:
    """Search the standards knowledge base and return ranked results."""
    return get_qa_engine().engine.search(query, top_k=top_k)
