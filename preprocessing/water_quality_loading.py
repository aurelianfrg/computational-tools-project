"""
Loads water quality data and translates the column names to English.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "water_quality"
YEAR = 2025

COM_COLUMNS = {
    "inseecommune": "commune_insee_code",
    "nomcommune": "commune_name",
    "quartier": "neighborhood",
    "cdreseau": "network_code",
    "nomreseau": "network_name",
    "debutalim": "supply_start_date",
}

PLV_COLUMNS = {
    "cddept": "department_code",
    "cdreseau": "network_code",
    "inseecommuneprinc": "main_commune_insee_code",
    "nomcommuneprinc": "main_commune_name",
    "cdreseauamont": "upstream_network_code",
    "nomreseauamont": "upstream_network_name",
    "pourcentdebit": "flow_percentage",
    "referenceprel": "sampling_reference",
    "dateprel": "sampling_date",
    "heureprel": "sampling_time",
    "conclusionprel": "sampling_conclusion",
    "ugelib": "management_unit_name",
    "distrlib": "distribution_operator_name",
    "moalib": "project_owner_name",
    "plvconformitebacterio": "bacteriological_compliance",
    "plvconformitechimique": "chemical_compliance",
    "plvconformitereferencebact": "bacteriological_reference_compliance",
    "plvconformitereferencechim": "chemical_reference_compliance",
}

RESULT_COLUMNS = {
    "cddept": "department_code",
    "referenceprel": "sampling_reference",
    "cdparametresiseeaux": "water_parameter_code",   
    "cdparametre": "sandre_parameter_code",          
    "libmajparametre": "parameter_name",
    "libminparametre": "parameter_name_lower",
    "libwebparametre": "parameter_name_web",
    "qualitparam": "parameter_quality_class",         
    "insituana": "analysis_location",                 
    "rqana": "raw_result",                            
    "cdunitereferencesiseeaux": "reference_unit",     
    "cdunitereference": "reference_unit_code",        
    "limitequal": "quality_limit",                    
    "refqual": "quality_reference_value",            
    "valtraduite": "numeric_value",                   
    "casparam": "cas_number",
    "referenceanl": "analysis_reference",
}


COM_DTYPES = {"inseecommune": str, "cdreseau": str}

PLV_DTYPES = {
    "cddept": str,
    "cdreseau": str,
    "inseecommuneprinc": str,
    "cdreseauamont": str,
    "referenceprel": str,
}

RESULT_DTYPES = {
    "cddept": "category",
    "referenceprel": str,
    "cdparametresiseeaux": "category",
    "cdparametre": "category",
    "libmajparametre": "category",
    "libminparametre": "category",
    "libwebparametre": "category",
    "qualitparam": "category",
    "insituana": "category",
    "rqana": str,
    "cdunitereferencesiseeaux": "category",
    "cdunitereference": "category",
    "limitequal": "category",
    "refqual": "category",
    "valtraduite": str,          
    "casparam": "category",
    "referenceanl": str,
}


def _load(filename, mapping, dtypes, columns=None, date_columns=()):
    """Loads the file and translates column names to English"""
    if columns is not None:
        reverse = {new: old for old, new in mapping.items()}
        unknown = [c for c in columns if c not in reverse]
        if unknown:
            raise ValueError(f"Nieznane kolumny: {unknown}")
        usecols = [reverse[c] for c in columns]
    else:
        usecols = None

    df = pd.read_csv(DATA_DIR / filename, sep=",", usecols=usecols, dtype=dtypes)
    df = df.rename(columns=mapping)

    for col in date_columns:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def load_com(year=YEAR, columns=None):
    return _load(f"DIS_COM_UDI_{year}.txt", COM_COLUMNS, COM_DTYPES,
                 columns, date_columns=["supply_start_date"])


def load_plv(year=YEAR, columns=None):
    return _load(f"DIS_PLV_{year}.txt", PLV_COLUMNS, PLV_DTYPES,
                 columns, date_columns=["sampling_date"])


def load_result(year=YEAR, columns=None):
    df = _load(f"DIS_RESULT_{year}.txt", RESULT_COLUMNS, RESULT_DTYPES, columns)
    if "numeric_value" in df.columns:
        df["numeric_value"] = pd.to_numeric(df["numeric_value"], errors="coerce")
    return df


if __name__ == "__main__":
    for name, df in [
        ("COM", load_com()),
        ("PLV", load_plv()),
        ("RESULT", load_result(columns=["sampling_reference", "water_parameter_code",
                                        "numeric_value"])),
    ]:
        print(f"{name}: {df.shape[0]:,} wierszy, kolumny: {list(df.columns)}")