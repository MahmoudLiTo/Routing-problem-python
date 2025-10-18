import os
import math
import pickle
import networkx as nx
import osmnx as ox

def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000.0
    phi1, phi2 = map(math.radians, [lat1, lat2])
    dphi, dlambda = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlambda/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def build_distance_matrix(coords, network_type, cache_file=None):
    if cache_file and os.path.exists(cache_file):
        with open(cache_file, 'rb') as f:
            return pickle.load(f)

    lats, lons = zip(*coords.values())
    lat_center, lon_center = sum(lats)/len(lats), sum(lons)/len(lons)
    N = len(coords)
    matrix = [[0]*N for _ in range(N)]
    keys = list(coords.keys())

    try:
        G = ox.graph_from_point((lat_center, lon_center), dist=50000, network_type=network_type)
        nodes = {nid: ox.nearest_nodes(G, lon, lat) for nid, (lat, lon) in coords.items()}
        for i, ni in enumerate(keys):
            lengths = nx.single_source_dijkstra_path_length(G, nodes[ni], weight='length')
            for j, nj in enumerate(keys):
                matrix[i][j] = 0 if i == j else int(lengths.get(nodes[nj], 1_000_000))
    except Exception:
        for i, ni in enumerate(keys):
            for j, nj in enumerate(keys):
                matrix[i][j] = 0 if i == j else int(haversine_m(*coords[ni], *coords[nj]))

    if cache_file:
        with open(cache_file, 'wb') as f:
            pickle.dump(matrix, f)
    return matrix