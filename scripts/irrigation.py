"""Agreste PK GC 2017/2021, irrigation uniquement. Voir docs/irrigation.md."""
import argparse
from csv import DictReader
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree as ET
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache/irrigation"
OUTPUT = ROOT / "web/public/data/irrigation.json"
AGRESTE = "https://agreste.agriculture.gouv.fr/agreste-web"
PUBLIC = AGRESTE + "/download/publication/publie"
INSEE = "https://www.insee.fr/fr/statistiques/fichier/2560698"
SOURCES = {
    "fr2017.ods": (
        PUBLIC + "/Chd2009/cc2020-9_donn%C3%A9es_global_g%C3%A9n%C3%A9ral.ods",
        "bf64b803e3d275047d76578f7c04964ba9226a0671ea39f53afe508e1352916a",
    ),
    "regions2017.zip": (
        PUBLIC + "/Chd2009/C%26D_2020-9_donn%C3%A9es_global_r%C3%A9gional.zip",
        "2b3a6303e1edcf2e8ea624bb42360d2cf30f7615311d6c4a07dbd38af89f972a",
    ),
    "fr2021.xlsx": (
        PUBLIC + "/Chd2413/cd2024-13_DonneesGlobalesPKGC-HorsCanne.xlsx",
        "920350092cf71107be0b3cd6f822e1edd5264c58bfce5f6c74e53c4cb4308cf2",
    ),
    "depts2015.zip": (
        INSEE + "/depts2015-txt.zip",
        "67ad93d56606e2b48e3560ca35de70abaea1ed267feb5519204daa0a2cdbc1f6",
    ),
    "reg2015.zip": (
        INSEE + "/reg2015-txt.zip",
        "f943f206fbc4d2d2766738a66169e3788a0c1e42b9fbed637d728fc6c76ba227",
    ),
}
# Never merge winter/spring or grain/silage series without their weights.
CROPS = {
    "Blé tendre": "ble-tendre", "Blé dur": "ble-dur", "Orge": "orge",
    "Colza": "colza", "Tournesol": "tournesol", "Pois protéagineux": "pois",
    "Maïs grain": "mais", "Pomme de terre": "pomme-de-terre",
    "Féverole": "feve", "Soja": "soja", "Lin Oléagineux": "lin", "Sorgho": "sorgho",
}


def source(name, offline):
    url, digest = SOURCES[name]
    path = CACHE / name
    data = path.read_bytes() if offline else subprocess.check_output(
        ["curl", "-fsSL", "--max-time", "75", "--retry", "3", url])
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Vérifier la révision du fichier {name} avant de l'utiliser")
    if not offline:
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return ZipFile(BytesIO(data))


def departments(files):
    """The regional workbook uses the former 22-region classification."""
    def rows(name):
        raw = files[name + ".zip"].read(name + ".txt").decode("cp1252")
        return DictReader(StringIO(raw), delimiter="\t")
    names = {row["REGION"]: row["NCCENR"] for row in rows("reg2015")}
    index = {r["DEP"]: names[r["REGION"]] for r in rows("depts2015") if len(r["DEP"]) == 2}
    if len(index) != 96 or len(set(index.values())) != 22:
        raise ValueError("Couverture métropolitaine incomplète dans le COG 2015")
    return index


def ods_rows(archive, width):
    root = ET.fromstring(archive.read("content.xml"))
    table = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
    office = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
    sheet, = [t for t in root.iter(f"{{{table}}}table")
              if t.get(f"{{{table}}}name") == "Irrigation"]
    for row in sheet.iter(f"{{{table}}}table-row"):
        fields = []
        for cell in row:
            # ODS displays the percent with fewer decimals than the numeric cell.
            value = cell.get(f"{{{office}}}value", "".join(cell.itertext()).strip())
            repeat = int(cell.get(f"{{{table}}}number-columns-repeated", "1"))
            fields.extend([value] * min(repeat, width - len(fields)))
            if len(fields) == width:
                break
        yield fields


def xlsx_rows(archive):
    book = ET.fromstring(archive.read("xl/workbook.xml"))
    if book.findall(".//{*}sheet")[12].get("name") != "Irrigation":
        raise ValueError("Onglet Irrigation déplacé")
    strings = ["".join(el.itertext()) for el in ET.fromstring(archive.read("xl/sharedStrings.xml"))]
    sheet = ET.fromstring(archive.read("xl/worksheets/sheet13.xml"))
    for row in sheet.iterfind(".//{*}row"):
        fields = {}
        for cell in row.findall("{*}c"):
            raw = cell.findtext("{*}v", "")
            fields[cell.get("r")] = strings[int(raw)] if cell.get("t") == "s" else raw
        yield [fields.get(col + row.get("r"), "") for col in "ABCD"]


def indicators(share, passes, mm):
    def number(value, upper):
        if value in ("ns", "nd", ""):
            return None
        n = float(value)
        if not 0 <= n <= upper:
            raise ValueError(f"Valeur d’irrigation incohérente {value}")
        return int(n) if n.is_integer() else n

    result = dict(share=number(share, 100), passes=number(passes, 100), mm=number(mm, 2000))
    if result["share"] is None or (result["mm"] is None) != (result["passes"] is None):
        raise ValueError("Indicateurs d’irrigation incomplets")
    return result


def survey(rows, year, regional=False):
    """Read only the first table, stopping before equipment and access figures."""
    result = {}
    headings = False
    for row in rows:
        if not row:
            continue
        if row[0] == "Espèce":
            if headings:
                break
            if (len(row) != (5 if regional else 4)
                    or not row[-3].startswith("Parcelle irriguée")
                    or not row[-2].startswith("Nombre moyen de passages")
                    or not row[-1].startswith("Apport total moyen")
                    or regional and row[1] != "Région (avant 2016)"):
                raise ValueError("Colonnes d’irrigation inattendues")
            headings = True
            continue
        if row[0].startswith("Source"):
            break
        if not headings or not row[0]:
            continue
        label = row[0].split("-", 1)[-1] if regional else row[0]
        if label not in CROPS:
            continue
        key = CROPS[label]
        dest = result.setdefault(row[1], {}) if regional else result
        if key in dest:
            raise ValueError(f"Doublon {row[:2]}")
        dest[key] = indicators(*row[-3:])
    present = {key for region in result.values() for key in region} if regional else set(result)
    if present != set(CROPS.values()) - ({"orge"} if year == 2021 else {"sorgho"}):
        raise ValueError(f"Couverture des espèces à revoir pour {year}")
    return result


def generate(offline):
    files = {name: source(name, offline) for name in SOURCES}
    dep = departments(files)
    national = survey(ods_rows(files["fr2017.ods"], 4), 2017)
    regional = ZipFile(BytesIO(files["regions2017.zip"].read("Irrigation_reg.ods")))
    regions = survey(ods_rows(regional, 5), 2017, regional=True)
    if set(regions) - set(dep.values()):
        raise ValueError("Région d’enquête absente du COG 2015")
    recent = survey(xlsx_rows(files["fr2021.xlsx"]), 2021)
    output = dict(
        year=2021, source=AGRESTE + "/disaron/Chd2413/detail/", crops=recent,
        history=dict(year=2017, source=AGRESTE + "/disaron/Chd2009/detail/",
                     crops=national, regions=regions, departments=dep),
    )
    return (json.dumps(output, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Relire les fichiers du cache")
    parser.add_argument("--check", action="store_true", help="Comparer sans réécrire la publication")
    args = parser.parse_args()
    content = generate(args.offline)
    if args.check:
        if OUTPUT.read_bytes() != content:
            raise SystemExit(f"Écart avec {OUTPUT}")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=OUTPUT.parent, delete=False) as tmp:
            tmp.write(content)
        Path(tmp.name).chmod(0o644)
        Path(tmp.name).replace(OUTPUT)
    print(f"{OUTPUT.name} · SHA-256 {sha256(content).hexdigest()}")


if __name__ == "__main__":
    main()
