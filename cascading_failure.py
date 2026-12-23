
import networkx as nx
from copy import deepcopy
from time import perf_counter

from topology import create_network
from services import get_services


# -------------------------------------------------
# Helper functions
# -------------------------------------------------

def edge_key(u, v):
    return tuple(sorted((u, v)))


def available_capacity(data):
    return max(0, data.get("capacity", 0))


def reset_loads(G):
    for u, v in G.edges():
        G[u][v]["load"] = 0


def path_edges(path):
    return list(zip(path[:-1], path[1:]))


def path_latency(G, path):
    return sum(
        G[u][v]["latency"]
        for u, v in path_edges(path)
    )


def remaining_capacity(G, path):
    return min(
        max(
            0,
            available_capacity(G[u][v])
            - G[u][v]["load"]
        )
        for u, v in path_edges(path)
    )


# -------------------------------------------------
# Create usable routing graph
# -------------------------------------------------

def usable_graph(G, service, required=0):

    H = nx.Graph()

    source = service["source"]
    target = service["target"]

    for node, data in G.nodes(data=True):

        if not data.get("active", True):
            continue

        # Service endpoints cannot act as routers
        if (
            data.get("type") == "service"
            and node not in (source, target)
        ):
            continue

        H.add_node(node)

    for u, v, data in G.edges(data=True):

        if u not in H or v not in H:
            continue

        if not data.get("active", True):
            continue

        capacity = available_capacity(data)

        if capacity <= 0:
            continue

        residual = capacity - data.get("load", 0)

        if residual < required:
            continue

        H.add_edge(
            u,
            v,
            latency=data["latency"]
        )

    return H


def find_path(G, service, required=0):

    H = usable_graph(G, service, required)

    try:
        path = nx.shortest_path(
            H,
            source=service["source"],
            target=service["target"],
            weight="latency"
        )

        return path

    except (
        nx.NetworkXNoPath,
        nx.NodeNotFound
    ):
        return None


# -------------------------------------------------
# Traffic allocation
# -------------------------------------------------

def allocate_traffic(G, path, bandwidth):

    for u, v in path_edges(path):
        G[u][v]["load"] += bandwidth


def route_round(G, services, algorithm):

    reset_loads(G)

    offered = {
        edge_key(u, v): 0
        for u, v in G.edges()
    }

    results = []

    ordered_services = deepcopy(services)

    # Intelligent routing protects high priorities
    if algorithm == "Intelligent":
        ordered_services.sort(
            key=lambda s: s["priority"]
        )

    for service in ordered_services:

        name = service["name"]
        demand = service["bandwidth"]
        minimum = service["min_bandwidth"]
        max_latency = service["max_latency"]

        path = None
        allocated = 0
        latency = None
        reason = "No usable route"

        if algorithm == "Baseline":

            # Select shortest path without
            # considering remaining bandwidth
            candidate = find_path(G, service)

            if candidate:

                # Uncontrolled traffic attempts
                for u, v in path_edges(candidate):
                    offered[edge_key(u, v)] += demand

                residual = remaining_capacity(
                    G, candidate
                )

                candidate_latency = path_latency(
                    G, candidate
                )

                if candidate_latency > max_latency:

                    reason = "Latency limit exceeded"

                elif residual >= demand:

                    path = candidate
                    allocated = demand
                    latency = candidate_latency

                    reason = "Shortest path admitted"

                else:

                    reason = (
                        "Insufficient capacity on "
                        "shortest path"
                    )

        else:

            # First try satisfying full demand
            candidate = find_path(
                G, service, demand
            )

            if (
                candidate
                and path_latency(G, candidate)
                <= max_latency
            ):

                path = candidate
                allocated = demand
                latency = path_latency(G, path)

                reason = "Full demand satisfied"

            else:

                # Try reduced bandwidth
                candidate = find_path(
                    G, service, minimum
                )

                if (
                    candidate
                    and path_latency(G, candidate)
                    <= max_latency
                ):

                    path = candidate

                    allocated = min(
                        demand,
                        remaining_capacity(G, path)
                    )

                    latency = path_latency(G, path)

                    reason = (
                        "Minimum bandwidth satisfied; "
                        "excess demand controlled"
                    )

                else:

                    reason = (
                        "No path satisfying minimum "
                        "bandwidth and latency"
                    )

            # Upstream admission control:
            # only admitted traffic enters the network
            if path and allocated > 0:

                for u, v in path_edges(path):
                    offered[edge_key(u, v)] += allocated

        if path and allocated > 0:

            allocate_traffic(
                G, path, allocated
            )

            if allocated >= demand:
                status = "Connected"
            else:
                status = "Degraded"

        else:

            status = "Disconnected"

        results.append({
            "Service": name,
            "Priority": service["priority"],
            "Status": status,
            "Requested (Mbps)": demand,
            "Allocated (Mbps)": allocated,
            "Latency (ms)": latency,
            "Path": (
                " -> ".join(path)
                if path else "No path"
            ),
            "Reason": reason
        })

    return results, offered


# -------------------------------------------------
# Detect overloaded links
# -------------------------------------------------

def detect_overloads(
    G,
    offered,
    threshold=1.10
):

    overloaded = []

    for u, v, data in G.edges(data=True):

        if not data.get("active", True):
            continue

        capacity = available_capacity(data)

        if capacity <= 0:
            continue

        traffic = offered.get(
            edge_key(u, v), 0
        )

        pressure = traffic / capacity

        if pressure > threshold:

            overloaded.append({
                "Source": u,
                "Destination": v,
                "Capacity (Mbps)": capacity,
                "Offered (Mbps)": traffic,
                "Pressure (%)": round(
                    pressure * 100, 2
                )
            })

    return overloaded


# -------------------------------------------------
# Calculate cascade metrics
# -------------------------------------------------

def cascade_metrics(results):

    total = len(results)

    connected = [
        r for r in results
        if r["Status"] != "Disconnected"
    ]

    critical = [
        r for r in results
        if r["Priority"] == 1
    ]

    critical_connected = [
        r for r in critical
        if r["Status"] != "Disconnected"
    ]

    requested = sum(
        r["Requested (Mbps)"]
        for r in results
    )

    allocated = sum(
        r["Allocated (Mbps)"]
        for r in results
    )

    latencies = [
        r["Latency (ms)"]
        for r in connected
        if r["Latency (ms)"] is not None
    ]

    return {
        "total_services": total,
        "connected_services": len(connected),
        "disconnected_services": (
            total - len(connected)
        ),
        "degraded_services": sum(
            r["Status"] == "Degraded"
            for r in results
        ),
        "flow_success_rate": round(
            len(connected) / total * 100, 2
        ) if total else 0,

        "critical_availability": round(
            len(critical_connected)
            / len(critical) * 100, 2
        ) if critical else None,

        "allocated_bandwidth": allocated,

        "bandwidth_satisfaction": round(
            allocated / requested * 100, 2
        ) if requested else 0,

        "average_latency": round(
            sum(latencies) / len(latencies), 2
        ) if latencies else None
    }


# -------------------------------------------------
# Main cascading failure simulation
# -------------------------------------------------

def simulate_cascade(
    network,
    services,
    initial_link=None,
    algorithm="Intelligent",
    threshold=1.10,
    overload_rounds=2,
    max_rounds=20
):

    if algorithm not in (
        "Baseline", "Intelligent"
    ):
        raise ValueError("Invalid algorithm")

    if threshold < 1:
        raise ValueError(
            "Threshold must be at least 1.0"
        )

    if overload_rounds < 1 or max_rounds < 1:
        raise ValueError(
            "Round counts must be positive"
        )

    start = perf_counter()

    G = deepcopy(network)

    events = []
    history = []
    secondary_failures = []
    snapshots = []
    counters = {}

    if initial_link:

        u, v = initial_link

        if not G.has_edge(u, v):
            raise ValueError("Invalid initial link")

        if not G[u][v].get("active", True):
            raise ValueError(
                "Initial link is already inactive"
            )

        G[u][v]["active"] = False
        G[u][v]["load"] = 0

        events.append({
            "Round": 0,
            "Event": "Initial Failure",
            "Link": f"{u} - {v}",
            "Reason": "Manually disabled link"
        })

    stable = False

    for round_no in range(1, max_rounds + 1):

        results, offered = route_round(
            G, services, algorithm
        )

        metrics = cascade_metrics(results)

        overloaded = detect_overloads(
            G, offered, threshold
        )

        overloaded_keys = {
            edge_key(
                item["Source"],
                item["Destination"]
            )
            for item in overloaded
        }

        # Reset overload counters for links
        # that are no longer overloaded
        for key in list(counters):

            if key not in overloaded_keys:
                counters[key] = 0

        failed_this_round = []

        for item in overloaded:

            u = item["Source"]
            v = item["Destination"]

            key = edge_key(u, v)

            counters[key] = (
                counters.get(key, 0) + 1
            )

            pressure = item["Pressure (%)"]

            events.append({
                "Round": round_no,
                "Event": "Overload Detected",
                "Link": f"{u} - {v}",
                "Reason": (
                    f"Offered pressure {pressure}% "
                    f"for {counters[key]} round(s)"
                )
            })

            if counters[key] >= overload_rounds:

                failed_this_round.append((u, v))

                events.append({
                    "Round": round_no,
                    "Event": "Secondary Failure",
                    "Link": f"{u} - {v}",
                    "Reason": (
                        f"Sustained offered traffic "
                        f"pressure of {pressure}%"
                    )
                })

        # Save routed state before secondary failures
        snapshots.append({
            "round": round_no,
            "network": deepcopy(G),
            "results": deepcopy(results),
            "overloaded": deepcopy(overloaded)
        })

        history.append({
            "Round": round_no,
            "Flow Success (%)":
                metrics["flow_success_rate"],
            "Critical Availability (%)":
                metrics["critical_availability"],
            "Allocated Bandwidth (Mbps)":
                metrics["allocated_bandwidth"],
            "Overloaded Links": len(overloaded),
            "New Failures": len(failed_this_round),
            "Active Links": sum(
                data.get("active", True)
                for _, _, data
                in G.edges(data=True)
            )
        })

        # Apply secondary failures simultaneously
        for u, v in failed_this_round:

            G[u][v]["active"] = False
            G[u][v]["load"] = 0

            secondary_failures.append((u, v))

        if not overloaded:

            stable = True

            events.append({
                "Round": round_no,
                "Event": "Network Stabilized",
                "Link": "-",
                "Reason": (
                    "No links exceed the "
                    "configured overload threshold"
                )
            })

            break

    # Recalculate final state after all failures
    results, offered = route_round(
        G, services, algorithm
    )

    metrics = cascade_metrics(results)

    metrics["secondary_failures"] = len(
        secondary_failures
    )

    metrics["total_failed_links"] = sum(
        not data.get("active", True)
        for _, _, data in G.edges(data=True)
    )

    metrics["cascade_rounds"] = len(history)

    metrics["stable"] = stable

    metrics["computation_time_ms"] = round(
        (perf_counter() - start) * 1000, 3
    )

    return {
        "network": G,
        "results": results,
        "metrics": metrics,
        "events": events,
        "history": history,
        "snapshots": snapshots,
        "secondary_failures": secondary_failures,
        "offered_traffic": offered
    }


# -------------------------------------------------
# Backend testing
# -------------------------------------------------

if __name__ == "__main__":

    G = create_network()
    services = get_services()

    print("=" * 60)
    print("CASCADING FAILURE SIMULATION")
    print("=" * 60)

    print("Initial failure: R1 - R3")
    print("Overload threshold: 110%")
    print("Required overload rounds: 2")

    for algorithm in [
        "Baseline",
        "Intelligent"
    ]:

        output = simulate_cascade(
            G,
            services,
            initial_link=("R1", "R3"),
            algorithm=algorithm,
            threshold=1.10,
            overload_rounds=2
        )

        print("\n" + "=" * 60)
        print(algorithm.upper())
        print("=" * 60)

        print("\nCASCADE EVENTS")

        for event in output["events"]:
            print(
                f"Round {event['Round']}: "
                f"{event['Event']} | "
                f"{event['Link']} | "
                f"{event['Reason']}"
            )

        print("\nFINAL SERVICE STATUS")

        for result in output["results"]:

            print(
                f"{result['Service']}: "
                f"{result['Status']} | "
                f"{result['Allocated (Mbps)']} Mbps"
            )

        print("\nFINAL METRICS")

        for key, value in output["metrics"].items():
            print(f"{key}: {value}")

    # Verify original network was not modified
    assert G["R1"]["R3"]["active"] is True

    print("\nTEST PASSED: Original network preserved.")
