# Non-ferrous alloy data for the materials engineering database.
# UNS already in DB (excluded): N06625, N07718, N10276, N06022, N08825, N08810,
#   A96061, A97075, A92024, R50250, R56400, C71500, K93120, K93050

NONFERROUS_DATA = [

    # -------------------------------------------------------------------------
    # NICKEL ALLOYS
    # -------------------------------------------------------------------------
    {
        "name": "Alloy 200",
        "uns": "N02200",
        "common_name": "Alloy200",
        "family": "Nickel Alloy",
        "description": (
            "Commercially pure wrought nickel (99.5% min Ni). "
            "Excellent resistance to caustic alkalis, food acids, and reducing conditions. "
            "Used in food equipment, chemical vessels, and alkaline battery components."
        ),
        "yield_mpa": 148.0,
        "tensile_mpa": 462.0,
        "elong_pct": 47.0,
        "hardness_hv": 145.0,
        "elastic_gpa": 204.0,
        "poisson": 0.31,
        "density": 8902.0,
        "charpy_j": 250.0,
        "comp": {
            "Ni": (99.0, 0.0, 99.5),
            "C":  (0.0, 0.15, 0.06),
            "Mn": (0.0, 0.35, 0.18),
            "Si": (0.0, 0.35, 0.10),
            "Cu": (0.0, 0.25, 0.10),
            "Fe": (0.0, 0.40, 0.20),
        },
        "elevated": [
            (100, 117.0, 448.0, 198.0),
            (200, 103.0, 427.0, 190.0),
            (300,  90.0, 400.0, 180.0),
            (400,  79.0, 365.0, 168.0),
            (500,  69.0, 317.0, 154.0),
            (600,  55.0, 248.0, 136.0),
        ],
        "thermal": [
            (20,  70.0, 13.3e-6, 456.0),
            (100, 62.0, 13.6e-6, 481.0),
            (200, 55.0, 14.0e-6, 511.0),
            (400, 44.0, 14.8e-6, 560.0),
            (600, 34.0, 15.6e-6, 600.0),
        ],
        "standards": [
            ("ASTM_B162", "N02200"),
        ],
        "asme_p_number": "41",
    },
    {
        "name": "Monel 400",
        "uns": "N04400",
        "common_name": "Monel400",
        "family": "Nickel Alloy",
        "description": (
            "Ni-Cu alloy with excellent resistance to seawater, hydrofluoric acid, and marine environments. "
            "Used in marine propellers, pump shafts, and chemical processing equipment."
        ),
        "yield_mpa": 276.0,
        "tensile_mpa": 550.0,
        "elong_pct": 35.0,
        "hardness_hv": 172.0,
        "elastic_gpa": 179.0,
        "poisson": 0.32,
        "density": 8800.0,
        "charpy_j": 200.0,
        "comp": {
            "Ni": (63.0, 70.0, 67.0),
            "Cu": (28.0, 34.0, 31.0),
            "Fe": (0.0,  2.5,  1.5),
            "Mn": (0.0,  2.0,  1.0),
            "Si": (0.0,  0.5,  0.2),
            "C":  (0.0,  0.3,  0.15),
        },
        "elevated": [
            (100, 234.0, 510.0, 175.0),
            (200, 207.0, 483.0, 169.0),
            (300, 186.0, 448.0, 162.0),
            (400, 165.0, 407.0, 153.0),
            (500, 145.0, 359.0, 141.0),
            (600, 124.0, 296.0, 126.0),
        ],
        "thermal": [
            (20,  21.8, 13.9e-6, 427.0),
            (100, 23.6, 14.3e-6, 440.0),
            (200, 25.7, 14.8e-6, 456.0),
            (400, 28.6, 15.7e-6, 490.0),
            (600, 31.4, 16.5e-6, 523.0),
        ],
        "standards": [
            ("ASTM_B127", "N04400"),
        ],
        "asme_p_number": "42",
    },
    {
        "name": "Monel R-405",
        "uns": "N04405",
        "common_name": "MonelR405",
        "family": "Nickel Alloy",
        "description": (
            "Free-machining version of Monel 400 with controlled sulfur addition. "
            "Used for valve stems, fasteners, and screw-machine products requiring good machinability."
        ),
        "yield_mpa": 276.0,
        "tensile_mpa": 550.0,
        "elong_pct": 35.0,
        "hardness_hv": 172.0,
        "elastic_gpa": 179.0,
        "poisson": 0.32,
        "density": 8800.0,
        "charpy_j": None,
        "comp": {
            "Ni": (63.0, 70.0, 67.0),
            "Cu": (28.0, 34.0, 31.0),
            "S":  (0.025, 0.060, 0.04),
            "Fe": (0.0,  2.5,  1.5),
            "Mn": (0.0,  2.0,  1.0),
            "C":  (0.0,  0.3,  0.12),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B164", "N04405"),
        ],
        "asme_p_number": "42",
    },
    {
        "name": "Monel K-500",
        "uns": "N05500",
        "common_name": "MonelK500",
        "family": "Nickel Alloy",
        "description": (
            "Age-hardenable Ni-Cu alloy with Al and Ti additions. "
            "Significantly higher strength than Monel 400. "
            "Used for pump shafts, marine propeller shafts, and fasteners requiring high strength and corrosion resistance."
        ),
        "yield_mpa": 655.0,
        "tensile_mpa": 1000.0,
        "elong_pct": 20.0,
        "hardness_hv": 313.0,
        "elastic_gpa": 179.0,
        "poisson": 0.32,
        "density": 8440.0,
        "charpy_j": None,
        "comp": {
            "Ni": (63.0, 70.0, 66.0),
            "Cu": (27.0, 33.0, 29.5),
            "Al": (2.30, 3.15, 2.7),
            "Ti": (0.35, 0.85, 0.60),
            "Fe": (0.0,  2.0,  1.0),
            "Mn": (0.0,  1.5,  0.75),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B865", "N05500"),
        ],
        "asme_p_number": "42",
    },
    {
        "name": "Inconel 600",
        "uns": "N06600",
        "common_name": "Inconel600",
        "family": "Nickel Alloy",
        "description": (
            "Ni-Cr-Fe alloy with outstanding resistance to high-temperature oxidation and carburization. "
            "Used in nuclear steam generators, heat-treating equipment, and chemical processing to 1175°C."
        ),
        "yield_mpa": 310.0,
        "tensile_mpa": 655.0,
        "elong_pct": 40.0,
        "hardness_hv": 205.0,
        "elastic_gpa": 207.0,
        "poisson": 0.29,
        "density": 8470.0,
        "charpy_j": 220.0,
        "comp": {
            "Ni": (72.0, 0.0,  76.0),
            "Cr": (14.0, 17.0, 15.5),
            "Fe": (6.0,  10.0,  8.0),
            "Mn": (0.0,   1.0,  0.5),
            "Si": (0.0,   0.5,  0.2),
            "Cu": (0.0,   0.5,  0.2),
            "C":  (0.0,  0.15,  0.08),
        },
        "elevated": [
            (100, 255.0, 607.0, 203.0),
            (200, 228.0, 579.0, 198.0),
            (300, 207.0, 552.0, 192.0),
            (400, 186.0, 524.0, 184.0),
            (500, 165.0, 483.0, 174.0),
            (600, 138.0, 420.0, 161.0),
            (700, 103.0, 338.0, 143.0),
            (800,  72.0, 241.0, 120.0),
        ],
        "thermal": [
            (20,  14.9, 13.3e-6, 444.0),
            (100, 16.0, 13.5e-6, 459.0),
            (200, 17.3, 13.8e-6, 476.0),
            (400, 19.9, 14.5e-6, 511.0),
            (600, 22.6, 15.3e-6, 544.0),
            (800, 25.3, 16.2e-6, 582.0),
        ],
        "standards": [
            ("ASTM_B168", "N06600"),
        ],
        "asme_p_number": "41",
    },
    {
        "name": "Inconel 601",
        "uns": "N06601",
        "common_name": "Inconel601",
        "family": "Nickel Alloy",
        "description": (
            "Ni-Cr alloy with Al addition for superior high-temperature oxidation resistance. "
            "Used in burner cans, radiant tubes, and industrial furnace components to 1250°C."
        ),
        "yield_mpa": 310.0,
        "tensile_mpa": 690.0,
        "elong_pct": 30.0,
        "hardness_hv": 216.0,
        "elastic_gpa": 207.0,
        "poisson": 0.29,
        "density": 8110.0,
        "charpy_j": None,
        "comp": {
            "Ni": (58.0, 63.0, 61.0),
            "Cr": (21.0, 25.0, 23.0),
            "Al": (1.0,  1.7,  1.4),
            "Fe": (0.0,  0.0,  13.0),
            "Mn": (0.0,  1.0,  0.5),
            "Si": (0.0,  0.5,  0.2),
        },
        "elevated": [
            (200,  255.0, 607.0, 203.0),
            (400,  214.0, 538.0, 190.0),
            (600,  169.0, 441.0, 172.0),
            (700,  138.0, 372.0, 158.0),
            (800,  103.0, 290.0, 140.0),
            (900,   62.0, 200.0, 116.0),
            (1000,  34.0, 138.0,  88.0),
        ],
        "thermal": [
            (20,  11.2, 13.7e-6, 448.0),
            (200, 13.0, 14.4e-6, 475.0),
            (400, 15.5, 15.2e-6, 510.0),
            (600, 18.0, 16.0e-6, 544.0),
            (800, 20.5, 16.9e-6, 578.0),
        ],
        "standards": [
            ("ASTM_B168", "N06601"),
        ],
        "asme_p_number": "41",
    },
    {
        "name": "Alloy 617",
        "uns": "N06617",
        "common_name": "Alloy617",
        "family": "Nickel Alloy",
        "description": (
            "Ni-Cr-Co-Mo solid-solution strengthened alloy with Al for oxidation resistance. "
            "ASME Code Case 1956 qualified. Used in advanced ultra-supercritical boilers and "
            "gas turbine combustors to 1100°C."
        ),
        "yield_mpa": 275.0,
        "tensile_mpa": 660.0,
        "elong_pct": 35.0,
        "hardness_hv": 206.0,
        "elastic_gpa": 211.0,
        "poisson": 0.29,
        "density": 8360.0,
        "charpy_j": 180.0,
        "comp": {
            "Ni": (44.5, 0.0,  55.0),
            "Cr": (20.0, 24.0, 22.0),
            "Co": (10.0, 15.0, 12.5),
            "Mo": (8.0,  10.0,  9.0),
            "Al": (0.8,   1.5,  1.2),
            "Ti": (0.0,   0.6,  0.3),
            "C":  (0.05, 0.15,  0.10),
            "Fe": (0.0,   3.0,  1.5),
        },
        "elevated": [
            (200,  241.0, 614.0, 208.0),
            (400,  214.0, 565.0, 202.0),
            (600,  193.0, 510.0, 194.0),
            (700,  172.0, 462.0, 188.0),
            (800,  138.0, 400.0, 179.0),
            (900,  103.0, 324.0, 165.0),
            (1000,  62.0, 228.0, 145.0),
        ],
        "thermal": [
            (20,  13.5, 12.7e-6, 419.0),
            (200, 15.5, 13.1e-6, 444.0),
            (400, 18.0, 13.7e-6, 477.0),
            (600, 20.5, 14.4e-6, 511.0),
            (800, 23.0, 15.2e-6, 544.0),
            (900, 24.0, 15.6e-6, 561.0),
        ],
        "standards": [
            ("ASTM_B166", "N06617"),
        ],
        "asme_p_number": "43",
    },
    {
        "name": "Alloy 690",
        "uns": "N06690",
        "common_name": "Alloy690",
        "family": "Nickel Alloy",
        "description": (
            "High-chromium Ni-Cr-Fe alloy (30% Cr) virtually immune to stress-corrosion cracking "
            "in PWR primary water. Primary material for nuclear steam generator tubing replacement."
        ),
        "yield_mpa": 275.0,
        "tensile_mpa": 620.0,
        "elong_pct": 30.0,
        "hardness_hv": 193.0,
        "elastic_gpa": 211.0,
        "poisson": 0.29,
        "density": 8190.0,
        "charpy_j": None,
        "comp": {
            "Ni": (58.0, 0.0,  62.0),
            "Cr": (27.0, 31.0, 29.0),
            "Fe": (7.0,  11.0,  9.0),
            "Mn": (0.0,   0.5,  0.25),
            "Si": (0.0,   0.5,  0.25),
            "C":  (0.0,  0.05,  0.025),
        },
        "elevated": [
            (100, 241.0, 572.0, 207.0),
            (200, 214.0, 538.0, 200.0),
            (300, 193.0, 510.0, 192.0),
            (400, 172.0, 483.0, 183.0),
            (500, 152.0, 448.0, 172.0),
            (600, 124.0, 393.0, 158.0),
        ],
        "thermal": [],
        "standards": [
            ("ASTM_B168", "N06690"),
        ],
        "asme_p_number": "41",
    },
    {
        "name": "Waspaloy",
        "uns": "N07001",
        "common_name": "Waspaloy",
        "family": "Nickel Alloy",
        "description": (
            "Age-hardenable Ni superalloy strengthened by gamma-prime precipitation. "
            "Used for gas turbine discs and blades operating to 870°C. "
            "Excellent creep and oxidation resistance."
        ),
        "yield_mpa": 862.0,
        "tensile_mpa": 1270.0,
        "elong_pct": 25.0,
        "hardness_hv": 397.0,
        "elastic_gpa": 211.0,
        "poisson": 0.29,
        "density": 8190.0,
        "charpy_j": None,
        "comp": {
            "Ni": (57.0, 0.0,  58.0),
            "Cr": (18.0, 21.0, 19.5),
            "Co": (12.0, 15.0, 13.5),
            "Mo": (3.5,   5.0,  4.3),
            "Ti": (2.75, 3.25,  3.0),
            "Al": (1.2,   1.6,  1.4),
            "C":  (0.02, 0.10,  0.07),
            "Fe": (0.0,   2.0,  1.0),
            "Zr": (0.0,  0.12,  0.06),
            "B":  (0.0,  0.01,  0.006),
        },
        "elevated": [
            (400,  800.0, 1186.0, 207.0),
            (500,  772.0, 1158.0, 203.0),
            (600,  745.0, 1117.0, 196.0),
            (700,  703.0, 1034.0, 187.0),
            (800,  531.0,  793.0, 172.0),
            (900,  310.0,  531.0, 150.0),
            (1000, 145.0,  276.0, 121.0),
        ],
        "thermal": [],
        "standards": [
            ("AMS_5544", "Waspaloy"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Inconel X-750",
        "uns": "N07750",
        "common_name": "InconelX750",
        "family": "Nickel Alloy",
        "description": (
            "Age-hardenable Ni-Cr alloy with Nb and Ti additions. "
            "Excellent spring properties at elevated temperatures. "
            "Used in nuclear vessel spring retainers and internals, gas turbine parts."
        ),
        "yield_mpa": 724.0,
        "tensile_mpa": 1100.0,
        "elong_pct": 20.0,
        "hardness_hv": 344.0,
        "elastic_gpa": 207.0,
        "poisson": 0.29,
        "density": 8250.0,
        "charpy_j": None,
        "comp": {
            "Ni": (70.0, 0.0,  73.0),
            "Cr": (14.0, 17.0, 15.5),
            "Fe": (5.0,   9.0,  7.0),
            "Ti": (2.25, 2.75,  2.5),
            "Al": (0.4,   1.0,  0.70),
            "Nb": (0.70, 1.20,  0.95),
        },
        "elevated": [
            (200, 690.0, 1062.0, 203.0),
            (400, 655.0, 1020.0, 196.0),
            (600, 620.0,  965.0, 187.0),
            (700, 531.0,  862.0, 178.0),
            (800, 379.0,  655.0, 161.0),
        ],
        "thermal": [],
        "standards": [
            ("AMS_5542", "X750"),
        ],
        "asme_p_number": "43",
    },
    {
        "name": "Alloy 800",
        "uns": "N08800",
        "common_name": "Alloy800",
        "family": "Nickel Alloy",
        "description": (
            "Incoloy 800: Fe-Ni-Cr alloy for high-temperature applications requiring "
            "resistance to oxidation and carburization. Used in steam reformers and "
            "heat exchangers to 800°C."
        ),
        "yield_mpa": 170.0,
        "tensile_mpa": 450.0,
        "elong_pct": 30.0,
        "hardness_hv": 141.0,
        "elastic_gpa": 196.0,
        "poisson": 0.30,
        "density": 7940.0,
        "charpy_j": None,
        "comp": {
            "Ni": (30.0, 35.0, 32.0),
            "Cr": (19.0, 23.0, 21.0),
            "Fe": (39.5,  0.0, 44.0),
            "Al": (0.15, 0.60, 0.38),
            "Ti": (0.15, 0.60, 0.38),
            "C":  (0.0,  0.10, 0.05),
            "Mn": (0.0,   1.5, 0.75),
        },
        "elevated": [
            (200, 138.0, 400.0, 192.0),
            (300, 124.0, 386.0, 188.0),
            (400, 114.0, 372.0, 183.0),
            (500, 103.0, 352.0, 176.0),
            (600,  93.0, 324.0, 166.0),
            (700,  79.0, 283.0, 153.0),
            (800,  62.0, 228.0, 136.0),
        ],
        "thermal": [
            (20,  11.5, 14.4e-6, 460.0),
            (200, 14.0, 15.1e-6, 490.0),
            (400, 16.6, 15.9e-6, 525.0),
            (600, 19.2, 16.7e-6, 558.0),
            (800, 21.8, 17.5e-6, 590.0),
        ],
        "standards": [
            ("ASTM_B409", "N08800"),
        ],
        "asme_p_number": "45",
    },
    {
        "name": "Hastelloy B-3",
        "uns": "N10675",
        "common_name": "HasB3",
        "family": "Nickel Alloy",
        "description": (
            "Ni-Mo alloy with improved thermal stability vs B-2. "
            "Outstanding resistance to hydrochloric, sulphuric, and phosphoric acids. "
            "Used in acid chemical reactors and distillation columns."
        ),
        "yield_mpa": 345.0,
        "tensile_mpa": 760.0,
        "elong_pct": 40.0,
        "hardness_hv": 238.0,
        "elastic_gpa": 213.0,
        "poisson": 0.30,
        "density": 9220.0,
        "charpy_j": None,
        "comp": {
            "Ni": (65.0, 0.0,  67.0),
            "Mo": (27.0, 32.0, 29.0),
            "Cr": (1.0,   3.0,  2.0),
            "Fe": (1.0,   3.0,  2.0),
            "Co": (0.0,   3.0,  1.0),
            "Mn": (0.0,   3.0,  1.0),
            "Si": (0.0,   0.1,  0.05),
        },
        "elevated": [
            (100, 317.0, 710.0, 211.0),
            (200, 296.0, 669.0, 207.0),
            (300, 276.0, 634.0, 201.0),
            (400, 255.0, 593.0, 193.0),
            (500, 234.0, 545.0, 183.0),
        ],
        "thermal": [],
        "standards": [
            ("ASTM_B333", "N10675"),
        ],
        "asme_p_number": "44",
    },
    {
        "name": "Alloy G-30",
        "uns": "N06030",
        "common_name": "AlloyG30",
        "family": "Nickel Alloy",
        "description": (
            "Ni-Cr-Fe-Mo-W-Cu alloy with exceptional resistance to phosphoric acid and "
            "flue gas desulphurisation environments. Used in fertiliser and acid production."
        ),
        "yield_mpa": 310.0,
        "tensile_mpa": 690.0,
        "elong_pct": 30.0,
        "hardness_hv": 216.0,
        "elastic_gpa": 205.0,
        "poisson": 0.30,
        "density": 8220.0,
        "charpy_j": None,
        "comp": {
            "Ni": (43.0,  0.0,  47.0),
            "Cr": (28.0, 31.5, 30.0),
            "Fe": (13.0, 17.0, 15.0),
            "Mo": (4.0,   6.0,  5.0),
            "W":  (1.5,   4.0,  2.5),
            "Cu": (1.0,   2.4,  2.0),
            "Nb": (0.3,   1.5,  0.8),
            "Co": (0.0,   5.0,  2.0),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B582", "N06030"),
        ],
        "asme_p_number": "45",
    },

    # -------------------------------------------------------------------------
    # COBALT ALLOYS
    # -------------------------------------------------------------------------
    {
        "name": "Stellite 6",
        "uns": "R30006",
        "common_name": "Stellite6",
        "family": "Cobalt Alloy",
        "description": (
            "Co-Cr-W hardfacing alloy with excellent wear and oxidation resistance to 500°C. "
            "Applied by welding to valve seats, wear surfaces, and cutting edges."
        ),
        "yield_mpa": 550.0,
        "tensile_mpa": 900.0,
        "elong_pct": 2.0,
        "hardness_hv": 410.0,
        "elastic_gpa": 206.0,
        "poisson": 0.29,
        "density": 8400.0,
        "charpy_j": None,
        "comp": {
            "Co": (60.0, 65.0, 63.0),
            "Cr": (27.0, 32.0, 29.0),
            "W":  (3.5,   5.5,  4.5),
            "C":  (0.9,   1.4,  1.2),
            "Ni": (0.0,   3.0,  2.0),
            "Fe": (0.0,   3.0,  1.5),
            "Mo": (0.0,   1.5,  0.5),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("AWS_A5.21", "Stellite6"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Stellite 21",
        "uns": "R30021",
        "common_name": "Stellite21",
        "family": "Cobalt Alloy",
        "description": (
            "Co-Cr-Mo hardfacing alloy combining oxidation/corrosion resistance with biocompatibility. "
            "Used for high-temperature wear surfaces and surgical implant components."
        ),
        "yield_mpa": 500.0,
        "tensile_mpa": 850.0,
        "elong_pct": 3.0,
        "hardness_hv": 340.0,
        "elastic_gpa": 200.0,
        "poisson": 0.29,
        "density": 8330.0,
        "charpy_j": None,
        "comp": {
            "Co": (58.0, 64.0, 62.0),
            "Cr": (26.0, 30.0, 28.0),
            "Mo": (4.5,   6.0,  5.5),
            "Ni": (1.0,   3.5,  2.5),
            "C":  (0.2,   0.3,  0.25),
            "Fe": (0.0,   3.0,  1.5),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("AWS_A5.21", "Stellite21"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "MP35N",
        "uns": "R30035",
        "common_name": "MP35N",
        "family": "Cobalt Alloy",
        "description": (
            "Multiphase Ni-Co-Cr-Mo alloy with exceptional strength, toughness, and corrosion resistance. "
            "Used for medical devices, high-strength springs, and fasteners in aggressive environments."
        ),
        "yield_mpa": 930.0,
        "tensile_mpa": 1000.0,
        "elong_pct": 35.0,
        "hardness_hv": 313.0,
        "elastic_gpa": 234.0,
        "poisson": 0.29,
        "density": 8430.0,
        "charpy_j": None,
        "comp": {
            "Ni": (33.0, 37.0, 35.0),
            "Co": (33.0, 37.0, 35.0),
            "Cr": (19.0, 21.0, 20.0),
            "Mo": (9.0,  10.5, 10.0),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_F562", "MP35N"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Haynes 25 (L-605)",
        "uns": "R30605",
        "common_name": "Haynes25",
        "family": "Cobalt Alloy",
        "description": (
            "Co-Cr-W-Ni solid-solution strengthened alloy with excellent high-temperature strength and oxidation resistance. "
            "Used for gas turbine combustion liners and blades to 1100°C."
        ),
        "yield_mpa": 552.0,
        "tensile_mpa": 1000.0,
        "elong_pct": 30.0,
        "hardness_hv": 313.0,
        "elastic_gpa": 236.0,
        "poisson": 0.29,
        "density": 9130.0,
        "charpy_j": None,
        "comp": {
            "Co": (49.0, 54.0, 51.0),
            "Cr": (19.0, 21.0, 20.0),
            "W":  (14.0, 16.0, 15.0),
            "Ni": (9.0,  11.0, 10.0),
            "Fe": (0.0,   3.0,  1.0),
            "Mn": (1.0,   2.0,  1.5),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("AMS_5537", "L605"),
        ],
        "asme_p_number": None,
    },

    # -------------------------------------------------------------------------
    # ALUMINUM ALLOYS
    # -------------------------------------------------------------------------
    {
        "name": "1100-H14",
        "uns": "A91100",
        "common_name": "1100H14",
        "family": "Aluminum Alloy",
        "description": (
            "Commercially pure aluminum (99% min) in H14 temper. "
            "Excellent corrosion resistance and formability. "
            "Used in chemical equipment, heat exchangers, and food processing."
        ),
        "yield_mpa": 117.0,
        "tensile_mpa": 124.0,
        "elong_pct": 9.0,
        "hardness_hv": 39.0,
        "elastic_gpa": 69.0,
        "poisson": 0.33,
        "density": 2710.0,
        "charpy_j": None,
        "comp": {
            "Al": (99.0, 0.0,  99.5),
            "Cu": (0.0,  0.05, 0.02),
            "Si": (0.0,  0.95, 0.4),
            "Fe": (0.0,  1.0,  0.5),
        },
        "elevated": [],
        "thermal": [
            (20,  222.0, 23.6e-6, 904.0),
            (100, 230.0, 24.3e-6, 938.0),
            (200, 239.0, 25.5e-6, 983.0),
        ],
        "standards": [
            ("ASTM_B209", "1100"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "2014-T6",
        "uns": "A92014",
        "common_name": "2014T6",
        "family": "Aluminum Alloy",
        "description": (
            "Al-Cu-Si-Mn alloy in T6 temper. High strength aerospace alloy. "
            "Used for structural aerospace forgings and extrusions where high strength is required."
        ),
        "yield_mpa": 414.0,
        "tensile_mpa": 483.0,
        "elong_pct": 13.0,
        "hardness_hv": 155.0,
        "elastic_gpa": 73.0,
        "poisson": 0.33,
        "density": 2800.0,
        "charpy_j": None,
        "comp": {
            "Al": (90.0, 0.0, 93.0),
            "Cu": (3.9,  5.0,  4.4),
            "Mn": (0.4,  1.2,  0.8),
            "Mg": (0.2,  0.8,  0.5),
            "Si": (0.5,  1.2,  0.9),
            "Zn": (0.0,  0.25, 0.1),
        },
        "elevated": [],
        "thermal": [
            (20,  154.0, 23.0e-6, 875.0),
            (100, 166.0, 24.0e-6, 921.0),
            (200, 179.0, 25.2e-6, 963.0),
        ],
        "standards": [
            ("AMS_2770", "2014T6"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "2219-T87",
        "uns": "A92219",
        "common_name": "2219T87",
        "family": "Aluminum Alloy",
        "description": (
            "Weldable Al-Cu alloy with good cryogenic toughness retaining strength to -196°C. "
            "Used in Space Shuttle external tanks and cryogenic structural applications."
        ),
        "yield_mpa": 393.0,
        "tensile_mpa": 476.0,
        "elong_pct": 10.0,
        "hardness_hv": 149.0,
        "elastic_gpa": 73.0,
        "poisson": 0.33,
        "density": 2840.0,
        "charpy_j": None,
        "comp": {
            "Al": (90.0, 0.0,  93.0),
            "Cu": (5.8,  6.8,  6.3),
            "Mn": (0.2,  0.4,  0.30),
            "Zr": (0.10, 0.25, 0.18),
            "Ti": (0.02, 0.10, 0.06),
            "V":  (0.05, 0.15, 0.10),
        },
        "elevated": [],
        "thermal": [
            (20,  121.0, 22.3e-6, 864.0),
            (100, 133.0, 23.2e-6, 909.0),
            (-196, None, None, None),
        ],
        "standards": [
            ("AMS_2770", "2219"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "3003-H14",
        "uns": "A93003",
        "common_name": "3003H14",
        "family": "Aluminum Alloy",
        "description": (
            "Al-Mn alloy in H14 temper. General-purpose alloy with good corrosion resistance "
            "and formability. Used in cookware, chemical storage tanks, and general sheet work."
        ),
        "yield_mpa": 145.0,
        "tensile_mpa": 152.0,
        "elong_pct": 8.0,
        "hardness_hv": 47.0,
        "elastic_gpa": 69.0,
        "poisson": 0.33,
        "density": 2730.0,
        "charpy_j": None,
        "comp": {
            "Al": (97.0, 0.0,  98.5),
            "Mn": (1.0,  1.5,  1.2),
            "Cu": (0.05, 0.20, 0.12),
            "Si": (0.0,  0.6,  0.25),
            "Fe": (0.0,  0.7,  0.4),
        },
        "elevated": [],
        "thermal": [
            (20, 193.0, 23.2e-6, 893.0),
        ],
        "standards": [
            ("ASTM_B209", "3003"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "5052-H32",
        "uns": "A95052",
        "common_name": "5052H32",
        "family": "Aluminum Alloy",
        "description": (
            "Al-Mg-Cr alloy in H32 temper with excellent corrosion resistance in marine environments. "
            "Used in marine sheet, pressure vessels, and aircraft fuel tanks."
        ),
        "yield_mpa": 193.0,
        "tensile_mpa": 228.0,
        "elong_pct": 12.0,
        "hardness_hv": 72.0,
        "elastic_gpa": 70.0,
        "poisson": 0.33,
        "density": 2680.0,
        "charpy_j": None,
        "comp": {
            "Al": (95.0, 0.0,  97.5),
            "Mg": (2.2,  2.8,  2.5),
            "Cr": (0.15, 0.35, 0.25),
            "Si": (0.0,  0.25, 0.1),
            "Fe": (0.0,  0.4,  0.2),
        },
        "elevated": [],
        "thermal": [
            (20,   138.0, 23.8e-6, 880.0),
            (100,  148.0, 24.6e-6, 913.0),
            (-150, None,  None,    None),
        ],
        "standards": [
            ("ASTM_B209", "5052"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "5083-H116",
        "uns": "A95083",
        "common_name": "5083H116",
        "family": "Aluminum Alloy",
        "description": (
            "Al-Mg-Mn alloy in H116 temper with excellent cryogenic toughness to -165°C. "
            "Used for LNG tank construction, offshore structures, and marine vessels."
        ),
        "yield_mpa": 228.0,
        "tensile_mpa": 317.0,
        "elong_pct": 16.0,
        "hardness_hv": 99.0,
        "elastic_gpa": 70.0,
        "poisson": 0.33,
        "density": 2660.0,
        "charpy_j": None,
        "comp": {
            "Al": (90.0, 0.0,  94.5),
            "Mg": (4.0,  4.9,  4.5),
            "Mn": (0.4,  1.0,  0.7),
            "Cr": (0.05, 0.25, 0.15),
            "Zn": (0.0,  0.25, 0.1),
        },
        "elevated": [],
        "thermal": [
            (20,   121.0, 23.4e-6, 900.0),
            (100,  130.0, 24.1e-6, 930.0),
            (-196, None,  None,    None),
        ],
        "standards": [
            ("ASTM_B209", "5083"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "5086-H32",
        "uns": "A95086",
        "common_name": "5086H32",
        "family": "Aluminum Alloy",
        "description": (
            "Al-Mg-Mn alloy with good weldability and corrosion resistance. "
            "Used in marine boat hulls, pressure vessels, and offshore applications."
        ),
        "yield_mpa": 207.0,
        "tensile_mpa": 276.0,
        "elong_pct": 12.0,
        "hardness_hv": 86.0,
        "elastic_gpa": 70.0,
        "poisson": 0.33,
        "density": 2660.0,
        "charpy_j": None,
        "comp": {
            "Al": (93.0, 0.0,  96.0),
            "Mg": (3.5,  4.5,  4.0),
            "Mn": (0.2,  0.7,  0.45),
            "Cr": (0.05, 0.25, 0.15),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B209", "5086"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "6063-T5",
        "uns": "A96063",
        "common_name": "6063T5",
        "family": "Aluminum Alloy",
        "description": (
            "Al-Mg-Si extrusion alloy in T5 temper. Excellent surface finish and anodising quality. "
            "Used in architectural extrusions, window frames, and curtain wall systems."
        ),
        "yield_mpa": 145.0,
        "tensile_mpa": 186.0,
        "elong_pct": 12.0,
        "hardness_hv": 58.0,
        "elastic_gpa": 69.0,
        "poisson": 0.33,
        "density": 2700.0,
        "charpy_j": None,
        "comp": {
            "Al": (97.0, 0.0,  98.5),
            "Mg": (0.45, 0.90, 0.70),
            "Si": (0.20, 0.60, 0.40),
            "Fe": (0.0,  0.35, 0.15),
        },
        "elevated": [],
        "thermal": [
            (20, 201.0, 23.4e-6, 900.0),
        ],
        "standards": [
            ("ASTM_B221", "6063"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "6082-T6",
        "uns": "A96082",
        "common_name": "6082T6",
        "family": "Aluminum Alloy",
        "description": (
            "Medium-strength Al-Mg-Si-Mn structural alloy common in European standards. "
            "Used in bridges, cranes, offshore structures, and transport applications."
        ),
        "yield_mpa": 260.0,
        "tensile_mpa": 310.0,
        "elong_pct": 10.0,
        "hardness_hv": 97.0,
        "elastic_gpa": 70.0,
        "poisson": 0.33,
        "density": 2700.0,
        "charpy_j": None,
        "comp": {
            "Al": (95.0, 0.0,  97.5),
            "Mg": (0.6,  1.2,  0.9),
            "Si": (0.7,  1.3,  1.0),
            "Mn": (0.4,  1.0,  0.7),
            "Fe": (0.0,  0.5,  0.25),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("EN_573", "6082"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "7005-T53",
        "uns": "A97005",
        "common_name": "7005T53",
        "family": "Aluminum Alloy",
        "description": (
            "Weldable Al-Zn-Mg alloy with good strength and corrosion resistance. "
            "Used in extruded structural sections, bicycle frames, and weldable high-strength applications."
        ),
        "yield_mpa": 290.0,
        "tensile_mpa": 350.0,
        "elong_pct": 10.0,
        "hardness_hv": 110.0,
        "elastic_gpa": 72.0,
        "poisson": 0.33,
        "density": 2780.0,
        "charpy_j": None,
        "comp": {
            "Al": (92.0, 0.0,  94.5),
            "Zn": (4.0,  5.0,  4.5),
            "Mg": (1.0,  1.8,  1.4),
            "Mn": (0.2,  0.7,  0.45),
            "Zr": (0.08, 0.20, 0.14),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B221", "7005"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "7050-T7451",
        "uns": "A97050",
        "common_name": "7050T7451",
        "family": "Aluminum Alloy",
        "description": (
            "Al-Zn-Cu-Mg alloy with superior stress-corrosion cracking resistance vs 7075. "
            "Used in aerospace thick plate for fuselage frames and bulkheads."
        ),
        "yield_mpa": 455.0,
        "tensile_mpa": 524.0,
        "elong_pct": 11.0,
        "hardness_hv": 164.0,
        "elastic_gpa": 72.0,
        "poisson": 0.33,
        "density": 2830.0,
        "charpy_j": None,
        "comp": {
            "Al": (86.0, 0.0,  90.0),
            "Zn": (5.7,  6.7,  6.2),
            "Cu": (2.0,  2.6,  2.3),
            "Mg": (1.9,  2.6,  2.25),
            "Zr": (0.08, 0.15, 0.12),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("AMS_2770", "7050"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "7075-T73",
        "uns": "A97075T73",
        "common_name": "7075T73",
        "family": "Aluminum Alloy",
        "description": (
            "Al-Zn-Mg-Cu alloy in T73 overaged temper for improved SCC resistance vs T6. "
            "Used in aerospace forgings and structural components requiring SCC resistance."
        ),
        "yield_mpa": 434.0,
        "tensile_mpa": 503.0,
        "elong_pct": 11.0,
        "hardness_hv": 157.0,
        "elastic_gpa": 72.0,
        "poisson": 0.33,
        "density": 2810.0,
        "charpy_j": None,
        "comp": {
            "Al": (87.0, 0.0,  91.0),
            "Zn": (5.1,  6.1,  5.6),
            "Mg": (2.1,  2.9,  2.5),
            "Cu": (1.2,  2.0,  1.6),
            "Cr": (0.18, 0.28, 0.23),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("AMS_2770", "7075T73"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "2024-T4",
        "uns": "A92024T4",
        "common_name": "2024T4",
        "family": "Aluminum Alloy",
        "description": (
            "Al-Cu-Mg alloy in T4 naturally aged temper. Better fracture toughness than T3. "
            "Used in aerospace fuselage skin, wing tension members, and structural applications."
        ),
        "yield_mpa": 325.0,
        "tensile_mpa": 470.0,
        "elong_pct": 19.0,
        "hardness_hv": 147.0,
        "elastic_gpa": 73.0,
        "poisson": 0.33,
        "density": 2780.0,
        "charpy_j": None,
        "comp": {
            "Al": (90.0, 0.0,  93.5),
            "Cu": (3.8,  4.9,  4.4),
            "Mg": (1.2,  1.8,  1.5),
            "Mn": (0.3,  0.9,  0.6),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("AMS_2770", "2024T4"),
        ],
        "asme_p_number": None,
    },

    # -------------------------------------------------------------------------
    # TITANIUM ALLOYS
    # -------------------------------------------------------------------------
    {
        "name": "Titanium Grade 2",
        "uns": "R50400",
        "common_name": "TiGr2",
        "family": "Titanium Alloy",
        "description": (
            "Most widely used commercial-purity titanium grade. "
            "Excellent corrosion resistance in seawater and oxidising media. "
            "Used in heat exchangers, chemical reactors, and marine components."
        ),
        "yield_mpa": 275.0,
        "tensile_mpa": 345.0,
        "elong_pct": 20.0,
        "hardness_hv": 108.0,
        "elastic_gpa": 103.0,
        "poisson": 0.37,
        "density": 4510.0,
        "charpy_j": None,
        "comp": {
            "Ti": (98.9, 0.0,  99.2),
            "O":  (0.0,  0.25, 0.18),
            "Fe": (0.0,  0.30, 0.20),
            "C":  (0.0,  0.08, 0.04),
            "N":  (0.0,  0.03, 0.015),
            "H":  (0.0,  0.015, 0.008),
        },
        "elevated": [],
        "thermal": [
            (20,  17.0, 8.6e-6,  520.0),
            (100, 17.5, 9.0e-6,  540.0),
            (200, 18.0, 9.5e-6,  565.0),
            (300, 18.4, 10.0e-6, 585.0),
        ],
        "standards": [
            ("ASTM_B265", "Gr2"),
            ("ASME_SB265", "Gr2"),
        ],
        "asme_p_number": "51",
    },
    {
        "name": "Titanium Grade 3",
        "uns": "R50550",
        "common_name": "TiGr3",
        "family": "Titanium Alloy",
        "description": (
            "Commercial-purity titanium Grade 3 with higher oxygen content than Grade 2. "
            "Intermediate strength between Grades 2 and 4 for demanding chemical service."
        ),
        "yield_mpa": 380.0,
        "tensile_mpa": 450.0,
        "elong_pct": 18.0,
        "hardness_hv": 141.0,
        "elastic_gpa": 103.0,
        "poisson": 0.37,
        "density": 4510.0,
        "charpy_j": None,
        "comp": {
            "Ti": (98.6, 0.0,  99.0),
            "O":  (0.0,  0.35, 0.28),
            "Fe": (0.0,  0.30, 0.20),
            "C":  (0.0,  0.08, 0.04),
            "N":  (0.0,  0.05, 0.02),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B265", "Gr3"),
        ],
        "asme_p_number": "51",
    },
    {
        "name": "Titanium Grade 4",
        "uns": "R50700",
        "common_name": "TiGr4",
        "family": "Titanium Alloy",
        "description": (
            "Highest-strength commercial-purity titanium. "
            "Used in demanding chemical service, implants, and aerospace where maximum CP Ti strength is needed."
        ),
        "yield_mpa": 483.0,
        "tensile_mpa": 550.0,
        "elong_pct": 15.0,
        "hardness_hv": 172.0,
        "elastic_gpa": 104.0,
        "poisson": 0.37,
        "density": 4510.0,
        "charpy_j": None,
        "comp": {
            "Ti": (98.2, 0.0,  98.8),
            "O":  (0.0,  0.40, 0.35),
            "Fe": (0.0,  0.50, 0.30),
            "C":  (0.0,  0.08, 0.04),
            "N":  (0.0,  0.05, 0.02),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B265", "Gr4"),
        ],
        "asme_p_number": "51",
    },
    {
        "name": "Ti-6Al-2Sn-4Zr-2Mo",
        "uns": "R54620",
        "common_name": "Ti6242",
        "family": "Titanium Alloy",
        "description": (
            "Near-alpha titanium alloy with excellent creep resistance to 550°C. "
            "Used in gas turbine compressor discs and blades where creep strength is critical."
        ),
        "yield_mpa": 862.0,
        "tensile_mpa": 930.0,
        "elong_pct": 10.0,
        "hardness_hv": 290.0,
        "elastic_gpa": 114.0,
        "poisson": 0.33,
        "density": 4540.0,
        "charpy_j": None,
        "comp": {
            "Ti": (83.0, 0.0,  87.0),
            "Al": (5.5,  6.5,  6.0),
            "Sn": (1.8,  2.2,  2.0),
            "Zr": (3.6,  4.4,  4.0),
            "Mo": (1.8,  2.2,  2.0),
            "Si": (0.06, 0.10, 0.08),
        },
        "elevated": [
            (300, 793.0, 862.0, 110.0),
            (500, 655.0, 724.0, 102.0),
            (600, 517.0, 586.0,  96.0),
        ],
        "thermal": [],
        "standards": [
            ("AMS_4975", "Ti6242"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Ti-3Al-2.5V",
        "uns": "R56320",
        "common_name": "Ti3Al25V",
        "family": "Titanium Alloy",
        "description": (
            "Alpha-beta titanium alloy primarily produced as seamless tubing. "
            "Weldable with good strength-to-weight ratio. "
            "Used in aircraft hydraulic lines and structural tubing."
        ),
        "yield_mpa": 585.0,
        "tensile_mpa": 690.0,
        "elong_pct": 15.0,
        "hardness_hv": 216.0,
        "elastic_gpa": 100.0,
        "poisson": 0.33,
        "density": 4480.0,
        "charpy_j": None,
        "comp": {
            "Ti": (91.0, 0.0,  94.0),
            "Al": (2.5,  3.5,  3.0),
            "V":  (2.0,  3.0,  2.5),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B338", "R56320"),
        ],
        "asme_p_number": "51",
    },
    {
        "name": "Ti-6Al-4V ELI",
        "uns": "R56210",
        "common_name": "Ti64ELI",
        "family": "Titanium Alloy",
        "description": (
            "Extra-low interstitial Ti-6Al-4V with superior fracture toughness and fatigue resistance. "
            "Used for biomedical implants, surgical instruments, and cryogenic applications to -196°C."
        ),
        "yield_mpa": 793.0,
        "tensile_mpa": 862.0,
        "elong_pct": 15.0,
        "hardness_hv": 270.0,
        "elastic_gpa": 114.0,
        "poisson": 0.33,
        "density": 4430.0,
        "charpy_j": None,
        "comp": {
            "Ti": (87.0, 0.0,  90.0),
            "Al": (5.5,  6.5,  6.0),
            "V":  (3.5,  4.5,  4.0),
            "O":  (0.0,  0.13, 0.10),
            "Fe": (0.0,  0.25, 0.15),
            "N":  (0.0,  0.05, 0.02),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_F136", "Ti64ELI"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Ti-10V-2Fe-3Al",
        "uns": "R58010",
        "common_name": "Ti10V2Fe3Al",
        "family": "Titanium Alloy",
        "description": (
            "Metastable beta titanium alloy capable of the highest strength levels among Ti alloys. "
            "Used in aerospace forgings for landing gear and other highly stressed components."
        ),
        "yield_mpa": 1100.0,
        "tensile_mpa": 1170.0,
        "elong_pct": 10.0,
        "hardness_hv": 365.0,
        "elastic_gpa": 112.0,
        "poisson": 0.33,
        "density": 4650.0,
        "charpy_j": None,
        "comp": {
            "Ti": (82.0, 0.0,  85.0),
            "V":  (9.0,  11.0, 10.0),
            "Fe": (1.6,  2.2,  2.0),
            "Al": (2.6,  3.4,  3.0),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("AMS_4986", "Ti10-2-3"),
        ],
        "asme_p_number": None,
    },

    # -------------------------------------------------------------------------
    # COPPER ALLOYS
    # -------------------------------------------------------------------------
    {
        "name": "Copper C102 (OFHC)",
        "uns": "C10200",
        "common_name": "OFCu",
        "family": "Copper Alloy",
        "description": (
            "Oxygen-free high-conductivity copper with 99.95% min Cu. "
            "Suitable for hydrogen service (no risk of hydrogen embrittlement). "
            "Used in electrical conductors, waveguides, and cryogenic applications."
        ),
        "yield_mpa": 69.0,
        "tensile_mpa": 221.0,
        "elong_pct": 45.0,
        "hardness_hv": 69.0,
        "elastic_gpa": 117.0,
        "poisson": 0.34,
        "density": 8940.0,
        "charpy_j": None,
        "comp": {
            "Cu": (99.95, 0.0,   99.97),
            "O":  (0.0,   0.0010, 0.0005),
        },
        "elevated": [],
        "thermal": [
            (20,  391.0, 17.0e-6, 386.0),
            (100, 388.0, 17.3e-6, 389.0),
            (200, 384.0, 17.7e-6, 393.0),
        ],
        "standards": [
            ("ASTM_B187", "C10200"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Copper C110 (ETP)",
        "uns": "C11000",
        "common_name": "ETPCu",
        "family": "Copper Alloy",
        "description": (
            "Electrolytic tough-pitch copper — the standard commercial conductor grade. "
            "Not suitable for hydrogen service (hydrogen embrittlement risk from Cu2O). "
            "Used in busbars, connectors, and electrical distribution."
        ),
        "yield_mpa": 69.0,
        "tensile_mpa": 220.0,
        "elong_pct": 45.0,
        "hardness_hv": 69.0,
        "elastic_gpa": 117.0,
        "poisson": 0.34,
        "density": 8940.0,
        "charpy_j": None,
        "comp": {
            "Cu": (99.9, 0.0,   99.95),
            "O":  (0.0,  0.040, 0.025),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B152", "C11000"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Beryllium Copper C172",
        "uns": "C17200",
        "common_name": "BeCu",
        "family": "Copper Alloy",
        "description": (
            "Age-hardened Cu-Be alloy — the highest-strength copper alloy. "
            "Non-sparking and non-magnetic. "
            "Used for non-sparking tools, precision springs, and electronic connectors."
        ),
        "yield_mpa": 1103.0,
        "tensile_mpa": 1310.0,
        "elong_pct": 3.0,
        "hardness_hv": 410.0,
        "elastic_gpa": 131.0,
        "poisson": 0.30,
        "density": 8250.0,
        "charpy_j": None,
        "comp": {
            "Cu": (96.0, 0.0,  97.5),
            "Be": (1.8,  2.0,  1.9),
            "Co": (0.20, 0.6,  0.35),
            "Ni": (0.0,  0.6,  0.2),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B196", "C17200"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Cartridge Brass C260",
        "uns": "C26000",
        "common_name": "CartridgeBrass",
        "family": "Copper Alloy",
        "description": (
            "70/30 Cu-Zn brass with excellent cold-forming capability. "
            "Used in cartridge cases, ammunition, deep-drawn parts, and radiator cores."
        ),
        "yield_mpa": 124.0,
        "tensile_mpa": 338.0,
        "elong_pct": 43.0,
        "hardness_hv": 105.0,
        "elastic_gpa": 110.0,
        "poisson": 0.35,
        "density": 8530.0,
        "charpy_j": None,
        "comp": {
            "Cu": (68.0, 72.0, 70.0),
            "Zn": (28.0, 32.0, 30.0),
        },
        "elevated": [],
        "thermal": [
            (20,  120.0, 19.9e-6, 375.0),
            (100, 125.0, 20.6e-6, 381.0),
        ],
        "standards": [
            ("ASTM_B19", "C26000"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Muntz Metal C280",
        "uns": "C28000",
        "common_name": "MuntzMetal",
        "family": "Copper Alloy",
        "description": (
            "60/40 Cu-Zn alpha-beta brass — susceptible to dezincification in seawater. "
            "Used in condenser plates, heat exchanger sheets, and architectural applications."
        ),
        "yield_mpa": 145.0,
        "tensile_mpa": 372.0,
        "elong_pct": 40.0,
        "hardness_hv": 116.0,
        "elastic_gpa": 100.0,
        "poisson": 0.35,
        "density": 8390.0,
        "charpy_j": None,
        "comp": {
            "Cu": (59.0, 63.0, 60.0),
            "Zn": (37.0, 41.0, 40.0),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B171", "C28000"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Admiralty Brass C443",
        "uns": "C44300",
        "common_name": "AdmiraltyBrass",
        "family": "Copper Alloy",
        "description": (
            "71/28/1 Cu-Zn-Sn brass with arsenic inhibitor against dezincification. "
            "Standard material for seawater condenser and heat exchanger tubing."
        ),
        "yield_mpa": 124.0,
        "tensile_mpa": 372.0,
        "elong_pct": 40.0,
        "hardness_hv": 116.0,
        "elastic_gpa": 110.0,
        "poisson": 0.35,
        "density": 8530.0,
        "charpy_j": None,
        "comp": {
            "Cu": (70.0, 73.0, 71.0),
            "Zn": (25.0, 29.0, 28.0),
            "Sn": (0.9,  1.2,  1.0),
            "As": (0.02, 0.06, 0.04),
        },
        "elevated": [],
        "thermal": [
            (20,  111.0, 19.9e-6, 375.0),
            (100, 116.0, 20.5e-6, 381.0),
        ],
        "standards": [
            ("ASTM_B111", "C44300"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Phosphor Bronze C510",
        "uns": "C51000",
        "common_name": "PhosphorBronze",
        "family": "Copper Alloy",
        "description": (
            "Cu-Sn-P alloy with excellent fatigue resistance, spring properties, and corrosion resistance. "
            "Used in springs, diaphragms, electrical connectors, and fasteners."
        ),
        "yield_mpa": 172.0,
        "tensile_mpa": 324.0,
        "elong_pct": 35.0,
        "hardness_hv": 101.0,
        "elastic_gpa": 110.0,
        "poisson": 0.34,
        "density": 8860.0,
        "charpy_j": None,
        "comp": {
            "Cu": (94.0, 0.0,  95.0),
            "Sn": (4.2,  5.8,  5.0),
            "P":  (0.03, 0.35, 0.20),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B103", "C51000"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Aluminum Bronze C630",
        "uns": "C63000",
        "common_name": "AlBronze9",
        "family": "Copper Alloy",
        "description": (
            "Al-Ni-Fe bronze with high strength, excellent marine corrosion resistance, "
            "and good bearing properties. Used in marine, aerospace, and chemical valve and pump components."
        ),
        "yield_mpa": 345.0,
        "tensile_mpa": 655.0,
        "elong_pct": 20.0,
        "hardness_hv": 204.0,
        "elastic_gpa": 117.0,
        "poisson": 0.32,
        "density": 7600.0,
        "charpy_j": None,
        "comp": {
            "Cu": (78.0, 82.0, 80.0),
            "Al": (8.5,  9.5,  9.0),
            "Ni": (4.0,  5.5,  5.0),
            "Fe": (2.0,  4.0,  3.0),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B150", "C63000"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "90/10 Copper-Nickel C706",
        "uns": "C70600",
        "common_name": "CuNi90_10",
        "family": "Copper Alloy",
        "description": (
            "Cu-Ni alloy with excellent resistance to seawater corrosion and biofouling. "
            "Widely used for seawater piping, heat exchanger tubes, and offshore platform systems."
        ),
        "yield_mpa": 105.0,
        "tensile_mpa": 310.0,
        "elong_pct": 30.0,
        "hardness_hv": 97.0,
        "elastic_gpa": 135.0,
        "poisson": 0.34,
        "density": 8940.0,
        "charpy_j": None,
        "comp": {
            "Cu": (86.0, 90.0, 88.5),
            "Ni": (9.0,  11.0, 10.0),
            "Fe": (1.0,  1.8,  1.4),
            "Mn": (0.5,  1.0,  0.7),
        },
        "elevated": [],
        "thermal": [
            (20,  40.0, 17.2e-6, 377.0),
            (100, 43.0, 17.6e-6, 381.0),
            (200, 46.0, 18.1e-6, 385.0),
        ],
        "standards": [
            ("ASTM_B111", "C70600"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Cast Aluminum Bronze C954",
        "uns": "C95400",
        "common_name": "AlBronzeCast",
        "family": "Copper Alloy",
        "description": (
            "Cast Al-Fe bronze alloy with good strength and marine corrosion resistance. "
            "Used in castings for pumps, valves, bearings, and marine hardware."
        ),
        "yield_mpa": 193.0,
        "tensile_mpa": 586.0,
        "elong_pct": 12.0,
        "hardness_hv": 183.0,
        "elastic_gpa": 110.0,
        "poisson": 0.32,
        "density": 7500.0,
        "charpy_j": None,
        "comp": {
            "Cu": (83.0, 0.0,  86.0),
            "Al": (10.0, 11.5, 10.5),
            "Fe": (3.0,  5.0,  4.5),
            "Ni": (0.0,  2.5,  1.5),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_B148", "C95400"),
        ],
        "asme_p_number": None,
    },

    # -------------------------------------------------------------------------
    # TOOL STEELS
    # -------------------------------------------------------------------------
    {
        "name": "D2 Tool Steel",
        "uns": "T30402",
        "common_name": "D2",
        "family": "Tool Steel",
        "description": (
            "Air-hardening, high-chromium cold-work tool steel with excellent wear resistance. "
            "Used for blanking and forming dies, slitting blades, and drawing punches."
        ),
        "yield_mpa": 1520.0,
        "tensile_mpa": 1720.0,
        "elong_pct": 2.0,
        "hardness_hv": 537.0,
        "elastic_gpa": 210.0,
        "poisson": 0.30,
        "density": 7700.0,
        "charpy_j": None,
        "comp": {
            "C":  (1.40, 1.60, 1.50),
            "Cr": (11.0, 13.0, 12.0),
            "Mo": (0.70, 1.20,  1.0),
            "V":  (0.50, 1.10, 0.90),
            "Mn": (0.0,  0.60, 0.30),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_A681", "D2"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "H13 Tool Steel",
        "uns": "T20813",
        "common_name": "H13",
        "family": "Tool Steel",
        "description": (
            "Chromium hot-work die steel — the most common material for pressure die casting dies. "
            "Excellent thermal fatigue resistance and hot strength. "
            "Also used for extrusion tooling and forging dies."
        ),
        "yield_mpa": 1170.0,
        "tensile_mpa": 1380.0,
        "elong_pct": 12.0,
        "hardness_hv": 432.0,
        "elastic_gpa": 215.0,
        "poisson": 0.29,
        "density": 7750.0,
        "charpy_j": None,
        "comp": {
            "C":  (0.32, 0.45, 0.40),
            "Cr": (4.75, 5.50, 5.25),
            "Mo": (1.10, 1.75, 1.35),
            "Si": (0.80, 1.20, 1.00),
            "V":  (0.80, 1.20, 1.00),
        },
        "elevated": [
            (200, 1100.0, 1310.0, 212.0),
            (400, 1000.0, 1170.0, 207.0),
            (500,  930.0, 1070.0, 200.0),
            (600,  760.0,  900.0, 190.0),
            (650,  600.0,  740.0, 183.0),
        ],
        "thermal": [],
        "standards": [
            ("ASTM_A681", "H13"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "H11 Tool Steel",
        "uns": "T20811",
        "common_name": "H11",
        "family": "Tool Steel",
        "description": (
            "Chromium hot-work tool steel with slightly lower vanadium than H13. "
            "Used in aerospace structural forgings and aircraft undercarriage components."
        ),
        "yield_mpa": 1170.0,
        "tensile_mpa": 1380.0,
        "elong_pct": 12.0,
        "hardness_hv": 432.0,
        "elastic_gpa": 215.0,
        "poisson": 0.29,
        "density": 7750.0,
        "charpy_j": None,
        "comp": {
            "C":  (0.33, 0.43, 0.38),
            "Cr": (4.75, 5.50, 5.25),
            "Mo": (1.10, 1.60, 1.35),
            "Si": (0.80, 1.20, 1.00),
            "V":  (0.30, 0.60, 0.40),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_A681", "H11"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "M2 High-Speed Steel",
        "uns": "T11302",
        "common_name": "M2",
        "family": "Tool Steel",
        "description": (
            "Molybdenum-type high-speed steel — the most widely used HSS grade. "
            "Used for drill bits, milling cutters, broaches, and general-purpose cutting tools."
        ),
        "yield_mpa": 1725.0,
        "tensile_mpa": 2070.0,
        "elong_pct": 2.0,
        "hardness_hv": 645.0,
        "elastic_gpa": 228.0,
        "poisson": 0.29,
        "density": 8160.0,
        "charpy_j": None,
        "comp": {
            "C":  (0.78, 0.88, 0.85),
            "W":  (5.50, 6.75,  6.0),
            "Mo": (4.50, 5.50,  5.0),
            "Cr": (3.75, 4.50,  4.0),
            "V":  (1.75, 2.20,  2.0),
            "Co": (0.0,  0.0,   0.0),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_A600", "M2"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "52100 Bearing Steel",
        "uns": "G52986",
        "common_name": "52100",
        "family": "Tool Steel",
        "description": (
            "Through-hardening high-carbon chromium bearing steel. "
            "The standard alloy for ball bearings, roller bearings, and bearing races."
        ),
        "yield_mpa": 1520.0,
        "tensile_mpa": 1860.0,
        "elong_pct": 4.0,
        "hardness_hv": 580.0,
        "elastic_gpa": 210.0,
        "poisson": 0.30,
        "density": 7810.0,
        "charpy_j": None,
        "comp": {
            "C":  (0.93, 1.05, 0.99),
            "Cr": (1.35, 1.60, 1.45),
            "Mn": (0.25, 0.45, 0.35),
            "Si": (0.15, 0.35, 0.25),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_A295", "52100"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "P20 Mold Steel",
        "uns": "T61206",
        "common_name": "P20",
        "family": "Tool Steel",
        "description": (
            "Prehardened Cr-Mo plastic mold steel supplied ready to use without further heat treatment. "
            "Used for large injection molds and die casting dies."
        ),
        "yield_mpa": 900.0,
        "tensile_mpa": 1100.0,
        "elong_pct": 8.0,
        "hardness_hv": 344.0,
        "elastic_gpa": 210.0,
        "poisson": 0.30,
        "density": 7850.0,
        "charpy_j": None,
        "comp": {
            "C":  (0.28, 0.40, 0.35),
            "Cr": (1.40, 2.00, 1.70),
            "Mo": (0.30, 0.55, 0.40),
            "Si": (0.20, 0.80, 0.40),
            "Mn": (0.60, 1.00, 0.80),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_A681", "P20"),
        ],
        "asme_p_number": None,
    },

    # -------------------------------------------------------------------------
    # CAST IRONS
    # -------------------------------------------------------------------------
    {
        "name": "Gray Iron Class 20",
        "uns": "F10004",
        "common_name": "GrayIron_A48_Cl20",
        "family": "Cast Iron",
        "description": (
            "Lowest-strength ASTM A48 gray iron with flake graphite microstructure. "
            "Excellent vibration damping and machinability. "
            "Used for machine bases, engine blocks, and housings. Superior in compression."
        ),
        "yield_mpa": None,
        "tensile_mpa": 138.0,
        "elong_pct": None,
        "hardness_hv": 163.0,
        "elastic_gpa": 66.0,
        "poisson": 0.26,
        "density": 7150.0,
        "charpy_j": None,
        "comp": {
            "C":  (3.1, 3.4, 3.3),
            "Si": (1.8, 2.3, 2.1),
            "Mn": (0.5, 0.8, 0.65),
            "Fe": (0.0, 0.0, 92.5),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_A48", "Cl20"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Gray Iron Class 30",
        "uns": "F10008",
        "common_name": "GrayIron_A48_Cl30",
        "family": "Cast Iron",
        "description": (
            "Medium-strength ASTM A48 gray iron. "
            "Good balance of strength, castability, and machinability. "
            "Used for cylinder blocks, machine tool beds, and pump housings."
        ),
        "yield_mpa": None,
        "tensile_mpa": 207.0,
        "elong_pct": None,
        "hardness_hv": 212.0,
        "elastic_gpa": 95.0,
        "poisson": 0.26,
        "density": 7200.0,
        "charpy_j": None,
        "comp": {
            "C":  (3.0, 3.3, 3.1),
            "Si": (1.6, 2.0, 1.8),
            "Mn": (0.5, 0.8, 0.65),
            "Fe": (0.0, 0.0, 92.5),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_A48", "Cl30"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Ductile Iron 65-45-12",
        "uns": "F32800",
        "common_name": "DuctileIron_65_45_12",
        "family": "Cast Iron",
        "description": (
            "Lowest-grade ASTM A536 ductile (nodular) iron with spheroidal graphite. "
            "Good ductility and toughness. "
            "Used for valves, fittings, and general heavy machinery castings."
        ),
        "yield_mpa": 310.0,
        "tensile_mpa": 448.0,
        "elong_pct": 12.0,
        "hardness_hv": 140.0,
        "elastic_gpa": 169.0,
        "poisson": 0.28,
        "density": 7100.0,
        "charpy_j": None,
        "comp": {
            "C":  (3.5,  3.9,  3.7),
            "Si": (2.0,  2.8,  2.5),
            "Mn": (0.0,  0.35, 0.20),
            "Mg": (0.035, 0.055, 0.045),
            "Fe": (0.0,  0.0,  91.0),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_A536", "65-45-12"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Ductile Iron 80-55-06",
        "uns": "F33100",
        "common_name": "DuctileIron_80_55_06",
        "family": "Cast Iron",
        "description": (
            "Medium-grade ASTM A536 ductile iron. "
            "Balance of strength and toughness. "
            "Used for crankshafts, gears, and heavy vehicle drivetrain components."
        ),
        "yield_mpa": 379.0,
        "tensile_mpa": 552.0,
        "elong_pct": 6.0,
        "hardness_hv": 179.0,
        "elastic_gpa": 169.0,
        "poisson": 0.28,
        "density": 7100.0,
        "charpy_j": None,
        "comp": {
            "C":  (3.5,  3.9,  3.7),
            "Si": (1.8,  2.6,  2.2),
            "Mn": (0.0,  0.35, 0.20),
            "Mg": (0.035, 0.055, 0.045),
            "Fe": (0.0,  0.0,  91.0),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_A536", "80-55-06"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Ductile Iron 100-70-03",
        "uns": "F34800",
        "common_name": "DuctileIron_100_70_03",
        "family": "Cast Iron",
        "description": (
            "High-strength normalized ASTM A536 ductile iron. "
            "Used where high strength is needed in agricultural equipment and railway components."
        ),
        "yield_mpa": 483.0,
        "tensile_mpa": 690.0,
        "elong_pct": 3.0,
        "hardness_hv": 248.0,
        "elastic_gpa": 169.0,
        "poisson": 0.28,
        "density": 7100.0,
        "charpy_j": None,
        "comp": {
            "C":  (3.5,  3.9,  3.7),
            "Si": (1.5,  2.2,  1.8),
            "Mn": (0.0,  0.35, 0.20),
            "Mg": (0.035, 0.055, 0.045),
            "Fe": (0.0,  0.0,  91.0),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_A536", "100-70-03"),
        ],
        "asme_p_number": None,
    },

    # -------------------------------------------------------------------------
    # SPECIALTY / OTHER
    # -------------------------------------------------------------------------
    {
        "name": "Invar 36",
        "uns": "K93600",
        "common_name": "Invar36",
        "family": "Specialty/Other",
        "description": (
            "Fe-36Ni alloy with near-zero coefficient of thermal expansion from -100 to +200°C. "
            "Used in precision instruments, geodetic tapes, LNG cargo containment, and tooling for composites."
        ),
        "yield_mpa": 276.0,
        "tensile_mpa": 483.0,
        "elong_pct": 30.0,
        "hardness_hv": 151.0,
        "elastic_gpa": 141.0,
        "poisson": 0.26,
        "density": 8100.0,
        "charpy_j": None,
        "comp": {
            "Fe": (63.0, 64.0, 63.8),
            "Ni": (35.0, 37.0, 36.0),
            "C":  (0.0,  0.05, 0.02),
            "Mn": (0.0,  0.60, 0.35),
            "Si": (0.0,  0.30, 0.15),
        },
        "elevated": [],
        "thermal": [
            (20,  10.5, 1.2e-6, 515.0),
            (100, 11.5, 1.5e-6, 525.0),
            (200, 13.0, 2.0e-6, 540.0),
        ],
        "standards": [
            ("ASTM_A658", "Invar"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Kovar",
        "uns": "K94801",
        "common_name": "Kovar",
        "family": "Specialty/Other",
        "description": (
            "Ni-Co-Fe alloy with CTE closely matched to borosilicate glass and alumina ceramics. "
            "Used for hermetic glass-to-metal seals, integrated circuit packages, and transistor headers."
        ),
        "yield_mpa": 276.0,
        "tensile_mpa": 517.0,
        "elong_pct": 30.0,
        "hardness_hv": 162.0,
        "elastic_gpa": 138.0,
        "poisson": 0.27,
        "density": 8360.0,
        "charpy_j": None,
        "comp": {
            "Fe": (53.0, 55.0, 54.0),
            "Ni": (28.0, 30.0, 29.0),
            "Co": (17.0, 18.0, 17.5),
            "Mn": (0.0,  0.5,  0.2),
            "Si": (0.0,  0.2,  0.1),
        },
        "elevated": [],
        "thermal": [
            (20,  17.3, 5.1e-6, 439.0),
            (100, 18.5, 5.3e-6, 452.0),
            (200, 20.0, 5.5e-6, 468.0),
        ],
        "standards": [
            ("ASTM_F15", "Kovar"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Nitinol 50/50",
        "uns": "N01001",
        "common_name": "Nitinol5050",
        "family": "Specialty/Other",
        "description": (
            "Near-equiatomic Ni-Ti shape memory alloy. "
            "Exhibits superelastic behaviour at body temperature and shape memory effect. "
            "Used in medical stents, orthodontic wires, and thermal actuators."
        ),
        "yield_mpa": 195.0,
        "tensile_mpa": 895.0,
        "elong_pct": 10.0,
        "hardness_hv": 280.0,
        "elastic_gpa": 83.0,
        "poisson": 0.33,
        "density": 6450.0,
        "charpy_j": None,
        "comp": {
            "Ni": (54.0, 57.0, 55.5),
            "Ti": (43.0, 46.0, 44.5),
        },
        "elevated": [],
        "thermal": [],
        "standards": [
            ("ASTM_F2063", "Nitinol"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "Zircaloy-4",
        "uns": "Z21220",
        "common_name": "Zircaloy4",
        "family": "Specialty/Other",
        "description": (
            "Zr-Sn-Fe-Cr alloy with very low neutron absorption cross-section. "
            "Outstanding resistance to water and steam corrosion. "
            "Used for PWR nuclear fuel cladding and structural components."
        ),
        "yield_mpa": 345.0,
        "tensile_mpa": 483.0,
        "elong_pct": 20.0,
        "hardness_hv": 151.0,
        "elastic_gpa": 99.0,
        "poisson": 0.37,
        "density": 6560.0,
        "charpy_j": None,
        "comp": {
            "Zr": (98.0, 0.0,   98.2),
            "Sn": (1.2,  1.7,   1.45),
            "Fe": (0.18, 0.24,  0.21),
            "Cr": (0.07, 0.13,  0.10),
            "O":  (0.098, 0.145, 0.12),
        },
        "elevated": [
            (300, 241.0, 345.0, 94.0),
            (400, 172.0, 276.0, 88.0),
        ],
        "thermal": [],
        "standards": [
            ("ASTM_B353", "Zircaloy4"),
        ],
        "asme_p_number": None,
    },
    {
        "name": "9% Nickel Steel",
        "uns": "K81590",
        "common_name": "Steel9Ni",
        "family": "Specialty/Other",
        "description": (
            "Fe-9Ni cryogenic steel with DBTT below -196°C, tested by Charpy at -196°C. "
            "ASME SA-553 Type I approved for LNG storage tanks operating at -165°C."
        ),
        "yield_mpa": 585.0,
        "tensile_mpa": 690.0,
        "elong_pct": 20.0,
        "hardness_hv": 220.0,
        "elastic_gpa": 196.0,
        "poisson": 0.29,
        "density": 7850.0,
        "charpy_j": 100.0,
        "comp": {
            "C":  (0.0,  0.13, 0.10),
            "Mn": (0.0,  0.90, 0.60),
            "Si": (0.0,  0.40, 0.25),
            "Ni": (8.50, 9.50, 9.0),
            "P":  (0.0,  0.015, 0.008),
            "S":  (0.0,  0.015, 0.006),
        },
        "elevated": [
            (-196, 740.0, 830.0, 210.0),
            (-165, 710.0, 800.0, 208.0),
        ],
        "thermal": [],
        "standards": [
            ("ASME_SA553", "TypeI"),
        ],
        "asme_p_number": None,
    },
]

NONFERROUS_COUNT = len(NONFERROUS_DATA)
