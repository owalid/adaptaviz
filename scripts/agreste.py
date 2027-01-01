"""Extrait les rendements départementaux de la SAA Agreste. Voir docs/agreste.md."""

import argparse
import csv
import hashlib
import io
import math
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data/agreste.csv"
IRRIGATION = ROOT / "data/mais-irrigation.csv"
QUALITY = ROOT / "data/agreste-quality.csv"
URL = (
    "https://agreste.agriculture.gouv.fr/agreste-web/download/publication/publie/"
    "SAA-SeriesLongues/S%C3%A9riesLongues_2010-2025_DonneesDefintives-"
    "D%C3%A9partementalesR%C3%A9gionales.zip"
)
SHA256 = "31d722a75458addfabdea1512068c006eb2c4807f00c92546cf9842a494669f0"
WORKBOOK = "SAA_2010-2025_definitives_donnees_departementales_AGRESTE.xlsx"
YEARS = range(2010, 2026)
# This release covers mainland France and Corsica, excluding Paris.
DEPS = {f"{i:02}" for i in range(1, 96) if i not in (20, 75)} | {"2A", "2B"}

# One published total or several disjoint items per EcoCrop species.
# Key = worksheet file number in this particular edition of the XLSX archive.
SHEETS = {
    1: {  # COP
        "ble-tendre": ("03 - Total blé tendre (01 + 02)",),
        "ble-dur": ("06 - Total blé dur (04 + 05)",),
        "seigle": ("07 - Seigle",),
        "orge": ("10 - Total orge et escourgeon (08 + 09)",),
        "avoine": ("13 - Total avoine (11 + 12)",),
        "mais": ("14 - Maïs grain irrigué", "15 - Maïs grain non irrigué"),
        "sorgho": ("19 - Sorgho grain",),
        "riz": ("26 - Total riz (24 + 25)",),
        "colza": ("31 - Total colza grain et navette (29 + 30)",),
        "tournesol": ("32 - Tournesol",),
        "soja": ("33 - Soja",),
        "lin": ("34 - Lin oléagineux",),
        "feve": ("38 - Féveroles et fèves",),
        "haricot": ("39 - Haricots secs (y compris semences)",),
        "lentille": ("40 - Lentilles (y compris semences)",),
        "pois": ("41 - Pois protéagineux",),
        "pois-chiche": ("43 - Pois chiches (y compris semences)",),
    },
    4: {"pomme-de-terre": ("07 - Pommes de terre (01 + … + 05)",)},  # PDT
    5: {  # LEG
        "chou-fleur": ("04 - Choux-fleurs",),
        "epinard": ("11 - Epinards",),
        "tomate": ("38 - Tomates plein air pour le frais", "39 - Tomates plein air pour l'industrie"),
        "carotte": ("46 - Total carottes (44 + 45)",),
        "oignon": ("50 - Oignon blanc", "51 - Oignon de couleur"),
    },
}


def rows(book, sheet, strings):
    """Read the three tabular sheets without requiring Excel or a dataframe library."""
    with book.open(f"xl/worksheets/sheet{sheet}.xml") as src:
        for _, row in ET.iterparse(src):
            if not row.tag.endswith("}row"):
                continue
            cells = {}
            for cell in row:
                key = cell.attrib["r"].rstrip("0123456789")
                value = cell.findtext("{*}v")
                cells[key] = strings[int(value)] if cell.get("t") == "s" else value
            row.clear()
            yield cells


def index_sheet(source, crops):
    wanted = {label for labels in crops.values() for label in labels}
    header = next((row for row in source if row.get("B") == "LIB_DEP"), {})
    if header.get("C") != "LIB_SAA" or header.get("D") != "STATUT_QUALITE":
        raise ValueError("En-tête SAA inconnu")
    columns = {v: k for k, v in header.items()}
    fields = {year: [columns[f"{p}_{year}"] for p in ("SURF", "REND", "PROD")] for year in YEARS}
    indexed, quality = {}, {}
    for row in source:
        label = row.get("C")
        code = (row.get("B") or "").split(" - ")[0]
        if label not in wanted or not code.startswith("0") or code[1:] not in DEPS:
            continue
        key = code[1:], label
        if key in indexed:
            raise ValueError(f"Doublon Agreste {key}")
        indexed[key] = {year: tuple(row.get(k) for k in keys) for year, keys in fields.items()}
        quality[key] = row.get("D")
    if len(indexed) != len(DEPS) * len(wanted):
        raise ValueError("Départements ou libellés SAA manquants")
    return indexed, quality


def combine(parts):
    """Preserve reported yields. For disjoint items, use total production / total area."""
    total_area = total_production = 0
    split = []
    for area, reported, production in parts:
        if area is None or production is None:
            return None
        area, production = int(area), float(production)
        if area < 0 or not math.isfinite(production) or production < 0:
            raise ValueError("Surface ou production SAA invalide")
        if area == 0:
            if production > 0:  # Inconsistent irrigation split for Hauts-de-France in 2025.
                return None
            split.append(None)
            continue
        if reported is None:
            return None
        value = float(reported)
        if not math.isfinite(value) or value < 0:
            raise ValueError("Rendement SAA invalide")
        # Published yields may be rounded independently of total production.
        if abs(production / area - value) > 0.01 * value:
            raise ValueError("Rendement SAA incompatible avec la production et la surface")
        split.append((value, area))
        total_area += area
        total_production += production
    if not total_area:
        return None
    value = split[0][0] if len(parts) == 1 else round(total_production / total_area, 4)
    return value, total_area, split


def group_quality(statuses, split):
    """Conservative local rule for composites, never infer an absent status."""
    used = [q for q, part in zip(statuses, split, strict=True) if part]
    return max(used) if used and all(q in ("1", "2", "3") for q in used) else ""


def encode(rows, header):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(sorted(rows))
    return buf.getvalue()


def generate(data):
    digest = hashlib.sha256(data).hexdigest()
    if digest != SHA256:
        raise ValueError(f"Archive SAA inattendue. Contrôler la source. SHA-256 reçu : {digest}")
    observations, irrigation, quality = [], [], []
    with ZipFile(io.BytesIO(data)) as archive, ZipFile(io.BytesIO(archive.read(WORKBOOK))) as book:
        strings = ["".join(s.itertext()) for s in ET.fromstring(book.read("xl/sharedStrings.xml"))]
        for sheet, crops in SHEETS.items():
            index, statuses = index_sheet(rows(book, sheet, strings), crops)
            for dep in DEPS:
                for year in YEARS:
                    for crop, labels in crops.items():
                        result = combine([index[dep, label][year] for label in labels])
                        if result is None:
                            continue
                        value, area, split = result
                        observations.append((dep, year, crop, value, area))
                        if year == YEARS[-1]:
                            quality.append((dep, crop, group_quality(
                                [statuses[dep, label] for label in labels], split
                            )))
                        if crop == "mais":
                            for status, item in zip(("oui", "non"), split, strict=True):
                                if item:
                                    irrigation.append((dep, year, status, *item))
    return {
        OUTPUT: encode(observations, ("dep", "year", "crop", "yield_q_ha", "area_ha")),
        IRRIGATION: encode(irrigation, ("dep", "year", "irrigation", "yield_q_ha", "area_ha")),
        QUALITY: encode(quality, ("dep", "crop", f"quality_{YEARS[-1]}")),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="copie locale de l’archive ZIP de référence")
    parser.add_argument("--check", action="store_true", help="contrôler les CSV sans les modifier")
    args = parser.parse_args()
    data = args.source.read_bytes() if args.source else subprocess.check_output(
        ["curl", "-fsSL", "--retry", "2", "--max-time", "120", URL]
    )
    outputs = generate(data)
    for path, csv_text in outputs.items():
        if args.check:
            if not path.exists() or path.read_bytes() != csv_text.encode():
                raise SystemExit(f"{path.name} diffère de la source. Relancer sans --check.")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=path.parent) as folder:
                temp = Path(folder) / path.name
                temp.write_text(csv_text, encoding="utf-8", newline="")
                temp.replace(path)
        print(f"{path.name} — {len(csv_text.splitlines()) - 1} observations")


if __name__ == "__main__":
    main()
