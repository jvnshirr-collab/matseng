"""
MatSEng custom exception hierarchy.
All application exceptions derive from MatSEngError.
"""


class MatSEngError(Exception):
    """Base exception for all MatSEng errors."""
    def __init__(self, message: str, code: str = "MATSENG_ERROR"):
        super().__init__(message)
        self.message = message
        self.code = code

    def __str__(self):
        return f"[{self.code}] {self.message}"


class MaterialNotFoundError(MatSEngError):
    def __init__(self, material: str):
        super().__init__(f"Material not found: {material}", "MATERIAL_NOT_FOUND")
        self.material = material


class InvalidInputError(MatSEngError):
    def __init__(self, message: str):
        super().__init__(message, "INVALID_INPUT")


class CalculationError(MatSEngError):
    def __init__(self, message: str):
        super().__init__(message, "CALCULATION_ERROR")


class DatabaseError(MatSEngError):
    def __init__(self, message: str):
        super().__init__(message, "DATABASE_ERROR")


class StandardNotFoundError(MatSEngError):
    def __init__(self, standard: str):
        super().__init__(f"Standard not found: {standard}", "STANDARD_NOT_FOUND")
        self.standard = standard


class UnitConversionError(MatSEngError):
    def __init__(self, from_unit: str, to_unit: str):
        super().__init__(
            f"Cannot convert from '{from_unit}' to '{to_unit}'",
            "UNIT_CONVERSION_ERROR",
        )


class ComplianceError(MatSEngError):
    def __init__(self, message: str):
        super().__init__(message, "COMPLIANCE_ERROR")


class ConfigurationError(MatSEngError):
    def __init__(self, message: str):
        super().__init__(message, "CONFIGURATION_ERROR")
