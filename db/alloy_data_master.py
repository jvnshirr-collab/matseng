"""
Master alloy data — combines all chunk modules.
Chunk files: alloy_data_steels, alloy_data_ss, alloy_data_nonferrous
"""
try:
    from db.alloy_data_steels import STEELS_DATA
except ImportError:
    STEELS_DATA = []

try:
    from db.alloy_data_ss import SS_DATA
except ImportError:
    SS_DATA = []

try:
    from db.alloy_data_nonferrous import NONFERROUS_DATA
except ImportError:
    NONFERROUS_DATA = []

ALLOY_DATA = STEELS_DATA + SS_DATA + NONFERROUS_DATA
ALLOY_COUNT = len(ALLOY_DATA)

if __name__ == "__main__":
    print(f"Total alloy records: {ALLOY_COUNT}")
    families: dict[str, int] = {}
    for a in ALLOY_DATA:
        f = a.get("family", "Unknown")
        families[f] = families.get(f, 0) + 1
    for f, n in sorted(families.items()):
        print(f"  {f}: {n}")
