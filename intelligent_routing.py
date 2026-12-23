
import networkx as nx


def intelligent_routing(G, services):

    # Copy the original network
    network = G.copy()

    # Reset previous traffic loads
    for u, v, data in network.edges(data=True):
        data["load"] = 0

    results = []
    logs = []

    # Process critical services first
    sorted_services = sorted(
        services,
        key=lambda s: s["priority"]
    )

    for service in sorted_services:

        name = service["name"]
        source = service["source"]
        target = service["target"]

        required = service["bandwidth"]
        minimum = service["min_bandwidth"]
        max_latency = service["max_latency"]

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

        # Build a graph using remaining capacity
        def find_path(bandwidth):

            routing_graph = nx.Graph()

            # Include only active nodes
            for node, data in network.nodes(data=True):

                if not data.get("active", True):
                    continue

                # Prevent service endpoints
                # from acting as routers
                if (
                    data["type"] == "service"
                    and node not in [source, target]
                ):
                    continue

                routing_graph.add_node(node)

            # Include only usable links
            for u, v, data in network.edges(data=True):

                if not data.get("active", True):
                    continue

                if u not in routing_graph:
                    continue

                if v not in routing_graph:
                    continue

                remaining = (
                    data["capacity"] - data["load"]
                )

                if remaining >= bandwidth:

                    routing_graph.add_edge(
                        u,
                        v,
                        latency=data["latency"]
                    )

            try:

                path = nx.shortest_path(
                    routing_graph,
                    source=source,
                    target=target,
                    weight="latency"
                )

                edges = list(
                    zip(path[:-1], path[1:])
                )

                latency = sum(
                    network[u][v]["latency"]
                    for u, v in edges
                )

                # Enforce latency constraint
                if latency > max_latency:
                    return None

                available = min(
                    (
                        network[u][v]["capacity"]
                        - network[u][v]["load"]
                        for u, v in edges
                    ),
                    default=required
                )

                return path, latency, available

            except (
                nx.NetworkXNoPath,
                nx.NodeNotFound
            ):

                return None

        # Attempt 1: Full bandwidth allocation
        selected = find_path(required)

        if selected is not None:

            path, latency, available = selected

            allocated = required

            status = "Connected"

            reason = (
                "Full bandwidth allocated using "
                "capacity-aware shortest path"
            )

        else:

            # Attempt 2: Minimum bandwidth allocation
            selected = find_path(minimum)

            if selected is not None:

                path, latency, available = selected

                allocated = min(
                    required,
                    available
                )

                status = "Degraded"

                reason = (
                    "Reduced bandwidth allocated "
                    "to maintain service connectivity"
                )

            else:

                allocated = 0

                status = "Disconnected"

                reason = (
                    "No active path satisfies minimum "
                    "bandwidth and latency requirements"
                )

        # Update network traffic
        if selected is not None:

            for u, v in zip(path[:-1], path[1:]):

                network[u][v]["load"] += allocated

            result["path"] = path
            result["latency"] = latency

        result["allocated_bandwidth"] = allocated
        result["status"] = status
        result["reason"] = reason

        results.append(result)

        # Generate explainable decision logs
        if status == "Connected":

            logs.append(
                f"{name} [Priority {service['priority']}]: "
                f"Allocated {allocated} Mbps through "
                f"{' -> '.join(path)}. "
                f"Latency: {latency} ms. "
                f"Full demand satisfied."
            )

        elif status == "Degraded":

            logs.append(
                f"{name} [Priority {service['priority']}]: "
                f"Requested {required} Mbps, "
                f"allocated {allocated} Mbps through "
                f"{' -> '.join(path)}. "
                f"Latency: {latency} ms. "
                f"Minimum requirement satisfied."
            )

        else:

            logs.append(
                f"{name} [Priority {service['priority']}]: "
                f"Disconnected. No feasible path meets "
                f"minimum bandwidth of {minimum} Mbps "
                f"and latency limit of {max_latency} ms."
            )

    return network, results, logs


# Backend testing
if __name__ == "__main__":

    from topology import create_network
    from services import get_services
    from metrics import calculate_metrics

    G = create_network()
    services = get_services()

    network, results, logs = intelligent_routing(
        G, services
    )

    print("INTELLIGENT ROUTING RESULTS")
    print("=" * 60)

    for log in logs:
        print(log)

    metrics = calculate_metrics(
        network, results
    )

    print("\nPERFORMANCE METRICS")
    print("=" * 60)

    for key, value in metrics.items():
        print(f"{key}: {value}")
