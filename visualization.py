
import plotly.graph_objects as go


def draw_network(G, services=None):

    fig = go.Figure()

    # Get current service priorities
    priority_map = {
        s["name"]: s["priority"]
        for s in (services or [])
    }

    # Draw network links
    for source, target, data in G.edges(data=True):

        x0, y0 = G.nodes[source]["pos"]
        x1, y1 = G.nodes[target]["pos"]

        capacity = data["capacity"]
        latency = data["latency"]
        load = data.get("load", 0)

        active = (
            data.get("active", True)
            and capacity > 0
            and G.nodes[source].get("active", True)
            and G.nodes[target].get("active", True)
        )

        utilization = (
            load / capacity * 100
            if capacity > 0 else 0
        )

        # Determine link color
        if not active:

            color = "#ef4444"
            dash = "dash"
            width = 3
            status = "Failed"

        elif utilization > 100:

            color = "#ef4444"
            dash = "solid"
            width = 5
            status = "Overloaded"

        elif utilization >= 80:

            color = "#f59e0b"
            dash = "solid"
            width = 4
            status = "High Utilization"

        elif load > 0:

            color = "#22c55e"
            dash = "solid"
            width = 3
            status = "Traffic Active"

        else:

            color = "#64748b"
            dash = "solid"
            width = 1.5
            status = "Unused"

        # Information displayed on hover
        hover_text = (
            f"Link: {source} - {target}<br>"
            f"Capacity: {capacity} Mbps<br>"
            f"Current Load: {load} Mbps<br>"
            f"Latency: {latency} ms<br>"
            f"Utilization: {utilization:.2f}%<br>"
            f"Status: {status}"
        )

        # Add network link
        fig.add_trace(
            go.Scatter(
                x=[x0, x1],
                y=[y0, y1],
                mode="lines",
                line=dict(
                    width=width,
                    color=color,
                    dash=dash
                ),
                text=hover_text,
                hoverinfo="text",
                showlegend=False
            )
        )

        # Display bandwidth label
        fig.add_annotation(
            x=(x0 + x1) / 2,
            y=(y0 + y1) / 2,
            text=f"{load}/{capacity} Mbps",
            showarrow=False,
            font=dict(
                size=10,
                color="#cbd5e1"
            ),
            bgcolor="rgba(15,23,42,0.85)"
        )

    # Prepare network nodes
    node_x = []
    node_y = []
    node_labels = []
    node_colors = []
    node_symbols = []
    node_hover = []

    for node, data in G.nodes(data=True):

        x, y = data["pos"]

        node_x.append(x)
        node_y.append(y)
        node_labels.append(node)

        node_type = data["type"]

        # Failed node
        if not data.get("active", True):

            color = "#475569"
            symbol = "x"

        # Internet source
        elif node_type == "source":

            color = "#8b5cf6"
            symbol = "diamond"

        # Router
        elif node_type == "router":

            color = "#38bdf8"
            symbol = "square"

        # Service endpoint
        else:

            default_priority = (
                1 if node in ["Hospital", "Emergency"]
                else 2 if node in ["Banking", "Government"]
                else 3
            )

            priority = priority_map.get(
                node, default_priority
            )

            color = {
                1: "#ef4444",
                2: "#f59e0b",
                3: "#22c55e"
            }[priority]

            symbol = "circle"

        node_colors.append(color)
        node_symbols.append(symbol)

        node_hover.append(
            f"Node: {node}<br>"
            f"Type: {node_type}<br>"
            f"Active: {data.get('active', True)}"
        )

    # Add network nodes
    fig.add_trace(
        go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            text=node_labels,
            textposition="bottom center",
            textfont=dict(
                size=13,
                color="white"
            ),
            hovertext=node_hover,
            hoverinfo="text",
            marker=dict(
                size=24,
                color=node_colors,
                symbol=node_symbols,
                line=dict(
                    width=2,
                    color="white"
                )
            ),
            showlegend=False
        )
    )

    # Configure graph appearance
    fig.update_layout(
        title="Live Network Traffic",
        template="plotly_dark",
        height=600,
        paper_bgcolor="#0e1117",
        plot_bgcolor="#0e1117",
        margin=dict(
            l=40,
            r=60,
            t=60,
            b=40
        ),
        xaxis=dict(
            visible=False,
            range=[-0.5, 5.2]
        ),
        yaxis=dict(
            visible=False,
            range=[-0.5, 5.5]
        ),
        hovermode="closest"
    )

    return fig


# Standalone visualization testing
if __name__ == "__main__":

    from topology import create_network
    from services import get_services
    from baseline_routing import baseline_routing

    G = create_network()
    services = get_services()

    network, results, logs = baseline_routing(
        G, services
    )

    fig = draw_network(network, services)

    fig.show()

