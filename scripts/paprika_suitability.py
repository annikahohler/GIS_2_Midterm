from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd


# Das Skript liegt in scripts/. Eine Ebene darüber liegt der Projektordner.
PROJEKTORDNER = Path(__file__).resolve().parents[1]
AUSGABEORDNER = PROJEKTORDNER / "output"

EINGABE = AUSGABEORDNER / "ProcessedCombined_data.gpkg"
AUSGABE = AUSGABEORDNER / "Paprika_Steiermark_Eignung.gpkg"
EINGABELAYER = "ProcessedCombined_data"
AUSGABELAYER = "Paprika_Eignung"

# Testgrenzen für Mai bis September.
# Reihenfolge: untere bedingte, untere gute, obere gute, obere bedingte Grenze.
TEMPERATURGRENZEN = (13, 16, 24, 27)
NIEDERSCHLAGSGRENZEN = (250, 350, 650, 850)
PH_GRENZEN = (5.0, 5.5, 6.8, 7.5)

# Bei der Hangneigung sind niedrige Werte günstig. Die Einheit ist Prozent.
GUTE_NEIGUNG = 15
BEDINGTE_NEIGUNG = 30


def bewerte_bereich(werte, grenzen):
    """Vergibt 1, 2 oder 3 Punkte für ein Kriterium mit günstigem Mittelbereich."""
    unten_bedingt, unten_gut, oben_gut, oben_bedingt = grenzen

    # Jeder vorhandene Wert startet mit 1 Punkt.
    punkte = pd.Series(1.0, index=werte.index)

    # Der breitere Bereich erhält 2 Punkte. Seine Grenzen zählen mit.
    punkte.loc[werte.between(unten_bedingt, oben_bedingt)] = 2

    # Der engere, gute Bereich überschreibt dort die 2 mit einer 3.
    punkte.loc[werte.between(unten_gut, oben_gut)] = 3

    # Wo der Eingangswert fehlt, bleibt auch die Bewertung leer.
    return punkte.where(werte.notna())


def main():
    if not EINGABE.is_file():
        raise FileNotFoundError(
            f"Eingabedatei fehlt: {EINGABE}\n"
            "Führe zuerst das Skript für die Datenaufbereitung aus."
        )

    daten = gpd.read_file(EINGABE, layer=EINGABELAYER)

    # Diese drei Spalten stammen aus der Datenaufbereitung.
    benoetigte_spalten = ["TM_Mai_Sep_C", "RR_Mai_Sep_mm", "neigung_pct", "ph"]
    fehlende_spalten = [
        spalte for spalte in benoetigte_spalten if spalte not in daten.columns
    ]
    if fehlende_spalten:
        raise ValueError(f"Fehlende Spalten im Eingabelayer: {fehlende_spalten}")

    # 1. Temperatur, Niederschlag und Hangneigung auf derselben Skala bewerten.
    daten["score_temperatur"] = bewerte_bereich(
        daten["TM_Mai_Sep_C"], TEMPERATURGRENZEN
    )
    daten["score_niederschlag"] = bewerte_bereich(
        daten["RR_Mai_Sep_mm"], NIEDERSCHLAGSGRENZEN
    )
    daten["score_ph"] = bewerte_bereich(
        daten["ph"], PH_GRENZEN
)

    # Bis einschließlich 15 % gibt es 3 Punkte.
    # Über 15 bis einschließlich 30 % gibt es 2 Punkte, darüber 1 Punkt.
    daten["score_neigung"] = pd.cut(
        daten["neigung_pct"],
        bins=[-np.inf, GUTE_NEIGUNG, BEDINGTE_NEIGUNG, np.inf],
        labels=[3, 2, 1],
    ).astype(float)

    # 2. AHP-Gewichte aus der Paarvergleichsmatrix berechnen.
    # Zeilen und Spalten folgen derselben Reihenfolge wie diese Liste.
    kriterien = [
    "score_temperatur",
    "score_niederschlag",
    "score_neigung",
    "score_ph"
]

    # Beispiel: Die 2 in Zeile 1, Spalte 2 bedeutet, dass Temperatur im
    # Paarvergleich doppelt so wichtig ist wie Niederschlag

    matrix = np.array([
    [1,     2,     4,    2],
    [1 / 2, 1,     2,    1],
    [1 / 4, 1 / 2, 1,    1 / 2],
    [1 / 2, 1,     2,    1],
])

    # Der Eigenvektor zum größten Eigenwert liefert die relativen Gewichte.
    # Durch das Teilen durch seine Summe ergeben die Gewichte zusammen 1.
    eigenwerte, eigenvektoren = np.linalg.eig(matrix)
    hauptindex = np.argmax(eigenwerte.real)
    lambda_max = eigenwerte[hauptindex].real
    hauptvektor = eigenvektoren[:, hauptindex].real
    gewichte = pd.Series(hauptvektor / hauptvektor.sum(), index=kriterien)

    # Das Konsistenzverhältnis prüft die Stimmigkeit der Paarvergleiche.
    # 0.58 ist der verwendete Random Index für drei Kriterien.
    anzahl_kriterien = len(kriterien)
    konsistenzindex = (lambda_max - anzahl_kriterien) / (anzahl_kriterien - 1)
    konsistenzverhaeltnis = konsistenzindex / 0.90

    # 3. Je Polygon die gewichteten Punkte addieren.
    # Fehlt eines der drei Kriterien, bleibt der Gesamtscore leer.
    daten["eignung_score"] = daten[kriterien].mul(gewichte).sum(
        axis=1,
        min_count=anzahl_kriterien,
    )

    # 4. Den Gesamtscore für die Karte in drei Testklassen einteilen.
    # Bis 1.67: gering. Über 1.67 bis 2.33: bedingt. Über 2.33: gut.
    daten["eignung_klasse"] = pd.cut(
        daten["eignung_score"],
        bins=[-np.inf, 1.67, 2.33, np.inf],
        labels=["Gering geeignet", "Bedingt geeignet", "Gut geeignet"],
    ).astype("string")

    # 5. Die Polygone mit ihren Bewertungen als GeoPackage für QGIS speichern.
    daten.to_file(AUSGABE, layer=AUSGABELAYER, driver="GPKG", index=False)

    print("AHP-Gewichte:")
    print(gewichte.round(3))
    print(f"\nKonsistenzverhältnis (CR): {konsistenzverhaeltnis:.4f}")
    print(f"\nGespeichert unter: {AUSGABE}")
    print("\nAnzahl der Polygone je Eignungsklasse:")
    print(daten["eignung_klasse"].value_counts(dropna=False))


if __name__ == "__main__":
    main()
