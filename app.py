
import streamlit as st
import pandas as pd
import plotly.express as px

from recovery_analysis import compare_recovery
from intelligent_routing import intelligent_routing
from topology import create_network
from services import get_services
from visualization import draw_network
from baseline_routing import baseline_routing
from metrics import calculate_metrics
from cascading_failure import simulate_cascade
from scenario_testing import (
    run_scenario_tests,
    summarize_results,
    summarize_by_failure,
    calculate_win_statistics
)
from explainable_routing import (
    generate_explanations,
    get_network_conditions,
    summarize_decisions
)

from time import perf_counter

from failure_simulator import (
    fail_link,
    restore_link,
    fail_node,
    restore_node,
    reduce_bandwidth,
    simulate_congestion,
    restore_bandwidth,
    clear_congestion,
    restore_all
)


# Page configuration
st.set_page_config(
    page_title="NetSurvive",
    page_icon="🌐",
    layout="wide"
)


# Initialize network
if "network" not in st.session_state:
    st.session_state.network = create_network()

if "services" not in st.session_state:
    st.session_state.services = get_services()


if "failure_history" not in st.session_state:

    st.session_state.failure_history = []

if "scenario_results" not in st.session_state:
    st.session_state.scenario_results = None



# Sidebar navigation
st.sidebar.title("🌐 NetSurvive")

st.sidebar.subheader("Control Panel")
algorithm = st.sidebar.radio(
    "Routing Algorithm",
    [
        "Baseline Routing",
        "Intelligent Routing"
    ],
    index=1
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard",
        "Network Topology",
        "Service Priorities",
        "Routing Analysis",
        "Failure Simulation",
        "Cascading Failure",
        "Scenario Testing",
        "Performance Comparison",
        "Decision Logs",
        "Recovery Analysis"
    ]
)


# Reset network

if st.sidebar.button("Reset Network"):
    st.session_state.scenario_results = None
    st.session_state.pop("cascade_output", None)

    st.session_state.network = create_network()

    st.session_state.services = get_services()

    st.session_state.failure_history = []

    # Clear old service input values
    for key in list(st.session_state.keys()):

        if key.startswith((
            "priority_",
            "bandwidth_",
            "minimum_",
            "latency_",
            "failure_"
        )):

            del st.session_state[key]

    st.rerun()



G = st.session_state.network
services = st.session_state.services




# Execute baseline routing
start = perf_counter()

baseline_network, baseline_results, baseline_logs = (
    baseline_routing(G, services)
)

baseline_time = (perf_counter() - start) * 1000


# Execute intelligent routing
start = perf_counter()

intelligent_network, intelligent_results, intelligent_logs = (
    intelligent_routing(G, services)
)

intelligent_time = (perf_counter() - start) * 1000


# Calculate metrics for both algorithms
baseline_metrics = calculate_metrics(
    baseline_network,
    baseline_results
)

intelligent_metrics = calculate_metrics(
    intelligent_network,
    intelligent_results
)

# Select the active routing algorithm
if algorithm == "Baseline Routing":

    routed_network = baseline_network
    results = baseline_results
    logs = baseline_logs
    metrics = baseline_metrics

else:

    routed_network = intelligent_network
    results = intelligent_results
    logs = intelligent_logs
    metrics = intelligent_metrics



# Display routing results
def show_results(results):

    rows = []

    for r in results:

        rows.append({
            "Service": r["service"],
            "Priority": r["priority"],
            "Category": r["category"],
            "Status": r["status"],
            "Requested (Mbps)": r["requested_bandwidth"],
            "Allocated (Mbps)": r["allocated_bandwidth"],
            "Latency (ms)": r["latency"],
            "Path": (
                " → ".join(r["path"])
                if r["path"]
                else "No path"
            ),
            "Reason": r["reason"]
        })

    st.dataframe(
        pd.DataFrame(rows),
        width="stretch",
        hide_index=True
    )


# Display network graph
def show_network():

    st.plotly_chart(
        draw_network(routed_network, services),
        width="stretch"
    )

    st.caption(
        "🟢 Active Traffic | "
        "⚪ Unused Link | "
        "🟠 High Utilization | "
        "🔴 Failed or Overloaded Link"
    )

    st.caption(
        "Service nodes: Red = Critical | "
        "Orange = Essential | Green = Normal"
    )


# Application heading
st.title("🌐 NetSurvive")

st.subheader(
    "Autonomous Internet Outage Survival "
    "and Network Intelligence Simulator"
)


# ==========================================
# DASHBOARD
# ==========================================

if page == "Dashboard":

    st.success(f"{algorithm} engine is running!")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Network Nodes",
        G.number_of_nodes()
    )

    col2.metric(
        "Active Links",
        metrics["active_links"]
    )

    col3.metric(
        "Critical Services",
        metrics["critical_services"]
    )

    col4.metric(
        "Flow Success Rate",
        f"{metrics['flow_success_rate']}%"
    )

    col5, col6, col7, col8 = st.columns(4)

    availability = metrics["critical_availability"]

    col5.metric(
        "Critical Availability",
        f"{availability}%"
        if availability is not None
        else "N/A"
    )

    latency = metrics["average_latency"]

    col6.metric(
        "Average Latency",
        f"{latency} ms"
        if latency is not None
        else "N/A"
    )

    col7.metric(
        "Allocated Bandwidth",
        f"{metrics['allocated_bandwidth']} Mbps"
    )

    col8.metric(
        "Disconnected Services",
        metrics["disconnected_services"]
    )

    st.divider()

    show_network()

    st.header("Live Service Status")

    show_results(results)


# ==========================================
# NETWORK TOPOLOGY
# ==========================================

elif page == "Network Topology":

    st.header("Interactive Network Topology")

    show_network()

    st.header("Network Link Details")

    link_details = []

    for u, v, data in routed_network.edges(data=True):

        capacity = data["capacity"]
        load = data["load"]

        active = (
            data.get("active", True)
            and capacity > 0
            and routed_network.nodes[u].get("active", True)
            and routed_network.nodes[v].get("active", True)
        )

        utilization = (
            load / capacity * 100
            if capacity > 0 else 0
        )

        link_details.append({
            "Source": u,
            "Destination": v,
            "Capacity (Mbps)": capacity,
            "Latency (ms)": data["latency"],
            "Load (Mbps)": load,
            "Available (Mbps)": (
                max(0, capacity - load)
                if active else 0
            ),
            "Utilization (%)": round(utilization, 2),
            "Status": "Active" if active else "Failed"
        })

    st.dataframe(
        pd.DataFrame(link_details),
        width="stretch",
        hide_index=True
    )


# ==========================================
# SERVICE PRIORITIES
# ==========================================

elif page == "Service Priorities":

    st.header("Service Priority Management")

    st.info(
        "Priority 1 = Critical | "
        "Priority 2 = Essential | "
        "Priority 3 = Normal"
    )

    categories = {
        1: "Critical",
        2: "Essential",
        3: "Normal"
    }

    for service in services:

        name = service["name"]

        with st.expander(name):

            priority = st.selectbox(
                "Service Priority",
                [1, 2, 3],
                index=service["priority"] - 1,
                key=f"priority_{name}"
            )

            bandwidth = st.number_input(
                "Desired Bandwidth (Mbps)",
                min_value=1,
                max_value=100,
                value=service["bandwidth"],
                key=f"bandwidth_{name}"
            )

            min_bandwidth = st.number_input(
                "Minimum Bandwidth (Mbps)",
                min_value=1,
                max_value=100,
                value=service["min_bandwidth"],
                key=f"minimum_{name}"
            )

            max_latency = st.number_input(
                "Maximum Latency (ms)",
                min_value=1,
                max_value=500,
                value=service["max_latency"],
                key=f"latency_{name}"
            )

            if st.button(
                "Update Service",
                key=f"update_{name}"
            ):

                if min_bandwidth > bandwidth:

                    st.error(
                        "Minimum bandwidth cannot "
                        "exceed desired bandwidth."
                    )

                else:

                    service["priority"] = priority
                    service["category"] = categories[priority]
                    service["bandwidth"] = bandwidth
                    service["min_bandwidth"] = min_bandwidth
                    service["max_latency"] = max_latency

                    st.session_state.update_message = (
                        f"{name} updated successfully!"
                    )

                    st.rerun()

    if "update_message" in st.session_state:

        st.success(
            st.session_state.pop("update_message")
        )

    st.header("Current Service Configuration")

    st.dataframe(
        pd.DataFrame(services),
        width="stretch",
        hide_index=True
    )


# ==========================================
# BASELINE ROUTING
# ==========================================

elif page == "Routing Analysis":

    st.header(algorithm)

    if algorithm == "Baseline Routing":

        st.info(
            "Dijkstra shortest-path routing with "
            "first-come, first-served allocation."
        )

    else:

        st.info(
            "Priority-aware and capacity-aware routing "
            "with minimum bandwidth and maximum "
            "latency constraints."
        )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Connected Services",
        metrics["connected_services"]
    )

    col2.metric(
        "Disconnected Services",
        metrics["disconnected_services"]
    )

    col3.metric(
        "Flow Success Rate",
        f"{metrics['flow_success_rate']}%"
    )

    st.subheader("Routing Results")

    show_results(results)

    st.subheader("Network Traffic Allocation")

    show_network()

    
    st.subheader("Bandwidth Allocation by Service")

    bandwidth_df = pd.DataFrame([
        {
            "Service": r["service"],
            "Requested": r["requested_bandwidth"],
            "Allocated": r["allocated_bandwidth"]
        }
        for r in results
    ])

    st.bar_chart(
        bandwidth_df,
        x="Service",
        y=["Requested", "Allocated"],
        stack=False,
        x_label="Service",
        y_label="Bandwidth (Mbps)"
    )

    st.subheader("Service Latency")

    latency_df = pd.DataFrame([
        {
            "Service": r["service"],
            "Latency (ms)": r["latency"]
        }
        for r in results
        if r["latency"] is not None
    ])

    if not latency_df.empty:

        st.bar_chart(
            latency_df,
            x="Service",
            y="Latency (ms)",
            x_label="Service",
            y_label="Latency (ms)"
        )

    else:

        st.warning("No connected services.")


    bandwidth_df = pd.DataFrame([
        {
            "Service": r["service"],
            "Requested": r["requested_bandwidth"],
            "Allocated": r["allocated_bandwidth"]
        }
        for r in results
    ])

    st.bar_chart(
        bandwidth_df.set_index("Service")
    )

    st.subheader("Service Latency")

    latency_df = pd.DataFrame([
        {
            "Service": r["service"],
            "Latency (ms)": r["latency"]
        }
        for r in results
        if r["latency"] is not None
    ])

    if not latency_df.empty:

        st.bar_chart(
    bandwidth_df,
    x="Service",
    y=["Requested", "Allocated"],
    stack=False,
    x_label="Service",
    y_label="Bandwidth (Mbps)"
)

    else:

        st.warning("No connected services.")


# ==========================================
# FAILURE SIMULATION
# ==========================================


elif page == "Failure Simulation":

    st.header("Interactive Network Failure Simulation")

    st.info(
        "Modify network conditions and observe "
        "automatic traffic rerouting in real time."
    )

    # Network summary
    active_links = sum(
        1 for u, v, data in G.edges(data=True)
        if data.get("active", True)
    )

    failed_links = G.number_of_edges() - active_links

    failed_nodes = sum(
        1 for node, data in G.nodes(data=True)
        if not data.get("active", True)
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Active Links", active_links)
    col2.metric("Failed Links", failed_links)
    col3.metric("Failed Nodes", failed_nodes)

    col4.metric(
        "Flow Success",
        f"{metrics['flow_success_rate']}%"
    )

    st.divider()

    # Failure controls
    st.subheader("Network Failure Controls")

    left, right = st.columns(2)

    with left:

        failure_type = st.selectbox(
            "Select Failure Type",
            [
                "Link Failure",
                "Restore Link",
                "Router Outage",
                "Restore Router",
                "Bandwidth Reduction",
                "Restore Bandwidth",
                "Network Congestion",
                "Clear Congestion"
            ],
            key="failure_type"
        )

    with right:

        if failure_type in [
            "Router Outage",
            "Restore Router"
        ]:

            routers = [
                node
                for node, data in G.nodes(data=True)
                if data["type"] == "router"
            ]

            selected_node = st.selectbox(
                "Select Router",
                routers,
                key="failure_node"
            )

        else:

            links = list(G.edges())

            selected_link = st.selectbox(
                "Select Network Link",
                links,
                format_func=lambda edge: (
                    f"{edge[0]} - {edge[1]}"
                ),
                key="failure_link"
            )

            u, v = selected_link

            st.caption(
                f"Original capacity: "
                f"{G[u][v]['original_capacity']} Mbps"
            )

            st.caption(
                f"Available capacity: "
                f"{G[u][v]['capacity']} Mbps"
            )

    percentage = 0

    if failure_type == "Bandwidth Reduction":

        percentage = st.slider(
            "Bandwidth Reduction (%)",
            min_value=0,
            max_value=100,
            value=50,
            step=5,
            key="failure_reduction"
        )

    elif failure_type == "Network Congestion":

        percentage = st.slider(
            "Background Traffic (%)",
            min_value=0,
            max_value=100,
            value=70,
            step=5,
            key="failure_congestion"
        )

    col1, col2 = st.columns(2)

    # Apply selected failure
    if col1.button(
        "Apply Network Change",
        type="primary"
    ):

        if failure_type == "Link Failure":

            event = fail_link(G, u, v)

        elif failure_type == "Restore Link":

            event = restore_link(G, u, v)

        elif failure_type == "Router Outage":

            event = fail_node(G, selected_node)

        elif failure_type == "Restore Router":

            event = restore_node(G, selected_node)

        elif failure_type == "Bandwidth Reduction":

            event = reduce_bandwidth(
                G, u, v, percentage
            )

        elif failure_type == "Restore Bandwidth":

            event = restore_bandwidth(G, u, v)

        elif failure_type == "Network Congestion":

            event = simulate_congestion(
                G, u, v, percentage
            )

        else:

            event = clear_congestion(G, u, v)

        st.session_state.failure_history.append(event)

        st.session_state.network = G

        st.rerun()

    # Restore all network conditions
    if col2.button("Restore All Network Links"):

        event = restore_all(G)

        st.session_state.failure_history.append(event)

        st.session_state.network = G

        st.rerun()

    st.divider()

    # Display latest network event
    if st.session_state.failure_history:

        latest = st.session_state.failure_history[-1]

        st.info(
            f"Latest Event: {latest['Action']} | "
            f"{latest['Target']} | "
            f"{latest['Details']}"
        )

    # Live network visualization
    st.subheader("Live Network After Changes")

    st.caption(
        f"Current Algorithm: {algorithm}"
    )

    st.plotly_chart(
        draw_network(routed_network, services),
        width="stretch",
        key="failure_network_graph"
    )

    st.caption(
        "Link labels show allocated service traffic "
        "and available capacity after background traffic."
    )

    # Routing recalculation time
    st.subheader("Routing Recalculation Time")

    time1, time2 = st.columns(2)

    time1.metric(
        "Baseline Computation Time",
        f"{baseline_time:.3f} ms"
    )

    time2.metric(
        "Intelligent Computation Time",
        f"{intelligent_time:.3f} ms"
    )

    st.caption(
        "Measured algorithm execution time, "
        "not physical network recovery time."
    )

    st.divider()

    # Live service status
    st.subheader("Service Status After Failure")

    service_rows = []

    for result in results:

        service_rows.append({

            "Service": result["service"],

            "Priority": result["priority"],

            "Status": result["status"],

            "Requested (Mbps)": (
                result["requested_bandwidth"]
            ),

            "Allocated (Mbps)": (
                result["allocated_bandwidth"]
            ),

            "Latency (ms)": result["latency"],

            "Path": (
                " -> ".join(result["path"])
                if result["path"]
                else "No path"
            ),

            "Reason": result["reason"]
        })

    st.dataframe(
        pd.DataFrame(service_rows),
        width="stretch",
        hide_index=True
    )

    # Network link conditions
    st.subheader("Network Link Conditions")

    link_rows = []

    for u, v, data in routed_network.edges(data=True):

        link_rows.append({

            "Link": f"{u} - {v}",

            "Original Capacity": (
                data["original_capacity"]
            ),

            "Available Capacity": data["capacity"],

            "Background Traffic": (
                data.get("background_load", 0)
            ),

            "Allocated Traffic": data["load"],

            "Status": (
                "Active"
                if data.get("active", True)
                else "Failed"
            )
        })

    st.dataframe(
        pd.DataFrame(link_rows),
        width="stretch",
        hide_index=True
    )

    st.divider()

    # Failure event history
    st.subheader("Network Failure Event History")

    if st.session_state.failure_history:

        history_df = pd.DataFrame(
            st.session_state.failure_history[::-1]
        )

        st.dataframe(
            history_df,
            width="stretch",
            hide_index=True
        )

        st.download_button(
            "Download Event History",
            data=history_df.to_csv(index=False),
            file_name="network_failure_history.csv",
            mime="text/csv"
        )

    else:

        st.info(
            "No network failure events recorded."
        )



# ==========================================
# PERFORMANCE COMPARISON
# ==========================================

elif page == "Cascading Failure":

    st.header("Cascading Failure Simulation")

    st.info(
        "Simulate how an initial network failure "
        "can trigger secondary failures due to "
        "sustained traffic overload."
    )

    st.caption(
        "Baseline models uncontrolled traffic "
        "attempts. Intelligent routing models "
        "upstream admission control."
    )

    # Use current network conditions
    cascade_network = st.session_state.network
    cascade_services = st.session_state.services

    active_edges = [
        (u, v)
        for u, v, data
        in cascade_network.edges(data=True)
        if data.get("active", True)
    ]

    if not active_edges:

        st.warning("No active links available.")

    else:

        st.subheader("Cascade Configuration")

        c1, c2 = st.columns(2)

        with c1:

            initial_link = st.selectbox(
                "Select Initial Failed Link",
                active_edges,
                format_func=lambda e:
                    f"{e[0]} - {e[1]}",
                key="cascade_initial_link"
            )

            threshold_percent = st.slider(
                "Overload Threshold (%)",
                min_value=100,
                max_value=150,
                value=110,
                step=5,
                key="cascade_threshold"
            )

        with c2:

            overload_rounds = st.slider(
                "Consecutive Overload Rounds",
                min_value=1,
                max_value=5,
                value=2,
                key="cascade_overload_rounds"
            )

            max_rounds = st.slider(
                "Maximum Simulation Rounds",
                min_value=5,
                max_value=30,
                value=20,
                key="cascade_max_rounds"
            )

        run_cascade = st.button(
            "Run Cascading Failure Simulation",
            type="primary",
            key="run_cascade"
        )

        if run_cascade:

            with st.spinner(
                "Simulating cascading failures..."
            ):

                baseline_output = simulate_cascade(
                    cascade_network,
                    cascade_services,
                    initial_link=initial_link,
                    algorithm="Baseline",
                    threshold=threshold_percent / 100,
                    overload_rounds=overload_rounds,
                    max_rounds=max_rounds
                )

                intelligent_output = simulate_cascade(
                    cascade_network,
                    cascade_services,
                    initial_link=initial_link,
                    algorithm="Intelligent",
                    threshold=threshold_percent / 100,
                    overload_rounds=overload_rounds,
                    max_rounds=max_rounds
                )

                st.session_state.cascade_output = {
                    "baseline": baseline_output,
                    "intelligent": intelligent_output,
                    "initial_link": initial_link,
                    "threshold": threshold_percent,
                    "overload_rounds": overload_rounds,
                    "max_rounds": max_rounds
                }

            st.success(
                "Cascading failure simulation completed."
            )

        if "cascade_output" in st.session_state:

            saved = st.session_state.cascade_output

            baseline = saved["baseline"]
            intelligent = saved["intelligent"]

            bm = baseline["metrics"]
            im = intelligent["metrics"]

            st.caption(
                f"Last simulation: "
                f"{saved['initial_link'][0]} - "
                f"{saved['initial_link'][1]} | "
                f"Threshold: {saved['threshold']}% | "
                f"Overload rounds: "
                f"{saved['overload_rounds']} | "
                f"Maximum rounds: "
                f"{saved['max_rounds']}"
            )

            st.caption(
                "Results represent the network and "
                "service settings at the time Run "
                "was clicked. Run again after changes."
            )

            st.divider()

            # -------------------------------------
            # Comparison metrics
            # -------------------------------------

            st.subheader("Cascade Performance Summary")

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "Baseline Secondary Failures",
                bm["secondary_failures"]
            )

            c2.metric(
                "Intelligent Secondary Failures",
                im["secondary_failures"]
            )

            c3.metric(
                "Secondary Failures Avoided",
                bm["secondary_failures"]
                - im["secondary_failures"]
            )

            c4.metric(
                "Flow Success Improvement",
                f"{im['flow_success_rate'] - bm['flow_success_rate']:.2f} pp"
            )

            # -------------------------------------
            # Final network comparison
            # -------------------------------------

            st.subheader("Network After Cascade")

            left, right = st.columns(2)

            with left:

                st.markdown("### Baseline Routing")

                st.metric(
                    "Flow Success",
                    f"{bm['flow_success_rate']}%"
                )

                st.plotly_chart(
                    draw_network(baseline["network"]),
                    width="stretch",
                    key="cascade_baseline_graph"
                )

                st.write(
                    "Stabilized:",
                    bm["stable"]
                )

            with right:

                st.markdown("### Intelligent Routing")

                st.metric(
                    "Flow Success",
                    f"{im['flow_success_rate']}%"
                )

                st.plotly_chart(
                    draw_network(
                        intelligent["network"]
                    ),
                    width="stretch",
                    key="cascade_intelligent_graph"
                )

                st.write(
                    "Stabilized:",
                    im["stable"]
                )

            # -------------------------------------
            # Detailed comparison
            # -------------------------------------

            st.subheader("Detailed Performance Comparison")

            comparison = pd.DataFrame({
                "Metric": [
                    "Connected Services",
                    "Disconnected Services",
                    "Degraded Services",
                    "Flow Success (%)",
                    "Critical Availability (%)",
                    "Allocated Bandwidth (Mbps)",
                    "Bandwidth Satisfaction (%)",
                    "Secondary Failures",
                    "Total Failed Links",
                    "Simulation Rounds",
                    "Computation Time (ms)"
                ],
                "Baseline": [
                    bm["connected_services"],
                    bm["disconnected_services"],
                    bm["degraded_services"],
                    bm["flow_success_rate"],
                    bm["critical_availability"],
                    bm["allocated_bandwidth"],
                    bm["bandwidth_satisfaction"],
                    bm["secondary_failures"],
                    bm["total_failed_links"],
                    bm["cascade_rounds"],
                    bm["computation_time_ms"]
                ],
                "Intelligent": [
                    im["connected_services"],
                    im["disconnected_services"],
                    im["degraded_services"],
                    im["flow_success_rate"],
                    im["critical_availability"],
                    im["allocated_bandwidth"],
                    im["bandwidth_satisfaction"],
                    im["secondary_failures"],
                    im["total_failed_links"],
                    im["cascade_rounds"],
                    im["computation_time_ms"]
                ]
            })

            st.dataframe(
                comparison,
                width="stretch",
                hide_index=True
            )

            # -------------------------------------
            # Cascade progression chart
            # -------------------------------------

            st.subheader("Cascade Progression")

            baseline_history = pd.DataFrame(
                baseline["history"]
            )

            baseline_history["Algorithm"] = (
                "Baseline"
            )

            intelligent_history = pd.DataFrame(
                intelligent["history"]
            )

            intelligent_history["Algorithm"] = (
                "Intelligent"
            )

            history = pd.concat(
                [
                    baseline_history,
                    intelligent_history
                ],
                ignore_index=True
            )

            fig = px.line(
                history,
                x="Round",
                y="Flow Success (%)",
                color="Algorithm",
                markers=True,
                title="Service Survival Across Rounds"
            )

            fig.update_yaxes(range=[0, 105])

            st.plotly_chart(
                fig,
                width="stretch",
                key="cascade_progression"
            )

            fig2 = px.bar(
                history,
                x="Round",
                y="New Failures",
                color="Algorithm",
                barmode="group",
                title="Secondary Failures by Round"
            )

            st.plotly_chart(
                fig2,
                width="stretch",
                key="cascade_failure_chart"
            )

            # -------------------------------------
            # Round-by-round visualization
            # -------------------------------------

            st.subheader("Inspect Simulation Round")

            selected_algorithm = st.radio(
                "Select Algorithm",
                ["Baseline", "Intelligent"],
                horizontal=True,
                key="cascade_inspect_algorithm"
            )

            selected_output = (
                baseline
                if selected_algorithm == "Baseline"
                else intelligent
            )

            snapshots = selected_output["snapshots"]

            selected_round = st.selectbox(
                "Select Simulation Round",
                list(range(1, len(snapshots) + 1)),
                key="cascade_inspect_round"
            )

            snapshot = snapshots[selected_round - 1]

            st.plotly_chart(
                draw_network(snapshot["network"]),
                width="stretch",
                key="cascade_round_graph"
            )

            st.caption(
                "Round visualization shows the routed "
                "state before new failures are applied."
            )

            if snapshot["overloaded"]:

                st.warning(
                    "Overloaded links detected."
                )

                st.dataframe(
                    pd.DataFrame(
                        snapshot["overloaded"]
                    ),
                    width="stretch",
                    hide_index=True
                )

            else:

                st.success(
                    "No overloaded links in this round."
                )

            # -------------------------------------
            # Final service status
            # -------------------------------------

            st.subheader("Final Service Status")

            tab1, tab2 = st.tabs([
                "Baseline",
                "Intelligent"
            ])

            with tab1:

                st.dataframe(
                    pd.DataFrame(baseline["results"]),
                    width="stretch",
                    hide_index=True
                )

            with tab2:

                st.dataframe(
                    pd.DataFrame(
                        intelligent["results"]
                    ),
                    width="stretch",
                    hide_index=True
                )

            # -------------------------------------
            # Cascade event history
            # -------------------------------------

            st.subheader("Cascade Event History")

            baseline_events = pd.DataFrame(
                baseline["events"]
            )

            baseline_events["Algorithm"] = (
                "Baseline"
            )

            intelligent_events = pd.DataFrame(
                intelligent["events"]
            )

            intelligent_events["Algorithm"] = (
                "Intelligent"
            )

            events = pd.concat(
                [
                    baseline_events,
                    intelligent_events
                ],
                ignore_index=True
            )

            st.dataframe(
                events,
                width="stretch",
                hide_index=True
            )

            st.download_button(
                "Download Cascade Report",
                data=events.to_csv(index=False),
                file_name="cascade_report.csv",
                mime="text/csv",
                key="download_cascade_report"
            )

            st.caption(
                "Simulation rounds are logical time "
                "steps. Computation time is measured "
                "execution time, not physical network "
                "recovery time."
            )

            if st.button(
                "Clear Cascade Results",
                key="clear_cascade_results"
            ):

                del st.session_state.cascade_output
                st.rerun()

# ==========================================
# SCENARIO TESTING
# ==========================================

elif page == "Scenario Testing":

    st.header("Automated Network Resilience Testing")

    st.info(
        "Run repeatable failure scenarios and compare "
        "Baseline Routing with Intelligent Routing."
    )

    st.subheader("Experiment Configuration")

    col1, col2 = st.columns(2)

    with col1:

        scenario_count = st.slider(
            "Number of Scenarios",
            min_value=5,
            max_value=100,
            value=20,
            step=5,
            key="scenario_count"
        )

        random_seed = st.number_input(
            "Random Seed",
            min_value=0,
            max_value=999999,
            value=42,
            step=1,
            key="scenario_seed"
        )

    with col2:

        failure_type = st.selectbox(
            "Failure Type",
            [
                "Mixed",
                "Link Failure",
                "Node Failure",
                "Bandwidth Reduction",
                "Congestion",
                "Multiple Link Failures"
            ],
            key="scenario_failure_type"
        )

        st.metric(
            "Total Algorithm Executions",
            scenario_count * 2
        )

    st.caption(
        "Each experiment starts from a fresh network "
        "using the current service requirements."
    )

    if st.button(
        "Run Automated Scenario Tests",
        type="primary",
        key="run_scenario_tests"
    ):

        with st.spinner(
            "Executing network resilience experiments..."
        ):

            experiment_network = create_network()

            scenario_results = run_scenario_tests(
                experiment_network,
                services,
                count=scenario_count,
                seed=int(random_seed),
                failure_type=failure_type
            )

            st.session_state.scenario_results = (
                scenario_results
            )

        st.success(
            "All scenario executions completed."
        )

    scenario_results = (
        st.session_state.scenario_results
    )

    if scenario_results is not None:

        summary = summarize_results(
            scenario_results
        )

        baseline = summary.loc["Baseline"]
        intelligent = summary.loc["Intelligent"]

        st.divider()

        st.caption(
            f"Last experiment | "
            f"Seed: {scenario_results['Seed'].iloc[0]} | "
            f"Scenarios: "
            f"{scenario_results['Scenario'].nunique()} | "
            f"Executions: {len(scenario_results)}"
        )

        st.caption(
            "Results reflect the configuration at the "
            "time the experiment was executed."
        )

        # =====================================
        # AVERAGE PERFORMANCE METRICS
        # =====================================

        st.subheader("Average Resilience Performance")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Baseline Flow Success",
            f"{baseline['flow_success_rate']:.2f}%"
        )

        c2.metric(
            "Intelligent Flow Success",
            f"{intelligent['flow_success_rate']:.2f}%"
        )

        flow_gain = (
            intelligent["flow_success_rate"]
            - baseline["flow_success_rate"]
        )

        c3.metric(
            "Flow Success Improvement",
            f"{flow_gain:.2f} pp"
        )

        critical_gain = (
            intelligent["critical_availability"]
            - baseline["critical_availability"]
        )

        c4.metric(
            "Critical Availability Gain",
            f"{critical_gain:.2f} pp"
            if pd.notna(critical_gain)
            else "N/A"
        )

        st.caption("pp = percentage points")

        c5, c6, c7, c8 = st.columns(4)

        c5.metric(
            "Baseline Bandwidth",
            f"{baseline['allocated_bandwidth']:.2f} Mbps"
        )

        c6.metric(
            "Intelligent Bandwidth",
            f"{intelligent['allocated_bandwidth']:.2f} Mbps"
        )

        c7.metric(
            "Baseline Average Latency",
            f"{baseline['average_latency']:.2f} ms"
            if pd.notna(baseline["average_latency"])
            else "N/A"
        )

        c8.metric(
            "Intelligent Average Latency",
            f"{intelligent['average_latency']:.2f} ms"
            if pd.notna(intelligent["average_latency"])
            else "N/A"
        )

        st.divider()

        # =====================================
        # WIN STATISTICS
        # =====================================

        st.subheader("Scenario Win Statistics")

        stats = calculate_win_statistics(
            scenario_results
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Intelligent Routing Wins",
            stats["wins"]
        )

        c2.metric(
            "Equal Performance",
            stats["ties"]
        )

        c3.metric(
            "Baseline Routing Wins",
            stats["losses"]
        )

        win_df = pd.DataFrame({
            "Result": [
                "Intelligent Wins",
                "Equal Performance",
                "Baseline Wins"
            ],
            "Count": [
                stats["wins"],
                stats["ties"],
                stats["losses"]
            ]
        })

        fig = px.pie(
            win_df,
            names="Result",
            values="Count",
            hole=0.45,
            color="Result",
            color_discrete_map={
                "Intelligent Wins": "#22C55E",
                "Equal Performance": "#94A3B8",
                "Baseline Wins": "#F59E0B"
            }
        )

        st.plotly_chart(
            fig,
            width="stretch",
            key="scenario_win_chart"
        )

        st.caption(
            "Wins are calculated using flow success rate."
        )

        # =====================================
        # AVERAGE METRICS TABLE
        # =====================================

        st.subheader("Average Performance Comparison")

        comparison = summary.T.copy()

        comparison["Difference"] = (
            comparison["Intelligent"]
            - comparison["Baseline"]
        ).round(2)

        comparison.index = [
            name.replace("_", " ").title()
            for name in comparison.index
        ]

        st.dataframe(
            comparison,
            width="stretch"
        )

        # =====================================
        # AVERAGE PERFORMANCE CHART
        # =====================================

        st.subheader("Average Resilience Metrics")

        chart_data = summary[
            [
                "flow_success_rate",
                "critical_availability",
                "bandwidth_satisfaction"
            ]
        ].reset_index()

        chart_data = chart_data.melt(
            id_vars="Algorithm",
            var_name="Metric",
            value_name="Percentage"
        )

        chart_data["Metric"] = (
            chart_data["Metric"].replace({
                "flow_success_rate":
                    "Flow Success",
                "critical_availability":
                    "Critical Availability",
                "bandwidth_satisfaction":
                    "Bandwidth Satisfaction"
            })
        )

        colors = {
            "Baseline": "#F59E0B",
            "Intelligent": "#22C55E"
        }

        fig = px.bar(
            chart_data,
            x="Metric",
            y="Percentage",
            color="Algorithm",
            barmode="group",
            color_discrete_map=colors,
            text_auto=".2f"
        )

        fig.update_yaxes(range=[0, 110])

        st.plotly_chart(
            fig,
            width="stretch",
            key="scenario_average_chart"
        )

        # =====================================
        # SCENARIO PROGRESSION
        # =====================================

        st.subheader("Flow Success Across Scenarios")

        fig = px.line(
            scenario_results,
            x="Scenario",
            y="flow_success_rate",
            color="Algorithm",
            markers=True,
            color_discrete_map=colors,
            labels={
                "flow_success_rate":
                    "Flow Success (%)"
            }
        )

        fig.update_yaxes(range=[0, 105])

        st.plotly_chart(
            fig,
            width="stretch",
            key="scenario_flow_chart"
        )

        st.subheader(
            "Critical Availability Across Scenarios"
        )

        fig = px.line(
            scenario_results,
            x="Scenario",
            y="critical_availability",
            color="Algorithm",
            markers=True,
            color_discrete_map=colors,
            labels={
                "critical_availability":
                    "Critical Availability (%)"
            }
        )

        fig.update_yaxes(range=[0, 105])

        st.plotly_chart(
            fig,
            width="stretch",
            key="scenario_critical_chart"
        )

        # =====================================
        # FAILURE TYPE COMPARISON
        # =====================================

        st.subheader("Performance by Failure Type")

        failure_summary = summarize_by_failure(
            scenario_results
        )

        st.dataframe(
            failure_summary,
            width="stretch",
            hide_index=True
        )

        fig = px.bar(
            failure_summary,
            x="Failure Type",
            y="flow_success_rate",
            color="Algorithm",
            barmode="group",
            color_discrete_map=colors,
            labels={
                "flow_success_rate":
                    "Average Flow Success (%)"
            }
        )

        fig.update_yaxes(range=[0, 110])

        st.plotly_chart(
            fig,
            width="stretch",
            key="scenario_failure_chart"
        )

        # =====================================
        # INDIVIDUAL SCENARIO INSPECTION
        # =====================================

        st.subheader("Inspect Individual Scenario")

        selected_scenario = st.selectbox(
            "Select Scenario",
            scenario_results["Scenario"]
            .unique().tolist(),
            key="scenario_inspection"
        )

        selected_results = scenario_results[
            scenario_results["Scenario"]
            == selected_scenario
        ]

        st.info(
            f"Failure Type: "
            f"{selected_results['Failure Type'].iloc[0]}"
            f" | Affected Component: "
            f"{selected_results['Affected Component'].iloc[0]}"
        )

        st.dataframe(
            selected_results,
            width="stretch",
            hide_index=True
        )

        # =====================================
        # COMPLETE RESULTS
        # =====================================

        st.subheader("Detailed Scenario Results")

        with st.expander("View All Experiment Results"):

            st.dataframe(
                scenario_results,
                width="stretch",
                hide_index=True
            )

        st.caption(
            "Average latency should be interpreted "
            "alongside connected service counts."
        )

        # =====================================
        # DOWNLOAD REPORTS
        # =====================================

        st.subheader("Download Experiment Reports")

        c1, c2 = st.columns(2)

        with c1:

            st.download_button(
                "Download Detailed Results",
                data=scenario_results.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name="scenario_results.csv",
                mime="text/csv",
                key="download_scenario_results"
            )

        with c2:

            st.download_button(
                "Download Average Metrics",
                data=summary.to_csv().encode("utf-8"),
                file_name="scenario_summary.csv",
                mime="text/csv",
                key="download_scenario_summary"
            )

        if st.button(
            "Clear Scenario Results",
            key="clear_scenario_results"
        ):

            st.session_state.scenario_results = None

            st.rerun()
elif page == "Performance Comparison":

    st.header("Baseline vs Intelligent Routing")

    st.info(
        "Both algorithms are evaluated using "
        "the same network and service requirements."
    )

    col1, col2, col3, col4 = st.columns(4)

    flow_gain = (
        intelligent_metrics["flow_success_rate"]
        - baseline_metrics["flow_success_rate"]
    )

    critical_gain = (
        intelligent_metrics["critical_availability"] or 0
    ) - (
        baseline_metrics["critical_availability"] or 0
    )

    bandwidth_gain = (
        intelligent_metrics["allocated_bandwidth"]
        - baseline_metrics["allocated_bandwidth"]
    )

    satisfaction_gain = (
        intelligent_metrics["bandwidth_satisfaction"]
        - baseline_metrics["bandwidth_satisfaction"]
    )

    col1.metric(
        "Flow Success Improvement",
        f"{flow_gain:.2f} pp"
    )

    col2.metric(
        "Critical Availability Gain",
        f"{critical_gain:.2f} pp"
        if intelligent_metrics["critical_availability"]
        is not None else "N/A"
    )

    col3.metric(
        "Additional Bandwidth",
        f"{bandwidth_gain} Mbps"
    )

    col4.metric(
        "Bandwidth Satisfaction Gain",
        f"{satisfaction_gain:.2f} pp"
    )

    st.caption("pp = percentage points")

    st.divider()

    # Side-by-side network graphs
    left, right = st.columns(2)

    with left:

        st.subheader("Baseline Routing")

        st.metric(
            "Flow Success",
            f"{baseline_metrics['flow_success_rate']}%"
        )

        st.plotly_chart(
            draw_network(
                baseline_network, services
            ),
            width="stretch",
            key="baseline_graph"
        )

    with right:

        st.subheader("Intelligent Routing")

        st.metric(
            "Flow Success",
            f"{intelligent_metrics['flow_success_rate']}%"
        )

        st.plotly_chart(
            draw_network(
                intelligent_network, services
            ),
            width="stretch",
            key="intelligent_graph"
        )

    st.divider()

    # Performance comparison table
    st.subheader("Detailed Performance Comparison")

    comparison_df = pd.DataFrame([
        {
            "Metric": key.replace("_", " ").title(),
            "Baseline": baseline_metrics[key],
            "Intelligent": intelligent_metrics[key]
        }
        for key in baseline_metrics
    ])

    st.dataframe(
        comparison_df,
        width="stretch",
        hide_index=True
    )

    # Percentage-based performance chart
    st.subheader("Performance Improvement")

    chart_df = pd.DataFrame([
        {
            "Metric": "Flow Success",
            "Baseline": baseline_metrics[
                "flow_success_rate"
            ],
            "Intelligent": intelligent_metrics[
                "flow_success_rate"
            ]
        },
        {
            "Metric": "Critical Availability",
            "Baseline": baseline_metrics[
                "critical_availability"
            ],
            "Intelligent": intelligent_metrics[
                "critical_availability"
            ]
        },
        {
            "Metric": "Bandwidth Satisfaction",
            "Baseline": baseline_metrics[
                "bandwidth_satisfaction"
            ],
            "Intelligent": intelligent_metrics[
                "bandwidth_satisfaction"
            ]
        }
    ])

    st.bar_chart(
        chart_df,
        x="Metric",
        y=["Baseline", "Intelligent"],
        stack=False,
        y_label="Performance (%)"
    )

    # Service-wise comparison
    st.subheader("Service-wise Routing Comparison")

    baseline_map = {
        r["service"]: r
        for r in baseline_results
    }

    intelligent_map = {
        r["service"]: r
        for r in intelligent_results
    }

    service_comparison = []

    for service in services:

        name = service["name"]

        b = baseline_map[name]
        i = intelligent_map[name]

        service_comparison.append({
            "Service": name,
            "Priority": service["priority"],
            "Requested (Mbps)": service["bandwidth"],
            "Baseline Status": b["status"],
            "Intelligent Status": i["status"],
            "Baseline Allocation": b["allocated_bandwidth"],
            "Intelligent Allocation": i["allocated_bandwidth"],
            "Baseline Latency": b["latency"],
            "Intelligent Latency": i["latency"]
        })

    st.dataframe(
        pd.DataFrame(service_comparison),
        width="stretch",
        hide_index=True
    )

    st.subheader("Bandwidth Allocation Comparison")

    allocation_df = pd.DataFrame([
        {
            "Service": service["name"],
            "Baseline": baseline_map[
                service["name"]
            ]["allocated_bandwidth"],
            "Intelligent": intelligent_map[
                service["name"]
            ]["allocated_bandwidth"]
        }
        for service in services
    ])

    st.bar_chart(
        allocation_df,
        x="Service",
        y=["Baseline", "Intelligent"],
        stack=False,
        y_label="Bandwidth (Mbps)"
    )

    if flow_gain > 0:

        st.success(
            f"Intelligent routing improves flow "
            f"success by {flow_gain:.2f} "
            f"percentage points."
        )

    elif flow_gain == 0:

        st.info(
            "Both algorithms have the same "
            "flow success rate under current conditions."
        )

    else:

        st.warning(
            "Baseline routing has higher connectivity "
            "under the current network conditions."
        )


# ==========================================
# DECISION LOGS
# ==========================================


elif page == "Decision Logs":

    st.header("Explainable Routing Decisions")

    st.info(
        f"Current Algorithm: {algorithm}"
    )

    st.caption(
        "Understand why services are rerouted, "
        "retained, degraded or disconnected."
    )

    # Generate dynamic explanations
    explanations = generate_explanations(
        G,
        services,
        results,
        algorithm
    )

    summary = summarize_decisions(
        explanations
    )

    conditions = get_network_conditions(G)

    # ==========================================
    # DECISION SUMMARY
    # ==========================================

    st.subheader("Routing Decision Summary")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Total Services",
        summary["total_services"]
    )

    c2.metric(
        "Rerouted Services",
        summary["rerouted"]
    )

    c3.metric(
        "Fully Connected",
        summary["connected"]
    )

    c4, c5, c6 = st.columns(3)

    c4.metric(
        "Degraded Services",
        summary["degraded"]
    )

    c5.metric(
        "Disconnected Services",
        summary["disconnected"]
    )

    c6.metric(
        "Critical Services Available",
        summary["critical_available"]
    )

    st.divider()

    # ==========================================
    # NETWORK CONDITIONS
    # ==========================================

    st.subheader("Detected Network Conditions")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Failed Links",
        len(conditions["failed_links"])
    )

    c2.metric(
        "Failed Nodes",
        len(conditions["failed_nodes"])
    )

    c3.metric(
        "Reduced Capacity Links",
        len(conditions["reduced_links"])
    )

    c4.metric(
        "Congested Links",
        len(conditions["congested_links"])
    )

    if not any(conditions.values()):

        st.success(
            "No abnormal network conditions detected."
        )

    else:

        for link in conditions["failed_links"]:

            st.error(
                f"Failed Link: {link}"
            )

        for node in conditions["failed_nodes"]:

            st.error(
                f"Inactive Node: {node}"
            )

        for link in conditions["reduced_links"]:

            st.warning(
                f"Reduced Capacity: {link}"
            )

        for link in conditions["congested_links"]:

            st.warning(
                f"Congestion: {link}"
            )

    # Latest network event
    if st.session_state.failure_history:

        latest = st.session_state.failure_history[-1]

        st.info(
            f"Latest Network Event: "
            f"{latest['Action']} | "
            f"{latest['Target']} | "
            f"{latest['Details']}"
        )

    st.divider()

    # ==========================================
    # DECISION DISTRIBUTION
    # ==========================================

    st.subheader("Routing Decision Distribution")

    explanation_df = pd.DataFrame(
        explanations
    )

    decision_df = (
        explanation_df["Decision"]
        .value_counts()
        .rename_axis("Decision")
        .reset_index(name="Count")
    )

    fig = px.pie(
        decision_df,
        names="Decision",
        values="Count",
        hole=0.45,
        color="Decision",
        color_discrete_map={
            "Rerouted": "#38BDF8",
            "Route Retained": "#22C55E",
            "Connection Lost": "#EF4444",
            "New Connection": "#8B5CF6",
            "Unavailable": "#94A3B8"
        }
    )

    st.plotly_chart(
        fig,
        width="stretch",
        key="decision_distribution"
    )

    st.divider()

    # ==========================================
    # FILTER DECISIONS
    # ==========================================

    st.subheader("Filter Routing Decisions")

    c1, c2, c3 = st.columns(3)

    with c1:

        selected_category = st.selectbox(
            "Service Category",
            [
                "All",
                "Critical",
                "Essential",
                "Normal"
            ],
            key="decision_category"
        )

    with c2:

        selected_status = st.selectbox(
            "Service Status",
            [
                "All",
                "Connected",
                "Degraded",
                "Disconnected"
            ],
            key="decision_status"
        )

    with c3:

        selected_decision = st.selectbox(
            "Routing Decision",
            [
                "All",
                "Rerouted",
                "Route Retained",
                "Connection Lost",
                "New Connection",
                "Unavailable"
            ],
            key="decision_type"
        )

    filtered = explanation_df.copy()

    if selected_category != "All":

        filtered = filtered[
            filtered["Category"]
            == selected_category
        ]

    if selected_status != "All":

        filtered = filtered[
            filtered["Status"]
            == selected_status
        ]

    if selected_decision != "All":

        filtered = filtered[
            filtered["Decision"]
            == selected_decision
        ]

    st.caption(
        f"Showing {len(filtered)} "
        f"of {len(explanation_df)} services."
    )

    # ==========================================
    # DETAILED EXPLANATIONS
    # ==========================================

    st.subheader("Service-wise Routing Explanations")

    if filtered.empty:

        st.warning(
            "No services match the selected filters."
        )

    for _, row in filtered.iterrows():

        if row["Status"] == "Connected":

            symbol = "🟢"

        elif row["Status"] == "Degraded":

            symbol = "🟠"

        else:

            symbol = "🔴"

        with st.expander(
            f"{symbol} {row['Service']} | "
            f"{row['Category']} | "
            f"{row['Decision']}",
            expanded=True
        ):

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Requested Bandwidth",
                f"{row['Requested (Mbps)']} Mbps"
            )

            c2.metric(
                "Allocated Bandwidth",
                f"{row['Allocated (Mbps)']} Mbps"
            )

            c3.metric(
                "Latency",
                f"{row['Latency (ms)']} ms"
                if pd.notna(row["Latency (ms)"])
                else "N/A"
            )

            st.write(
                "**Priority:**",
                row["Priority"]
            )

            st.write(
                "**Processing Order:**",
                row["Processing Order"]
            )

            st.write(
                "**Minimum Bandwidth:**",
                f"{row['Minimum (Mbps)']} Mbps"
            )

            st.write(
                "**Maximum Latency:**",
                f"{row['Maximum Latency (ms)']} ms"
            )

            st.markdown("**Healthy Reference Path**")

            st.code(
                row["Reference Path"],
                language="text"
            )

            st.markdown("**Current Routing Path**")

            st.code(
                row["Current Path"],
                language="text"
            )

            st.write(
                "**Affected Components:**",
                row["Affected Components"]
            )

            satisfaction = (
                row["Bandwidth Satisfaction (%)"]
            )

            st.progress(
                min(
                    1.0,
                    max(0.0, satisfaction / 100)
                )
            )

            st.caption(
                f"Bandwidth Satisfaction: "
                f"{satisfaction:.2f}%"
            )

            st.markdown(
                "**Why was this decision made?**"
            )

            if row["Status"] == "Disconnected":

                st.error(row["Explanation"])

            elif row["Status"] == "Degraded":

                st.warning(row["Explanation"])

            else:

                st.success(row["Explanation"])

    st.caption(
        "Reference routes are calculated using a "
        "healthy network with the current service "
        "requirements. They are not historical "
        "snapshots of previous routing decisions."
    )

    st.divider()

    # ==========================================
    # ROUTING COMPARISON TABLE
    # ==========================================

    st.subheader("Detailed Decision Comparison")

    st.dataframe(
        filtered,
        width="stretch",
        hide_index=True
    )

    # ==========================================
    # ORIGINAL ROUTING LOGS
    # ==========================================

    with st.expander("View Original Routing Logs"):

        for result, log in zip(results, logs):

            if result["status"] == "Disconnected":

                st.error(log)

            elif result["status"] == "Degraded":

                st.warning(log)

            else:

                st.success(log)

    # ==========================================
    # DOWNLOAD REPORTS
    # ==========================================

    st.subheader("Download Decision Reports")

    c1, c2 = st.columns(2)

    with c1:

        st.download_button(
            "Download Complete Decision Report",
            data=explanation_df.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="routing_decision_report.csv",
            mime="text/csv",
            key="download_decision_report"
        )

    with c2:

        st.download_button(
            "Download Filtered Decisions",
            data=filtered.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="filtered_decisions.csv",
            mime="text/csv",
            key="download_filtered_decisions"
        )
# Sidebar footer
st.sidebar.divider()

st.sidebar.caption(
    f"Current Algorithm: {algorithm}"
)

st.sidebar.caption(
    "NetSurvive | Network Intelligence Simulator"
)
