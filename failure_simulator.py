
from datetime import datetime


def create_event(action, target, details):

    return {
        "Time": datetime.now().strftime("%H:%M:%S"),
        "Action": action,
        "Target": target,
        "Details": details
    }


# 1. Disable a network link
def fail_link(G, u, v):

    if not G.has_edge(u, v):
        raise ValueError("Link does not exist.")

    G[u][v]["manual_failure"] = True
    refresh_link_status(G)

    return create_event(
        "Link Failure",
        f"{u} - {v}",
        "Network link disabled"
    )


# 2. Restore a network link
def restore_link(G, u, v):

    if not G.has_edge(u, v):
        raise ValueError("Link does not exist.")

    G[u][v]["manual_failure"] = False
    refresh_link_status(G)

    return create_event(
        "Link Restoration",
        f"{u} - {v}",
        "Manual link failure cleared"
    )


# 3. Shut down a router
def fail_node(G, node):

    if node not in G:
        raise ValueError("Node does not exist.")

    G.nodes[node]["active"] = False

    refresh_link_status(G)

    return create_event(
        "Node Outage",
        node,
        "Node and its connected links disabled"
    )


# 4. Restore a router
def restore_node(G, node):

    if node not in G:
        raise ValueError("Node does not exist.")

    G.nodes[node]["active"] = True

    refresh_link_status(G)

    return create_event(
        "Node Restoration",
        node,
        "Node restored"
    )


# Update effective link availability
def refresh_link_status(G):

    for u, v, data in G.edges(data=True):

        manual_failure = data.get(
            "manual_failure", False
        )

        u_active = G.nodes[u].get(
            "active", True
        )

        v_active = G.nodes[v].get(
            "active", True
        )

        data["active"] = (
            not manual_failure
            and u_active
            and v_active
        )

        if not data["active"]:
            data["load"] = 0


# 5. Reduce link bandwidth
def reduce_bandwidth(G, u, v, percentage):

    if not G.has_edge(u, v):
        raise ValueError("Link does not exist.")

    if not 0 <= percentage <= 100:
        raise ValueError("Invalid percentage.")

    data = G[u][v]

    original = data["original_capacity"]

    data["configured_capacity"] = round(
        original * (1 - percentage / 100), 2
    )

    update_effective_capacity(data)

    return create_event(
        "Bandwidth Reduction",
        f"{u} - {v}",
        f"Reduced by {percentage}%. "
        f"Available: {data['capacity']} Mbps"
    )


# 6. Simulate background traffic congestion
def simulate_congestion(G, u, v, percentage):

    if not G.has_edge(u, v):
        raise ValueError("Link does not exist.")

    if not 0 <= percentage <= 100:
        raise ValueError("Invalid percentage.")

    data = G[u][v]

    data["congestion_percentage"] = percentage

    update_effective_capacity(data)

    return create_event(
        "Congestion",
        f"{u} - {v}",
        f"{percentage}% reserved for background traffic. "
        f"Available: {data['capacity']} Mbps"
    )


# Calculate remaining usable link capacity
def update_effective_capacity(data):

    configured = data.get(
        "configured_capacity",
        data["original_capacity"]
    )

    congestion = data.get(
        "congestion_percentage", 0
    )

    background = round(
        configured * congestion / 100, 2
    )

    data["background_load"] = background

    data["capacity"] = round(
        max(0, configured - background), 2
    )


# 7. Restore original bandwidth
def restore_bandwidth(G, u, v):

    if not G.has_edge(u, v):
        raise ValueError("Link does not exist.")

    data = G[u][v]

    data["configured_capacity"] = (
        data["original_capacity"]
    )

    update_effective_capacity(data)

    return create_event(
        "Bandwidth Restoration",
        f"{u} - {v}",
        f"Available: {data['capacity']} Mbps"
    )


# 8. Remove congestion
def clear_congestion(G, u, v):

    if not G.has_edge(u, v):
        raise ValueError("Link does not exist.")

    data = G[u][v]

    data["congestion_percentage"] = 0

    update_effective_capacity(data)

    return create_event(
        "Congestion Cleared",
        f"{u} - {v}",
        f"Available: {data['capacity']} Mbps"
    )


# 9. Restore all network conditions
def restore_all(G):

    for node in G.nodes():

        G.nodes[node]["active"] = True

    for u, v, data in G.edges(data=True):

        data["manual_failure"] = False
        data["configured_capacity"] = (
            data["original_capacity"]
        )

        data["congestion_percentage"] = 0
        data["background_load"] = 0
        data["load"] = 0

        update_effective_capacity(data)

    refresh_link_status(G)

    return create_event(
        "Network Restoration",
        "Entire Network",
        "All failures and congestion cleared"
    )


# Backend testing
if __name__ == "__main__":

    from topology import create_network

    G = create_network()

    print("FAILURE SIMULATOR TEST")
    print("=" * 50)

    print(fail_link(G, "R1", "R3"))
    assert not G["R1"]["R3"]["active"]

    print(restore_link(G, "R1", "R3"))
    assert G["R1"]["R3"]["active"]

    print(fail_node(G, "R5"))
    assert not G.nodes["R5"]["active"]

    print(restore_node(G, "R5"))
    assert G.nodes["R5"]["active"]

    print(reduce_bandwidth(G, "ISP", "R1", 50))
    assert G["ISP"]["R1"]["capacity"] == 60

    print(simulate_congestion(G, "ISP", "R1", 50))
    assert G["ISP"]["R1"]["capacity"] == 30

    print(clear_congestion(G, "ISP", "R1"))
    assert G["ISP"]["R1"]["capacity"] == 60

    print(restore_all(G))
    assert G["ISP"]["R1"]["capacity"] == 120

    assert all(
        data["active"]
        for u, v, data in G.edges(data=True)
    )

    print("\nALL FAILURE SIMULATOR TESTS PASSED")
