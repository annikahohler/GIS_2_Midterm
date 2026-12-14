import marimo

__generated_with = "0.25.2"
app = marimo.App()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # GIS-Based Land Suitability Assessment for *Capsicum annuum L.* in Styria
    This analysis aims to adapt and implement the GIS-AHP-based land suitability assessment approach proposed by Otieno et al. (2023) to identify areas in Styria, Austria, that are potentially suitable for the cultivation of *Capsicum annuum L.* (pepper).\
    The analysis combines spatial data on climate, soil properties and slope. These criteria are reclassified according to their suitability for pepper cultivation and integrated using a weighted overlay approach based on the Analytic Hierarchy Process (AHP).\
    The methodology is adapted to the available datasets and regional conditions of Styria rather than being an exact reproduction of the original study.
    ### Reference

    Otieno, M. A., Gitari, H. I., Maitra, S., & Nungula, E. Z. (2023). GIS-AHP Technique Land Suitability Assessment for Capsicum (*Capsicum annuum L.*) Production. *International Journal of Bioresources Science*.\
    [https://doi.org/10.30954/2347-9655.01.2023.3](https://doi.org/10.30954/2347-9655.01.2023.3)
    """)
    return


@app.cell
def _():
    # Import nessesarry libraries.
    from pathlib import Path
    import geopandas as gpd
    import rasterio
    from rasterstats import zonal_stats

    return Path, gpd, rasterio, zonal_stats


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Project configuration

    Define the project directories and spatial parameters used throughout the data preparation workflow.
    """)
    return


@app.cell
def _(Path):
    # Build file paths relative to the project folder.
    PROJECT_DIR = Path(__file__).resolve().parents[1]
    DATA_DIR = PROJECT_DIR / "data"
    OUTPUT_DIR = PROJECT_DIR / "output"

    # Define climate fields and spatial settings.
    CLIMATE_FIELDS = ["TM_Mai_Sep_C", "RR_Mai_Sep_mm"]
    METRIC_CRS = "EPSG:3035"
    MAX_CLIMATE_DISTANCE_M = 1000

    # These are the 3 paths used in this analysis
    PROJECT_DIR, DATA_DIR, OUTPUT_DIR
    return (
        CLIMATE_FIELDS,
        DATA_DIR,
        MAX_CLIMATE_DISTANCE_M,
        METRIC_CRS,
        OUTPUT_DIR,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Load and clip soil polygons

    First, load the soil polygons and assign a unique ID (`zelle_id`) to each polygon. The study area boundary is then loaded and used to clip the soil polygons to the extent of Styria. Both datasets are transformed to the same CRS before clipping.
    """)
    return


@app.cell
def _(DATA_DIR, gpd):
    # Load soil polygons and assign a unique ID.
    soil = gpd.read_file(DATA_DIR / "Bodenkarte.gpkg").reset_index(drop=True)
    soil["cell_id"] = soil.index + 1

    # Load study area boundary.
    boundary = gpd.read_file(DATA_DIR / "Verwaltungsgrenzen.shp")

    # Clip soil polygons to the study area.
    cells = gpd.clip(soil,boundary.to_crs(soil.crs),keep_geom_type=True)

    # Display the first five records.
    soil.head()
    return cells, soil


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Calculate mean slope

    The mean slope is calculated for each soil polygon using the Slope75m raster and zonal statistics. The polygons are reprojected to match the raster CRS before the calculation. The resulting mean slope values are added to the soil dataset. (This can take some time)
    """)
    return


@app.cell
def _(DATA_DIR, cells, rasterio, zonal_stats):
    # Import slope
    slope_path = DATA_DIR / "Slope75m.tif"

    with rasterio.open(slope_path) as raster: # Open and read raster
        slope_polygons = cells.to_crs(raster.crs).geometry #use same crs
        slope_stats = zonal_stats(slope_polygons, str(slope_path), stats=["mean"]) # Calculates mean slope for each polygon

    # Create a copy and add mean slope values
    cells_with_slope = cells.copy()
    cells_with_slope["slope_pct"] = [result["mean"] for result in slope_stats]
    return (cells_with_slope,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Prepare soil centroids

    The original soil polygons are selected based on the IDs of the clipped polygons. Their centroids are then calculated in EPSG:3035. These points will be used to find the nearest climate data points.
    """)
    return


@app.cell
def _(METRIC_CRS, cells_with_slope, soil):
    # Select original soil polygons that intersect the study area.
    points = soil.loc[soil["cell_id"].isin(cells_with_slope["cell_id"]),
            ["cell_id", "geometry"]].to_crs(METRIC_CRS)

    # Calculate centroids.
    points.geometry = points.geometry.centroid
    return (points,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Load and assign climate data to soil polygons

    The climate dataset is loaded. Only the nessesary climate variables (mean temperature and total precipitation) and geometry are used. Data is reprojected to EPSG:3035. The nearest climate point is assigned to each soil centroid, considering a maximum distance of 1,000 metres.

    If multiple climate points are equally close, only one record per soil polygon is retained. Finally, the climate attributes are joined to the soil polygons, creating a combined dataset containing soil, slope and climate information.
    """)
    return


@app.cell
def _(
    CLIMATE_FIELDS,
    DATA_DIR,
    MAX_CLIMATE_DISTANCE_M,
    METRIC_CRS,
    cells_with_slope,
    gpd,
    points,
):
    # Load climate data.
    climate = gpd.read_file(DATA_DIR / "Klimadaten.gpkg")
    # Keep only the required climate fields and geometry.
    climate = climate[[*CLIMATE_FIELDS, "geometry"]].to_crs(METRIC_CRS)

    # Match each soil centroid with the nearest climate point.
    matches = points.sjoin_nearest(climate, how="left", 
                       max_distance=MAX_CLIMATE_DISTANCE_M,
                       distance_col="climate_dist_m",)

    # Keep only one climate record per soil polygon.
    matches = matches.sort_values(["cell_id", "index_right"])
    matches = matches.drop_duplicates("cell_id")

    # Add climate values to the soil polygons.
    result = cells_with_slope.merge(
        matches[["cell_id", *CLIMATE_FIELDS, "climate_dist_m"]],
        on="cell_id",
        how="left",
        validate="one_to_one",
    )

    # Display the combined dataset.
    result.head()
    return (result,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Export processed dataset

    The combined dataset is exported as a GeoPackage for further analysis. The number of exported soil polygons and missing values for each criterion are displayed to verify the output.
    """)
    return


@app.cell
def _(CLIMATE_FIELDS, OUTPUT_DIR, result):
    # Create output directory if it does not exist.
    OUTPUT_DIR.mkdir(exist_ok=True)
    # Export the processed dataset as .gpkg
    output_path = OUTPUT_DIR / "ProcessedCombined_data.gpkg"
    result.to_file(output_path, layer="ProcessedCombined_data", index=False)

    # Display export information and missing values.
    print(f"Saved {len(result)} soil polygons to {output_path}")
    print("Missing values per criterion:")
    print(result[["slope_pct", "ph", *CLIMATE_FIELDS]].isna().sum())
    return


if __name__ == "__main__":
    app.run()
