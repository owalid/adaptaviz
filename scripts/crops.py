"""Rebuild Adaptaviz crop envelopes from the FAO EcoCrop snapshot. See docs/cultures.md."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "web/public/data/crops.json"
REVISION = "ea43ecd418fd1a1ea08d32c7dce64b7fae02dec4"
URL = f"https://raw.githubusercontent.com/OpenCLIM/ecocrop/{REVISION}/EcoCrop_DB.csv"
SHA256 = "4187e8846336e185c4583165211c5981855e95adfbefd897bd2bd481de48d106"
DATASHEET = "https://ecocrop.apps.fao.org/ecocrop/srv/en/dataSheet?id="

# EcoPort code → stable key, display name, use group, expected source taxon.
CROPS = {
    2114: ("ble-tendre", "Blé tendre", "Céréale", "Triticum aestivum"),
    10582: ("ble-dur", "Blé dur", "Céréale", "Triticum durum"),
    10579: ("ble-compact", "Blé compact", "Céréale", "Triticum compactum"),
    2175: ("mais", "Maïs", "Céréale", "Zea mays"),
    1232: ("orge", "Orge", "Céréale", "Hordeum vulgare"),
    1929: ("seigle", "Seigle", "Céréale", "Secale cereale"),
    481: ("avoine", "Avoine", "Céréale", "Avena sativa"),
    48747: ("sorgho", "Sorgho", "Céréale", "Sorghum bicolor"),
    1574: ("riz", "Riz", "Céréale", "Oryza sativa"),
    2285: ("sarrasin", "Sarrasin", "Céréale", "Fagopyrum esculentum"),
    1150: ("soja", "Soja", "Légumineuse", "Glycine max"),
    1721: ("pois", "Pois", "Légumineuse", "Pisum sativum"),
    2479: ("pois-chiche", "Pois chiche", "Légumineuse", "Cicer arietinum"),
    2146: ("feve", "Fève", "Légumineuse", "Vicia faba"),
    1668: ("haricot", "Haricot", "Légumineuse", "Phaseolus vulgaris"),
    7209: ("lentille", "Lentille", "Légumineuse", "Lens culinaris"),
    549: ("colza", "Colza", "Oléagineux", "Brassica napus"),
    1191: ("tournesol", "Tournesol", "Oléagineux", "Helianthus annuus"),
    7336: ("lin", "Lin", "Oléagineux", "Linum usitatissimum"),
    1971: ("pomme-de-terre", "Pomme de terre", "Légume", "Solanum tuberosum"),
    871: ("carotte", "Carotte", "Légume", "Daucus carota"),
    1379: ("tomate", "Tomate", "Légume", "Lycopersicon esculentum"),
    364: ("oignon", "Oignon", "Légume", "Allium cepa"),
    1997: ("epinard", "Épinard", "Légume", "Spinacia oleracea"),
    553: ("chou-fleur", "Chou-fleur", "Légume", "Brassica oleracea var. botrytis"),
    1547: ("basilic", "Basilic", "Autre", "Ocimum basilicum"),
}


def soil_ph(row):
    """Keep unknown pH distinct from any measured or limiting value."""
    values = [row[k] for k in ("PHMIN", "PHOPMN", "PHOPMX", "PHMAX")]
    if any(v in (None, "", "NA") for v in values):
        return None
    a, b, c, d = map(float, values)
    if not 0 <= a < b <= c < d <= 14:
        raise ValueError(f"{row['ScientificName']} : seuils de pH incohérents {values}")
    return [a, b, c, d]


def extract(rows):
    """Reject missing records, ID collisions, unexpected species and unusable envelopes."""
    selected = {}
    for row in rows:
        code = int(row["EcoPortCode"])
        slug, name, family, latin = CROPS[code]
        if code in selected or row["ScientificName"].strip() != latin:
            raise ValueError(f"{name} : identité EcoPort {code} incohérente ou répétée")

        temp = [int(row[k]) for k in ("TMIN", "TOPMN", "TOPMX", "TMAX")]
        rain = [int(row[k]) for k in ("RMIN", "ROPMN", "ROPMX", "RMAX")]
        for values, low, high in ((temp, -50, 60), (rain, 0, 15000)):
            a, b, c, d = values
            if not low <= a < b <= c < d <= high:
                raise ValueError(f"{name} : seuils incohérents {values}")
        start, end = int(row["GMIN"]), int(row["GMAX"])
        if not 1 <= start <= end <= 365:
            raise ValueError(f"{name} : cycle incohérent de {start} à {end} jours")

        selected[code] = {
            "id": slug,
            "name": name,
            "latin": latin,
            "family": family,
            "temp": temp,
            "rain": rain,
            "ph": soil_ph(row),
            "months": max(1, round((start + end) / 2 * 12 / 365)),
            "source": f"{DATASHEET}{code}",
        }
    missing = CROPS.keys() - selected.keys()
    if missing:
        raise ValueError(f"Fiches EcoPort manquantes : {sorted(missing)}")
    return [selected[code] for code in CROPS]


def download(url):
    return subprocess.check_output(["curl", "-fsS", "--max-time", "60", "--retry", "2", url])


def check_sheet(row, html):
    """Check the numeric fields without trusting changes in live HTML for publication."""
    sheet = re.sub(r"\s+", " ", html)
    if f"<h2>{row['ScientificName']}</h2>" not in sheet:
        raise ValueError(f"Taxon ou présentation modifiée pour EcoPort {row['EcoPortCode']}")
    for label, keys in (
        ("Temperat. requir.", ("TOPMN", "TOPMX", "TMIN", "TMAX")),
        ("Rainfall (annual)", ("ROPMN", "ROPMX", "RMIN", "RMAX")),
        ("Soil PH", ("PHOPMN", "PHOPMX", "PHMIN", "PHMAX")),
        ("Crop cycle", ("GMIN", "GMAX")),
    ):
        if label == "Soil PH" and soil_ph(row) is None:
            continue
        section = sheet.partition(f"<th>{label}</th>")[2].split("</tr>", 1)[0]
        found = re.findall(r"<td>\s*(-?\d+(?:\.\d+)?)\s*</td>", section)[:len(keys)]
        if list(map(float, found)) != [float(row[key]) for key in keys]:
            raise ValueError(f"{row['ScientificName']} : vérifier la rubrique FAO « {label} »")


def generate(data, verify_fao=False):
    digest = hashlib.sha256(data).hexdigest()
    if digest != SHA256:
        raise ValueError(f"Export EcoCrop inattendu, contrôler la source. SHA-256 reçu : {digest}")
    reader = csv.DictReader(io.StringIO(data.decode("cp1252"), newline=""))
    rows = [row for row in reader if int(row["EcoPortCode"]) in CROPS]
    crops = extract(rows)
    if verify_fao:
        for row in rows:
            page = download(DATASHEET + row["EcoPortCode"])
            check_sheet(row, page.decode("utf-8"))
    # Keep one complete crop per line to make reviews of threshold changes easy.
    lines = [json.dumps(crop, ensure_ascii=False) for crop in crops]
    return "[\n  " + ",\n  ".join(lines) + "\n]\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="copie locale de l’export EcoCrop de référence")
    parser.add_argument("--check", action="store_true", help="vérifier le catalogue sans le modifier")
    parser.add_argument("--verify-fao", action="store_true", help="comparer aussi aux fiches en ligne de la FAO")
    args = parser.parse_args()
    data = args.csv.read_bytes() if args.csv else download(URL)
    result = generate(data, args.verify_fao)
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != result:
            raise SystemExit("Catalogue différent de la source. Relancer sans --check pour le régénérer.")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=OUTPUT.parent) as folder:
            path = Path(folder) / OUTPUT.name
            path.write_text(result, encoding="utf-8")
            path.replace(OUTPUT)
    print(f"EcoCrop {REVISION[:7]} — {len(CROPS)} cultures vérifiées.")


if __name__ == "__main__":
    main()
