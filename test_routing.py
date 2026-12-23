
import pytest

from topology import create_network
from services import get_services
from baseline_routing import baseline_routing
from metrics import calculate_metrics


# Test 1: Network topology
def test_network_topology():

    G = create_network()

    assert G.number_of_nodes() == 13
    assert G.number_of_edges() == 20


# Test 2: Service configuration
def test_service_configuration():

    services = get_services()

    assert len(services) == 6

    priorities = {
        s["priority"] for s in services
    }

    assert priorities == {1, 2, 3}


# Test 3: Normal network routing
def test_normal_routing():

    G = create_network()
    services = get_services()

    network, results, logs = baseline_routing(
        G, services
    )

    assert len(results) == 6

    assert all(
        r["status"] == "Connected"
        for r in results
    )


# Test 4: Total bandwidth allocation
def test_bandwidth_allocation():

    G = create_network()
    services = get_services()

    network, results, logs = baseline_routing(
        G, services
    )

    total = sum(
        r["allocated_bandwidth"]
        for r in results
    )

    assert total == 115


# Test 5: Link capacity constraint
def test_capacity_constraint():

    G = create_network()
    services = get_services()

    network, results, logs = baseline_routing(
        G, services
    )

    for u, v, data in network.edges(data=True):

        assert 0 <= data["load"] <= data["capacity"]


# Test 6: Insufficient bandwidth
def test_insufficient_bandwidth():

    G = create_network()
    services = get_services()

    for service in services:

        if service["name"] == "Hospital":

            service["bandwidth"] = 60

    network, results, logs = baseline_routing(
        G, services
    )

    hospital = next(
        r for r in results
        if r["service"] == "Hospital"
    )

    assert hospital["status"] == "Disconnected"

    assert hospital["allocated_bandwidth"] == 0


# Test 7: Link failure and rerouting
def test_link_failure():

    G = create_network()
    services = get_services()

    G["R1"]["R3"]["active"] = False

    network, results, logs = baseline_routing(
        G, services
    )

    assert network["R1"]["R3"]["load"] == 0

    for result in results:

        path = result["path"]

        for u, v in zip(path[:-1], path[1:]):

            assert {u, v} != {"R1", "R3"}

    hospital = next(
        r for r in results
        if r["service"] == "Hospital"
    )

    assert hospital["status"] == "Connected"

    assert hospital["latency"] == 30


# Test 8: Router outage
def test_router_outage():

    G = create_network()
    services = get_services()

    G.nodes["R5"]["active"] = False

    network, results, logs = baseline_routing(
        G, services
    )

    for result in results:

        assert "R5" not in result["path"]

    emergency = next(
        r for r in results
        if r["service"] == "Emergency"
    )

    assert emergency["status"] == "Disconnected"


# Test 9: Complete internet outage
def test_complete_outage():

    G = create_network()
    services = get_services()

    G.nodes["ISP"]["active"] = False

    network, results, logs = baseline_routing(
        G, services
    )

    assert all(
        r["status"] == "Disconnected"
        for r in results
    )

    metrics = calculate_metrics(
        network, results
    )

    assert metrics["flow_success_rate"] == 0

    assert metrics["allocated_bandwidth"] == 0


# Test 10: Performance metrics
def test_performance_metrics():

    G = create_network()
    services = get_services()

    network, results, logs = baseline_routing(
        G, services
    )

    metrics = calculate_metrics(
        network, results
    )

    assert metrics["flow_success_rate"] == 100

    assert metrics["critical_availability"] == 100

    assert metrics["average_latency"] == pytest.approx(
        24.17
    )

    assert metrics["allocated_bandwidth"] == 115

    assert metrics["failed_links"] == 0


# Test 11: Failure performance metrics
def test_failure_metrics():

    G = create_network()
    services = get_services()

    G["R1"]["R3"]["active"] = False

    network, results, logs = baseline_routing(
        G, services
    )

    metrics = calculate_metrics(
        network, results
    )

    assert metrics["active_links"] == 19

    assert metrics["failed_links"] == 1

    assert metrics["connected_services"] == 5

    assert metrics["allocated_bandwidth"] == 85

    assert metrics["flow_success_rate"] == pytest.approx(
        83.33
    )


# Test 12: Original network preservation
def test_original_network_unchanged():

    G = create_network()
    services = get_services()

    baseline_routing(G, services)

    for u, v, data in G.edges(data=True):

        assert data["load"] == 0
