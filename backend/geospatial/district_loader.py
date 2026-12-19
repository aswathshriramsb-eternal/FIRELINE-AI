"""Multi-scale Nilgiris District geospatial loader & tile/feature cache.

Acquires and caches offline-ready real OpenStreetMap + Copernicus DEM GLO-30 + ESA WorldCover 2021
data for the entire Nilgiris district (Tamil Nadu, India):
- District administrative boundary polygon (OSM relation)
- Towns, villages, hamlets (OSM place=town/village/city)
- Major & local roads (OSM highway=trunk/primary/secondary/tertiary/residential/unclassified)
- Rivers, streams, reservoirs/lakes (OSM waterway=river/stream, natural=water)
- Accommodations: hotels, resorts, guest houses, homestays/chalets (OSM tourism=hotel/guest_house/chalet/hostel)
- Tiled DEM & WorldCover clips covering the full district bounding box
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from pyproj import Transformer
from rasterio.merge import merge
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject
from rasterio.windows import from_bounds
from shapely.geometry import Polygon, mapping, shape
from shapely.ops import linemerge, unary_union

from backend.core.config import ROOT_DIR
from backend.geospatial.coordinate_transform import CRS_UTM43N, CRS_WGS84

DISTRICT_RAW_DIR = ROOT_DIR / "data" / "raw" / "nilgiris_district"
DISTRICT_PROC_DIR = ROOT_DIR / "data" / "processed" / "nilgiris_district"
OVERPASS_MIRRORS = [
    "https://overpass.private.coffee/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
]

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

COPERNICUS_TILES = [
    "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N11_00_E076_00_DEM/Copernicus_DSM_COG_10_N11_00_E076_00_DEM.tif",
    "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N11_00_E077_00_DEM/Copernicus_DSM_COG_10_N11_00_E077_00_DEM.tif",
]
ESA_WC_URL = (
    "https://esa-worldcover.s3.eu-central-1.amazonaws.com/"
    "v200/2021/map/ESA_WorldCover_10m_2021_v200_N09E075_Map.tif"
)


def _overpass_query(query: str, dest: Path) -> dict[str, Any]:
    if dest.exists() and dest.stat().st_size > 200:
        return json.loads(dest.read_text(encoding="utf-8"))
    dest.parent.mkdir(parents=True, exist_ok=True)
    data = urllib.parse.urlencode({"data": query}).encode("utf-8")
    last_err: Exception | None = None
    for endpoint in OVERPASS_MIRRORS:
        try:
            req = urllib.request.Request(endpoint, data=data, headers={"User-Agent": "FIRELINE-AI-Digital-Twin/2.0"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8")
            parsed = json.loads(raw)
            dest.write_text(raw, encoding="utf-8")
            return parsed
        except Exception as exc:
            last_err = exc
    raise RuntimeError(f"All Overpass mirrors failed: {last_err}")


def _fetch_district_boundary() -> tuple[dict[str, Any], tuple[float, float, float, float]]:
    """Fetch real Nilgiris district boundary polygon from Nominatim (OSM relation 448985)."""
    cache = DISTRICT_RAW_DIR / "nilgiris_boundary_raw.json"
    if cache.exists() and cache.stat().st_size > 200:
        d = json.loads(cache.read_text(encoding="utf-8"))
    else:
        url = f"{NOMINATIM_URL}?" + urllib.parse.urlencode({
            "county": "Nilgiris",
            "state": "Tamil Nadu",
            "country": "India",
            "format": "json",
            "polygon_geojson": 1,
            "limit": 1,
        })
        req = urllib.request.Request(url, headers={"User-Agent": "FIRELINE-AI-Digital-Twin/2.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            items = json.loads(resp.read().decode("utf-8"))
        if not items or "geojson" not in items[0]:
            raise RuntimeError("No Nilgiris district polygon returned by Nominatim")
        d = items[0]
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(d), encoding="utf-8")

    poly = shape(d["geojson"]).simplify(0.0005, preserve_topology=True)
    minx, miny, maxx, maxy = poly.bounds  # west_lon, south_lat, east_lon, north_lat
    out = {
        "name": d.get("display_name", "The Nilgiris, Tamil Nadu, India").split(",")[0],
        "osm_relation_id": d.get("osm_id"),
        "bounds_wgs84": {
            "west_lon": round(minx, 6),
            "south_lat": round(miny, 6),
            "east_lon": round(maxx, 6),
            "north_lat": round(maxy, 6),
        },
        "geometry": mapping(poly),
    }
    return out, (minx, miny, maxx, maxy)


def _fetch_district_osm_features(bounds: tuple[float, float, float, float]) -> dict[str, Any]:
    """Fetch towns, roads, rivers/water, and accommodations across the Nilgiris bounding box."""
    w, s, e, n = bounds
    bbox = f"{s - 0.01:.4f},{w - 0.01:.4f},{n + 0.01:.4f},{e + 0.01:.4f}"

    # 1. Towns, settlements & major formations/peaks
    q_places = (
        f'[out:json][timeout:45];'
        f'('
        f'node["place"~"city|town|village"]({bbox});'
        f'node["natural"="peak"]({bbox});'
        f');out;'
    )
    places_raw = _overpass_query(q_places, DISTRICT_RAW_DIR / "nilgiris_places_raw.json")

    # 2. Major & local roads
    q_roads = (
        f'[out:json][timeout:60];'
        f'way["highway"~"trunk|primary|secondary|tertiary"]({bbox});'
        f'out geom;'
    )
    roads_raw = _overpass_query(q_roads, DISTRICT_RAW_DIR / "nilgiris_roads_raw.json")

    # 3. Rivers & water bodies
    q_water = (
        f'[out:json][timeout:60];'
        f'('
        f'way["waterway"~"river|stream"]({bbox});'
        f'way["natural"="water"]({bbox});'
        f');out geom;'
    )
    water_raw = _overpass_query(q_water, DISTRICT_RAW_DIR / "nilgiris_water_raw.json")

    # 4. Accommodations (hotels, resorts, guest houses, homestays/chalets/hostels)
    q_accom = (
        f'[out:json][timeout:45];'
        f'('
        f'nwr["tourism"~"hotel|resort|guest_house|hostel|chalet|alpine_hut"]({bbox});'
        f');out center;'
    )
    accom_raw = _overpass_query(q_accom, DISTRICT_RAW_DIR / "nilgiris_accommodations_raw.json")

    return {
        "places": places_raw.get("elements", []),
        "roads": roads_raw.get("elements", []),
        "water": water_raw.get("elements", []),
        "accommodations": accom_raw.get("elements", []),
    }


def _fetch_district_rasters(bounds: tuple[float, float, float, float]) -> tuple[Path, Path]:
    """Download/clip Copernicus DEM GLO-30 (across E076 & E077 tiles) and ESA WorldCover for the full district."""
    w, s, e, n = bounds
    pad = 0.02
    dem_out = DISTRICT_RAW_DIR / "nilgiris_district_dem_30m.tif"
    wc_out = DISTRICT_RAW_DIR / "nilgiris_district_worldcover_10m.tif"

    env_opts = {
        "GDAL_DISABLE_READDIR_ON_SCANNED_DIR": "EMPTY_DIR",
        "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
        "VSI_CACHE": "TRUE",
    }

    if not dem_out.exists() or dem_out.stat().st_size < 10_000:
        srcs = []
        tmp_clips = []
        with rasterio.Env(**env_opts):
            for idx, url in enumerate(COPERNICUS_TILES):
                # Check if tile overlaps district longitude
                tile_w = 76.0 if "E076" in url else 77.0
                tile_e = tile_w + 1.0
                cw = max(w - pad, tile_w)
                ce = min(e + pad, tile_e)
                if ce <= cw:
                    continue
                with rasterio.open(f"/vsicurl/{url}") as src:
                    win = from_bounds(cw, s - pad, ce, n + pad, src.transform).round_offsets().round_lengths()
                    data = src.read(1, window=win)
                    tfm = src.window_transform(win)
                    meta = src.meta.copy()
                    meta.update({"driver": "GTiff", "height": data.shape[0], "width": data.shape[1], "transform": tfm, "compress": "deflate"})
                    tmp = DISTRICT_RAW_DIR / f"_tmp_dem_{idx}.tif"
                    with rasterio.open(tmp, "w", **meta) as dst:
                        dst.write(data, 1)
                    tmp_clips.append(tmp)

            opened = [rasterio.open(p) for p in tmp_clips]
            mosaic, out_tfm = merge(opened)
            out_meta = opened[0].meta.copy()
            out_meta.update({"height": mosaic.shape[1], "width": mosaic.shape[2], "transform": out_tfm, "compress": "deflate"})
            with rasterio.open(dem_out, "w", **out_meta) as dst:
                dst.write(mosaic)
            for ds in opened:
                ds.close()
            for p in tmp_clips:
                p.unlink(missing_ok=True)

    if not wc_out.exists() or wc_out.stat().st_size < 10_000:
        # Downsample district overview WorldCover slightly (or keep 30 m for fast regional tiles; raw 10 m window for 64x64)
        with rasterio.Env(**env_opts):
            with rasterio.open(f"/vsicurl/{ESA_WC_URL}") as src:
                win = from_bounds(w - pad, s - pad, e + pad, n + pad, src.transform).round_offsets().round_lengths()
                # Read at 1/2 resolution (20 m) for fast district-wide disk cache (~15 MB instead of 60 MB) while retaining crisp detail
                out_h = max(1, int(win.height // 2))
                out_w = max(1, int(win.width // 2))
                data = src.read(1, window=win, out_shape=(out_h, out_w), resampling=Resampling.nearest)
                tfm = src.window_transform(win) * rasterio.Affine.scale(win.width / out_w, win.height / out_h)
                meta = src.meta.copy()
                meta.update({"driver": "GTiff", "height": out_h, "width": out_w, "transform": tfm, "compress": "deflate"})
                with rasterio.open(wc_out, "w", **meta) as dst:
                    dst.write(data, 1)

    return dem_out, wc_out


def fetch_local_buildings_and_roads(center_lat: float, center_lon: float, radius_m: int = 3600) -> dict[str, Any]:
    """Progressive detail loader for Local View: fetches real OSM buildings & local roads around a region."""
    cache_key = f"{center_lat:.3f}_{center_lon:.3f}_{radius_m}"
    cache_file = DISTRICT_PROC_DIR / "local_cache" / f"local_{cache_key}.json"
    if cache_file.exists():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    q = (
        f'[out:json][timeout:35];'
        f'('
        f'way["building"](around:{radius_m},{center_lat:.5f},{center_lon:.5f});'
        f'way["highway"~"residential|unclassified|service|track"](around:{radius_m},{center_lat:.5f},{center_lon:.5f});'
        f');out geom 1500;'
    )
    data = urllib.parse.urlencode({"data": q}).encode("utf-8")
    raw = None
    for endpoint in OVERPASS_MIRRORS:
        try:
            req = urllib.request.Request(endpoint, data=data, headers={"User-Agent": "FIRELINE-AI-Digital-Twin/2.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
            break
        except Exception:
            continue
    if raw is None:
        return {"buildings": [], "local_roads": [], "status": "unavailable"}

    buildings = []
    local_roads = []
    for el in raw.get("elements", []):
        tags = el.get("tags", {})
        geom = el.get("geometry", [])
        if len(geom) < 2:
            continue
        if "building" in tags and len(buildings) < 1200:
            lats = [p["lat"] for p in geom]
            lons = [p["lon"] for p in geom]
            buildings.append({
                "lat": round(sum(lats) / len(lats), 6),
                "lon": round(sum(lons) / len(lons), 6),
                "type": tags.get("building", "yes"),
                "name": tags.get("name"),
                "levels": tags.get("building:levels"),
            })
        elif "highway" in tags and len(local_roads) < 800:
            local_roads.append({
                "kind": tags.get("highway"),
                "name": tags.get("name"),
                "coords": [[round(p["lat"], 6), round(p["lon"], 6)] for p in geom[::max(1, len(geom) // 16)]],
            })

    out = {"buildings": buildings, "local_roads": local_roads, "status": "ok"}
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(out), encoding="utf-8")
    return out


def build_district_overview_bundle() -> dict[str, Any]:
    """Acquire and process the full Nilgiris District multi-scale bundle."""
    DISTRICT_RAW_DIR.mkdir(parents=True, exist_ok=True)
    DISTRICT_PROC_DIR.mkdir(parents=True, exist_ok=True)

    boundary_obj, bounds = _fetch_district_boundary()
    osm = _fetch_district_osm_features(bounds)
    dem_path, wc_path = _fetch_district_rasters(bounds)

    # Reproject district DEM & WorldCover to UTM 43N at 500 m overview resolution
    to_utm = Transformer.from_crs(CRS_WGS84, CRS_UTM43N, always_xy=True)
    to_geo = Transformer.from_crs(CRS_UTM43N, CRS_WGS84, always_xy=True)

    w_lon, s_lat, e_lon, n_lat = bounds
    sw_e, sw_n = to_utm.transform(w_lon, s_lat)
    ne_e, ne_n = to_utm.transform(e_lon, n_lat)
    # Snap overview bounds to 500 m grid
    res_m = 500.0
    west_e = np.floor(sw_e / res_m) * res_m
    south_n = np.floor(sw_n / res_m) * res_m
    east_e = np.ceil(ne_e / res_m) * res_m
    north_n = np.ceil(ne_n / res_m) * res_m

    cols = int(round((east_e - west_e) / res_m))
    rows = int(round((north_n - south_n) / res_m))
    dst_tfm = from_origin(west_e, north_n, res_m, res_m)

    elev_dist = np.full((rows, cols), np.nan, dtype=np.float32)
    with rasterio.open(dem_path) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=elev_dist,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=dst_tfm,
            dst_crs=CRS_UTM43N,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear,
        )

    wc_dist = np.zeros((rows, cols), dtype=np.uint8)
    with rasterio.open(wc_path) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=wc_dist,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=dst_tfm,
            dst_crs=CRS_UTM43N,
            dst_nodata=0,
            resampling=Resampling.mode,
        )

    # Mask outside actual Nilgiris polygon? Keep terrain continuous inside bbox + highlight exact boundary!
    valid_elev = np.isfinite(elev_dist)
    if not valid_elev.all() and valid_elev.any():
        from scipy.ndimage import distance_transform_edt
        idx = distance_transform_edt(~valid_elev, return_distances=False, return_indices=True)
        elev_dist[~valid_elev] = elev_dist[tuple(idx)][~valid_elev]

    # Helper to convert lat/lon -> district world X, Z (in km relative to district center!)
    center_e = (west_e + east_e) / 2.0
    center_n = (south_n + north_n) / 2.0

    def latlon_to_utm_rel_km(lat: float, lon: float) -> tuple[float, float]:
        e, n = to_utm.transform(lon, lat)
        return round((e - center_e) / 1000.0, 4), round((center_n - n) / 1000.0, 4)

    # Build boundary polyline in district km coords
    poly = shape(boundary_obj["geometry"])
    b_rings: list[list[list[float]]] = []
    geom_list = [poly] if poly.geom_type == "Polygon" else list(poly.geoms)
    for g in geom_list:
        ring = []
        for lon, lat in g.exterior.coords:
            x_km, z_km = latlon_to_utm_rel_km(lat, lon)
            ring.append([x_km, z_km])
        b_rings.append(ring)

    # Places (towns, villages, peaks) inside or near Nilgiris polygon
    places_out = []
    for el in osm["places"]:
        tags = el.get("tags", {})
        lat, lon = el.get("lat"), el.get("lon")
        if lat is None or lon is None:
            continue
        name = tags.get("name")
        if not name:
            continue
        kind = tags.get("place") or ("peak" if tags.get("natural") == "peak" else "place")
        x_km, z_km = latlon_to_utm_rel_km(lat, lon)
        places_out.append({
            "name": name,
            "kind": kind,
            "lat": round(lat, 5),
            "lon": round(lon, 5),
            "x_km": x_km,
            "z_km": z_km,
            "ele": tags.get("ele"),
        })

    # Roads
    roads_out = []
    for el in osm["roads"]:
        tags = el.get("tags", {})
        geom = el.get("geometry", [])
        if len(geom) < 2:
            continue
        step = max(1, len(geom) // 24)
        pts = geom[::step]
        if pts[-1] != geom[-1]:
            pts.append(geom[-1])
        roads_out.append({
            "osm_id": el.get("id"),
            "kind": tags.get("highway", "road"),
            "name": tags.get("name"),
            "ref": tags.get("ref"),
            "pts": [list(latlon_to_utm_rel_km(p["lat"], p["lon"])) for p in pts],
        })

    # Water bodies & rivers
    water_out = []
    for el in osm["water"]:
        tags = el.get("tags", {})
        geom = el.get("geometry", [])
        if len(geom) < 2:
            continue
        step = max(1, len(geom) // 20)
        pts = geom[::step]
        if pts[-1] != geom[-1]:
            pts.append(geom[-1])
        water_out.append({
            "kind": tags.get("waterway") or tags.get("natural", "water"),
            "name": tags.get("name"),
            "pts": [list(latlon_to_utm_rel_km(p["lat"], p["lon"])) for p in pts],
        })

    # Accommodations (hotels, resorts, guest houses, homestays/chalets)
    accom_out = []
    for el in osm["accommodations"]:
        tags = el.get("tags", {})
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if lat is None or lon is None:
            continue
        x_km, z_km = latlon_to_utm_rel_km(lat, lon)
        accom_out.append({
            "osm_id": el.get("id"),
            "name": tags.get("name") or f"OSM {tags.get('tourism', 'lodging')}",
            "kind": tags.get("tourism", "hotel"),
            "lat": round(lat, 5),
            "lon": round(lon, 5),
            "x_km": x_km,
            "z_km": z_km,
            "phone": tags.get("phone") or tags.get("contact:phone"),
            "website": tags.get("website") or tags.get("contact:website"),
            "source": "OpenStreetMap",
        })

    center_lon_c, center_lat_c = to_geo.transform(center_e, center_n)

    overview = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "district_name": boundary_obj["name"],
        "osm_relation_id": boundary_obj["osm_relation_id"],
        "crs_metric": CRS_UTM43N,
        "crs_geo": CRS_WGS84,
        "tile_resolution_m": res_m,
        "rows": rows,
        "cols": cols,
        "width_km": round((east_e - west_e) / 1000.0, 2),
        "height_km": round((north_n - south_n) / 1000.0, 2),
        "center_utm": [round(center_e, 1), round(center_n, 1)],
        "center_latlon": [round(center_lat_c, 6), round(center_lon_c, 6)],
        "utm_bounds": {"west": west_e, "east": east_e, "south": south_n, "north": north_n},
        "wgs84_bounds": boundary_obj["bounds_wgs84"],
        "elev_min_m": round(float(elev_dist.min()), 1),
        "elev_max_m": round(float(elev_dist.max()), 1),
        "elevation": np.round(elev_dist, 1).ravel().tolist(),
        "worldcover": wc_dist.ravel().tolist(),
        "boundary_rings_km": b_rings,
        "places": places_out,
        "roads": roads_out,
        "water": water_out,
        "accommodations": accom_out,
        "counts": {
            "places": len(places_out),
            "roads": len(roads_out),
            "water": len(water_out),
            "accommodations": len(accom_out),
        },
    }
    (DISTRICT_PROC_DIR / "district_overview.json").write_text(json.dumps(overview), encoding="utf-8")
    return overview


if __name__ == "__main__":
    ov = build_district_overview_bundle()
    print(f"District: {ov['district_name']} (OSM rel {ov['osm_relation_id']})")
    print(f"Grid: {ov['cols']}x{ov['rows']} @ {ov['tile_resolution_m']}m ({ov['width_km']} x {ov['height_km']} km)")
    print(f"Elev: {ov['elev_min_m']} - {ov['elev_max_m']} m")
    print(f"Counts: {ov['counts']}")
