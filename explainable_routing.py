from topology import create_network
from baseline_routing import baseline_routing
from intelligent_routing import intelligent_routing


def format_path(path):

    return " -> ".join(path) if path else "No path"


def get_network_conditions(G):

    failed_nodes = [
        node
        for node, data in G.nodes(data=True)
        if not data.get("active", True)
    ]

    failed_links = []
    reduced_links = []
    congested_links = []

    for u, v, data in G.edges(data=True):

        link = f"{u} - {v}"

        if not data.get("active", True):
            failed_links.append(link)

        if data.get("background_load", 0) > 0:

            congested_links.append(
                f"{link}: "
                f"{data['background_load']} Mbps "
                "background traffic"
            )

        if (
            data["capacity"]
            < data.get(
                "original_capacity",
                data["capacity"]
            )
        ):

            reduced_links.append(
                f"{link}: "
                f"{data['capacity']} Mbps "
                "effective capacity"
            )

    return {
        "failed_nodes": failed_nodes,
        "failed_links": failed_links,
        "reduced_links": reduced_links,
        "congested_links": congested_links
    }


def generate_explanations(
    G,
    services,
    current_results,
    algorithm
):

    # Create a healthy reference network
    healthy_network = create_network()

    is_intelligent = (
        algorithm == "Intelligent Routing"
    )

    # Calculate reference routing decisions
    if is_intelligent:

        _, reference_results, _ = (
            intelligent_routing(
                healthy_network,
                services
            )
        )

    else:

        _, reference_results, _ = (
            baseline_routing(
                healthy_network,
                services
            )
        )

    reference_map = {
        r["service"]: r
        for r in reference_results
    }

    service_map = {
        s["name"]: s
        for s in services
    }

    explanations = []

    for position, result in enumerate(
        current_results,
        start=1
    ):

        name = result["service"]

        service = service_map[name]

        reference = reference_map[name]

        requested = result["requested_bandwidth"]

        allocated = result["allocated_bandwidth"]

        minimum = service["min_bandwidth"]

        max_latency = service["max_latency"]

        status = result["status"]

        old_path = reference["path"]

        new_path = result["path"]

        reasons = []

        # Identify routing changes
        if old_path and new_path:

            if old_path != new_path:

                decision = "Rerouted"

                reasons.append(
                    "Current route differs from "
                    "the healthy reference route."
                )

            else:

                decision = "Route Retained"

                reasons.append(
                    "The healthy reference route "
                    "remains usable."
                )

        elif not old_path and new_path:

            decision = "New Connection"

            reasons.append(
                "Service is connected under "
                "the current network conditions."
            )

        elif old_path and not new_path:

            decision = "Connection Lost"

            reasons.append(
                "The service was connected in "
                "the healthy reference network "
                "but is now disconnected."
            )

        else:

            decision = "Unavailable"

            reasons.append(
                "No route was allocated in "
                "either network state."
            )

        # Identify affected reference links
        affected_links = []

        for u, v in zip(
            old_path[:-1],
            old_path[1:]
        ):

            if not G.has_edge(u, v):

                affected_links.append(
                    f"{u} - {v}: Missing link"
                )

                continue

            data = G[u][v]

            if not data.get("active", True):

                affected_links.append(
                    f"{u} - {v}: Failed link"
                )

            elif (
                not G.nodes[u].get("active", True)
                or not G.nodes[v].get("active", True)
            ):

                affected_links.append(
                    f"{u} - {v}: Inactive node"
                )

            elif (
                data["capacity"]
                < data.get(
                    "original_capacity",
                    data["capacity"]
                )
            ):

                affected_links.append(
                    f"{u} - {v}: "
                    "Reduced effective capacity"
                )

        if affected_links:

            reasons.append(
                "Affected reference components: "
                + "; ".join(affected_links)
                + "."
            )

        # Explain priority processing
        if is_intelligent:

            reasons.append(
                f"Processed at position {position} "
                f"using priority "
                f"{service['priority']} "
                f"({service['category']}). "
                "Higher-priority services "
                "are processed first."
            )

        else:

            reasons.append(
                f"Processed at arrival position "
                f"{position}. Baseline routing "
                "does not explicitly sort "
                "services by priority."
            )

        # Explain bandwidth allocation
        if status == "Connected":

            reasons.append(
                f"Full requested bandwidth of "
                f"{requested} Mbps was allocated."
            )

        elif status == "Degraded":

            reasons.append(
                f"Full demand of {requested} Mbps "
                "could not be allocated using "
                "the routing constraints."
            )

            reasons.append(
                f"Allocated {allocated} Mbps, "
                f"meeting the minimum requirement "
                f"of {minimum} Mbps."
            )

        else:

            reasons.append(
                "No bandwidth was allocated."
            )

        # Explain latency constraints
        latency = result["latency"]

        if latency is not None:

            if latency <= max_latency:

                reasons.append(
                    f"Path latency of {latency} ms "
                    f"is within the service limit "
                    f"of {max_latency} ms."
                )

            else:

                reasons.append(
                    f"Path latency of {latency} ms "
                    f"exceeds the service limit "
                    f"of {max_latency} ms."
                )

        # Include the actual routing engine reason
        reasons.append(
            "Routing engine: "
            + result["reason"]
            + "."
        )

        satisfaction = (
            round(allocated / requested * 100, 2)
            if requested > 0
            else 0
        )

        explanations.append({

            "Service": name,

            "Priority": service["priority"],

            "Category": service["category"],

            "Processing Order": position,

            "Status": status,

            "Decision": decision,

            "Reference Path": format_path(old_path),

            "Current Path": format_path(new_path),

            "Requested (Mbps)": requested,

            "Minimum (Mbps)": minimum,

            "Allocated (Mbps)": allocated,

            "Reference Allocation (Mbps)":
                reference["allocated_bandwidth"],

            "Bandwidth Satisfaction (%)":
                satisfaction,

            "Latency (ms)": latency,

            "Maximum Latency (ms)": max_latency,

            "Affected Components":
                "; ".join(affected_links)
                if affected_links else "None",

            "Explanation": " ".join(reasons)

        })

    return explanations


def summarize_decisions(explanations):

    return {

        "total_services": len(explanations),

        "rerouted": sum(
            r["Decision"] == "Rerouted"
            for r in explanations
        ),

        "connected": sum(
            r["Status"] == "Connected"
            for r in explanations
        ),

        "degraded": sum(
            r["Status"] == "Degraded"
            for r in explanations
        ),

        "disconnected": sum(
            r["Status"] == "Disconnected"
            for r in explanations
        ),

        "critical_available": sum(
            r["Priority"] == 1
            and r["Status"] != "Disconnected"
            for r in explanations
        )
    }


# Backend testing
if __name__ == "__main__":

    from services import get_services
    from failure_simulator import fail_link

    G = create_network()

    services = get_services()

    fail_link(G, "R1", "R3")

    _, results, _ = intelligent_routing(
        G,
        services
    )

    explanations = generate_explanations(
        G,
        services,
        results,
        "Intelligent Routing"
    )

    print("=" * 65)
    print("EXPLAINABLE ROUTING DECISIONS")
    print("=" * 65)

    print("\nNETWORK CONDITIONS")

    for key, value in get_network_conditions(G).items():

        print(f"{key}: {value}")

    for row in explanations:

        print("\n" + "-" * 65)

        print("Service:", row["Service"])

        print("Status:", row["Status"])

        print("Decision:", row["Decision"])

        print("Reference Path:", row["Reference Path"])

        print("Current Path:", row["Current Path"])

        print("Explanation:", row["Explanation"])

    print("\n" + "=" * 65)
    print("DECISION SUMMARY")
    print("=" * 65)

    for key, value in summarize_decisions(
        explanations
    ).items():

        print(f"{key}: {value}")