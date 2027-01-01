"""Estimate PRA soil water capacity from the INRAE plate or the pinned original GeoTIFF."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile
import warnings

import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.warp import transform
import scipy.ndimage as ndi
from scipy.spatial import cKDTree
import shapely

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'web/public/data/soils.json'
PRA = ROOT / 'static/data/small-regions.json'
CACHE = ROOT / '.cache/soil/cart.png'
DOI = '10.15454/9IRARJ'
PLATE = ('https://cartograph-e.hub.inrae.fr/var/hub_internet_ces_theia_cns/storage/'
         'images/7/9/4/2/2497-1-fre-FR/2dabcb83e28b-ru_france_en.png')
PLATE_SHA = '96527397ddbd37123b71afabee83968b6b9b790d6a09f1f8376afc4f3abd61b5'
TIFF_PATH = CACHE.with_name('AWCr_mm_0_200.tif')
TIFF_URL = ('https://entrepot.recherche.data.gouv.fr/api/access/datafile/'
            ':persistentId?persistentId=doi:10.15454/9IRARJ/XFBF6W')
TIFF_MD5 = 'd3c9ef312fb66a208a63f275c1623900'  # Published checksum of AWCr_mm_0_200.tif.
# Fixed registration for this exact plate. Pixel edges in Lambert-93 metres.
GRID = rasterio.Affine(1281.74, 0, 100400, 0, -1279.86, 7111600)


def plate_path(offline):
    if not offline:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        data = subprocess.check_output(['curl', '-fsSL', '--max-time', '60', PLATE])
        if hashlib.sha256(data).hexdigest() != PLATE_SHA:
            raise ValueError('Carte INRAE modifiée. Revoir la légende et le calage géographique.')
        CACHE.write_bytes(data)
    if hashlib.sha256(CACHE.read_bytes()).hexdigest() != PLATE_SHA:
        raise ValueError('Version de carte INRAE incorrecte')
    return CACHE


def boundaries(crs):
    features = json.loads(PRA.read_bytes())['features']
    codes = [item['properties']['code_pra'] for item in features]
    if len(codes) != 714 or len(set(codes)) != len(codes):
        raise ValueError('Codes PRA modifiés')
    shapes = shapely.from_geojson([json.dumps(i['geometry']) for i in features])
    x, y = shapely.get_coordinates(shapes).T
    xy = np.column_stack(transform('EPSG:4326', crs, x, y))
    return codes, shapely.make_valid(shapely.set_coordinates(shapes, xy))


def largest(mask):
    """The plate omits Corsica. Keep only the contiguous mainland, not the legend."""
    labels, _ = ndi.label(mask, structure=np.ones((3, 3)))
    sizes = np.bincount(labels.flatten())
    if len(sizes) < 2:
        raise ValueError('Aucune emprise continentale reconnue')
    return ndi.binary_fill_holes(labels == 1 + np.argmax(sizes[1:]))


def decode(rgb):
    if rgb.shape != (778, 813, 3):
        raise ValueError('Dimensions de la carte INRAE inattendues')
    # Median across the central strip avoids ticks, labels and transition edges.
    palette = np.median(rgb[446:602, 35:60], axis=1)
    distance, index = cKDTree(palette).query(rgb)
    mainland = largest(distance <= 60)
    valid = (distance < 45) & ndi.binary_erosion(mainland)
    capacity = 400 * (602 - index - 446.5) / 157
    return np.where(valid, capacity, np.nan), mainland, distance


def zone_average(ids, values, n):
    valid = np.isfinite(values) & (ids > 0)
    count = np.bincount(ids[valid], minlength=n + 1)[1:]
    total = np.bincount(ids[valid], values[valid], minlength=n + 1)[1:]
    return count, total


def divide(num, den):
    return np.divide(num, den, out=np.full(len(num), np.nan), where=den > 0)


def summarize(codes, expected, count, total, sensitivity=None):
    zones = {}
    for i, code in enumerate(codes):
        coverage = count[i] / expected[i] if expected[i] else 0
        enough = count[i] >= 10 and coverage >= 0.5
        row = dict(ru=5 * round(float(total[i] / count[i]) / 5) if enough else None,
                   coverage=round(float(coverage), 3), n=int(count[i]))
        if sensitivity is not None:
            row['shift'] = int(np.ceil(sensitivity[i])) if enough and np.isfinite(sensitivity[i]) else None
        zones[code] = row
    return zones


def read_rgb(path):
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', rasterio.errors.NotGeoreferencedWarning)
        with rasterio.open(path) as src:
            return src.read([1, 2, 3]).transpose(1, 2, 0)


def registration(path):
    """Refit the axis-aligned transform and report boundary misalignment in pixels."""
    from scipy.optimize import least_squares

    values, mainland, distance = decode(read_rgb(path))
    codes, shapes = boundaries('EPSG:2154')
    mainland_shapes = shapes[[c[:2] not in ('2A', '2B') for c in codes]]
    left, bottom, right, top = shapely.total_bounds(mainland_shapes)
    # Start with the approximate width (766 px) and height (762 px) of the mainland.
    px, py = (right-left)/766, (top-bottom)/762
    grid = rasterio.Affine(px/4, 0, left, 0, -py/4, top)
    base = largest(rasterize(mainland_shapes, (3100, 3100), transform=grid))

    def edge(mask):
        return mask & ~ndi.binary_erosion(mask)

    y, x = (np.array(np.nonzero(edge(base))) + .5)/4
    field = ndi.distance_transform_edt(~edge(mainland))

    def residuals(params):
        sx, sy, dx, dy = params
        return ndi.map_coordinates(field, [y*sy + dy - .5, x*sx + dx - .5],
                                   order=1, mode='constant', cval=10)

    fit = least_squares(residuals, [1, 1, 0, 0], loss='soft_l1')
    sx, sy, dx, dy = fit.x
    print('Lambert-93 x0, y0, pas X, pas Y', left - dx*px/sx, top + dy*py/sy, px/sx, py/sy)
    print('Écart au contour en pixels, médiane et P95', np.percentile(fit.fun, [50, 95]))
    ids = mainland_ids(codes, shapes, values.shape)
    expected = np.bincount(ids.ravel(), minlength=len(codes)+1)[1:]
    count, total = zone_average(ids, values, len(codes))
    ns, sums = zone_average(ids, np.where(distance < 25, values, np.nan), len(codes))
    change = np.abs(divide(sums, ns) - divide(total, count))
    valid = (count >= 10) & (2*count >= expected)
    print('Seuil couleur 25 au lieu de 45, écart en mm médiane, P95 et max',
          np.percentile(change[valid], [50, 95, 100]))
    print('Écart de couleur >30 mm', [codes[i] for i in np.flatnonzero(valid & (change > 30))])


def mainland_ids(codes, shapes, size):
    return rasterize([(s, i+1) for i, s in enumerate(shapes)
                      if codes[i][:2] not in ('2A', '2B')],
                     size, transform=GRID, dtype='uint16')


def from_plate(path):
    values, mainland, distance = decode(read_rgb(path))
    codes, shapes = boundaries('EPSG:2154')
    n = len(codes)
    ids = mainland_ids(codes, shapes, values.shape)
    expected = np.bincount(ids.flatten(), minlength=n+1)[1:]
    count, total = zone_average(ids, values, n)
    overlap = ((ids > 0) & mainland).sum() / ((ids > 0) | mainland).sum()
    if overlap < 0.98:
        raise ValueError('Écart excessif entre carte INRAE et contours PRA')
    base = divide(total, count)
    offsets = []
    for dx, dy in [(2, 0), (-2, 0), (0, 2), (0, -2)]:
        shifted = ndi.shift(values, (dy, dx), order=0, cval=np.nan)
        ns, sums = zone_average(ids, shifted, n)
        offsets.append(np.abs(divide(sums, ns) - base))
    sensitivity = np.max(offsets, axis=0)
    zones = summarize(codes, expected, count, total, sensitivity)
    stats = dict(overlap=round(float(overlap), 4),
                 colorDistanceP95=round(float(np.percentile(distance[np.isfinite(values)], 95)), 1))
    return dict(method='plate', source=PLATE_SHA, doi=DOI, url=PLATE, diagnostics=stats, zones=zones)


def fetch_tiff():
    """Fetch the pinned product only on request, never install an HTTP error page."""
    if TIFF_PATH.exists():
        return TIFF_PATH  # from_tiff still verifies the full file
    TIFF_PATH.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=TIFF_PATH.parent, delete=False) as stream:
        tmp = Path(stream.name)
    try:
        subprocess.run(['curl', '-fsSL', '--max-time', '600', '--output', str(tmp), TIFF_URL],
                       check=True)
        with tmp.open('rb') as stream:
            if hashlib.file_digest(stream, 'md5').hexdigest() != TIFF_MD5:
                raise ValueError('Téléchargement INRAE incomplet ou modifié')
        tmp.replace(TIFF_PATH)
    finally:
        tmp.unlink(missing_ok=True)
    return TIFF_PATH


def from_tiff(path):
    """Read the exact total RU product, excluding soil fractions and per-layer rasters."""
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'md5').hexdigest() != TIFF_MD5:
            raise ValueError('Fichier différent du raster AWCr_mm_0_200.tif V1 publié')
    with path.open('rb') as stream:
        sha = hashlib.file_digest(stream, 'sha256').hexdigest()
    with rasterio.open(path) as src:
        if src.count != 1 or not src.crs or not src.crs.is_projected:
            raise ValueError('Le GeoTIFF doit contenir une bande projetée')
        if src.crs.linear_units_factor[1] != 1 or not all(80 <= abs(r) <= 100 for r in src.res):
            raise ValueError('La maille nominale du GeoTIFF doit être de 90 mètres')
        codes, shapes = boundaries(src.crs)
        n = len(codes)
        tree = shapely.STRtree(shapes)
        count = np.zeros(n, dtype=int)
        total = np.zeros(n)
        for y in range(0, src.height, 1024):
            for x in range(0, src.width, 1024):
                win = rasterio.windows.Window(x, y, min(1024, src.width-x), min(1024, src.height-y))
                indices = sorted(tree.query(shapely.box(*src.window_bounds(win))))
                if not indices:
                    continue
                values = src.read(1, window=win, masked=True).astype('float64').filled(np.nan)
                values[values < 0] = np.nan
                if np.any(values > 1500):
                    raise ValueError('Vérifier unités et masque de valeurs manquantes')
                ids = rasterize([(shapes[i], int(i)+1) for i in indices], values.shape,
                                transform=src.window_transform(win), dtype='uint16')
                ns, sums = zone_average(ids, values, n)
                count += ns
                total += sums
        expected = np.maximum(count, shapely.area(shapes) / abs(src.transform.determinant))
        zones = summarize(codes, expected, count, total)
        if sum(row['ru'] is not None for row in zones.values()) < 675:
            raise ValueError('Couverture insuffisante du GeoTIFF sur la France métropolitaine')
    return dict(method='geotiff', source=sha, doi=DOI, url='https://doi.org/'+DOI, zones=zones)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--offline', action='store_true', help='Relire le cache de la planche INRAE')
    source.add_argument('--download-tif', action='store_true', help='Charger le produit original à 90 m')
    source.add_argument('--tif', type=Path, help='Fichier original AWCr_mm_0_200.tif du DOI 10.15454/9IRARJ')
    parser.add_argument('--registration', action='store_true', help='Recalculer le calage de la planche')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--output', type=Path, default=OUT)
    args = parser.parse_args()
    if args.registration:
        if args.tif or args.download_tif or args.check:
            parser.error('--registration ne peut être combiné avec --tif ou --check')
        registration(plate_path(args.offline))
        return
    installed_tiff = args.output.exists() and json.loads(args.output.read_bytes()).get('method') == 'geotiff'
    if args.download_tif or (not args.tif and installed_tiff):
        try:
            args.tif = TIFF_PATH if args.offline else fetch_tiff()
        except (subprocess.CalledProcessError, ValueError) as error:
            raise SystemExit("GeoTIFF INRAE indisponible ou invalide. Le sol publié reste inchangé.") from error
    result = from_tiff(args.tif) if args.tif else from_plate(plate_path(args.offline))
    payload = (json.dumps(result, sort_keys=True, allow_nan=False, separators=(',', ':'))+'\n').encode()
    if args.check:
        if args.output.read_bytes() != payload:
            raise SystemExit(f'Différence dans {args.output}')
    else:
        args.output.parent.mkdir(exist_ok=True, parents=True)
        with NamedTemporaryFile(dir=args.output.parent, delete=False) as tmp:
            tmp.write(payload)
        Path(tmp.name).chmod(0o644)
        Path(tmp.name).replace(args.output)
    rows = result['zones'].values()
    print(f"{result['method']} · {sum(r['ru'] is not None for r in rows)} PRA sur {len(rows)}")


if __name__ == '__main__':
    main()
