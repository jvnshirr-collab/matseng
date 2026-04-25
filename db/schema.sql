-- MatSEng Database Schema (reference only — ORM handles creation)

CREATE TABLE IF NOT EXISTS material_families (
    id INTEGER PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS materials (
    id INTEGER PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    uns_number VARCHAR(20) UNIQUE,
    common_name VARCHAR(100),
    family_id INTEGER REFERENCES material_families(id),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS mechanical_properties (
    id INTEGER PRIMARY KEY,
    material_id INTEGER NOT NULL REFERENCES materials(id),
    condition VARCHAR(100) DEFAULT 'RT',
    yield_strength_mpa REAL,
    tensile_strength_mpa REAL,
    elongation_pct REAL,
    reduction_area_pct REAL,
    hardness_hv REAL,
    elastic_modulus_gpa REAL,
    poisson_ratio REAL,
    density_kg_m3 REAL,
    charpy_j REAL,
    UNIQUE(material_id, condition)
);

CREATE TABLE IF NOT EXISTS thermal_properties (
    id INTEGER PRIMARY KEY,
    material_id INTEGER NOT NULL REFERENCES materials(id),
    temp_c REAL NOT NULL,
    conductivity_w_mk REAL,
    expansion_per_c REAL,
    specific_heat_j_kgk REAL,
    UNIQUE(material_id, temp_c)
);

CREATE TABLE IF NOT EXISTS chemical_compositions (
    id INTEGER PRIMARY KEY,
    material_id INTEGER NOT NULL REFERENCES materials(id),
    element VARCHAR(10) NOT NULL,
    min_pct REAL,
    max_pct REAL,
    nominal_pct REAL,
    UNIQUE(material_id, element)
);

CREATE TABLE IF NOT EXISTS standard_references (
    id INTEGER PRIMARY KEY,
    material_id INTEGER NOT NULL REFERENCES materials(id),
    standard_key VARCHAR(100) NOT NULL,
    grade VARCHAR(50),
    notes TEXT
);

CREATE TABLE IF NOT EXISTS test_conditions (
    id INTEGER PRIMARY KEY,
    material_id INTEGER NOT NULL REFERENCES materials(id),
    test_type VARCHAR(50),
    temperature_c REAL,
    strain_rate REAL,
    result_value REAL,
    result_unit VARCHAR(30),
    notes TEXT
);

CREATE TABLE IF NOT EXISTS phase_diagram_points (
    id INTEGER PRIMARY KEY,
    system VARCHAR(20) NOT NULL,
    composition_pct REAL NOT NULL,
    temperature_c REAL NOT NULL,
    phase_region VARCHAR(100) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_materials_uns ON materials(uns_number);
CREATE INDEX IF NOT EXISTS idx_mech_material ON mechanical_properties(material_id);
CREATE INDEX IF NOT EXISTS idx_thermal_material ON thermal_properties(material_id);
CREATE INDEX IF NOT EXISTS idx_chem_material ON chemical_compositions(material_id);
