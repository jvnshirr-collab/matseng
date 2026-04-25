"""
MatSEng CLI — 20 commands for materials engineering calculations.
"""
import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(__file__))

# Fix Unicode on Windows terminals
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass


def cmd_seed(args):
    """Initialize DB and seed all materials."""
    from db.seed import init_db, seed_base_materials
    from db.seed_extended import seed_extended
    init_db()
    seed_base_materials()
    seed_extended()
    print("Database seeded with 30 materials.")


def cmd_lookup(args):
    """Lookup material by name or UNS."""
    from core.database import get_session
    from core.repository import MaterialRepository, PropertyRepository
    with get_session() as s:
        repo = MaterialRepository(s)
        if args.uns:
            mat = repo.get_by_uns(args.uns)
        else:
            mat = repo.get_or_none(args.name)
            if not mat:
                print(f"Material '{args.name}' not found.")
                return
        props = PropertyRepository(s)
        mech = props.get_mechanical(mat.id)
        comp = props.get_composition(mat.id)

        print(f"\n{'='*60}")
        print(f"  {mat.name}")
        print(f"  UNS: {mat.uns_number or 'N/A'}  |  Common: {mat.common_name or 'N/A'}")
        print(f"{'='*60}")
        if mech:
            print(f"  Yield:     {mech.yield_strength_mpa} MPa")
            print(f"  Tensile:   {mech.tensile_strength_mpa} MPa")
            print(f"  Elongation:{mech.elongation_pct}%")
            print(f"  Hardness:  {mech.hardness_hv} HV")
            print(f"  Modulus:   {mech.elastic_modulus_gpa} GPa")
            print(f"  Density:   {mech.density_kg_m3} kg/m3")
        if comp:
            print(f"\n  Composition:")
            for c in comp:
                print(f"    {c.element:>3s}: {c.nominal_pct or 0:.2f}%"
                      f" ({c.min_pct or 0:.2f}-{c.max_pct or 0:.2f})")


def cmd_select(args):
    """Select materials by criteria."""
    from core.selector import MaterialSelector, SelectionCriteria
    sel = MaterialSelector()
    criteria = SelectionCriteria(
        min_yield_mpa=args.min_yield,
        max_density_kg_m3=args.max_density,
        performance_index=args.index,
        limit=10,
    )
    results = sel.select(criteria)
    print(f"\n{'Rank':<5} {'Material':<30} {'Yield(MPa)':<12} {'Perf Index':<12}")
    print("-" * 60)
    for r in results:
        print(f"{r.rank:<5} {r.name[:29]:<30} {r.yield_mpa or 0:<12.0f} {r.performance_value:<12.4f}")


def cmd_check(args):
    """Check compliance against standard."""
    from standards.index import check_compliance
    import standards.phase2  # noqa
    result = check_compliance(args.standard, yield_mpa=args.yield_val,
                              tensile_mpa=args.tensile)
    if result["passed"]:
        print(f"PASS - Compliant with {args.standard}")
    else:
        print(f"FAIL - Non-compliant with {args.standard}")
        for f in result["failures"]:
            print(f"  - {f}")


def cmd_mtc(args):
    """Check MTC from JSON file."""
    from core.mtc import MTCParser, MTCComplianceRunner
    from standards.index import STANDARDS_LIBRARY
    import standards.phase2  # noqa
    parser = MTCParser()
    record = parser.parse_file(args.path)
    runner = MTCComplianceRunner(STANDARDS_LIBRARY)
    result = runner.check(record)
    status = "PASS" if result.passed else "FAIL"
    print(f"{status} - Heat {result.heat_number} vs {result.standard_key}")
    for f in result.failures:
        print(f"  FAIL: {f}")


def cmd_corrosion(args):
    """Show corrosion resistance ratings."""
    from core.corrosion import CorrosionDatabase
    db = CorrosionDatabase()
    ratings = db.get_all_ratings(args.uns)
    print(f"\nCorrosion ratings for {args.uns}:")
    print(f"{'Environment':<20} {'Rating':<6} {'Description'}")
    print("-" * 70)
    for env, r in ratings.items():
        print(f"{env:<20} {r.rating:<6} {r.description}")


def cmd_convert(args):
    """Convert units."""
    from core.units import convert
    result = convert(args.value, args.from_unit, args.to_unit)
    print(f"{args.value} {args.from_unit} = {result:.6g} {args.to_unit}")


def cmd_standards(args):
    """List all standards."""
    from standards.index import StandardsIndex
    import standards.phase2  # noqa
    idx = StandardsIndex()
    print("\nLoaded Standards:")
    for key in idx.list_all():
        print(f"  {key}")


def cmd_phase(args):
    """Query phase diagram."""
    from core.phase_diagrams import query_phase_diagram
    r = query_phase_diagram(args.system, args.comp, args.temp)
    print(f"\n{r.system} Phase Diagram at {r.composition}% / {r.temperature_c} C")
    print(f"  Region: {r.region_name}")
    print(f"  Phases: {', '.join(r.phases)}")
    if r.notes:
        print(f"  Notes:  {r.notes}")


def cmd_creep(args):
    """Creep rupture life."""
    from core.creep import LM_CURVES
    if args.curve not in LM_CURVES:
        print(f"Unknown curve '{args.curve}'. Available: {list(LM_CURVES)}")
        return
    r = LM_CURVES[args.curve].rupture_life(args.stress, args.temp)
    print(f"\nCreep Rupture Life: {r.alloy}")
    print(f"  Stress: {r.stress_mpa} MPa  |  Temp: {r.temp_c} C")
    print(f"  Rupture: {r.rupture_hours:,.0f} hours ({r.rupture_hours/8760:.1f} years)")
    print(f"  LMP: {r.lmp}  |  Regime: {r.creep_regime}")


def cmd_nelson(args):
    """Nelson curve check."""
    from core.process_equipment import check_nelson_curve
    r = check_nelson_curve(args.material, args.temp, args.pressure)
    status = "SAFE" if r.acceptable else "UNSAFE"
    print(f"\nNelson Curve: {r.material} at {r.temperature_c} C")
    print(f"  Operating: {r.operating_pressure_bar} bar")
    print(f"  Max allowed: {r.max_allowed_pressure_bar} bar")
    print(f"  Status: {status} (margin: {r.margin_pct:.1f}%)")


def cmd_sour(args):
    """Sour service check."""
    from core.sour_service import check_sour_service_cra, check_sour_service_carbon_steel, SourEnvironment
    env = SourEnvironment(
        h2s_partial_pressure_kpa=args.total_pressure * args.h2s_pct / 100 * 100,
        total_pressure_bar=args.total_pressure,
        temperature_c=args.temp,
    )
    if args.uns:
        r = check_sour_service_cra(args.uns, args.hardness, env)
    else:
        r = check_sour_service_carbon_steel("K02501", args.hardness, env)
    status = "ACCEPTABLE" if r.acceptable else "NOT ACCEPTABLE"
    print(f"\nSour Service: {r.material_uns} — {status}")
    for f in r.failures:
        print(f"  FAIL: {f}")
    for w in r.warnings:
        print(f"  WARN: {w}")


def cmd_fad(args):
    """FAD assessment."""
    from core.fitness_for_service import fad_assessment
    r = fad_assessment(args.crack_mm, args.stress, args.kic, args.yield_mpa, args.tensile_mpa)
    status = "PASS" if r.passed else "FAIL"
    print(f"\nFAD Assessment ({r.assessment_level}): {status}")
    print(f"  Lr={r.Lr:.4f}  Kr={r.Kr:.4f}  Kr_limit={r.Kr_limit:.4f}")
    print(f"  Margin: {r.margin:.4f}")


def cmd_shell(args):
    """ASME VIII shell calculation."""
    from core.asme_viii import cylindrical_shell
    r = cylindrical_shell(args.pressure, args.radius, args.stress)
    print(f"\nASME VIII Cylindrical Shell:")
    print(f"  Required thickness: {r.required_thickness_mm:.3f} mm")
    print(f"  MAWP: {r.mawp_mpa:.4f} MPa")


def cmd_pipe(args):
    """B31.3 pipe wall."""
    from core.piping import pipe_wall_thickness
    r = pipe_wall_thickness(args.pressure, args.od, args.stress,
                            corrosion_allowance_mm=args.ca)
    print(f"\nB31.3 Pipe Wall:")
    print(f"  Required: {r.required_thickness_mm:.3f} mm")
    print(f"  Schedule: {r.schedule or 'N/A'}")
    print(f"  MAWP: {r.mawp_mpa:.4f} MPa")


def cmd_heater_tube(args):
    """API 530 heater tube."""
    from core.process_equipment import api530_tube_design
    r = api530_tube_design(args.material, args.od, args.temp, args.pressure)
    print(f"\nAPI 530 Heater Tube: {r.material}")
    print(f"  Required: {r.required_thickness_mm:.3f} mm")
    print(f"  Allowable stress: {r.allowable_stress_mpa:.1f} MPa")
    print(f"  100kh rupture: {r.rupture_stress_mpa:.1f} MPa")


def cmd_cui(args):
    """CUI risk assessment."""
    from core.process_equipment import cui_risk_assessment
    r = cui_risk_assessment(args.temp, args.material, args.insulation)
    print(f"\nCUI Risk: {r.risk_level}")
    for f in r.factors:
        print(f"  - {f}")
    print(f"Recommendations:")
    for rec in r.recommendations:
        print(f"  - {rec}")


def cmd_remaining_life(args):
    """Remaining life calculation."""
    from core.inspection import remaining_life
    r = remaining_life(args.t_actual, args.t_min, args.rate)
    print(f"\nRemaining Life: {r.remaining_life_yr:.1f} years")
    print(f"  Next inspection: {r.next_inspection_yr:.1f} years")


def cmd_mds(args):
    """Material Data Sheet."""
    from core.material_selection_advanced import generate_mds
    r = generate_mds(args.uns)
    print(f"\n{'='*60}")
    print(f"  MATERIAL DATA SHEET: {r.name}")
    print(f"  UNS: {r.uns}  |  Family: {r.family}")
    print(f"{'='*60}")
    print(f"\n  Mechanical Properties:")
    for k, v in r.mechanical.items():
        print(f"    {k}: {v}")
    print(f"\n  Thermal Properties:")
    for k, v in r.thermal.items():
        print(f"    {k}: {v}")
    print(f"\n  Fabrication:")
    for k, v in r.fabrication.items():
        print(f"    {k}: {v}")
    print(f"\n  Applications: {r.applications}")


def cmd_fmea(args):
    """Generate FMEA."""
    from core.failure_analysis import generate_fmea
    r = generate_fmea(args.tag, sour=args.sour)
    print(f"\nFMEA for {r.equipment_tag}")
    print(f"Max RPN: {r.max_rpn}  |  Critical items: {len(r.critical_items)}")
    print(f"\n{'Component':<15} {'Failure Mode':<20} {'RPN':<6} {'Recommendation'}")
    print("-" * 80)
    for i in r.items:
        print(f"{i.component:<15} {i.failure_mode:<20} {i.rpn:<6} {i.recommendation[:40]}")


def main():
    parser = argparse.ArgumentParser(prog="matseng", description="MatSEng CLI")
    sub = parser.add_subparsers(dest="command")

    # seed
    sub.add_parser("seed", help="Initialize and seed database")

    # lookup
    p = sub.add_parser("lookup", help="Lookup material")
    p.add_argument("name", nargs="?", default="")
    p.add_argument("--uns", default=None)

    # select
    p = sub.add_parser("select", help="Select materials")
    p.add_argument("--min-yield", type=float, default=None)
    p.add_argument("--max-density", type=float, default=None)
    p.add_argument("--index", default="specific_strength")

    # check
    p = sub.add_parser("check", help="Compliance check")
    p.add_argument("standard")
    p.add_argument("--yield", dest="yield_val", type=float, default=None)
    p.add_argument("--tensile", type=float, default=None)

    # mtc
    p = sub.add_parser("mtc", help="MTC compliance")
    p.add_argument("path")

    # corrosion
    p = sub.add_parser("corrosion", help="Corrosion ratings")
    p.add_argument("uns")

    # convert
    p = sub.add_parser("convert", help="Unit conversion")
    p.add_argument("value", type=float)
    p.add_argument("from_unit")
    p.add_argument("to_unit")

    # standards
    sub.add_parser("standards", help="List standards")

    # phase
    p = sub.add_parser("phase", help="Phase diagram query")
    p.add_argument("system")
    p.add_argument("--comp", type=float, required=True)
    p.add_argument("--temp", type=float, required=True)

    # creep
    p = sub.add_parser("creep", help="Creep rupture life")
    p.add_argument("curve")
    p.add_argument("--stress", type=float, required=True)
    p.add_argument("--temp", type=float, required=True)

    # nelson
    p = sub.add_parser("nelson", help="Nelson curve check")
    p.add_argument("material")
    p.add_argument("--temp", type=float, required=True)
    p.add_argument("--pressure", type=float, required=True)

    # sour
    p = sub.add_parser("sour", help="Sour service check")
    p.add_argument("--total-pressure", type=float, default=100)
    p.add_argument("--h2s-pct", type=float, default=1.0)
    p.add_argument("--temp", type=float, default=60)
    p.add_argument("--uns", default=None)
    p.add_argument("--hardness", type=float, default=200)

    # fad
    p = sub.add_parser("fad", help="FAD assessment")
    p.add_argument("--crack-mm", type=float, required=True)
    p.add_argument("--stress", type=float, required=True)
    p.add_argument("--kic", type=float, required=True)
    p.add_argument("--yield-mpa", type=float, required=True)
    p.add_argument("--tensile-mpa", type=float, required=True)

    # shell
    p = sub.add_parser("shell", help="ASME VIII shell")
    p.add_argument("--pressure", type=float, required=True)
    p.add_argument("--radius", type=float, required=True)
    p.add_argument("--stress", type=float, required=True)

    # pipe
    p = sub.add_parser("pipe", help="B31.3 pipe wall")
    p.add_argument("--pressure", type=float, required=True)
    p.add_argument("--od", type=float, required=True)
    p.add_argument("--stress", type=float, required=True)
    p.add_argument("--ca", type=float, default=0.0)

    # heater-tube
    p = sub.add_parser("heater-tube", help="API 530 heater tube")
    p.add_argument("material")
    p.add_argument("--od", type=float, required=True)
    p.add_argument("--temp", type=float, required=True)
    p.add_argument("--pressure", type=float, required=True)

    # cui
    p = sub.add_parser("cui", help="CUI risk assessment")
    p.add_argument("--temp", type=float, required=True)
    p.add_argument("--material", default="carbon_steel")
    p.add_argument("--insulation", default="mineral_wool")

    # remaining-life
    p = sub.add_parser("remaining-life", help="Remaining life")
    p.add_argument("--t-actual", type=float, required=True)
    p.add_argument("--t-min", type=float, required=True)
    p.add_argument("--rate", type=float, required=True)

    # mds
    p = sub.add_parser("mds", help="Material Data Sheet")
    p.add_argument("uns")

    # fmea
    p = sub.add_parser("fmea", help="Generate FMEA")
    p.add_argument("tag")
    p.add_argument("--sour", action="store_true")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        return

    commands = {
        "seed": cmd_seed, "lookup": cmd_lookup, "select": cmd_select,
        "check": cmd_check, "mtc": cmd_mtc, "corrosion": cmd_corrosion,
        "convert": cmd_convert, "standards": cmd_standards,
        "phase": cmd_phase, "creep": cmd_creep, "nelson": cmd_nelson,
        "sour": cmd_sour, "fad": cmd_fad, "shell": cmd_shell,
        "pipe": cmd_pipe, "heater-tube": cmd_heater_tube,
        "cui": cmd_cui, "remaining-life": cmd_remaining_life,
        "mds": cmd_mds, "fmea": cmd_fmea,
    }

    fn = commands.get(args.command)
    if fn:
        fn(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
