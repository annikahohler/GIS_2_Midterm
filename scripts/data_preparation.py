from pathlib import Path
import geopandas as gpd
import rasterio
from rasterstats import zonal_stats


# Build file paths relative to the project folder.
PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_DIR / "data"
OUTPUT_DIR = PROJECT_DIR / "output"

CLIMATE_FIELDS = ["TM_Mai_Sep_C", "RR_Mai_Sep_mm"] # shows which data will be used
METRIC_CRS = "EPSG:3035" #assigns CRS
MAX_CLIMATE_DISTANCE_M = 1000 # maximum distance (m) from a soil cell centroid to its nearest climate point


def main():
    # load the soil polygons and assign a new unique ID to each polygon
    soil = gpd.read_file(DATA_DIR / "Bodenkarte.gpkg").reset_index(drop=True)
    soil["zelle_id"] = soil.index + 1

    #clip the soil polygons to the study area
    boundary = gpd.read_file(DATA_DIR / "Verwaltungsgrenzen.shp")
    cells = gpd.clip(soil, boundary.to_crs(soil.crs), keep_geom_type=True)
  

    # calculate mean slope in percent for each polygon
    slope_path = DATA_DIR / "Slope75m.tif"
    with rasterio.open(slope_path) as raster: #open and read raster
        polygons = cells.to_crs(raster.crs).geometry #use same crs
        stats = zonal_stats(polygons, str(slope_path), stats=["mean"]) # calculates mean slope for each polygon

    cells["neigung_pct"] = [result["mean"] for result in stats] #gets mean and saves it in tht table

    # select the original soil polygons
    points = soil.loc[
        soil["zelle_id"].isin(cells["zelle_id"]), ["zelle_id", "geometry"]
    ].to_crs(METRIC_CRS)
    points.geometry = points.geometry.centroid #use centroids of each polygon to find the nearest cimate point

    #load climate data and keep only temperature/ prcipitation(climate fields)and geometry
    climate = gpd.read_file(DATA_DIR / "Klimadaten.gpkg")
    climate = climate[[*CLIMATE_FIELDS, "geometry"]].to_crs(METRIC_CRS)
    matches = points.sjoin_nearest( #gets for each point closest climate data
        climate,
        how="left",
        max_distance=MAX_CLIMATE_DISTANCE_M,
        distance_col="klima_dist_m", #saves distance of climate point  - just for examination
    )

    #keep just one climate record per soil polygon if more are equally close
    matches = matches.sort_values(["zelle_id", "index_right"])
    matches = matches.drop_duplicates("zelle_id")

    # add the climate values to the soil polygons
    result = cells.merge(
        matches[["zelle_id", *CLIMATE_FIELDS, "klima_dist_m"]],
        on="zelle_id",
        how="left",
        validate="one_to_one",
    )

    # save in seperate folder
    OUTPUT_DIR.mkdir(exist_ok=True)
    output_path = OUTPUT_DIR / "ProcessedCombined_data.gpkg"
    result.to_file(output_path, layer="ProcessedCombined_data", index=False)

    print(f"Saved {len(result)} soil polygons to {output_path}")
    print("Missing values per criterion:")
    print(result[["neigung_pct", "ph", *CLIMATE_FIELDS]].isna().sum())


if __name__ == "__main__":
    main()
