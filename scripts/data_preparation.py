from pathlib import Path
import geopandas as gpd
import rasterio
from rasterstats import zonal_stats


# Build file paths relative to the project folder.
PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_DIR = PROJECT_DIR / "output"

CLIMATE_FIELDS = ["TM_Mai_Sep_C", "RR_Mai_Sep_mm"]
METRIC_CRS = "EPSG:3035"
MAX_CLIMATE_DISTANCE_M = 1000


def main():
    # Load the soil polygons and keep a unique ID for each original polygon.
    soil = gpd.read_file(DATA_DIR / "Bodenkarte.gpkg").reset_index(drop=True)
    soil["zelle_id"] = soil.index + 1

    # Clip the soil polygons to the study area.
    boundary = gpd.read_file(DATA_DIR / "Verwaltungsgrenzen.shp")
    cells = gpd.clip(soil, boundary.to_crs(soil.crs), keep_geom_type=True)

    if cells.empty:
        raise ValueError("The soil polygons do not overlap the study area.")

    # Calculate mean slope in percent for each clipped polygon.
    slope_path = DATA_DIR / "Slope75m.tif"
    with rasterio.open(slope_path) as raster:
        polygons = cells.to_crs(raster.crs).geometry
        stats = zonal_stats(polygons, str(slope_path), stats=["mean"])

    cells["neigung_pct"] = [result["mean"] for result in stats]

    # Use the original polygon centroids for the climate lookup.
    points = soil.loc[
        soil["zelle_id"].isin(cells["zelle_id"]), ["zelle_id", "geometry"]
    ].to_crs(METRIC_CRS)
    points.geometry = points.geometry.centroid

    # Assign the nearest climate feature within 1 km.
    climate = gpd.read_file(DATA_DIR / "Klimadaten.gpkg")
    climate = climate[[*CLIMATE_FIELDS, "geometry"]].to_crs(METRIC_CRS)
    matches = points.sjoin_nearest(
        climate,
        how="left",
        max_distance=MAX_CLIMATE_DISTANCE_M,
        distance_col="klima_dist_m",
    )

    # Keep one climate record per soil polygon if several are equally close.
    matches = matches.sort_values(["zelle_id", "index_right"])
    matches = matches.drop_duplicates("zelle_id")

    # Join the climate values back to the clipped soil polygons.
    result = cells.merge(
        matches[["zelle_id", *CLIMATE_FIELDS, "klima_dist_m"]],
        on="zelle_id",
        how="left",
        validate="one_to_one",
    )

    OUTPUT_DIR.mkdir(exist_ok=True)
    output_path = OUTPUT_DIR / "Paprika_Eingangsdaten.gpkg"
    result.to_file(output_path, layer="Paprika_Eingangsdaten", index=False)

    print(f"Saved {len(result)} soil polygons to {output_path}")
    print("Missing values per criterion:")
    print(result[["neigung_pct", *CLIMATE_FIELDS]].isna().sum())


if __name__ == "__main__":
    main()