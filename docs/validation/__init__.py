"""
MatSEng validation suite.

Reproduces published benchmark problems from:
  - BS 7910:2019 Annex A (fitness-for-service examples)
  - ASME VIII Div 1 UG-27, UG-32, UG-99
  - ASME B31.3 Appendix A
  - API 579-1/ASME FFS-1 (examples)
  - NIMS creep-rupture data sheets
  - ASTM E140 hardness conversion
  - ASTM E399 fracture toughness

Each benchmark lists:
  - source (standard clause, edition, example number)
  - inputs
  - published answer
  - MatSEng answer (computed)
  - relative error
"""
