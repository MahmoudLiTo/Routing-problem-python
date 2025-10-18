import pandas as pd
from ortools.constraint_solver import pywrapcp, routing_enums_pb2

def solve_route_with_or_tools(sub_dist_matrix, pickups_deliveries, demands, time_limit_sec=60, vehicle_capacity=9999):
    M = len(sub_dist_matrix)
    if M == 0: return None, None
    depot = M
    mgr = pywrapcp.RoutingIndexManager(M+1, 1, [depot], [depot])
    routing = pywrapcp.RoutingModel(mgr)

    def dist_cb(f, t):
        fn, tn = mgr.IndexToNode(f), mgr.IndexToNode(t)
        return 0 if depot in [fn, tn] else int(sub_dist_matrix[fn][tn])
    routing.SetArcCostEvaluatorOfAllVehicles(routing.RegisterTransitCallback(dist_cb))

    node_demands = [0]*(M+1)
    for i, (pu, do) in enumerate(pickups_deliveries):
        node_demands[pu] += demands[i]
        node_demands[do] -= demands[i]
    def dem_cb(i): return node_demands[mgr.IndexToNode(i)]
    routing.AddDimensionWithVehicleCapacity(routing.RegisterUnaryTransitCallback(dem_cb), 0, [int(vehicle_capacity)], True, 'Capacity')

    for pu, do in pickups_deliveries:
        routing.AddPickupAndDelivery(mgr.NodeToIndex(pu), mgr.NodeToIndex(do))
        routing.solver().Add(routing.VehicleVar(mgr.NodeToIndex(pu)) == routing.VehicleVar(mgr.NodeToIndex(do)))

    params = pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PARALLEL_CHEAPEST_INSERTION
    params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    params.time_limit.FromSeconds(time_limit_sec)
    sol = routing.SolveWithParameters(params)
    if not sol: return None, None

    seq, max_load, dim = [], 0, routing.GetDimensionOrDie('Capacity')
    i = routing.Start(0)
    while not routing.IsEnd(i):
        n = mgr.IndexToNode(i)
        if n < M:
            seq.append(n)
            max_load = max(max_load, sol.Value(dim.CumulVar(i)))
        i = sol.Value(routing.NextVar(i))
    return seq, max_load