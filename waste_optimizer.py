import networkx as nx
import random
import math


# ==========================================
# SMART WASTE COLLECTION CONFIGURATION
# ==========================================

DEPOT = "Depot"

# Waste-bin fill percentage
WASTE_DEMAND = {
    "A": 92,
    "B": 35,
    "C": 87,
    "D": 45,
    "E": 96
}

# Road connections and distances in KM
ROADS = [
    ("Depot", "A", 4),
    ("Depot", "B", 6),
    ("A", "B", 2),
    ("A", "C", 5),
    ("B", "C", 2),
    ("B", "D", 5),
    ("C", "D", 3),
    ("C", "E", 6),
    ("D", "E", 2),
    ("D", "Depot", 9),
    ("E", "Depot", 10)
]

# Collection threshold
DEFAULT_THRESHOLD = 90

# Kept only for compatibility with the old dashboard.
# Truck capacity is not used in this optimizer.
TRUCK_CAPACITY = None


# ==========================================
# CREATE ROAD NETWORK
# ==========================================

def create_road_network(waste_demand, roads=None):

    graph = nx.Graph()

    if roads is None:
        roads = ROADS

    graph.add_node(DEPOT)

    for road in roads:

        if isinstance(road, dict):
            start = road.get("from")
            end = road.get("to")
            distance = road.get("distance")

        else:
            start, end, distance = road

        if start is None or end is None:
            continue

        distance = float(distance)

        if distance <= 0:
            raise ValueError("Road distance must be greater than zero.")

        graph.add_edge(
            str(start),
            str(end),
            weight=distance
        )

    # Add waste-bin locations to the graph
    for location in waste_demand:

        location = str(location)

        if location not in graph:
            graph.add_node(location)

            # Connect newly added locations to the depot
            graph.add_edge(
                DEPOT,
                location,
                weight=5.0
            )

    if not nx.is_connected(graph):
        raise ValueError(
            "Road network is disconnected. "
            "Please connect all locations to the depot."
        )

    return graph


# ==========================================
# DIJKSTRA SHORTEST DISTANCE
# ==========================================

def shortest_distance(graph, start, end):

    try:
        return nx.dijkstra_path_length(
            graph,
            start,
            end,
            weight="weight"
        )

    except nx.NetworkXNoPath:
        return float("inf")


# ==========================================
# EXPAND ROUTE USING DIJKSTRA
# ==========================================

def expand_route(graph, route):

    complete_route = []

    if not route:
        return complete_route

    for index in range(len(route) - 1):

        start = route[index]
        end = route[index + 1]

        path = nx.dijkstra_path(
            graph,
            start,
            end,
            weight="weight"
        )

        if index == 0:
            complete_route.extend(path)
        else:
            complete_route.extend(path[1:])

    return complete_route


# ==========================================
# CALCULATE ROUTE DISTANCE
# ==========================================

def calculate_route_distance(graph, route):

    total_distance = 0.0

    for index in range(len(route) - 1):

        start = route[index]
        end = route[index + 1]

        total_distance += graph[start][end]["weight"]

    return round(total_distance, 2)


# ==========================================
# SELECT BINS ABOVE THRESHOLD
# ==========================================

def get_collection_locations(
    waste_demand,
    threshold=DEFAULT_THRESHOLD
):

    selected = []

    for location, percentage in waste_demand.items():

        if float(percentage) >= threshold:
            selected.append(str(location))

    return selected


# ==========================================
# MINIMUM TRUCK COUNT
# ==========================================

def minimum_trucks_required(waste_demand):

    selected = get_collection_locations(waste_demand)

    return 1 if selected else 0


# ==========================================
# TOTAL WASTE LEVEL
# ==========================================

def calculate_total_waste(waste_demand):

    return round(
        sum(float(value) for value in waste_demand.values()),
        2
    )


# ==========================================
# ALLOCATE BINS TO MULTIPLE TRUCKS
# ==========================================

def allocate_trucks(
    number_of_trucks,
    waste_demand,
    graph=None,
    threshold=DEFAULT_THRESHOLD
):

    selected_locations = get_collection_locations(
        waste_demand,
        threshold
    )

    if not selected_locations:
        return []

    number_of_trucks = max(1, int(number_of_trucks))

    number_of_trucks = min(
        number_of_trucks,
        len(selected_locations)
    )

    trucks = [
        {
            "truck": index + 1,
            "locations": [],
            "waste": 0
        }
        for index in range(number_of_trucks)
    ]

    if graph is None:
        graph = create_road_network(waste_demand)

    # Sort locations by distance from depot
    selected_locations.sort(
        key=lambda location: shortest_distance(
            graph,
            DEPOT,
            location
        ),
        reverse=True
    )

    # Distribute locations evenly among trucks
    for location in selected_locations:

        selected_truck = min(
            trucks,
            key=lambda truck: len(truck["locations"])
        )

        selected_truck["locations"].append(location)

        selected_truck["waste"] += float(
            waste_demand[location]
        )

    return trucks


# ==========================================
# GREEDY ROUTE OPTIMIZATION
# ==========================================

def greedy_route(graph, locations):

    if not locations:
        return [DEPOT, DEPOT]

    remaining = list(locations)

    route = [DEPOT]
    current = DEPOT

    while remaining:

        next_location = min(
            remaining,
            key=lambda location: shortest_distance(
                graph,
                current,
                location
            )
        )

        route.append(next_location)

        remaining.remove(next_location)

        current = next_location

    route.append(DEPOT)

    return route


# ==========================================
# ANT COLONY OPTIMIZATION
# ==========================================

def aco_route(
    graph,
    locations,
    ants=30,
    iterations=80,
    alpha=1.0,
    beta=3.0,
    evaporation=0.45,
    seed=42
):

    if not locations:
        return [DEPOT, DEPOT]

    if len(locations) == 1:
        return [DEPOT, locations[0], DEPOT]

    random.seed(seed)

    nodes = list(locations)

    all_nodes = [DEPOT] + nodes

    distances = {}

    for start in all_nodes:

        for end in all_nodes:

            if start == end:
                distances[(start, end)] = 0

            else:
                distances[(start, end)] = shortest_distance(
                    graph,
                    start,
                    end
                )

    pheromone = {}

    for start in all_nodes:

        for end in all_nodes:

            if start != end:
                pheromone[(start, end)] = 1.0

    best_route = None
    best_distance = float("inf")

    for iteration in range(iterations):

        iteration_routes = []

        for ant in range(ants):

            unvisited = nodes.copy()

            route = [DEPOT]
            current = DEPOT

            while unvisited:

                probabilities = []

                for candidate in unvisited:

                    distance = distances[(current, candidate)]

                    pheromone_value = pheromone[
                        (current, candidate)
                    ]

                    visibility = 1.0 / max(distance, 0.001)

                    probability = (
                        (pheromone_value ** alpha)
                        *
                        (visibility ** beta)
                    )

                    probabilities.append(probability)

                total_probability = sum(probabilities)

                if total_probability <= 0:
                    next_location = random.choice(unvisited)

                else:

                    probabilities = [
                        value / total_probability
                        for value in probabilities
                    ]

                    next_location = random.choices(
                        unvisited,
                        weights=probabilities,
                        k=1
                    )[0]

                route.append(next_location)

                unvisited.remove(next_location)

                current = next_location

            route.append(DEPOT)

            distance = sum(
                distances[(route[i], route[i + 1])]
                for i in range(len(route) - 1)
            )

            iteration_routes.append((route, distance))

            if distance < best_distance:

                best_distance = distance
                best_route = route.copy()

        # Evaporate pheromone
        for key in pheromone:

            pheromone[key] *= (1 - evaporation)

            pheromone[key] = max(
                pheromone[key],
                0.0001
            )

        # Deposit pheromone
        for route, distance in iteration_routes:

            deposit = 1.0 / max(distance, 0.001)

            for index in range(len(route) - 1):

                edge = (
                    route[index],
                    route[index + 1]
                )

                pheromone[edge] += deposit

                reverse_edge = (
                    route[index + 1],
                    route[index]
                )

                if reverse_edge in pheromone:
                    pheromone[reverse_edge] += deposit

    return best_route


# ==========================================
# BUILD TRUCK RESULT
# ==========================================

def build_truck_result(
    graph,
    trucks,
    ga_population=60,
    ga_generations=180,
    mutation_rate=0.15,
    seed=42
):

    results = []

    for truck in trucks:

        locations = truck["locations"]

        # Greedy route
        initial_order = greedy_route(
            graph,
            locations
        )

        # ACO optimized route
        optimized_order = aco_route(
            graph,
            locations,
            ants=30,
            iterations=80,
            seed=seed + truck["truck"]
        )

        # Expand routes through actual roads
        initial_route = expand_route(
            graph,
            initial_order
        )

        optimized_route = expand_route(
            graph,
            optimized_order
        )

        initial_distance = calculate_route_distance(
            graph,
            initial_route
        )

        optimized_distance = calculate_route_distance(
            graph,
            optimized_route
        )

        distance_saved = (
            initial_distance - optimized_distance
        )

        results.append({

            "truck": truck["truck"],

            "locations": locations,

            "waste": round(truck["waste"], 2),

            "initial_order": initial_order,

            "optimized_order": optimized_order,

            "initial_route": initial_route,

            "route": optimized_route,

            "initial_distance": initial_distance,

            "distance": optimized_distance,

            "distance_saved": round(distance_saved, 2)

        })

    return results


# ==========================================
# MAIN OPTIMIZATION FUNCTION
# ==========================================

def run_optimization(
    waste_demand=None,
    number_of_trucks=4,
    roads=None,
    ga_population=60,
    ga_generations=180,
    mutation_rate=0.15,
    seed=42,
    threshold=DEFAULT_THRESHOLD
):

    if waste_demand is None:
        waste_demand = WASTE_DEMAND.copy()

    else:
        waste_demand = {
            str(location): float(value)
            for location, value in waste_demand.items()
        }

    if roads is None:
        roads = ROADS.copy()

    else:
        roads = list(roads)

    if not waste_demand:
        raise ValueError("No waste bins available.")

    for location, percentage in waste_demand.items():

        if not 0 <= percentage <= 100:
            raise ValueError(
                f"Waste percentage for {location} "
                "must be between 0 and 100."
            )

    graph = create_road_network(
        waste_demand,
        roads
    )

    trucks = allocate_trucks(
        number_of_trucks,
        waste_demand,
        graph,
        threshold
    )

    results = build_truck_result(
        graph,
        trucks,
        ga_population=ga_population,
        ga_generations=ga_generations,
        mutation_rate=mutation_rate,
        seed=seed
    )

    initial_total = sum(
        item["initial_distance"]
        for item in results
    )

    optimized_total = sum(
        item["distance"]
        for item in results
    )

    saved = initial_total - optimized_total

    percentage = (
        (saved / initial_total) * 100
        if initial_total > 0 else 0.0
    )

    return {

        "total_waste": calculate_total_waste(
            waste_demand
        ),

        "minimum_trucks": minimum_trucks_required(
            waste_demand
        ),

        "trucks_used": len(results),

        "initial_total_distance": round(
            initial_total, 2
        ),

        "improved_total_distance": round(
            optimized_total, 2
        ),

        "total_distance": round(
            optimized_total, 2
        ),

        "distance_saved": round(
            saved, 2
        ),

        "improvement_percentage": round(
            percentage, 2
        ),

        "initial_results": results,

        "results": results,

        "graph": graph,

        "selected_locations": get_collection_locations(
            waste_demand,
            threshold
        ),

        "threshold": threshold,

        "algorithm": "Dijkstra + Greedy + Ant Colony Optimization"

    }


# ==========================================
# TEST THE OPTIMIZER
# ==========================================

def main():

    print("\n" + "=" * 60)
    print(" SMART WASTE COLLECTION AND ROUTE OPTIMIZATION ")
    print("=" * 60)

    result = run_optimization(
        waste_demand=WASTE_DEMAND,
        number_of_trucks=4,
        threshold=90
    )

    print("\nWASTE SUMMARY")
    print("-" * 60)

    print("Total waste level:", result["total_waste"], "%")

    print(
        "Collection threshold:",
        result["threshold"],
        "%"
    )

    print(
        "Selected bins:",
        result["selected_locations"]
    )

    print(
        "Trucks used:",
        result["trucks_used"]
    )

    print("\nTRUCK ROUTES")
    print("-" * 60)

    for truck in result["results"]:

        print("\nTruck:", truck["truck"])

        print(
            "Locations:",
            ", ".join(truck["locations"])
        )

        print(
            "Greedy route:",
            " -> ".join(truck["initial_route"])
        )

        print(
            "Greedy distance:",
            truck["initial_distance"],
            "KM"
        )

        print(
            "ACO route:",
            " -> ".join(truck["route"])
        )

        print(
            "ACO distance:",
            truck["distance"],
            "KM"
        )

        print(
            "Distance saved:",
            truck["distance_saved"],
            "KM"
        )

    print("\nOVERALL PERFORMANCE")
    print("-" * 60)

    print(
        "Greedy total distance:",
        result["initial_total_distance"],
        "KM"
    )

    print(
        "ACO total distance:",
        result["improved_total_distance"],
        "KM"
    )

    print(
        "Distance saved:",
        result["distance_saved"],
        "KM"
    )

    print(
        "Improvement:",
        result["improvement_percentage"],
        "%"
    )

    print("\nAlgorithm:", result["algorithm"])

    print("\nOPTIMIZATION COMPLETED.")


if __name__ == "__main__":
    main()