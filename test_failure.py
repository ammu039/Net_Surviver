
from topology import create_network
from services import get_services
from baseline_routing import baseline_routing
from metrics import calculate_metrics
from visualization import draw_network


# Create network and services
G = create_network()
services = get_services()

# Simulate link failure
G["R1"]["R3"]["active"] = False

print("NETWORK FAILURE SIMULATION")
print("=" * 50)
print("Failed Link: R1 -> R3")

# Recalculate routing
network, results, logs = baseline_routing(
    G, services
)

# Display routing results
print("\nROUTING DECISIONS")
print("=" * 50)

for log in logs:
    print(log)

# Calculate performance metrics
metrics = calculate_metrics(network, results)

print("\nPERFORMANCE AFTER FAILURE")
print("=" * 50)

for key, value in metrics.items():
    print(f"{key}: {value}")

# Verify failed link is not used
for result in results:

    path = result["path"]

    for u, v in zip(path[:-1], path[1:]):

        assert {u, v} != {"R1", "R3"}

print("\nTEST PASSED: Failed link avoided successfully.")

# Display updated network
fig = draw_network(network, services)
fig.show()
