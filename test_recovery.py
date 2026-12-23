
from copy import deepcopy

import pytest

from topology import create_network
from services import get_services
from failure_simulator import fail_link, fail_node
from intelligent_routing import intelligent_routing

from recovery_analysis import (
    is_available,
    measure_routing_time,
    identify_disrupted_services,
    calculate_recovery_metrics,
    compare_recovery
)


# Helper function
def single_failure_comparison():

    G = create_network()

    services = get_services()

    fail_link(G, "R1", "R3")

    return compare_recovery(
        G,
        services,
        repetitions=3
    )


# Test 1: Service availability
def test_service_availability():

    assert is_available({
        "status": "Connected",
        "allocated_bandwidth": 25
    })

    assert is_available({
        "status": "Degraded",
        "allocated_bandwidth": 15
    })

    assert not is_available({
        "status": "Disconnected",
        "allocated_bandwidth": 0
    })


# Test 2: Healthy network recovery
def test_healthy_network_recovery():

    comparison = compare_recovery(
        create_network(),
        get_services(),
        repetitions=3
    )

    for data in comparison.values():

        recovery = data["recovery"]

        assert recovery["healthy_connected"] == 6

        assert recovery["current_connected"] == 6

        assert recovery["disrupted_services"] == 0

        assert recovery["recovered_services"] == 0

        assert recovery["recovery_rate"] is None

        assert recovery["bandwidth_loss"] == 0

        assert (
            recovery["simulated_recovery_time_ms"]
            is None
        )


# Test 3: Disrupted service identification
def test_disrupted_service_identification():

    G = create_network()

    services = get_services()

    _, reference_results, _ = intelligent_routing(
        G,
        services
    )

    fail_link(G, "R1", "R3")

    disrupted = identify_disrupted_services(
        G,
        reference_results
    )

    assert set(disrupted) == {
        "Hospital",
        "Emergency",
        "Banking"
    }


# Test 4: Single link failure recovery
def test_single_link_failure_recovery():

    comparison = single_failure_comparison()

    recovery = comparison["Intelligent"]["recovery"]

    assert recovery["disrupted_services"] == 3

    assert recovery["recovered_services"] == 3

    assert recovery["unrecovered_services"] == 0

    assert recovery["recovery_rate"] == 100

    assert recovery["current_connected"] == 6


# Test 5: Baseline versus intelligent routing
def test_algorithm_recovery_comparison():

    comparison = single_failure_comparison()

    baseline = comparison["Baseline"]["recovery"]

    intelligent = comparison["Intelligent"]["recovery"]

    assert baseline["current_connected"] == 5

    assert intelligent["current_connected"] == 6

    assert baseline["rerouted_services"] == 3

    assert intelligent["rerouted_services"] == 4


# Test 6: Critical service recovery
def test_critical_service_recovery():

    comparison = single_failure_comparison()

    for data in comparison.values():

        recovery = data["recovery"]

        assert recovery["critical_disrupted"] == 2

        assert recovery["critical_recovered"] == 2

        assert recovery["critical_recovery_rate"] == 100


# Test 7: Bandwidth recovery
def test_bandwidth_recovery():

    comparison = single_failure_comparison()

    baseline = comparison["Baseline"]["recovery"]

    intelligent = comparison["Intelligent"]["recovery"]

    assert baseline["current_bandwidth"] == 85

    assert intelligent["current_bandwidth"] == 115

    assert baseline["bandwidth_loss"] == 30

    assert intelligent["bandwidth_loss"] == 0

    assert intelligent["recovered_bandwidth"] == 60

    assert (
        intelligent["current_bandwidth"]
        - baseline["current_bandwidth"]
    ) == 30


# Test 8: Router outage recovery
def test_router_outage_recovery():

    G = create_network()

    fail_node(G, "R5")

    comparison = compare_recovery(
        G,
        get_services(),
        repetitions=3
    )

    recovery = comparison["Intelligent"]["recovery"]

    details = {
        row["Service"]: row
        for row in recovery["service_details"]
    }

    assert (
        details["Emergency"]["Recovery Status"]
        == "Not Recovered"
    )

    assert (
        details["Banking"]["Recovery Status"]
        == "Not Recovered"
    )

    assert recovery["unrecovered_services"] >= 2

    assert recovery["recovery_rate"] < 100


# Test 9: Complete network outage
def test_complete_network_outage():

    G = create_network()

    # Disable every network link
    for u, v in list(G.edges()):

        fail_link(G, u, v)

    comparison = compare_recovery(
        G,
        get_services(),
        repetitions=3
    )

    for data in comparison.values():

        recovery = data["recovery"]

        assert recovery["current_connected"] == 0

        assert recovery["disrupted_services"] == 6

        assert recovery["recovered_services"] == 0

        assert recovery["unrecovered_services"] == 6

        assert recovery["recovery_rate"] == 0

        assert recovery["critical_recovery_rate"] == 0

        assert recovery["current_bandwidth"] == 0

        assert (
            recovery["simulated_recovery_time_ms"]
            is None
        )


# Test 10: Routing computation time
def test_routing_computation_time():

    G = create_network()

    services = get_services()

    _, results, _, computation_time = measure_routing_time(
        G,
        services,
        intelligent_routing,
        repetitions=3
    )

    assert len(results) == 6

    assert computation_time >= 0


# Test 11: Simulated recovery timing formula
def test_simulated_recovery_timing():

    G = create_network()

    services = get_services()

    fail_link(G, "R1", "R3")

    comparison = compare_recovery(
        G,
        services,
        repetitions=3,
        detection_delay_ms=100,
        installation_delay_ms=40
    )

    for data in comparison.values():

        recovery = data["recovery"]

        expected_time = (
            100
            + recovery["routing_computation_time_ms"]
            + 40
        )

        assert recovery[
            "simulated_recovery_time_ms"
        ] == pytest.approx(
            expected_time,
            abs=0.0002
        )


# Test 12: Service recovery status classification
def test_service_recovery_status():

    comparison = single_failure_comparison()

    baseline_details = {
        row["Service"]: row
        for row in comparison["Baseline"]
        ["recovery"]["service_details"]
    }

    intelligent_details = {
        row["Service"]: row
        for row in comparison["Intelligent"]
        ["recovery"]["service_details"]
    }

    assert (
        baseline_details["Streaming"]["Recovery Status"]
        == "Additional Connection Lost"
    )

    assert (
        intelligent_details["Streaming"]["Recovery Status"]
        == "Indirectly Rerouted"
    )

    assert (
        intelligent_details["Hospital"]["Recovery Status"]
        == "Recovered"
    )

    assert (
        intelligent_details["Government"]["Recovery Status"]
        == "Unaffected Route"
    )


# Test 13: Invalid timing configuration
def test_invalid_timing_configuration():

    G = create_network()

    services = get_services()

    with pytest.raises(ValueError):

        measure_routing_time(
            G,
            services,
            intelligent_routing,
            repetitions=0
        )

    _, reference_results, _ = intelligent_routing(
        G,
        services
    )

    with pytest.raises(ValueError):

        calculate_recovery_metrics(
            G,
            services,
            reference_results,
            reference_results,
            computation_time_ms=-1
        )

    with pytest.raises(ValueError):

        compare_recovery(
            G,
            services,
            repetitions=1,
            detection_delay_ms=-10
        )


# Test 14: Recovery metric consistency
def test_recovery_metric_consistency():

    comparison = single_failure_comparison()

    for data in comparison.values():

        recovery = data["recovery"]

        assert (
            recovery["recovered_services"]
            + recovery["unrecovered_services"]
        ) == recovery["disrupted_services"]

        assert (
            recovery["healthy_bandwidth"]
            - recovery["current_bandwidth"]
        ) == recovery["bandwidth_loss"]

        assert 0 <= recovery["recovery_rate"] <= 100

        assert (
            len(recovery["service_details"])
            == recovery["total_services"]
        )


# Test 15: Original network remains unchanged
def test_recovery_input_integrity():

    G = create_network()

    services = get_services()

    fail_link(G, "R1", "R3")

    original_edges = deepcopy(
        list(G.edges(data=True))
    )

    original_nodes = deepcopy(
        list(G.nodes(data=True))
    )

    original_services = deepcopy(services)

    compare_recovery(
        G,
        services,
        repetitions=3
    )

    assert list(G.edges(data=True)) == original_edges

    assert list(G.nodes(data=True)) == original_nodes

    assert services == original_services
