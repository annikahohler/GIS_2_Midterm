import marimo

__generated_with = "0.25.2"
app = marimo.App()


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Project setup

    First, import the required libraries and define the input and output paths. The processed dataset from the data preparation workflow serves as the input for the suitability assessment.

    **NOTE:** You habe to run the data_preperation skript, before running the analysis.
    """)
    return


@app.cell
def _():
    # Import necessary libraries.
    from pathlib import Path
    import geopandas as gpd
    import numpy as np
    import pandas as pd

     # Define project directories.
    PROJECT_DIR = Path(__file__).resolve().parents[1]
    OUTPUT_DIR = PROJECT_DIR / "output"

    # Define input and output files.
    INPUT_FILE = OUTPUT_DIR / "ProcessedCombined_data.gpkg"
    OUTPUT_FILE = OUTPUT_DIR / "Paprika_Steiermark_Eignung.gpkg"

    # Define GeoPackage layers.
    INPUT_LAYER = "ProcessedCombined_data"
    OUTPUT_LAYER = "Paprika_Eignung"
    return INPUT_FILE, INPUT_LAYER, OUTPUT_FILE, OUTPUT_LAYER, gpd, np, pd


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Define suitability thresholds

    The suitability thresholds define the conditions for classifying each criterion into three suitability levels: good (3), conditional (2) and low (1).

    For temperature, precipitation and soil pH, a favourable intermediate range is defined using four threshold values. For slope, lower values indicate higher suitability.
    """)
    return


@app.cell
def _():
    # Define suitability thresholds for May to September.
    # Order: lower conditional, lower good, upper good, upper conditional.
    TEMPERATURE_THRESHOLDS = (13, 16, 24, 27)
    PRECIPITATION_THRESHOLDS = (250, 350, 650, 850)
    PH_THRESHOLDS = (5.0, 5.5, 6.8, 7.5)

    # Define slope thresholds in percent.
    GOOD_SLOPE = 15
    CONDITIONAL_SLOPE = 30
    return (
        CONDITIONAL_SLOPE,
        GOOD_SLOPE,
        PH_THRESHOLDS,
        PRECIPITATION_THRESHOLDS,
        TEMPERATURE_THRESHOLDS,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Define suitability evaluation function

    The function `bewerte_bereich()` assigns a suitability score of 1, 2 or 3 to each value based on the defined thresholds.

    Values within the conditional range receive 2 points, while values within the narrower favourable range receive 3 points. Values outside these ranges receive 1 point. Missing values remain unclassified. The function will be called later
    """)
    return


@app.cell
def _(pd):
    def evaluate_range(values, thresholds):
        """Assigns suitability scores of 1, 2 or 3 based on the defined thresholds."""
        lower_conditional, lower_good, upper_good, upper_conditional = thresholds

        # Initialize all available values with 1 point.
        scores = pd.Series(1.0, index=values.index)

        # Assign 2 points within the conditional suitability range.
        scores.loc[values.between(lower_conditional, upper_conditional)] = 2

        # Assign 3 points within the favourable suitability range.
        scores.loc[values.between(lower_good, upper_good)] = 3

        # Keep missing input values unclassified.
        return scores.where(values.notna())

    return (evaluate_range,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Load and validate input data

    The processed GeoPackage from the data preparation workflow is loaded. Before starting the suitability assessment, the dataset is checked to ensure that all required criteria are available.
    """)
    return


@app.cell
def _(INPUT_FILE, INPUT_LAYER, gpd):
    # Check if the input file exists.
    if not INPUT_FILE.is_file():
        raise FileNotFoundError(
             f"Input file not found: {INPUT_FILE}\n"
            "Run the data preparation script first.")


    # Load the processed dataset.
    data = gpd.read_file(INPUT_FILE, layer=INPUT_LAYER)

    # Check if all required columns are available.
    required_columns = ["TM_Mai_Sep_C", "RR_Mai_Sep_mm", "slope_pct", "ph"]
    missing_columns = [
        column for column in required_columns if column not in data.columns]

    if missing_columns:
        raise ValueError(f"Missing columns in input layer: {missing_columns}")
    return (data,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Calculate suitability scores

    Each of the four criteria is evaluated independently and assigned a suitability score from 1 to 3.

    Temperature, precipitation and soil pH are evaluated using the previously defined favourable ranges. Slope is classified separately, as lower slope values indicate higher suitability.
    """)
    return


@app.cell
def _(
    CONDITIONAL_SLOPE,
    GOOD_SLOPE,
    PH_THRESHOLDS,
    PRECIPITATION_THRESHOLDS,
    TEMPERATURE_THRESHOLDS,
    data,
    evaluate_range,
    np,
    pd,
):
    # Create a copy of the input dataset for the suitability assessment.
    scored_data = data.copy()

    # Evaluate temperature, precipitation and soil pH.
    scored_data["score_temperature"] = evaluate_range(
        scored_data["TM_Mai_Sep_C"], TEMPERATURE_THRESHOLDS)

    scored_data["score_precipitation"] = evaluate_range(
        scored_data["RR_Mai_Sep_mm"], PRECIPITATION_THRESHOLDS)

    scored_data["score_ph"] = evaluate_range(
         scored_data["ph"], PH_THRESHOLDS)

    # Classify slope based on the defined thresholds.
    scored_data["score_slope"] = pd.cut(
        scored_data["slope_pct"],
        bins=[-np.inf, GOOD_SLOPE, CONDITIONAL_SLOPE, np.inf],
        labels=[3, 2, 1],).astype(float)

    # Display the resulting suitability scores.
    scored_data[["score_temperature", "score_precipitation", "score_slope", "score_ph"]].head()
    return (scored_data,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Calculate AHP weights

    The Analytic Hierarchy Process (AHP) is used to determine the relative importance of the four suitability criteria. A pairwise comparison matrix is defined, and its principal eigenvector is calculated to derive the weights.

    The consistency ratio (CR) is also calculated to assess the consistency of the pairwise comparisons.
    """)
    return


@app.cell
def _(np, pd):
    # Define the criteria in the same order as the comparison matrix.
    criteria = [
        "score_temperature",
        "score_precipitation",
        "score_slope",
        "score_ph"
       ]


    # Define the pairwise comparison matrix. The 2 in row 1, column 2 means, that temperature
    # is twice as import for suitability classification than percipication.
    matrix = np.array([
       [1,     2,     4,    2],
       [1 / 2, 1,     2,    1],
       [1 / 4, 1 / 2, 1,    1 / 2],
       [1 / 2, 1,     2,    1],])

    # Calculate the principal eigenvector and corresponding eigenvalue.
    # All weights must equal to 1.
    eigenvalues, eigenvectors = np.linalg.eig(matrix)
    principal_index = np.argmax(eigenvalues.real)
    lambda_max = eigenvalues[principal_index].real
    principal_vector = eigenvectors[:, principal_index].real

    # Normalize the eigenvector to obtain the AHP weights.
    weights = pd.Series(principal_vector / principal_vector.sum(),index=criteria)

    # Calculate the consistency ratio (CR). The used random index is 0.9
    number_of_criteria = len(criteria)
    consistency_index = (lambda_max - number_of_criteria) / (number_of_criteria - 1)
    consistency_ratio = consistency_index / 0.90

    # Display the AHP weights and consistency ratio.
    print("AHP weights:")
    print(weights.round(3))
    print(f"\nConsistency ratio (CR): {consistency_ratio:.4f}")
    return consistency_ratio, criteria, number_of_criteria, weights


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Calculate weighted suitability score

    The weighted suitability score is calculated for each soil polygon by multiplying the individual criterion scores by their corresponding AHP weights and summing the results.

    The calculation requires all four criteria to have valid values. If at least one criterion is missing, the overall suitability score remains empty.
    """)
    return


@app.cell
def _(criteria, number_of_criteria, scored_data, weights):
    # Calculate the weighted suitability score for each polygon.
    # If one of the weights is missing, score is nan.
    data_with_score = scored_data.copy()

    data_with_score["suitability_score"] = data_with_score[criteria].mul(weights).sum(
        axis=1,
         min_count=number_of_criteria,
    )
    # Every soil-polygon has now a weighted suitability score 1-3.
    return (data_with_score,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Classify overall suitability

    The weighted suitability scores are classified into three suitability classes: low, conditional and good suitability.\
    The classification uses the following thresholds:
    - 1.00–1.67: Low suitability
    - 1.67–2.33: Conditional suitability
    - 2.33–3.00: Good suitability
    """)
    return


@app.cell
def _(data_with_score, np, pd):
    # Create suitability classes based on the weighted scores.
    classified_data = data_with_score.copy()

    classified_data["suitability_class"] = pd.cut(
        classified_data["suitability_score"],
        bins=[-np.inf, 1.67, 2.33, np.inf],
        labels=["Low suitability", "Moderate suitability", "High suitability"],
    ).astype("string")

    # Display the classified results.
    classified_data[["suitability_score", "suitability_class"]].head()
    return (classified_data,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Export results and display statistics

    The final suitability dataset is exported as a GeoPackage for further visualization and analysis in QGIS.

    The AHP weights, consistency ratio and number of polygons in each suitability class are displayed to provide an overview of the results.
    """)
    return


@app.cell
def _(OUTPUT_FILE, OUTPUT_LAYER, classified_data, consistency_ratio, weights):
    # Export the classified polygons as a GeoPackage.
    classified_data.to_file(OUTPUT_FILE,layer=OUTPUT_LAYER,driver="GPKG",index=False)

    # Display the AHP weights.
    print("AHP weights:")
    print(weights.round(3))

    # Display the consistency ratio.
    print(f"\nConsistency ratio (CR): {consistency_ratio:.4f}")

    # Display the output path.
    print(f"\nSaved to: {OUTPUT_FILE}")

    # Display the number of polygons in each suitability class.
    print("\nNumber of polygons per suitability class:")
    print(classified_data["suitability_class"].value_counts(dropna=False))
    return


if __name__ == "__main__":
    app.run()
