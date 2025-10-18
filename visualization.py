import folium, random

def plot_routes(agg_persons, res_df, coords, lat_center, lon_center, output_file):
    m = folium.Map(location=[lat_center, lon_center], zoom_start=9)
    colors = ['red','blue','green','purple','orange','darkred','lightred','beige','darkblue','darkgreen','cadetblue','darkpurple']

    for _, group in agg_persons.groupby('Assigned Route'):
        route_name = group['Assigned Route'].iloc[0]
        seq_row = res_df.loc[res_df['route'] == route_name]
        if seq_row.empty: continue
        seq = seq_row['seq'].iloc[0]
        coords_list = list(pd.unique(pd.concat([group['pickup_coord'], group['dropoff_coord']])))
        path = [(coords[t][0], coords[t][1]) for i, t in enumerate(coords_list) if i in seq and t in coords]

        if len(path) < 2: continue
        color = random.choice(colors)
        folium.PolyLine(path, color=color, weight=3, opacity=0.8, tooltip=route_name).add_to(m)
    m.save(output_file)
