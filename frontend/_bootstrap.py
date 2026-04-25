"""Shared path bootstrap used by every page in frontend/pages."""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)           # matseng/
_PARENT = os.path.dirname(_ROOT)         # super cool materials eng app/
for _p in (_ROOT, _PARENT):
    if _p not in sys.path:
        sys.path.insert(0, _p)
