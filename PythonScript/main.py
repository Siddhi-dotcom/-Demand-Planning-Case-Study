"""
Tesla Model 3 Demand Planning Case Study
-----------------------------------------

Run:
    python main.py

Outputs:
    outputs/Q3_optimized_matches.xlsx
    outputs/Q4_optimized_matches.xlsx
    outputs/Q5_dashboard.png

Console output:
    Q1 and Q2 vehicle counts printed with brief context
"""
## Uncomment below line to install dependencies (only once)
# pip install pandas numpy matplotlib

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt


# CONFIG

DATA_PATH   = "data/Tesla Demand Planning, Technical Case Study.xlsx"
OUTPUT_DIR  = "outputs"

TESLA_RED   = "#E31937"
TESLA_DARK  = "#1a1a1a"
TESLA_GRAY  = "#8c8c8c"
TESLA_LIGHT = "#f5f5f5"


# LOADING DATA
def load_data(path):
    vehicle  = pd.read_excel(path, sheet_name="vehicle")
    order    = pd.read_excel(path, sheet_name="order")
    location = pd.read_excel(path, sheet_name="location")
    return vehicle, order, location


# DATA CLEANING AND PREPARATION
def clean_data(vehicle, order, location):
    # Filtering ineligibles (is_available_for_match == 0)
    v = vehicle[vehicle["is_available_for_match"] == 1].copy()
    o = order[order["is_available_for_match"] == 1].copy()

    # Normalize dates
    v["factory_gate_date"] = pd.to_datetime(v["factory_gate_date"]).dt.normalize()
    o["reservation_date"]  = pd.to_datetime(o["reservation_date"]).dt.normalize()

    # Extract country from location for orders (order table has no country column)
    o["country"] = o["location"].str.split("-").str[1]

    # Build config_key for matching
    # Includes country, stage, wheels, paint, seats
    # Autopilot firmware is explicitly excluded per assignment rules
    cfg_cols = ["country", "stage", "wheels", "paint", "seats"]
    v["config_key"] = v[cfg_cols].agg("|".join, axis=1)
    o["config_key"] = o[cfg_cols].agg("|".join, axis=1)

    # Merge location metadata (metro, logistics_route) into both tables
    v = v.merge(location, on="location", how="left")
    o = o.merge(location, on="location", how="left")

    return v, o


# QUESTION 1 : How many vehicles have a match available across all geographies?
def answer_q1(vehicle, order):
    order_configs = set(order["config_key"])
    vehicle["has_any_match"] = vehicle["config_key"].isin(order_configs)
    return int(vehicle["has_any_match"].sum())


# QUESTION 2 : How many vehicles have a match available without moving cars between logistics routes?
def answer_q2(vehicle, order):
    order_route_configs = set(
        zip(order["config_key"], order["logistics_route"])
    )
    vehicle["route_config_tuple"] = list(
        zip(vehicle["config_key"], vehicle["logistics_route"])
    )
    vehicle["has_route_match"] = vehicle["route_config_tuple"].isin(order_route_configs)
    return int(vehicle["has_route_match"].sum())


# QUESTION 3 : Provide an optimized list of matches without moving cars between locations
# Time priority: oldest reservation_date, then oldest factory_gate_date
def answer_q3(vehicle, order, output_path):
    candidates = vehicle.merge(
        order,
        on=["config_key", "location"],
        suffixes=("_v", "_o")
    )

    # Sort by priority: oldest reservation first, then oldest factory gate first
    candidates = candidates.sort_values(
        by=["reservation_date", "factory_gate_date"],
        ascending=[True, True]
    )

    # Greedy assignment with mutual exclusivity
    matched_vins   = set()
    matched_orders = set()
    matches = []

    for _, row in candidates.iterrows():
        if row["vin"] in matched_vins or row["id"] in matched_orders:
            continue
        matches.append({"vin": row["vin"], "order_id": row["id"]})
        matched_vins.add(row["vin"])
        matched_orders.add(row["id"])

    df = pd.DataFrame(matches)
    df.to_excel(output_path, index=False)
    return df


# QUESTION 4 : Provide an optimized list of matches without moving cars between "logistics routes". 
# Geographic priority: location > metro > logistics_route
# Time priority: oldest reservation_date, then oldest factory_gate_date
def geo_priority(row):
    """
    Geographic proximity score ranking.
    1 = exact same location (best, no movement)
    2 = same metro, different location
    3 = same logistics route, different metro (still allowed)
    """
    if row["location_v"] == row["location_o"]:
        return 1
    elif row["metro_v"] == row["metro_o"]:
        return 2
    else:
        return 3


def answer_q4(vehicle, order, output_path):
    candidates = vehicle.merge(
        order,
        on=["config_key", "logistics_route"],
        suffixes=("_v", "_o")
    )

    candidates["geo_priority"] = candidates.apply(geo_priority, axis=1)

    # Sort: oldest reservation > oldest factory gate > closest geography
    candidates = candidates.sort_values(
        by=["reservation_date", "factory_gate_date", "geo_priority"],
        ascending=[True, True, True]
    )

    matched_vins   = set()
    matched_orders = set()
    matches = []

    for _, row in candidates.iterrows():
        if row["vin"] in matched_vins or row["id"] in matched_orders:
            continue
        matches.append({
            "vin":              row["vin"],
            "order_id":         row["id"],
            "geo_priority":     row["geo_priority"],
            "location_vehicle": row["location_v"],
            "location_order":   row["location_o"],
            "logistics_route":  row["logistics_route"]
        })
        matched_vins.add(row["vin"])
        matched_orders.add(row["id"])

    df = pd.DataFrame(matches)

    # Submission file only needs vin and order_id
    df[["vin", "order_id"]].to_excel(output_path, index=False)

    # Return full df for dashboard use
    return df


# QUESTION 5 : Visual dashboard saved as a PNG for review
def build_dashboard(vehicle, order, q3_df, q4_df, output_path):
    """
    Building a six-panel dashboard describing matching, distribution, and supply.
    Saved as a single PNG for easy viewing without a specialized environment.
    """
    fig, axes = plt.subplots(3, 2, figsize=(18, 20))
    fig.suptitle(
        "Tesla Model 3 Demand Planning and Matching Analysis",
        fontsize=20, fontweight="bold", y=0.98
    )
    fig.patch.set_facecolor(TESLA_LIGHT)

    for ax in axes.flatten():
        ax.set_facecolor("white")
        for spine in ax.spines.values():
            spine.set_color("#dddddd")

    # Panel 1: Matching funnel
    ax1 = axes[0, 0]
    stages = ["Eligible Vehicles", "Config Match\n(Any Geo)",
              "Same Route\nMatch", "Same Location\nMatch"]
    values = [
        len(vehicle),
        int(vehicle["has_any_match"].sum()),
        int(vehicle["has_route_match"].sum()),
        len(q3_df)
    ]
    colors = [TESLA_DARK, "#c0392b", TESLA_RED, "#e74c3c"]
    bars = ax1.barh(stages, values, color=colors, height=0.5)
    ax1.set_xlabel("Number of Vehicles", fontsize=11)
    ax1.set_title("Matching Funnel", fontsize=13, fontweight="bold", pad=15)
    for bar, val in zip(bars, values):
        ax1.text(bar.get_width() + 5, bar.get_y() + bar.get_height() / 2,
                 str(val), va="center", fontsize=12, fontweight="bold")
    ax1.invert_yaxis()

    # Panel 2: Stranded vehicles
    ax2 = axes[0, 1]
    stranded = (
        vehicle[vehicle["has_any_match"] & ~vehicle["has_route_match"]]
        ["logistics_route"].value_counts()
    )
    bars2 = ax2.bar(stranded.index, stranded.values, color=TESLA_RED, alpha=0.85)
    ax2.set_title("Stranded Vehicles by Logistics Route",
                  fontsize=13, fontweight="bold", pad=15)
    ax2.set_ylabel("Vehicles", fontsize=11)
    ax2.tick_params(axis="x", rotation=45)
    for bar in bars2:
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
                 str(int(bar.get_height())), ha="center", fontsize=10, fontweight="bold")

    # Panel 3: Supply vs demand
    ax3 = axes[1, 0]
    v_by_route = vehicle["logistics_route"].value_counts()
    o_by_route = order["logistics_route"].value_counts()
    routes = sorted(set(v_by_route.index) | set(o_by_route.index))
    v_counts = [v_by_route.get(r, 0) for r in routes]
    o_counts = [o_by_route.get(r, 0) for r in routes]
    x = np.arange(len(routes))
    width = 0.35
    ax3.bar(x - width/2, v_counts, width, label="Vehicles (Supply)", color=TESLA_DARK, alpha=0.85)
    ax3.bar(x + width/2, o_counts, width, label="Orders (Demand)",   color=TESLA_RED,  alpha=0.85)
    ax3.set_title("Supply vs Demand by Logistics Route",
                  fontsize=13, fontweight="bold", pad=15)
    ax3.set_ylabel("Count", fontsize=11)
    ax3.set_xticks(x)
    ax3.set_xticklabels(routes, rotation=45, ha="right")
    ax3.legend()

    # Panel 4: Geo priority donut
    ax4 = axes[1, 1]
    geo_labels = ["Exact Location\n(Priority 1)", "Same Metro\n(Priority 2)", "Same Route\n(Priority 3)"]
    geo_values = [
        (q4_df["geo_priority"] == 1).sum(),
        (q4_df["geo_priority"] == 2).sum(),
        (q4_df["geo_priority"] == 3).sum()
    ]
    wedges, texts, autotexts = ax4.pie(
        geo_values,
        labels=geo_labels,
        colors=[TESLA_DARK, TESLA_RED, TESLA_GRAY],
        autopct="%1.1f%%",
        explode=(0.05, 0.05, 0.05),
        startangle=90,
        textprops={"fontsize": 11}
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontweight("bold")
    ax4.set_title("Route-Optimized Match Quality",
                  fontsize=13, fontweight="bold", pad=15)

    # Panel 5: Top locations
    ax5 = axes[2, 0]
    top_locs = q4_df["location_vehicle"].value_counts().head(10)
    short_names = [
        loc.replace("NA-US-", "").replace("NA-CA-", "CA-").split("-")[-2]
        + " - " + loc.split("-")[-1]
        for loc in top_locs.index
    ]
    bars5 = ax5.barh(short_names, top_locs.values, color=TESLA_DARK, alpha=0.85)
    ax5.invert_yaxis()
    ax5.set_title("Top 10 Locations by Match Volume",
                  fontsize=13, fontweight="bold", pad=15)
    ax5.set_xlabel("Matches", fontsize=11)
    for bar in bars5:
        ax5.text(bar.get_width() + 0.2, bar.get_y() + bar.get_height() / 2,
                 str(int(bar.get_width())), va="center", fontsize=10, fontweight="bold")

    # Panel 6: Unmatched configs
    ax6 = axes[2, 1]
    unmatched = (
        vehicle[~vehicle["has_any_match"]]["config_key"].value_counts()
    )
    short_cfg = [c.replace("US|", "").replace("CA|", "CA ") for c in unmatched.index]
    bars6 = ax6.barh(short_cfg, unmatched.values, color=TESLA_GRAY, alpha=0.85)
    ax6.invert_yaxis()
    ax6.set_title("Unmatched Vehicle Configurations",
                  fontsize=13, fontweight="bold", pad=15)
    ax6.set_xlabel("Vehicles", fontsize=11)
    ax6.set_xlim(0, unmatched.max() + 1.5)
    for bar in bars6:
        ax6.text(bar.get_width() + 0.05, bar.get_y() + bar.get_height() / 2,
                 str(int(bar.get_width())), va="center", fontsize=10, fontweight="bold")

    plt.tight_layout(rect=[0, 0, 1, 0.97])
    plt.savefig(output_path, dpi=150, bbox_inches="tight", facecolor=TESLA_LIGHT)
    plt.close(fig)


# MAIN PIPELINE
def main():
    print("=" * 70)
    print("Tesla Model 3 Demand Planning Case Study")
    print("=" * 70)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 1. Load data
    print("\n[1/5] Loading data...")
    vehicle_raw, order_raw, location = load_data(DATA_PATH)
    print(f"      Vehicles: {len(vehicle_raw)} | Orders: {len(order_raw)} | Locations: {len(location)}")

    # 2. Clean and prepare
    print("\n[2/5] Cleaning and preparing data...")
    vehicle, order = clean_data(vehicle_raw, order_raw, location)
    print(f"      Eligible vehicles: {len(vehicle)} | Eligible orders: {len(order)}")

    # 3. Q1 and Q2 counts
    print("\n[3/5] Computing match availability...")
    q1 = answer_q1(vehicle, order)
    q2 = answer_q2(vehicle, order)

    # 4. Q3 and Q4 optimized lists
    print("\n[4/5] Running optimized matching...")
    q3_df = answer_q3(vehicle, order, f"{OUTPUT_DIR}/Q3_optimized_matches.xlsx")
    q4_df = answer_q4(vehicle, order, f"{OUTPUT_DIR}/Q4_optimized_matches.xlsx")

    # 5. Build dashboard
    print("\n[5/5] Building dashboard...")
    build_dashboard(vehicle, order, q3_df, q4_df, f"{OUTPUT_DIR}/Q5_dashboard.png")

    # Final summary
    print("\n" + "=" * 70)
    print("RESULTS")
    print("=" * 70)
    print(f"Q1  Vehicles with a match across all geographies : {q1}")
    print(f"Q2  Vehicles with a match within same route      : {q2}")
    print(f"Q3  Optimized matches at same location           : {len(q3_df)}")
    print(f"Q4  Optimized matches within route               : {len(q4_df)}")
    print(f"Q5  Dashboard saved                              : {OUTPUT_DIR}/Q5_dashboard.png")
    print("\nAll outputs saved to the 'outputs/' folder.")
    print("=" * 70)


if __name__ == "__main__":
    main()