
from time import perf_counter
from copy import deepcopy
from statistics import median

from topology import create_network
from services import get_services
from baseline_routing import baseline_routing
from intelligent_routing import intelligent_routing
from metrics import calculate_metrics
from failure_simulator import fail_link


# ==========================================
# SIMULATION CONFIGURATION
# ==========================================

DETECTION_DELAY_MS = 50.0
ROUTE_INSTALLATION_DELAY_MS = 20.0


# ==========================================
# CHECK SERVICE AVAILABILITY
# ==========================================

def is_available(result):

    return (
        result["status"] in ["Connected", "Degraded"]
        and result["allocated_bandwidth"] > 0
    )


# ==========================================
# MEASURE ROUTING COMPUTATION TIME
# ==========================================

def measure_routing_time(
    G,
    services,
    routing_function,
    repetitions=10
):

    if repetitions < 1:
        raise ValueError("Repetitions must be at least 1")

    execution_times = []

    for _ in range(repetitions):

        network = deepcopy(G)
        service_copy = deepcopy(services)

        start_time = perf_counter()

        routed_network, results, logs = (
            routing_function(
                network,
                service_copy
            )
        )

        end_time = perf_counter()

        elapsed_ms = (
            end_time - start_time
        ) * 1000

        execution_times.append(elapsed_ms)

    return (
        routed_network,
        results,
        logs,
        median(execution_times)
    )


# ==========================================
# IDENTIFY DISRUPTED REFERENCE ROUTES
# ==========================================

def identify_disrupted_services(
    G,
    reference_results
):

    disrupted = []

    # Combined traffic on healthy reference links
    reference_loads = {}

    for result in reference_results:

        if not is_available(result):
            continue

        path = result["path"]

        for u, v in zip(path[:-1], path[1:]):

            edge = tuple(sorted((u, v)))

            reference_loads[edge] = (
                reference_loads.get(edge, 0)
                + result["allocated_bandwidth"]
            )

    # Check every healthy reference route
    for result in reference_results:

        if not is_available(result):
            continue

        path = result["path"]

        affected = False

        # Check failed nodes
        for node in path:

            if (
                node not in G
                or not G.nodes[node].get(
                    "active", True
                )
            ):

                affected = True
                break

        # Check failed links and capacity
        if not affected:

            for u, v in zip(path[:-1], path[1:]):

                if not G.has_edge(u, v):

                    affected = True
                    break

                data = G[u][v]

                if not data.get("active", True):

                    affected = True
                    break

                edge = tuple(sorted((u, v)))

                if (
                    reference_loads[edge]
                    > data["capacity"]
                ):

                    affected = True
                    break

        if affected:

            disrupted.append(result["service"])

    return disrupted


# ==========================================
# CALCULATE RECOVERY METRICS
# ==========================================

def calculate_recovery_metrics(
    G,
    services,
    reference_results,
    current_results,
    computation_time_ms,
    detection_delay_ms=DETECTION_DELAY_MS,
    installation_delay_ms=ROUTE_INSTALLATION_DELAY_MS
):

    if min(
        computation_time_ms,
        detection_delay_ms,
        installation_delay_ms
    ) < 0:
        raise ValueError("Timing values cannot be negative")

    reference_map = {
        r["service"]: r
        for r in reference_results
    }

    current_map = {
        r["service"]: r
        for r in current_results
    }

    service_map = {
        s["name"]: s
        for s in services
    }

    disrupted = identify_disrupted_services(
        G,
        reference_results
    )

    recovered = []
    unrecovered = []
    rerouted = []
    critical_disrupted = []
    critical_recovered = []

    recovered_bandwidth = 0

    service_details = []

    # ======================================
    # ANALYZE EACH SERVICE
    # ======================================

    for name, reference in reference_map.items():

        current = current_map[name]

        service = service_map[name]

        old_path = reference["path"]
        new_path = current["path"]

        was_disrupted = name in disrupted

        available = is_available(current)

        is_rerouted = (
            bool(old_path)
            and bool(new_path)
            and old_path != new_path
        )

        if is_rerouted:

            rerouted.append(name)

        # Critical service detection
        if (
            was_disrupted
            and service["priority"] == 1
        ):

            critical_disrupted.append(name)

        recovery_time = None

        if was_disrupted:

            if available:

                recovered.append(name)

                recovered_bandwidth += (
                    current["allocated_bandwidth"]
                )

                if service["priority"] == 1:

                    critical_recovered.append(name)

                recovery_status = "Recovered"

                # Modeled recovery duration
                recovery_time = (
                    detection_delay_ms
                    + computation_time_ms
                    + installation_delay_ms
                )

            else:

                unrecovered.append(name)

                recovery_status = "Not Recovered"

        elif not is_available(reference):

            if available:
                recovery_status = "New Connection"
            else:
                recovery_status = "Previously Unavailable"

        elif not available:

            recovery_status = "Additional Connection Lost"

        elif is_rerouted:

            recovery_status = "Indirectly Rerouted"

        else:

            recovery_status = "Unaffected Route"

        service_details.append({

            "Service": name,

            "Category": service["category"],

            "Priority": service["priority"],

            "Disrupted": was_disrupted,

            "Recovery Status": recovery_status,

            "Current Status": current["status"],

            "Reference Path":
                " -> ".join(old_path)
                if old_path else "No path",

            "Current Path":
                " -> ".join(new_path)
                if new_path else "No path",

            "Reference Bandwidth (Mbps)":
                reference["allocated_bandwidth"],

            "Current Bandwidth (Mbps)":
                current["allocated_bandwidth"],

            "Bandwidth Change (Mbps)":
                current["allocated_bandwidth"]
                - reference["allocated_bandwidth"],

            "Current Latency (ms)":
                current["latency"],

            "Simulated Recovery Time (ms)":
                round(recovery_time, 4)
                if recovery_time is not None
                else None
        })

    # ======================================
    # CALCULATE SUMMARY
    # ======================================

    healthy_connected = sum(
        is_available(r)
        for r in reference_results
    )

    current_connected = sum(
        is_available(r)
        for r in current_results
    )

    healthy_bandwidth = sum(
        r["allocated_bandwidth"]
        for r in reference_results
    )

    current_bandwidth = sum(
        r["allocated_bandwidth"]
        for r in current_results
    )

    disrupted_bandwidth = sum(
        reference_map[name]["allocated_bandwidth"]
        for name in disrupted
    )

    recovery_rate = (
        len(recovered) / len(disrupted) * 100
        if disrupted else None
    )

    critical_recovery_rate = (
        len(critical_recovered)
        / len(critical_disrupted) * 100
        if critical_disrupted else None
    )

    simulated_recovery_time = (
        detection_delay_ms
        + computation_time_ms
        + installation_delay_ms
        if recovered else None
    )

    return {

        "total_services": len(services),

        "healthy_connected": healthy_connected,

        "current_connected": current_connected,

        "disrupted_services": len(disrupted),

        "recovered_services": len(recovered),

        "unrecovered_services": len(unrecovered),

        "rerouted_services": len(rerouted),

        "recovery_rate":
            round(recovery_rate, 2)
            if recovery_rate is not None
            else None,

        "critical_disrupted":
            len(critical_disrupted),

        "critical_recovered":
            len(critical_recovered),

        "critical_recovery_rate":
            round(critical_recovery_rate, 2)
            if critical_recovery_rate is not None
            else None,

        "healthy_bandwidth": healthy_bandwidth,

        "current_bandwidth": current_bandwidth,

        "disrupted_bandwidth": disrupted_bandwidth,

        "recovered_bandwidth": recovered_bandwidth,

        "bandwidth_loss":
            healthy_bandwidth - current_bandwidth,

        "routing_computation_time_ms":
            round(computation_time_ms, 4),

        "detection_delay_ms":
            detection_delay_ms,

        "installation_delay_ms":
            installation_delay_ms,

        "simulated_recovery_time_ms":
            round(simulated_recovery_time, 4)
            if simulated_recovery_time is not None
            else None,

        "disrupted_service_names": disrupted,

        "recovered_service_names": recovered,

        "unrecovered_service_names": unrecovered,

        "rerouted_service_names": rerouted,

        "service_details": service_details
    }


# ==========================================
# COMPARE BOTH ROUTING ALGORITHMS
# ==========================================

def compare_recovery(
    G,
    services,
    repetitions=10,
    detection_delay_ms=DETECTION_DELAY_MS,
    installation_delay_ms=ROUTE_INSTALLATION_DELAY_MS
):

    healthy_network = create_network()

    algorithms = {

        "Baseline": baseline_routing,

        "Intelligent": intelligent_routing
    }

    comparison = {}

    for name, routing_function in algorithms.items():

        # Healthy reference results
        _, reference_results, _ = routing_function(
            deepcopy(healthy_network),
            deepcopy(services)
        )

        # Current routing and computation time
        (
            routed_network,
            current_results,
            logs,
            computation_time
        ) = measure_routing_time(
            G,
            services,
            routing_function,
            repetitions
        )

        # Calculate recovery statistics
        recovery = calculate_recovery_metrics(
            G,
            services,
            reference_results,
            current_results,
            computation_time,
            detection_delay_ms,
            installation_delay_ms
        )

        # Existing performance metrics
        performance = calculate_metrics(
            routed_network,
            current_results
        )

        comparison[name] = {

            "recovery": recovery,

            "performance": performance,

            "results": current_results,

            "logs": logs
        }

    return comparison


# ==========================================
# BACKEND TESTING
# ==========================================

if __name__ == "__main__":

    G = create_network()

    services = get_services()

    # Introduce major link failure
    fail_link(G, "R1", "R3")

    comparison = compare_recovery(
        G,
        services,
        repetitions=10
    )

    print("=" * 65)
    print("NETSURVIVE - NETWORK RECOVERY ANALYSIS")
    print("=" * 65)

    print("\nFailure Scenario: R1 - R3")
    print("Timing repetitions: 10")
    print("Detection delay: 50 ms (assumed)")
    print("Installation delay: 20 ms (assumed)")

    for algorithm, data in comparison.items():

        recovery = data["recovery"]

        performance = data["performance"]

        print("\n" + "=" * 65)

        print(algorithm.upper(), "ROUTING")

        print("=" * 65)

        for key, value in recovery.items():

            if key != "service_details":

                print(f"{key}: {value}")

        print("\nPERFORMANCE METRICS")

        for key in [
            "flow_success_rate",
            "critical_availability",
            "average_latency",
            "allocated_bandwidth",
            "bandwidth_satisfaction"
        ]:

            print(f"{key}: {performance[key]}")

        print("\nSERVICE RECOVERY DETAILS")

        for row in recovery["service_details"]:

            print(
                f"{row['Service']}: "
                f"{row['Recovery Status']} | "
                f"{row['Current Status']} | "
                f"{row['Current Bandwidth (Mbps)']} Mbps"
            )

    baseline = comparison["Baseline"]["recovery"]

    intelligent = comparison["Intelligent"]["recovery"]

    print("\n" + "=" * 65)
    print("RECOVERY PERFORMANCE COMPARISON")
    print("=" * 65)

    print(
        "Additional connected services:",
        intelligent["current_connected"]
        - baseline["current_connected"]
    )

    print(
        "Additional allocated bandwidth:",
        intelligent["current_bandwidth"]
        - baseline["current_bandwidth"],
        "Mbps"
    )

    print("\nRecovery analysis completed successfully.")
