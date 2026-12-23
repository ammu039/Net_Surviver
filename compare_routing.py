
from topology import create_network
from services import get_services
from baseline_routing import baseline_routing
from intelligent_routing import intelligent_routing
from metrics import calculate_metrics


def compare_algorithms(G, services):

    baseline_network, baseline_results, baseline_logs = (
        baseline_routing(G, services)
    )

    intelligent_network, intelligent_results, intelligent_logs = (
        intelligent_routing(G, services)
    )

    baseline_metrics = calculate_metrics(
        baseline_network,
        baseline_results
    )

    intelligent_metrics = calculate_metrics(
        intelligent_network,
        intelligent_results
    )

    print("\nBASELINE ROUTING DECISIONS")
    print("=" * 60)

    for log in baseline_logs:
        print(log)

    print("\nINTELLIGENT ROUTING DECISIONS")
    print("=" * 60)

    for log in intelligent_logs:
        print(log)

    print("\nPERFORMANCE COMPARISON")
    print("=" * 65)

    print(
        f"{'Metric':<28}"
        f"{'Baseline':>15}"
        f"{'Intelligent':>15}"
    )

    print("-" * 65)

    for key in baseline_metrics:

        baseline = baseline_metrics[key]
        intelligent = intelligent_metrics[key]

        print(
            f"{key:<28}"
            f"{str(baseline):>15}"
            f"{str(intelligent):>15}"
        )


# Scenario 1: Normal network
print("\nSCENARIO 1: NORMAL NETWORK")

G = create_network()
services = get_services()

compare_algorithms(G, services)


# Scenario 2: Major link failure
print("\nSCENARIO 2: R1-R3 LINK FAILURE")

G = create_network()
services = get_services()

G["R1"]["R3"]["active"] = False

compare_algorithms(G, services)


# Scenario 3: Increased Hospital demand
print("\nSCENARIO 3: HOSPITAL BANDWIDTH SHORTAGE")

G = create_network()
services = get_services()

for service in services:

    if service["name"] == "Hospital":

        service["bandwidth"] = 60

compare_algorithms(G, services)
