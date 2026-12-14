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
    PROJEKTORDNER = Path(__file__).resolve().parents[1]
    AUSGABEORDNER = PROJEKTORDNER / "output"

    # Define input and output files.
    EINGABE = AUSGABEORDNER / "ProcessedCombined_data.gpkg"
    AUSGABE = AUSGABEORDNER / "Paprika_Steiermark_Eignung.gpkg"

    # Define GeoPackage layers.
    EINGABELAYER = "ProcessedCombined_data"
    AUSGABELAYER = "Paprika_Eignung"
    return AUSGABE, AUSGABELAYER, EINGABE, EINGABELAYER, gpd, np, pd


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
    TEMPERATURGRENZEN = (13, 16, 24, 27)
    NIEDERSCHLAGSGRENZEN = (250, 350, 650, 850)
    PH_GRENZEN = (5.0, 5.5, 6.8, 7.5)

    # Define slope thresholds in percent.
    GUTE_NEIGUNG = 15
    BEDINGTE_NEIGUNG = 30
    return (
        BEDINGTE_NEIGUNG,
        GUTE_NEIGUNG,
        NIEDERSCHLAGSGRENZEN,
        PH_GRENZEN,
        TEMPERATURGRENZEN,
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
    def bewerte_bereich(werte, grenzen):
        """Assigns suitability scores of 1, 2 or 3 based on the defined thresholds."""
        unten_bedingt, unten_gut, oben_gut, oben_bedingt = grenzen

        # Initialize all available values with 1 point.
        punkte = pd.Series(1.0, index=werte.index)

        # Assign 2 points within the conditional suitability range.
        punkte.loc[werte.between(unten_bedingt, oben_bedingt)] = 2

        # Assign 3 points within the favourable suitability range.
        punkte.loc[werte.between(unten_gut, oben_gut)] = 3

        # Keep missing input values unclassified.
        return punkte.where(werte.notna())

    return (bewerte_bereich,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Load and validate input data

    The processed GeoPackage from the data preparation workflow is loaded. Before starting the suitability assessment, the dataset is checked to ensure that all required criteria are available.
    """)
    return


@app.cell
def _(EINGABE, EINGABELAYER, gpd):
    # Check if the input file exists.
    if not EINGABE.is_file():
        raise FileNotFoundError(
            f"Input file not found: {EINGABE}\n"
            "Run the data preparation script first."
        )

    # Load the processed dataset.
    daten = gpd.read_file(EINGABE, layer=EINGABELAYER)

    # Check if all required columns are available.
    benoetigte_spalten = ["TM_Mai_Sep_C", "RR_Mai_Sep_mm", "neigung_pct", "ph"]
    fehlende_spalten = [
        spalte for spalte in benoetigte_spalten if spalte not in daten.columns
    ]

    if fehlende_spalten:
        raise ValueError(f"Missing columns in input layer: {fehlende_spalten}")
    return (daten,)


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
    BEDINGTE_NEIGUNG,
    GUTE_NEIGUNG,
    NIEDERSCHLAGSGRENZEN,
    PH_GRENZEN,
    TEMPERATURGRENZEN,
    bewerte_bereich,
    daten,
    np,
    pd,
):
    # Create a copy of the input dataset for the suitability assessment.
    daten_bewertet = daten.copy()

    # Evaluate temperature, precipitation and soil pH.
    daten_bewertet["score_temperatur"] = bewerte_bereich(
        daten_bewertet["TM_Mai_Sep_C"], TEMPERATURGRENZEN
    )

    daten_bewertet["score_niederschlag"] = bewerte_bereich(
        daten_bewertet["RR_Mai_Sep_mm"], NIEDERSCHLAGSGRENZEN
    )

    daten_bewertet["score_ph"] = bewerte_bereich(
        daten_bewertet["ph"], PH_GRENZEN
    )

    # Classify slope based on the defined thresholds.
    daten_bewertet["score_neigung"] = pd.cut(
        daten_bewertet["neigung_pct"],
        bins=[-np.inf, GUTE_NEIGUNG, BEDINGTE_NEIGUNG, np.inf],
        labels=[3, 2, 1],
    ).astype(float)

    # Display the resulting suitability scores.
    daten_bewertet[
        ["score_temperatur", "score_niederschlag", "score_neigung", "score_ph"]
    ].head()
    return (daten_bewertet,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Calculate suitability scores

    Each of the four criteria is evaluated independently and assigned a suitability score from 1 to 3.

    Temperature, precipitation and soil pH are evaluated using the previously defined favourable ranges. Slope is classified separately, as lower slope values indicate higher suitability.
    """)
    return


@app.cell
def _(np, pd):
    # Define the criteria in the same order as the comparison matrix.
    kriterien = [
        "score_temperatur",
        "score_niederschlag",
        "score_neigung",
        "score_ph"
    ]

    # Define the pairwise comparison matrix. The 2 in row 1, column 2 means, that temperature
    # is twice as import for suitability classification than percipication.
    matrix = np.array([
        [1,     2,     4,    2],
        [1 / 2, 1,     2,    1],
        [1 / 4, 1 / 2, 1,    1 / 2],
        [1 / 2, 1,     2,    1],
    ])

    # Calculate the principal eigenvector and corresponding eigenvalue.
    # All weights must equal to 1.
    eigenwerte, eigenvektoren = np.linalg.eig(matrix)
    hauptindex = np.argmax(eigenwerte.real)
    lambda_max = eigenwerte[hauptindex].real
    hauptvektor = eigenvektoren[:, hauptindex].real

    # Normalize the eigenvector to obtain the AHP weights.
    gewichte = pd.Series(hauptvektor / hauptvektor.sum(),index=kriterien)

    # Calculate the consistency ratio (CR). The used random index is 0.9
    anzahl_kriterien = len(kriterien)
    konsistenzindex = (lambda_max - anzahl_kriterien) / (anzahl_kriterien - 1)
    konsistenzverhaeltnis = konsistenzindex / 0.90

    # Display the AHP weights and consistency ratio.
    print("AHP weights:")
    print(gewichte.round(3))
    print(f"\nConsistency ratio (CR): {konsistenzverhaeltnis:.4f}")
    return anzahl_kriterien, gewichte, konsistenzverhaeltnis, kriterien


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Calculate weighted suitability score

    The weighted suitability score is calculated for each soil polygon by multiplying the individual criterion scores by their corresponding AHP weights and summing the results.

    The calculation requires all four criteria to have valid values. If at least one criterion is missing, the overall suitability score remains empty.
    """)
    return


@app.cell
def _(anzahl_kriterien, daten_bewertet, gewichte, kriterien):
    # Calculate the weighted suitability score for each polygon.
    # If one of the weights is missing, score is nan.
    daten_mit_score = daten_bewertet.copy()

    daten_mit_score["eignung_score"] = daten_mit_score[kriterien].mul(gewichte).sum(
        axis=1,
        min_count=anzahl_kriterien,
    )
    # Every soil-polygon has now a weighted suitability score 1-3.
    return (daten_mit_score,)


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
def _(daten_mit_score, np, pd):
    # Create suitability classes based on the weighted scores.
    daten_klassifiziert = daten_mit_score.copy()

    daten_klassifiziert["eignung_klasse"] = pd.cut(
        daten_klassifiziert["eignung_score"],
        bins=[-np.inf, 1.67, 2.33, np.inf],
        labels=["Gering geeignet", "Bedingt geeignet", "Gut geeignet"],
    ).astype("string")

    # Display the classified results.
    daten_klassifiziert[["eignung_score", "eignung_klasse"]].head()
    return (daten_klassifiziert,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Export results and display statistics

    The final suitability dataset is exported as a GeoPackage for further visualization and analysis in QGIS.

    The AHP weights, consistency ratio and number of polygons in each suitability class are displayed to provide an overview of the results.
    """)
    return


@app.cell
def _(
    AUSGABE,
    AUSGABELAYER,
    daten_klassifiziert,
    gewichte,
    konsistenzverhaeltnis,
):
    # Export the classified polygons as a GeoPackage.
    daten_klassifiziert.to_file(AUSGABE,layer=AUSGABELAYER,driver="GPKG",index=False)

    # Display the AHP weights.
    print("AHP weights:")
    print(gewichte.round(3))
    # Display the consistency ratio.
    print(f"\nConsistency ratio (CR): {konsistenzverhaeltnis:.4f}")
    # Display the output path.
    print(f"\nSaved to: {AUSGABE}")
    # Display the number of polygons in each suitability class.
    print("\nNumber of polygons per suitability class:")
    print(daten_klassifiziert["eignung_klasse"].value_counts(dropna=False))
    return


if __name__ == "__main__":
    app.run()
