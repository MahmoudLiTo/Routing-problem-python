import pandas as pd
import regex as re
import os


def clean_token(tok: str) -> str:
    """Strip spaces and trailing ',None' artifacts from string tokens."""
    if not isinstance(tok, str):
        return tok
    t = tok.strip()
    if t.endswith(",None"):
        t = t[:-5]
    return t.strip()


def try_parse_pair(s: str):
    """Try to parse 'lat,lon' pairs directly from string."""
    if not isinstance(s, str):
        return None, None
    parts = [p.strip() for p in s.split(",")]
    if len(parts) >= 2:
        try:
            return float(parts[0]), float(parts[1])
        except Exception:
            return None, None
    return None, None


def load_and_preprocess_excel(filename: str):
    """
    Loads the Excel file (from same folder), cleans coordinates, and merges pickup/drop data.
    Returns:
        nodes_df, persons_df, vehicles_df, agg_persons, bad_pairs
    """
    # Build absolute path to file in same folder as this script
    base_dir = os.path.dirname(os.path.abspath(__file__))
    excel_path = os.path.join(base_dir, filename)

    print(f"📘 Loading Excel file from: {excel_path}")
    nodes_df = pd.read_excel(excel_path, sheet_name="MD GPS ROUTES PU & DO ")
    persons_df = pd.read_excel(excel_path, sheet_name="MD Person Allocation")

    # -------------------- Vehicles --------------------
    vehicles = nodes_df[['Route Name', 'Bus Capacity (min_max)', 'Route Cost Total', 'Km / route (one way)']].drop_duplicates()
    vehicles['costkm'] = vehicles['Route Cost Total'] / vehicles['Km / route (one way)']

    vehicles["Bus_Capacity_c"] = (
        vehicles["Bus Capacity (min_max)"]
        .astype(str)
        .str.strip()
        .apply(lambda x: re.split(r"[_-]", x))
        .apply(lambda x: (
            int(sum(map(int, x)) / len(x)) if all(i.isdigit() for i in x) else pd.NA
        ))
    )

    # -------------------- Persons: Clean & Merge --------------------
    nodes_df = nodes_df.drop_duplicates(subset=["Route Name", "Station Name", "Station Type"])
    persons_df['PickUp_clean'] = persons_df['PickUp Location'].astype(str).apply(clean_token)
    persons_df['DropOff_clean'] = persons_df['DropOff Location'].astype(str).apply(clean_token)

    # Merge pickup coords
    df_pickup = nodes_df[nodes_df['Station Type'].str.lower().str.contains('pick')]
    df_persons = persons_df.merge(
        df_pickup[['Route Name', 'Station Name', 'Latitudine', 'Longitudine']],
        left_on=['PickUp_clean', 'Assigned Route'],
        right_on=['Station Name', 'Route Name'],
        how='left'
    ).rename(columns={'Latitudine': 'Pickup_Lat', 'Longitudine': 'Pickup_Lon'}).drop(columns=['Station Name'])

    # Merge dropoff coords
    df_dropoff = nodes_df[nodes_df['Station Type'].str.lower().str.contains('drop')]
    df_persons = df_persons.merge(
        df_dropoff[['Route Name', 'Station Name', 'Latitudine', 'Longitudine']],
        left_on=['DropOff_clean', 'Assigned Route'],
        right_on=['Station Name', 'Route Name'],
        how='left'
    ).rename(columns={'Latitudine': 'Dropoff_Lat', 'Longitudine': 'Dropoff_Lon'}).drop(columns=['Station Name'])

    # -------------------- Fallbacks for missing coords --------------------
    df_persons['Pickup_Lat'] = df_persons['Pickup_Lat'].fillna(df_persons['PickUp Location'].astype(str).apply(lambda x: try_parse_pair(x)[0]))
    df_persons['Pickup_Lon'] = df_persons['Pickup_Lon'].fillna(df_persons['PickUp Location'].astype(str).apply(lambda x: try_parse_pair(x)[1]))
    df_persons['Dropoff_Lat'] = df_persons['Dropoff_Lat'].fillna(df_persons['DropOff Location'].astype(str).apply(lambda x: try_parse_pair(x)[0]))
    df_persons['Dropoff_Lon'] = df_persons['Dropoff_Lon'].fillna(df_persons['DropOff Location'].astype(str).apply(lambda x: try_parse_pair(x)[1]))

    # -------------------- Report unresolved coordinates --------------------
    bad = df_persons[~(df_persons['Pickup_Lat'].notna() & df_persons['Pickup_Lon'].notna() &
                       df_persons['Dropoff_Lat'].notna() & df_persons['Dropoff_Lon'].notna())]
    bad_pairs = bad[['PickUp Location', 'DropOff Location', 'Assigned Route', 'Pickup_Lat', 'Pickup_Lon', 'Dropoff_Lat', 'Dropoff_Lon']].drop_duplicates()

    if not bad_pairs.empty:
        out_path = os.path.join(base_dir, "data_coordinate_issues.csv")
        #bad_pairs.to_csv(out_path, index=False)
        print(f"⚠️ {len(bad_pairs)} pickup/dropoff pairs missing coordinates. Logged to {out_path}")

    # -------------------- Build Aggregated Persons --------------------
    df_persons['pickup_coord'] = df_persons['Pickup_Lat'].astype(str) + "," + df_persons['Pickup_Lon'].astype(str)
    df_persons['dropoff_coord'] = df_persons['Dropoff_Lat'].astype(str) + "," + df_persons['Dropoff_Lon'].astype(str)
    df_persons['demand'] = 1

    agg_persons = (
        df_persons
        .groupby(['pickup_coord', 'dropoff_coord', 'Assigned Route'], as_index=False)
        .agg({'demand': 'sum'})
    )
    agg_persons['pid'] = agg_persons.index

    return nodes_df, persons_df, vehicles, df_persons, agg_persons, bad_pairs
