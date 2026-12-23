from copy import deepcopy

from topology import create_network
from services import get_services
from intelligent_routing import intelligent_routing
from baseline_routing import baseline_routing
from failure_simulator import fail_link, fail_node

from explainable_routing import (
    format_path,
    get_network_conditions,
    generate_explanations,
    summarize_decisions
)


# Helper function
def get_explanations(G, services, algorithm="Intelligent Routing"):

    if algorithm == "Intelligent Routing":
        _, results, _ = intelligent_routing(G, services)
    else:
        _, results, _ = baseline_routing(G, services)

    return generate_explanations(
        G,
        services,
        results,
        algorithm
    )


# Test 1: Path formatting
def test_path_formatting():

    assert format_path(
        ["ISP", "R1", "Hospital"]
    ) == "ISP -> R1 -> Hospital"

    assert format_path([]) == "No path"


# Test 2: Healthy network conditions
def test_healthy_network_conditions():

    G = create_network()

    conditions = get_network_conditions(G)

    assert not any(conditions.values())


# Test 3: Explanation count
def test_explanation_count():

    G = create_network()
    services = get_services()

    explanations = get_explanations(G, services)

    assert len(explanations) == len(services)


# Test 4: Healthy reference paths
def test_healthy_reference_paths():

    explanations = get_explanations(
        create_network(),
        get_services()
    )

    for row in explanations:

        assert row["Decision"] == "Route Retained"

        assert (
            row["Reference Path"]
            == row["Current Path"]
        )

        assert row["Status"] == "Connected"


# Test 5: Failed link detection
def test_failed_link_detection():

    G = create_network()

    fail_link(G, "R1", "R3")

    conditions = get_network_conditions(G)

    assert len(conditions["failed_links"]) == 1

    assert any(
        link in conditions["failed_links"]
        for link in ["R1 - R3", "R3 - R1"]
    )


# Test 6: Rerouting explanations
def test_rerouting_explanations():

    G = create_network()

    fail_link(G, "R1", "R3")

    explanations = get_explanations(
        G,
        get_services()
    )

    rerouted = [
        row for row in explanations
        if row["Decision"] == "Rerouted"
    ]

    assert len(rerouted) == 4

    for row in rerouted:

        assert (
            row["Reference Path"]
            != row["Current Path"]
        )

        assert row["Explanation"]


# Test 7: Critical service availability
def test_critical_service_availability():

    G = create_network()

    fail_link(G, "R1", "R3")

    explanations = get_explanations(
        G,
        get_services()
    )

    summary = summarize_decisions(explanations)

    assert summary["critical_available"] == 2

    assert summary["connected"] == 6

    assert summary["disconnected"] == 0


# Test 8: Router outage explanations
def test_router_outage_explanations():

    G = create_network()

    fail_node(G, "R5")

    conditions = get_network_conditions(G)

    assert "R5" in conditions["failed_nodes"]

    explanations = get_explanations(
        G,
        get_services()
    )

    service_map = {
        row["Service"]: row
        for row in explanations
    }

    assert (
        service_map["Emergency"]["Status"]
        == "Disconnected"
    )

    assert (
        service_map["Banking"]["Status"]
        == "Disconnected"
    )

    assert (
        service_map["Emergency"]["Decision"]
        == "Connection Lost"
    )


# Test 9: Reduced bandwidth explanations
def test_degraded_service_explanation():

    G = create_network()

    services = get_services()

    for service in services:

        if service["name"] == "Hospital":

            service["bandwidth"] = 60

    explanations = get_explanations(
        G,
        services
    )

    hospital = next(
        row for row in explanations
        if row["Service"] == "Hospital"
    )

    assert hospital["Status"] == "Degraded"

    assert hospital["Requested (Mbps)"] == 60

    assert hospital["Allocated (Mbps)"] == 50

    assert (
        hospital["Allocated (Mbps)"]
        >= hospital["Minimum (Mbps)"]
    )

    assert "minimum requirement" in hospital["Explanation"]


# Test 10: Priority processing order
def test_priority_processing_order():

    G = create_network()

    services = get_services()

    # Reverse arrival order to verify priority sorting
    services.reverse()

    explanations = get_explanations(
        G,
        services
    )

    priorities = [
        row["Priority"]
        for row in explanations
    ]

    assert priorities == sorted(priorities)

    assert [
        row["Processing Order"]
        for row in explanations
    ] == list(range(1, len(services) + 1))


# Test 11: Baseline disconnection explanation
def test_baseline_explanations():

    G = create_network()

    fail_link(G, "R1", "R3")

    explanations = get_explanations(
        G,
        get_services(),
        "Baseline Routing"
    )

    streaming = next(
        row for row in explanations
        if row["Service"] == "Streaming"
    )

    assert streaming["Status"] == "Disconnected"

    assert streaming["Allocated (Mbps)"] == 0

    assert (
        "Insufficient bandwidth"
        in streaming["Explanation"]
    )

    assert (
        "arrival position"
        in streaming["Explanation"]
    )


# Test 12: Explanation engine does not modify inputs
def test_explanation_input_integrity():

    G = create_network()

    services = get_services()

    fail_link(G, "R1", "R3")

    _, results, _ = intelligent_routing(
        G,
        services
    )

    original_edges = deepcopy(
        list(G.edges(data=True))
    )

    original_nodes = deepcopy(
        list(G.nodes(data=True))
    )

    original_services = deepcopy(services)

    original_results = deepcopy(results)

    generate_explanations(
        G,
        services,
        results,
        "Intelligent Routing"
    )

    assert list(G.edges(data=True)) == original_edges

    assert list(G.nodes(data=True)) == original_nodes

    assert services == original_services

    assert results == original_results