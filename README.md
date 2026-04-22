# Tesla Model 3 Demand Planning Case Study

A Python-based matching engine for assigning Tesla Model 3 vehicles to customer orders based on configuration compatibility, geographic constraints, and business priority rules.

## Project Overview

This project solves a constrained vehicle-to-order matching problem using the Tesla case study workbook. The pipeline reads the source Excel file, cleans and prepares the data, answers all five assignment questions, and saves the required outputs.

The logic is implemented in `main.py`, which covers:

- loading the workbook sheets
- filtering ineligible records
- preparing matching keys
- calculating Q1 and Q2 counts
- generating optimized matches for Q3 and Q4
- building the Q5 dashboard image

## Summary of Results

Based on the current implementation in `main.py`, the results are:

| Question | Answer |
|----------|--------|
| Q1. Vehicles with a match across all geographies | 485 |
| Q2. Vehicles with a match within the same logistics route | 411 |
| Q3. Optimized matches at the same location | 253 |
| Q4. Optimized matches within the same logistics route | 376 |
| Q5. Dashboard | `outputs/Q5_dashboard.png` |

## Correct Project Structure

Below is the project structure based on the provided folder layout.

```text
project-root/
├── HTML Dashboard/
│   └── index.html
├── PythonScript/
│   ├── data/
│   │   └── Tesla Demand Planning, Technical Case Study.xlsx
│   └── main.py
└── README.md
```

## Important Note About Paths

The paths inside `main.py` are:

- `data/Tesla Demand Planning, Technical Case Study.xlsx`
- `outputs/`

Because of that, `main.py` should be run from inside the `PythonScript` folder so the relative paths resolve correctly.

## How to Run

### 1. Install dependencies

```bash
pip install pandas numpy matplotlib openpyxl
```

### 2. Go to the Python script folder

```bash
cd PythonScript
```

### 3. Run the script

```bash
python main.py
```

## Expected Output Files

When `main.py` runs successfully, it creates an `outputs/` folder inside `PythonScript/` and saves:

```text
PythonScript/
├── outputs/
│   ├── Q3_optimized_matches.xlsx
│   ├── Q4_optimized_matches.xlsx
│   └── Q5_dashboard.png
```

It also prints the Q1 and Q2 results to the console.

## Input Data

The script reads the Excel workbook:

```text
PythonScript/data/Tesla Demand Planning, Technical Case Study.xlsx
```

It loads three sheets:

- `vehicle`
- `order`
- `location`

## Approach

The assignment is treated as a constrained matching problem rather than a simple join.

### Step 1. Load data
The script reads the three workbook sheets into pandas DataFrames.

### Step 2. Clean and prepare data
The following preparation steps are applied:

- records with `is_available_for_match == 0` are removed
- date columns are converted to normalized date values
- country is extracted from the order location string
- a `config_key` is created for matching
- location metadata is merged into both vehicle and order tables

### Step 3. Build the configuration key
Matching is based on:

- `country`
- `stage`
- `wheels`
- `paint`
- `seats`

These fields are combined into a single `config_key`.

Autopilot firmware is intentionally excluded from matching, which is also documented directly in the code comments.

### Step 4. Answer Q1
Q1 counts how many vehicles have a matching order configuration anywhere across all geographies.

### Step 5. Answer Q2
Q2 counts how many vehicles have a matching order configuration within the same logistics route.

### Step 6. Answer Q3
Q3 generates optimized one-to-one matches where:

- vehicle and order have the same `config_key`
- vehicle and order are in the exact same `location`

Priority order used in the code:

1. oldest `reservation_date`
2. oldest `factory_gate_date`

The result is written to:

```text
PythonScript/outputs/Q3_optimized_matches.xlsx
```

### Step 7. Answer Q4
Q4 generates optimized one-to-one matches where:

- vehicle and order have the same `config_key`
- vehicle and order are in the same `logistics_route`

Geographic priority is applied as:

1. same location
2. same metro
3. same logistics route

Then the matches are sorted using:

1. oldest `reservation_date`
2. oldest `factory_gate_date`
3. closest geography

The submission file is written to:

```text
PythonScript/outputs/Q4_optimized_matches.xlsx
```

### Step 8. Answer Q5
The script builds a static six-panel dashboard using matplotlib and saves it as:

```text
PythonScript/outputs/Q5_dashboard.png
```

## Dashboard File

The project structure also includes:

```text
HTML Dashboard/index.html
```

This README only confirms the file location based on the provided folder structure. The dashboard logic inside that HTML file is not described here, since the validated implementation reviewed for this README was `main.py`.

## Key Assumptions

1. A valid match requires the same:
   - country
   - stage
   - wheels
   - paint
   - seats

2. Orders do not have a direct country column, so country is extracted from the `location` field.

3. Ineligible records are excluded before any matching is performed.

4. Matching is one-to-one:
   - one vehicle can match only one order
   - one order can match only one vehicle

5. The greedy assignment logic is deterministic because the candidate pairs are sorted before assignment.

## Main Functions in `main.py`

- `load_data(path)`  
  Loads the `vehicle`, `order`, and `location` sheets.

- `clean_data(vehicle, order, location)`  
  Applies filtering, date normalization, country extraction, config key creation, and metadata merges.

- `answer_q1(vehicle, order)`  
  Computes the count for Q1.

- `answer_q2(vehicle, order)`  
  Computes the count for Q2.

- `answer_q3(vehicle, order, output_path)`  
  Generates same-location optimized matches and writes the Excel output.

- `geo_priority(row)`  
  Assigns geographic priority for Q4.

- `answer_q4(vehicle, order, output_path)`  
  Generates route-constrained optimized matches and writes the Excel output.

- `build_dashboard(vehicle, order, q4_df, output_path)`  
  Creates the Q5 dashboard image.

- `main()`  
  Runs the full pipeline end to end.

## Notes

- The README has been updated to match the provided folder structure image.
- The earlier structure that referenced folders such as `dashboard/`, `notebook/`, and a top-level `data/` folder does not match the provided project layout.
- This updated version is aligned with the actual `main.py` paths and the structure image you shared.
