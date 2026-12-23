
import networkx as nx


def baseline_routing(G, services):

    # Copy the original network
    network = G.copy()

    # Reset previous traffic loads
    for u, v, data in network.edges(data=True):
        data["load"] = 0

    # Create a graph containing active nodes and links
    active_network = nx.Graph()

    for node, data in network.nodes(data=True):
        if data.get("active", True):
            active_network.add_node(node, **data)

    for u, v, data in network.edges(data=True):

        if (
            data.get("active", True)
            and data["capacity"] > 0
            and u in active_network
            and v in active_network
        ):
            active_network.add_edge(u, v, **data)

    results = []
    logs = []

    # Process services in arrival order
    for service in services:

        name = service["name"]
        source = service["source"]
        target = service["target"]
        required = service["bandwidth"]

        result = {
            "service": name,
            "priority": service["priority"],
            "category": service["category"],
            "requested_bandwidth": required,
            "allocated_bandwidth": 0,
            "latency": None,
            "path": [],
            "status": "Disconnected",
            "reason": ""
        }

        try:

            # Prevent other service endpoints from
            # being used as intermediate routers
            allowed_nodes = [
                node
                for node, data in active_network.nodes(data=True)
                if data.get("type") != "service"
                or node in [source, target]
            ]

            routing_graph = active_network.subgraph(
                allowed_nodes
            )

            # Find shortest path using Dijkstra
            path = nx.shortest_path(
                routing_graph,
                source=source,
                target=target,
                weight="latency"
            )

            edges = list(zip(path[:-1], path[1:]))

            # Calculate total path latency
            total_latency = sum(
                network[u][v]["latency"]
                for u, v in edges
            )

            # Calculate remaining path bandwidth
            available_bandwidth = min(
                (
                    network[u][v]["capacity"]
                    - network[u][v]["load"]
                    for u, v in edges
                ),
                default=float("inf")
            )

            # Check whether bandwidth is sufficient
            if available_bandwidth >= required:

                # Allocate traffic on every link
                for u, v in edges:
                    network[u][v]["load"] += required

                result["path"] = path
                result["allocated_bandwidth"] = required
                result["latency"] = total_latency
                result["status"] = "Connected"

                result["reason"] = (
                    "Shortest path selected successfully"
                )

                logs.append(
                    f"{name}: Allocated {required} Mbps "
                    f"through {' -> '.join(path)}. "
                    f"Latency: {total_latency} ms."
                )

            else:

                result["reason"] = (
                    "Insufficient bandwidth on shortest path"
                )

                logs.append(
                    f"{name}: Disconnected. "
                    f"Required {required} Mbps, "
                    f"available {available_bandwidth} Mbps."
                )

        except (nx.NetworkXNoPath, nx.NodeNotFound):

            result["reason"] = "No active path available"

            logs.append(
                f"{name}: Disconnected. "
                "No active path available."
            )

        results.append(result)

    return network, results, logs


# Backend testing
if __name__ == "__main__":

    from topology import create_network
    from services import get_services

    G = create_network()
    services = get_services()

    network, results, logs = baseline_routing(
        G, services
    )

    print("BASELINE ROUTING RESULTS")
    print("=" * 50)

    for result in results:

        print("\nService:", result["service"])
        print("Status:", result["status"])

        print(
            "Path:",
            " -> ".join(result["path"])
            if result["path"]
            else "No path"
        )

        print(
            "Allocated bandwidth:",
            result["allocated_bandwidth"],
            "Mbps"
        )

        print("Latency:", result["latency"], "ms")
        print("Reason:", result["reason"])

    print("\nLINK UTILIZATION")
    print("=" * 50)

    for u, v, data in network.edges(data=True):

        if data["load"] > 0:

            print(
                f"{u} -> {v}: "
                f"{data['load']}/{data['capacity']} Mbps"
            )

    connected = sum(
        r["status"] == "Connected"
        for r in results
    )

    total_bandwidth = sum(
        r["allocated_bandwidth"]
        for r in results
    )

    print("\nSUMMARY")
    print("=" * 50)
    print("Total services:", len(results))
    print("Connected services:", connected)
    print("Disconnected services:", len(results) - connected)
    print("Total allocated bandwidth:", total_bandwidth, "Mbps")
    print("Flow success rate:", connected / len(results) * 100, "%")
