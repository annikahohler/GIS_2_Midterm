# GIS_2_Midterm

This repository is used for the midterm project in 26W GST.200UB GIS analysis techniques 2 by group 4.


# Paper reproduction challenge

# GIS-AHP land suitability assessment for paprika production in Styria

## Project abstract

The assessment of agricultural land suitability is essential for identifying areas with favourable environmental conditions for crop production and supporting sustainable agricultural land-use planning. This project aims to reproduce and adapt the GIS-based multi-criteria evaluation methodology proposed by Otieno et al. (2023) for assessing land suitability for the cultivation of *Capsicum annuum* L. (paprika), transferring the methodological framework from Kenya to Styria, Austria.

Four environmental criteria influencing crop suitability are considered: mean growing-season temperature, cumulative growing-season precipitation, soil pH and slope inclination. Spatial datasets are integrated through geometric clipping, zonal statistics and nearest-neighbour spatial joins, using soil polygons as the fundamental spatial analysis units. Each criterion is reclassified according to predefined suitability thresholds and weighted using the Analytic Hierarchy Process (AHP). A weighted linear combination is subsequently applied to derive a composite suitability index, distinguishing between three suitability classes: low, conditional and high suitability.

The methodological framework is implemented in Python and documented through interactive marimo notebooks to establish a transparent, reproducible and transferable spatial analysis workflow. Beyond identifying potentially suitable areas for paprika cultivation in Styria, the project investigates the applicability and limitations of transferring an established agricultural land suitability assessment methodology to a different geographical and agroecological context.

## Repository structure

```text
GIS_2_Midterm/
├── data/                              # Input spatial datasets
├── docs/                              # Project deliverables and documentation
│   ├── group_contract.md              # Group responsibilities and agreements
│   ├── Midterm_Presentation_Group4.pdf       # Group presentation
│   └── Midterm_Synthesis_Report_Group4.pdf   # Methodological synthesis report
├── output/
│   ├── ProcessedCombined_data.gpkg    # Intermediate processed dataset
│   └── Paprika_Steiermark_Eignung.gpkg # Final suitability assessment
├── scripts/
│   ├── data_preperation_marimo.py     # Data preparation notebook
│   ├── paprika_suitability_marimo.py  # Suitability assessment notebook
│   ├── data_preparation.py            # Alternative Python script
│   └── paprika_suitability.py         # Alternative Python script
├── .gitignore                         # Git exclusion rules
├── AGENTS.md                          # Guidelines for AI assistants
├── pyproject.toml                     # Project configuration and dependencies
├── uv.lock                            # Locked dependencies
└── README.md                          # Project documentation
```

The recommended workflow is based on the two interactive marimo notebooks. Standalone Python scripts are additionally provided as an alternative in case of compatibility issues with marimo.

## Project setup

### Hardware requirements

The workflow is designed to run on a standard personal computer without dedicated GPU acceleration. It was successfully tested on the following system:

| Component | Specification |
| --- | --- |
| Processor | 11th Gen Intel Core i3-1115G4 @ 3.00 GHz |
| RAM | 8 GB |
| Graphics | Integrated Intel UHD Graphics |
| Operating system | Windows (64-bit) |
| System architecture | x86-64 |
| Project storage footprint | Approximately 800 MB |
| Recommended free disk space | 2 GB |

The total execution time for data preparation and suitability assessment was approximately 30 minutes on the specified system. Runtime may vary depending on the available hardware.

Minimum hardware requirements have not been systematically evaluated.

### Software requirements

**Required:**

- [Python](https://www.python.org/) >= 3.12 — execution of the analysis
- [uv](https://docs.astral.sh/uv/) — environment and dependency management
- [Git](https://git-scm.com/) — repository cloning and version control
- [marimo](https://marimo.io/) — interactive Python notebooks

**Optional:**

- [QGIS](https://qgis.org/) — visualization and inspection of spatial outputs
- [Visual Studio Code](https://code.visualstudio.com/) — code editing and development

### Python dependencies

All required Python dependencies are specified in `pyproject.toml`, with resolved dependency versions recorded in `uv.lock` to ensure reproducibility. Dependencies are installed automatically through `uv sync`.

### Environment setup

1. Install Git and uv.

2. Clone the repository:

```bash
git clone https://github.com/annikahohler/GIS_2_Midterm.git
cd GIS_2_Midterm
```

3. Create the virtual environment and install the project dependencies:

```bash
uv sync --locked
```

4. Verify the Python environment and marimo installations:

```bash
uv run python --version
uv run marimo --version
```

The virtual environment is automatically created in the `.venv/` directory. Manual installation of individual Python packages is not required.

Internet access is required for the initial environment setup and dependency installation.

## Input data

The analysis integrates four spatial datasets representing soil, topography, climate and administrative boundaries. All input datasets must be located in the `data/` directory.

| Dataset | File | Data type | Purpose |
| --- | --- | --- | --- |
| Soil map | `Bodenkarte.gpkg` | Vector polygons | Soil pH and spatial analysis units |
| Administrative boundaries | `Verwaltungsgrenzen.shp` | Vector polygons | Delineation of the study area |
| Slope | `Slope75m.tif` | Raster | Calculation of mean slope per soil polygon |
| Climate data | `Klimadaten.gpkg` | Vector points | Mean temperature and cumulative precipitation from May to September |

The administrative boundary shapefile must be accompanied by its associated files (`.shx`, `.dbf` and `.prj`).

Detailed information on data provenance, preprocessing decisions and dataset limitations is provided in the accompanying synthesis report.

## Methodological workflow

The analysis follows a GIS-based multi-criteria evaluation approach using the Analytic Hierarchy Process (AHP) and consists of two main processing stages.

```mermaid
flowchart TD
    A[Soil polygons] --> E[Data preparation]
    B[Administrative boundaries] --> E
    C[Slope raster] --> E
    D[Climate points] --> E
    E --> F[Combined spatial dataset]
    F --> G[Criterion reclassification]
    G --> H[Weighted overlay]
    I[AHP weights] --> H
    H --> J[Suitability classification]
    J --> K[Final GeoPackage]
```
In the repository are 2 versions of the scripts provided: the standalone Python scripts (`.py`) were created first as complete, executable files. The marimo versions were added later to make the individual processing steps easier to follow, execute and document interactively.

### 1. Data preparation

`data_preperation_marimo.py`

The spatial input datasets are integrated into a single polygon-based dataset through:

- Clipping of soil polygons to the study area
- Harmonization of coordinate reference systems
- Calculation of mean slope per polygon using zonal statistics
- Assignment of climate attributes using a nearest-neighbour spatial join (maximum distance: 1,000 m; EPSG:3035)
- Integration of all environmental criteria and identification of missing values

The soil polygons serve as the spatial analysis units for the subsequent suitability assessment.

### 2. Suitability assessment

`paprika_suitability_marimo.py`

The four environmental criteria are reclassified into three suitability scores (1 = low, 2 = conditional, 3 = good) and weighted using AHP.

| Criterion | Good suitability (3) | Broader suitability range (2 or 3) | AHP weight |
| --- | --- | --- | ---: |
| Temperature | 16–24 °C | 13–27 °C | 44.44% |
| Precipitation | 350–650 mm | 250–850 mm | 22.22% |
| Slope | ≤ 15% | ≤ 30% | 11.11% |
| Soil pH | 5.5–6.8 | 5.0–7.5 | 22.22% |

Values within the broader range but outside the good range receive a score of 2. Values outside both ranges receive a score of 1.

The AHP weights are derived from a pairwise comparison matrix and evaluated using the consistency ratio (CR). The standardized scores are combined through a weighted linear combination:

$$
S = \sum_{i=1}^{4} w_i \cdot s_i
$$

The resulting suitability index is classified as follows:

| Suitability index | Suitability class |
| --- | --- |
| 1.00–1.67 | Gering geeignet |
| > 1.67 and ≤ 2.33 | Bedingt geeignet |
| > 2.33–3.00 | Gut geeignet |

Polygons with missing criterion values remain unclassified.

## Running the analysis

The recommended workflow uses two interactive marimo notebooks, which provide executable Python code alongside methodological explanations.

All terminal commands must be executed from the repository root directory after completing the environment setup.

### Step 1: Data preparation

Open the data preparation notebook:

```bash
uv run --locked marimo edit scripts/data_preperation_marimo.py
```

The notebook opens in your default web browser. Execute all cells using the **Run all cells** option if they have not been executed automatically.

The notebook preprocesses and integrates the spatial input datasets. In particular, the calculation of mean slope using zonal statistics may take several minutes.

Wait until all cells have finished executing and the successful export of the processed dataset is confirmed.

**Output:**

```text
output/ProcessedCombined_data.gpkg
```

GeoPackage layer: `ProcessedCombined_data`

### Step 2: Suitability assessment

Once data preparation is complete, open a new terminal from the repository root directory and start the suitability assessment notebook:

```bash
uv run --locked marimo edit scripts/paprika_suitability_marimo.py
```

Execute all cells if they have not been executed automatically.

The notebook performs criterion reclassification, AHP weighting, consistency assessment and calculation of the composite suitability index.

**Output:**

```text
output/Paprika_Steiermark_Eignung.gpkg
```

GeoPackage layer: `Paprika_Eignung`

The notebooks must be executed in the specified order, as the suitability assessment depends on the intermediate dataset generated during data preparation.

The total execution time for both processing stages is approximately 30 minutes on the system specified under Hardware requirements.

### Alternative execution using Python scripts

If compatibility issues prevent the execution of the marimo notebooks, the analysis can alternatively be reproduced using the standalone Python scripts:

```bash
uv run --locked python scripts/data_preparation.py
uv run --locked python scripts/paprika_suitability.py
```

Both implementations follow the same methodology but use different attribute names. Therefore, the Python scripts and marimo notebooks should not be mixed within a single analysis run.

Both workflows export their results using the same GeoPackage filenames and may overwrite previously generated outputs.

## Output and visualization

The final GeoPackage (`output/Paprika_Steiermark_Eignung.gpkg`) contains the soil polygon geometries, environmental attributes, individual criterion scores, composite suitability index and final suitability classification.

The following attributes generated by the marimo notebooks are particularly relevant for visualization:

| Attribute | Description |
| --- | --- |
| `score_temperature` | Temperature suitability score |
| `score_precipitation` | Precipitation suitability score |
| `score_slope` | Slope suitability score |
| `score_ph` | Soil pH suitability score |
| `suitability_score` | Composite numerical suitability index |
| `suitability_class` | Final suitability classification |

The final dataset can be opened in QGIS for visualization and further spatial analysis.

Two visualization approaches are possible:

- Categorized symbology based on `suitability_class` (Low suitability, Moderate suitability, High suitability)
- Graduated symbology based on `suitability_score` (values between 1 and 3)

Missing suitability values should be displayed separately from areas classified as having low suitability.

When using the alternative standalone Python scripts, the corresponding attributes for visualization are `eignung_klasse` and `eignung_score`.

## Methodological adaptations and limitations

This project represents a methodological adaptation of Otieno et al. (2023) rather than an exact geographical reproduction.

The main adaptations include:

- Transfer of the study area from Kenya to Styria, Austria
- Selection of four environmental suitability criteria
- Use of growing-season rather than annual climate indicators
- Use of soil polygons as spatial analysis units
- Implementation of the GIS-AHP methodology in Python

Several methodological limitations must be considered when interpreting the results:

- Spatial aggregation of slope values may conceal local variability within individual soil polygons.
- Nearest-neighbour climate assignment assumes that the selected climate point adequately represents the corresponding soil polygon.
- The analysis is limited by the spatial and temporal characteristics of the available input datasets.
- Additional environmental criteria, including soil drainage, texture, electrical conductivity, elevation and land use, are not explicitly considered.
- The weighted linear combination allows favourable environmental conditions to compensate for unfavourable conditions.
- The selected suitability thresholds and AHP weights influence the final classification and require scientific justification.

The resulting suitability assessment should therefore be interpreted as a model-based estimation of potential agricultural suitability rather than a validated recommendation for paprika cultivation.

A more detailed discussion of methodological decisions, deviations from the original study and reproducibility challenges is provided in the accompanying synthesis report.

## Reproducibility

Reproducibility is supported through:

- Executable marimo notebooks combining Python code and methodological explanations
- Alternative standalone Python scripts in case of notebook compatibility issues
- Relative file paths and a structured repository organization
- Dependency management using uv
- Version-controlled project configuration (`pyproject.toml`) and dependency lockfile (`uv.lock`)
- Documented input datasets and processing steps
- Explicit suitability thresholds, AHP weights and classification boundaries
- Consistent handling of missing environmental attributes
- Standardized spatial output formats (GeoPackage)

## Collaboration and AI transparency

Group responsibilities and collaboration agreements are documented in [group_contract.md](docs/group_contract.md).

The repository uses Git for version control and collaborative development. Contributions should be documented through meaningful and descriptive commits.

Guidelines for the responsible use of AI-assisted development are provided in [AGENTS.md](AGENTS.md).

AI assistance has been used to support this work, however AI-generated suggestions must be critically reviewed and verified by the group members.

## References

Otieno, M. A., Gitari, H. I., Maitra, S., & Nungula, E. Z. (2023).
GIS-AHP Technique Land Suitability Assessment for Capsicum
(*Capsicum annuum* L.) Production.
*International Journal of Bioresource Science, 10*(1), 19–30.
https://doi.org/10.30954/2347-9655.01.2023.3 
