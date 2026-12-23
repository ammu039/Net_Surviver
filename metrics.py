
def calculate_metrics(network, results):

    # Total number of services
    total_services = len(results)

    # Connected services
    connected = [
        r for r in results
        if r["status"] in ["Connected", "Degraded"]
    ]

    # Disconnected services
    disconnected = [
        r for r in results
        if r["status"] == "Disconnected"
    ]

    # Critical services
    critical = [
        r for r in results
        if r["priority"] == 1
    ]

    # Connected critical services
    critical_connected = [
        r for r in critical
        if r["status"] in ["Connected", "Degraded"]
    ]

    # Flow success rate
    flow_success = (
        len(connected) / total_services * 100
        if total_services else 0
    )

    # Critical service availability
    critical_availability = (
        len(critical_connected) / len(critical) * 100
        if critical else None
    )

    # Average latency
    latencies = [
        r["latency"]
        for r in connected
        if r["latency"] is not None
    ]

    average_latency = (
        sum(latencies) / len(latencies)
        if latencies else None
    )

    # Requested bandwidth
    requested_bandwidth = sum(
        r["requested_bandwidth"]
        for r in results
    )

    # Allocated bandwidth
    allocated_bandwidth = sum(
        r["allocated_bandwidth"]
        for r in results
    )

    # Bandwidth satisfaction
    bandwidth_satisfaction = (
        allocated_bandwidth
        / requested_bandwidth * 100
        if requested_bandwidth else 0
    )

    active_links = 0
    failed_links = 0
    utilizations = []

    # Calculate network link utilization
    for u, v, data in network.edges(data=True):

        if (
            data.get("active", True)
            and data["capacity"] > 0
            and network.nodes[u].get("active", True)
            and network.nodes[v].get("active", True)
        ):

            active_links += 1

            utilization = (
                data["load"] / data["capacity"] * 100
            )

            utilizations.append(utilization)

        else:

            failed_links += 1

    # Average link utilization
    average_utilization = (
        sum(utilizations) / len(utilizations)
        if utilizations else 0
    )

    # Maximum link utilization
    maximum_utilization = (
        max(utilizations)
        if utilizations else 0
    )

    return {
        "total_services": total_services,
        "connected_services": len(connected),
        "disconnected_services": len(disconnected),
        "critical_services": len(critical),

        "flow_success_rate": round(
            flow_success, 2
        ),

        "critical_availability": (
            round(critical_availability, 2)
            if critical_availability is not None
            else None
        ),

        "average_latency": (
            round(average_latency, 2)
            if average_latency is not None
            else None
        ),

        "requested_bandwidth": requested_bandwidth,
        "allocated_bandwidth": allocated_bandwidth,

        "bandwidth_satisfaction": round(
            bandwidth_satisfaction, 2
        ),

        "active_links": active_links,
        "failed_links": failed_links,

        "average_utilization": round(
            average_utilization, 2
        ),

        "maximum_utilization": round(
            maximum_utilization, 2
        )
    }


# Backend testing
if __name__ == "__main__":

    from topology import create_network
    from services import get_services
    from baseline_routing import baseline_routing

    G = create_network()
    services = get_services()

    network, results, logs = baseline_routing(
        G, services
    )

    metrics = calculate_metrics(
        network, results
    )

    print("NETWORK PERFORMANCE METRICS")
    print("=" * 50)

    for key, value in metrics.items():
        print(f"{key}: {value}")
