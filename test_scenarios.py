import pandas as pd

from topology import create_network
from services import get_services

from scenario_testing import (
    generate_scenarios,
    apply_scenario,
    run_scenario_tests,
    summarize_results,
    calculate_win_statistics
)


# Test 1: Correct scenario count
def test_scenario_count():
    G = create_network()

    scenarios = generate_scenarios(
        G, count=20, seed=42
    )

    assert len(scenarios) == 20


# Test 2: Same seed reproducibility
def test_same_seed_reproducibility():
    G = create_network()

    first = generate_scenarios(
        G, count=20, seed=42
    )

    second = generate_scenarios(
        G, count=20, seed=42
    )

    assert first == second


# Test 3: Different random seeds
def test_different_seeds():
    G = create_network()

    first = generate_scenarios(
        G, count=20, seed=42
    )

    second = generate_scenarios(
        G, count=20, seed=100
    )

    assert first != second


# Test 4: Original network remains unchanged
def test_original_network_unchanged():
    G = create_network()

    scenario = {
        "id": 1,
        "type": "Link Failure",
        "link": ("R1", "R3")
    }

    failed_network = apply_scenario(G, scenario)

    assert G["R1"]["R3"]["active"] is True

    assert failed_network["R1"]["R3"]["active"] is False


# Test 5: Correct algorithm execution count
def test_algorithm_execution_count():
    results = run_scenario_tests(
        create_network(),
        get_services(),
        count=10,
        seed=42
    )

    assert len(results) == 20


# Test 6: Fair algorithm comparison
def test_fair_scenario_comparison():
    results = run_scenario_tests(
        create_network(),
        get_services(),
        count=10,
        seed=42
    )

    for _, group in results.groupby("Scenario"):

        assert len(group) == 2

        assert set(group["Algorithm"]) == {
            "Baseline", "Intelligent"
        }

        assert group["Failure Type"].nunique() == 1

        assert group["Affected Component"].nunique() == 1


# Test 7: Valid performance metric ranges
def test_valid_metrics():
    results = run_scenario_tests(
        create_network(),
        get_services(),
        count=10,
        seed=42
    )

    columns = [
        "flow_success_rate",
        "critical_availability",
        "bandwidth_satisfaction"
    ]

    for column in columns:
        assert results[column].between(0, 100).all()


# Test 8: Average performance summary
def test_average_summary():
    results = run_scenario_tests(
        create_network(),
        get_services(),
        count=10,
        seed=42
    )

    summary = summarize_results(results)

    assert "Baseline" in summary.index

    assert "Intelligent" in summary.index


# Test 9: Correct win statistics
def test_win_statistics():
    results = run_scenario_tests(
        create_network(),
        get_services(),
        count=10,
        seed=42
    )

    stats = calculate_win_statistics(results)

    total = (
        stats["wins"]
        + stats["ties"]
        + stats["losses"]
    )

    assert total == 10


# Test 10: Complete experiment reproducibility
def test_repeatable_results():
    first = run_scenario_tests(
        create_network(),
        get_services(),
        count=10,
        seed=42
    )

    second = run_scenario_tests(
        create_network(),
        get_services(),
        count=10,
        seed=42
    )

    pd.testing.assert_frame_equal(first, second)