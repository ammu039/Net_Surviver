import random
from copy import deepcopy

import pandas as pd

from topology import create_network
from services import get_services
from baseline_routing import baseline_routing
from intelligent_routing import intelligent_routing
from metrics import calculate_metrics

from failure_simulator import (
    fail_link,
    fail_node,
    reduce_bandwidth,
    simulate_congestion
)


SCENARIO_TYPES = [
    "Link Failure",
    "Node Failure",
    "Bandwidth Reduction",
    "Congestion",
    "Multiple Link Failures"
]


# Generate repeatable failure scenarios
def generate_scenarios(G, count=20, seed=42,
                       failure_type="Mixed"):

    rng = random.Random(seed)

    edges = sorted(
        tuple(sorted((u, v)))
        for u, v in G.edges()
        if G[u][v].get("active", True)
    )

    routers = sorted(
        node for node, data in G.nodes(data=True)
        if data.get("type") == "router"
        and data.get("active", True)
    )

    scenarios = []

    for i in range(count):

        selected_type = (
            rng.choice(SCENARIO_TYPES)
            if failure_type == "Mixed"
            else failure_type
        )

        scenario = {
            "id": i + 1,
            "type": selected_type
        }

        if selected_type == "Node Failure":

            scenario["node"] = rng.choice(routers)

        elif selected_type == "Multiple Link Failures":

            scenario["links"] = rng.sample(
                edges, min(2, len(edges))
            )

        else:

            scenario["link"] = rng.choice(edges)

            if selected_type in [
                "Bandwidth Reduction",
                "Congestion"
            ]:
                scenario["percentage"] = rng.randint(30, 80)

        scenarios.append(scenario)

    return scenarios


# Apply a failure scenario to a network copy
def apply_scenario(G, scenario):

    network = deepcopy(G)

    failure_type = scenario["type"]

    if failure_type == "Link Failure":

        u, v = scenario["link"]
        fail_link(network, u, v)

    elif failure_type == "Node Failure":

        fail_node(network, scenario["node"])

    elif failure_type == "Bandwidth Reduction":

        u, v = scenario["link"]

        reduce_bandwidth(
            network, u, v,
            scenario["percentage"]
        )

    elif failure_type == "Congestion":

        u, v = scenario["link"]

        simulate_congestion(
            network, u, v,
            scenario["percentage"]
        )

    elif failure_type == "Multiple Link Failures":

        for u, v in scenario["links"]:
            fail_link(network, u, v)

    return network


# Convert scenario details into readable text
def describe_scenario(scenario):

    if "node" in scenario:
        return scenario["node"]

    if "links" in scenario:

        return ", ".join(
            f"{u} - {v}"
            for u, v in scenario["links"]
        )

    u, v = scenario["link"]

    description = f"{u} - {v}"

    if "percentage" in scenario:

        description += (
            f" ({scenario['percentage']}%)"
        )

    return description


# Evaluate one routing algorithm
def evaluate_algorithm(network, services, algorithm):

    G = deepcopy(network)
    service_copy = deepcopy(services)

    if algorithm == "Baseline":

        routed_network, results, logs = baseline_routing(
            G, service_copy
        )

    else:

        routed_network, results, logs = intelligent_routing(
            G, service_copy
        )

    metrics = calculate_metrics(
        routed_network, results
    )

    return metrics


# Execute all experiments
def run_scenario_tests(G, services, count=20,
                       seed=42, failure_type="Mixed"):

    scenarios = generate_scenarios(
        G, count, seed, failure_type
    )

    records = []

    for scenario in scenarios:

        failed_network = apply_scenario(
            G, scenario
        )

        for algorithm in ["Baseline", "Intelligent"]:

            metrics = evaluate_algorithm(
                failed_network,
                services,
                algorithm
            )

            record = {
                "Scenario": scenario["id"],
                "Seed": seed,
                "Failure Type": scenario["type"],
                "Affected Component": describe_scenario(
                    scenario
                ),
                "Algorithm": algorithm
            }

            record.update(metrics)

            records.append(record)

    return pd.DataFrame(records)


# Calculate average performance
def summarize_results(results):

    metric_columns = [
        "flow_success_rate",
        "critical_availability",
        "average_latency",
        "allocated_bandwidth",
        "bandwidth_satisfaction",
        "connected_services",
        "disconnected_services",
        "average_utilization",
        "maximum_utilization"
    ]

    summary = results.groupby(
        "Algorithm"
    )[metric_columns].mean()

    return summary.round(2)


# Calculate performance for each failure type
def summarize_by_failure(results):

    return results.groupby(
        ["Failure Type", "Algorithm"]
    )[
        [
            "flow_success_rate",
            "critical_availability",
            "bandwidth_satisfaction"
        ]
    ].mean().round(2).reset_index()


# Count wins, losses and ties
def calculate_win_statistics(results):

    comparison = results.pivot(
        index="Scenario",
        columns="Algorithm",
        values="flow_success_rate"
    )

    return {
        "wins": int(
            (
                comparison["Intelligent"]
                > comparison["Baseline"]
            ).sum()
        ),
        "ties": int(
            (
                comparison["Intelligent"]
                == comparison["Baseline"]
            ).sum()
        ),
        "losses": int(
            (
                comparison["Intelligent"]
                < comparison["Baseline"]
            ).sum()
        )
    }


# Terminal testing
if __name__ == "__main__":

    G = create_network()
    services = get_services()

    print("=" * 60)
    print("AUTOMATED NETWORK RESILIENCE TESTING")
    print("=" * 60)

    results = run_scenario_tests(
        G,
        services,
        count=20,
        seed=42,
        failure_type="Mixed"
    )

    print("\nSCENARIO RESULTS")
    print(results.to_string(index=False))

    print("\nAVERAGE PERFORMANCE")
    print(summarize_results(results).T)

    print("\nPERFORMANCE BY FAILURE TYPE")
    print(summarize_by_failure(results))

    print("\nWIN STATISTICS")
    print(calculate_win_statistics(results))

    results.to_csv(
        "scenario_test_results.csv",
        index=False
    )

    print("\nTotal scenarios:", 20)
    print("Total algorithm executions:", len(results))
    print("Report saved: scenario_test_results.csv")
    print("SCENARIO TESTING COMPLETED")