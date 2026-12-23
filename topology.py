
import networkx as nx


def create_network():

    G = nx.Graph()

    # Internet source
    G.add_node("ISP", type="source", pos=(0, 2.5))

    # Network routers
    routers = {
        "R1": (1, 4),
        "R2": (1, 1),
        "R3": (2, 4),
        "R4": (2, 1),
        "R5": (3, 4),
        "R6": (3, 1)
    }

    for router, position in routers.items():
        G.add_node(
            router,
            type="router",
            pos=position
        )

    # Service endpoints
    endpoints = {
        "Hospital": (4.5, 5),
        "Emergency": (4.5, 4),
        "Banking": (4.5, 3),
        "Government": (4.5, 2),
        "Browsing": (4.5, 1),
        "Streaming": (4.5, 0)
    }

    for service, position in endpoints.items():
        G.add_node(
            service,
            type="service",
            pos=position
        )

    # Link format:
    # Source, Destination, Capacity (Mbps), Latency (ms)

    links = [
        ("ISP", "R1", 120, 5),
        ("ISP", "R2", 100, 8),

        ("R1", "R2", 60, 10),
        ("R1", "R3", 100, 5),
        ("R1", "R4", 60, 12),

        ("R2", "R3", 70, 12),
        ("R2", "R4", 80, 5),

        ("R3", "R4", 50, 10),
        ("R3", "R5", 90, 5),
        ("R4", "R6", 80, 5),

        ("R3", "R6", 50, 15),
        ("R4", "R5", 60, 15),
        ("R5", "R6", 50, 10),

        ("R5", "Hospital", 50, 5),
        ("R5", "Emergency", 40, 5),
        ("R5", "Banking", 30, 8),

        ("R6", "Government", 30, 8),
        ("R6", "Browsing", 30, 10),
        ("R6", "Streaming", 40, 10),

        ("R6", "Hospital", 30, 15)
    ]

    for source, target, capacity, latency in links:

        G.add_edge(
            source,
            target,
            capacity=capacity,
            original_capacity=capacity,
            latency=latency,
            load=0,
            active=True
        )

    return G


if __name__ == "__main__":

    G = create_network()

    print("Network created successfully!")
    print("Total nodes:", G.number_of_nodes())
    print("Total links:", G.number_of_edges())

    print("\nShortest path to Hospital:")

    path = nx.shortest_path(
        G,
        source="ISP",
        target="Hospital",
        weight="latency"
    )

    print(" -> ".join(path))
