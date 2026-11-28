
import math
import random
import networkx as nx

DEPOT = "D"
TRUCK_CAPACITY = 100

WASTE_DEMAND = {
    "A": 25, "B": 30, "C": 20, "E": 35, "F": 25,
    "G": 30, "H": 20, "I": 25, "J": 30
}

ROADS = [
    ("D", "A", 2), ("D", "B", 4),
    ("A", "B", 2), ("A", "C", 3),
    ("B", "C", 2), ("B", "E", 4),
    ("C", "F", 3), ("E", "F", 2),
    ("E", "G", 3), ("F", "G", 2),
    ("F", "H", 4), ("G", "H", 2),
    ("G", "I", 3), ("H", "I", 2),
    ("H", "J", 4), ("I", "J", 2),
    ("J", "D", 7), ("C", "D", 5),
    ("E", "D", 6), ("I", "D", 6),
    ("A", "E", 5), ("B", "F", 5),
    ("C", "G", 6)
]


def create_road_network(waste_demand, roads):
    graph = nx.Graph()
    graph.add_node(DEPOT)
    graph.add_nodes_from(waste_demand.keys())

    for start, end, distance in roads:
        if start not in graph or end not in graph:
            raise ValueError(
                f"Road {start}-{end} uses an unknown location. "
                "Add the location first."
            )
        if start == end:
            raise ValueError("A road must connect two different locations.")
        if distance <= 0:
            raise ValueError("Road distance must be positive.")
        graph.add_edge(start, end, weight=float(distance))

    if not nx.is_connected(graph):
        unreachable = sorted(
            set(graph.nodes) -
            nx.node_connected_component(graph, DEPOT)
        )
        raise ValueError(
            "Road network is disconnected. Connect these locations "
            "to the depot: " + ", ".join(unreachable)
        )

    return graph


def calculate_total_waste(waste_demand):
    return sum(waste_demand.values())


def minimum_trucks_required(waste_demand):
    total = calculate_total_waste(waste_demand)
    return math.ceil(total / TRUCK_CAPACITY)


def allocate_trucks(number_of_trucks, waste_demand):
    if number_of_trucks < 1:
        raise ValueError("At least one truck is required.")

    if not waste_demand:
        raise ValueError("Add at least one collection place.")

    for location, demand in waste_demand.items():
        if not isinstance(demand, (int, float)) or demand <= 0:
            raise ValueError(
                f"Waste at {location} must be greater than zero."
            )

        if demand > TRUCK_CAPACITY:
            raise ValueError(
                f"{location} has {demand} KG waste. "
                f"One location cannot exceed {TRUCK_CAPACITY} KG."
            )

    total = calculate_total_waste(waste_demand)
    minimum = minimum_trucks_required(waste_demand)

    if number_of_trucks * TRUCK_CAPACITY < total:
        raise ValueError(
            f"Insufficient truck capacity. Need at least {minimum} trucks."
        )

    locations = sorted(
        waste_demand.items(),
        key=lambda item: item[1],
        reverse=True
    )

    for truck_count in range(minimum, number_of_trucks + 1):
        bins = [
            {
                "truck": i + 1,
                "capacity": TRUCK_CAPACITY,
                "waste": 0,
                "locations": []
            }
            for i in range(truck_count)
        ]

        def backtrack(index):
            if index == len(locations):
                return True

            location, demand = locations[index]
            tried_loads = set()

            for truck in bins:
                current_load = truck["waste"]

                if current_load in tried_loads:
                    continue

                if current_load + demand <= TRUCK_CAPACITY:
                    tried_loads.add(current_load)
                    truck["waste"] += demand
                    truck["locations"].append(location)

                    if backtrack(index + 1):
                        return True

                    truck["waste"] -= demand
                    truck["locations"].remove(location)

            return False

        if backtrack(0):
            return [
                truck for truck in bins if truck["locations"]
            ]

    raise ValueError("Unable to allocate all collection places.")


def dijkstra_path(graph, start, end):
    return nx.dijkstra_path(
        graph, start, end, weight="weight"
    )


def dijkstra_distance(graph, start, end):
    return nx.dijkstra_path_length(
        graph, start, end, weight="weight"
    )


def build_distance_matrix(graph, locations):
    nodes = [DEPOT] + list(locations)
    matrix = {}

    for source in nodes:
        distances = nx.single_source_dijkstra_path_length(
            graph, source, weight="weight"
        )

        for target in nodes:
            matrix[(source, target)] = float(distances[target])

    return matrix


def initial_route(graph, locations, distance_matrix=None):
    remaining = set(locations)
    current = DEPOT
    order = []

    while remaining:
        if distance_matrix is None:
            next_location = min(
                remaining,
                key=lambda loc: dijkstra_distance(
                    graph, current, loc
                )
            )
        else:
            next_location = min(
                remaining,
                key=lambda loc: distance_matrix[(current, loc)]
            )

        order.append(next_location)
        remaining.remove(next_location)
        current = next_location

    return order


def calculate_route_distance(
    graph, order, distance_matrix=None
):
    sequence = [DEPOT] + list(order) + [DEPOT]
    total = 0.0

    for start, end in zip(sequence, sequence[1:]):
        if distance_matrix is None:
            total += dijkstra_distance(graph, start, end)
        else:
            total += distance_matrix[(start, end)]

    return total


def expand_route(graph, order):
    sequence = [DEPOT] + list(order) + [DEPOT]
    full_route = []

    for index, (start, end) in enumerate(
        zip(sequence, sequence[1:])
    ):
        path = dijkstra_path(graph, start, end)

        if index == 0:
            full_route.extend(path)
        else:
            full_route.extend(path[1:])

    return full_route


def _order_crossover(parent_a, parent_b, rng):
    size = len(parent_a)

    if size < 2:
        return list(parent_a)

    left, right = sorted(rng.sample(range(size), 2))
    child = [None] * size
    child[left:right + 1] = parent_a[left:right + 1]

    remaining = [
        gene for gene in parent_b if gene not in child
    ]

    fill_positions = (
        list(range(right + 1, size)) +
        list(range(0, left))
    )

    for position, gene in zip(fill_positions, remaining):
        child[position] = gene

    return child


def genetic_algorithm(
    graph,
    initial_order,
    population_size=60,
    generations=180,
    mutation_rate=0.15,
    seed=42
):
    rng = random.Random(seed)
    locations = list(initial_order)

    if len(locations) < 2:
        return (
            list(initial_order),
            calculate_route_distance(graph, initial_order)
        )

    distance_matrix = build_distance_matrix(
        graph, locations
    )

    def fitness_distance(chromosome):
        return calculate_route_distance(
            graph,
            chromosome,
            distance_matrix=distance_matrix
        )

    population_size = max(10, int(population_size))
    generations = max(1, int(generations))

    population = [list(initial_order)]

    while len(population) < population_size:
        chromosome = list(locations)
        rng.shuffle(chromosome)
        population.append(chromosome)

    best_order = list(initial_order)
    best_distance = fitness_distance(best_order)

    def tournament_select(pop):
        contenders = rng.sample(
            pop, k=min(4, len(pop))
        )
        return min(contenders, key=fitness_distance)

    for _ in range(generations):
        population.sort(key=fitness_distance)

        if fitness_distance(population[0]) < best_distance:
            best_order = list(population[0])
            best_distance = fitness_distance(best_order)

        next_population = [
            list(chromosome)
            for chromosome in population[:2]
        ]

        while len(next_population) < population_size:
            parent_a = tournament_select(population)
            parent_b = tournament_select(population)

            child = _order_crossover(
                parent_a, parent_b, rng
            )

            if rng.random() < mutation_rate and len(child) >= 2:
                i, j = rng.sample(range(len(child)), 2)
                child[i], child[j] = child[j], child[i]

            next_population.append(child)

        population = next_population

    population.sort(key=fitness_distance)

    if fitness_distance(population[0]) < best_distance:
        best_order = list(population[0])
        best_distance = fitness_distance(best_order)

    initial_distance = fitness_distance(initial_order)

    if best_distance > initial_distance:
        return list(initial_order), initial_distance

    return best_order, best_distance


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
        locations = list(truck["locations"])

        matrix = build_distance_matrix(
            graph, locations
        )

        original_order = initial_route(
            graph, locations, matrix
        )

        original_distance = calculate_route_distance(
            graph, original_order, matrix
        )

        optimized_order, optimized_distance = genetic_algorithm(
            graph,
            original_order,
            population_size=ga_population,
            generations=ga_generations,
            mutation_rate=mutation_rate,
            seed=seed + truck["truck"]
        )

        results.append({
            "truck": truck["truck"],
            "capacity": TRUCK_CAPACITY,
            "waste": truck["waste"],
            "locations": locations,
            "initial_order": original_order,
            "initial_route": expand_route(
                graph, original_order
            ),
            "initial_distance": round(original_distance, 2),
            "optimized_order": optimized_order,
            "route": expand_route(
                graph, optimized_order
            ),
            "distance": round(optimized_distance, 2),
            "distance_saved": round(
                original_distance - optimized_distance, 2
            )
        })

    return results


def run_optimization(
    number_of_trucks=4,
    waste_demand=None,
    roads=None,
    ga_population=60,
    ga_generations=180,
    mutation_rate=0.15,
    seed=42
):
    if waste_demand is None:
        waste_demand = WASTE_DEMAND.copy()
    else:
        waste_demand = dict(waste_demand)

    if roads is None:
        roads = ROADS.copy()
    else:
        roads = list(roads)

    graph = create_road_network(
        waste_demand, roads
    )

    trucks = allocate_trucks(
        number_of_trucks, waste_demand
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
        item["initial_distance"] for item in results
    )

    optimized_total = sum(
        item["distance"] for item in results
    )

    saved = initial_total - optimized_total

    percentage = (
        saved / initial_total * 100
        if initial_total else 0.0
    )

    return {
        "total_waste": calculate_total_waste(waste_demand),
        "minimum_trucks": minimum_trucks_required(waste_demand),
        "trucks_used": len(results),
        "initial_total_distance": round(initial_total, 2),
        "improved_total_distance": round(optimized_total, 2),
        "total_distance": round(optimized_total, 2),
        "distance_saved": round(saved, 2),
        "improvement_percentage": round(percentage, 2),
        "initial_results": results,
        "results": results,
        "graph": graph,
        "algorithm": "Dijkstra + Genetic Algorithm"
    }
