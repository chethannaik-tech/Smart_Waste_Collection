import streamlit as st
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import random

from waste_optimizer import (
    run_optimization,
    WASTE_DEMAND,
    ROADS,
    DEPOT,
    DEFAULT_THRESHOLD,
    get_collection_locations
)


# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Smart Waste Collection Optimizer",
    page_icon="♻️",
    layout="wide"
)


# =====================================================
# SESSION STATE
# =====================================================

defaults = {
    "waste": WASTE_DEMAND.copy(),
    "roads": ROADS.copy(),
    "trucks": 4,
    "optimization_result": None,
    "waste_revision": 0,
    "threshold": DEFAULT_THRESHOLD
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def invalidate_results():
    st.session_state.optimization_result = None


def total_waste():
    return sum(
        float(value)
        for value in st.session_state.waste.values()
    )


def selected_locations():
    return get_collection_locations(
        st.session_state.waste,
        st.session_state.threshold
    )


def remove_location(location):

    st.session_state.waste.pop(location, None)

    st.session_state.roads = [
        road for road in st.session_state.roads
        if location not in road[:2]
    ]

    invalidate_results()


# =====================================================
# PROFESSIONAL GREEN CSS
# =====================================================

st.markdown("""
<style>

.stApp {
    background-color: #f4f8f5 !important;
    color: #1e293b !important;
}

.main .block-container {
    max-width: 1500px;
    padding: 1rem 2rem 2rem 2rem;
}

h1, h2, h3, h4 {
    color: #14532d !important;
}

p, li, label {
    color: #334155 !important;
}

section[data-testid="stSidebar"] {
    background-color: #103b2e !important;
}

section[data-testid="stSidebar"] * {
    color: #ffffff !important;
}

section[data-testid="stSidebar"] [data-testid="stMetric"] {
    background-color: #1b5943 !important;
    border: 1px solid #32775b;
    border-radius: 12px;
    padding: 16px;
}

section[data-testid="stSidebar"] [data-testid="stMetricValue"] {
    color: #ffffff !important;
}

section[data-testid="stSidebar"] [data-testid="stMetricLabel"] {
    color: #d1fae5 !important;
}

[data-testid="stMetric"] {
    background-color: #ffffff !important;
    border: 1px solid #d5e5da;
    border-radius: 12px;
    padding: 16px;
}

[data-testid="stMetricValue"] {
    color: #15803d !important;
}

[data-testid="stMetricLabel"] {
    color: #475569 !important;
}

.stTextInput input,
.stNumberInput input {
    background-color: #ffffff !important;
    color: #1e293b !important;
    border: 1px solid #94a3b8 !important;
}

div[data-baseweb="select"] > div {
    background-color: #ffffff !important;
    border: 1px solid #94a3b8 !important;
}

div[data-baseweb="select"] * {
    color: #1e293b !important;
}

.stButton button,
.stDownloadButton button,
.stFormSubmitButton button {
    background-color: #15803d !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
}

.stButton button *,
.stDownloadButton button *,
.stFormSubmitButton button * {
    color: #ffffff !important;
}

.stButton button:hover,
.stDownloadButton button:hover {
    background-color: #166534 !important;
}

div[data-testid="stAlert"] {
    background-color: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 10px !important;
}

.dashboard-header {
    background: linear-gradient(
        120deg,
        #103b2e,
        #16a34a
    );
    padding: 24px 30px;
    border-radius: 16px;
    margin-bottom: 25px;
}

.dashboard-header h1 {
    color: #ffffff !important;
    margin: 0 !important;
    font-size: 32px !important;
}

.stProgress > div > div > div {
    background-color: #16a34a !important;
}

[data-testid="stExpander"] {
    background-color: #ffffff !important;
    border: 1px solid #d5e5da !important;
    border-radius: 12px !important;
}

hr {
    border-color: #cbd5e1 !important;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# HEADER
# =====================================================

st.markdown("""
<div class="dashboard-header">
    <h1>♻️ Smart Waste Collection Optimizer</h1>
</div>
""", unsafe_allow_html=True)

st.caption(
    "Intelligent waste monitoring and shortest-route planning"
)


# =====================================================
# SIDEBAR
# =====================================================

st.sidebar.title("⚙️ Control Panel")

st.sidebar.subheader("🚛 Truck Management")

st.sidebar.metric(
    "Available Trucks",
    st.session_state.trucks
)

left, right = st.sidebar.columns(2)

with left:
    if st.button(
        "➕ Add",
        key="add_truck",
        use_container_width=True
    ):
        st.session_state.trucks += 1
        invalidate_results()
        st.rerun()

with right:
    if st.button(
        "➖ Remove",
        key="remove_truck",
        use_container_width=True,
        disabled=st.session_state.trucks <= 1
    ):
        st.session_state.trucks -= 1
        invalidate_results()
        st.rerun()

st.sidebar.markdown("---")

st.sidebar.subheader("Collection Settings")

new_threshold = st.sidebar.slider(
    "Collection Threshold (%)",
    min_value=10,
    max_value=100,
    value=int(st.session_state.threshold),
    step=5
)

if new_threshold != st.session_state.threshold:
    st.session_state.threshold = new_threshold
    invalidate_results()

st.sidebar.metric(
    "Total Bin Fill Levels",
    f"{total_waste():.0f}%"
)

st.sidebar.metric(
    "Collection Locations",
    len(st.session_state.waste)
)

st.sidebar.metric(
    "Bins Ready for Collection",
    len(selected_locations())
)

st.sidebar.markdown("---")

st.sidebar.caption(
    "Only bins meeting the selected threshold "
    "are assigned for collection."
)


# =====================================================
# OVERVIEW
# =====================================================

st.subheader("📊 Waste Collection Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Bin Fill Levels",
    f"{total_waste():.0f}%"
)

c2.metric(
    "Collection Places",
    len(st.session_state.waste)
)

c3.metric(
    "Ready for Collection",
    len(selected_locations())
)

c4.metric(
    "Available Trucks",
    st.session_state.trucks
)


# =====================================================
# WASTE MANAGEMENT
# =====================================================

st.markdown("---")
st.subheader("♻️ Waste Bin Management")

st.caption(
    "Update the waste fill percentage of each collection bin."
)

revision = st.session_state.waste_revision

with st.form(f"waste_edit_form_{revision}"):

    edited_waste = {}

    for location, demand in st.session_state.waste.items():

        edited_waste[location] = st.number_input(
            f"Location {location} - Fill Level (%)",
            min_value=0,
            max_value=100,
            value=int(demand),
            step=5,
            key=f"waste_edit_{revision}_{location}"
        )

    save_waste = st.form_submit_button(
        "💾 Save Waste Changes",
        use_container_width=True
    )

if save_waste:

    st.session_state.waste = edited_waste

    st.session_state.waste_revision += 1

    invalidate_results()

    st.success("Waste levels updated successfully.")

    st.rerun()


# =====================================================
# SENSOR SIMULATION
# =====================================================

st.markdown("---")
st.subheader("📡 Smart Sensor Simulation")

st.write(
    "Simulate sensor readings to update the waste fill "
    "percentage of collection bins."
)

if st.button(
    "📡 Simulate Sensor Readings",
    use_container_width=True
):

    for location in st.session_state.waste:

        change = random.randint(-10, 15)

        current = st.session_state.waste[location]

        st.session_state.waste[location] = max(
            0,
            min(100, current + change)
        )

    st.session_state.waste_revision += 1

    invalidate_results()

    st.success("Sensor readings updated successfully.")

    st.rerun()


# =====================================================
# ADD COLLECTION PLACE
# =====================================================

st.markdown("---")
st.subheader("📍 Collection Place Management")

with st.form("add_place_form"):

    place_name = st.text_input(
        "New Collection Place Name",
        placeholder="Example: F"
    ).strip().upper()

    place_waste = st.number_input(
        "Initial Waste Fill Level (%)",
        min_value=0,
        max_value=100,
        value=20,
        step=5
    )

    add_place = st.form_submit_button(
        "➕ Add Collection Place",
        use_container_width=True
    )

if add_place:

    if not place_name:
        st.error("Please enter a location name.")

    elif place_name == DEPOT:
        st.error("This name is reserved for the depot.")

    elif place_name in st.session_state.waste:
        st.error("This location already exists.")

    else:

        st.session_state.waste[place_name] = int(
            place_waste
        )

        st.session_state.waste_revision += 1

        invalidate_results()

        st.success(
            f"Location {place_name} added successfully."
        )

        st.info(
            "Connect this location to the road network "
            "using Road Network Management."
        )

        st.rerun()


# =====================================================
# REMOVE COLLECTION PLACE
# =====================================================

if st.session_state.waste:

    remove_choice = st.selectbox(
        "Select Collection Place to Remove",
        list(st.session_state.waste.keys()),
        key="remove_place_choice"
    )

    if st.button(
        "🗑️ Remove Selected Place",
        use_container_width=True
    ):

        remove_location(remove_choice)

        st.session_state.waste_revision += 1

        st.success(
            f"Location {remove_choice} removed."
        )

        st.rerun()


# =====================================================
# CURRENT COLLECTION POINTS
# =====================================================

st.markdown("---")
st.subheader("📋 Current Collection Points")

waste_df = pd.DataFrame([
    {
        "Location": location,
        "Waste Fill Level (%)": demand,
        "Collection Status": (
            "Ready"
            if demand >= st.session_state.threshold
            else "Not Ready"
        )
    }
    for location, demand in st.session_state.waste.items()
])

st.dataframe(
    waste_df,
    use_container_width=True,
    hide_index=True
)


# =====================================================
# ROAD NETWORK MANAGEMENT
# =====================================================

st.markdown("---")
st.subheader("🛣️ Road Network Management")

st.caption(
    "Add roads connecting the depot and collection locations. "
    "Road distances are measured in KM."
)

road_nodes = [
    DEPOT
] + list(st.session_state.waste.keys())

with st.form("add_road_form"):

    road_col1, road_col2, road_col3 = st.columns(3)

    with road_col1:
        road_start = st.selectbox(
            "Starting Point",
            road_nodes
        )

    with road_col2:
        road_end = st.selectbox(
            "Ending Point",
            road_nodes,
            index=min(1, len(road_nodes) - 1)
        )

    with road_col3:
        road_distance = st.number_input(
            "Distance (KM)",
            min_value=1,
            max_value=500,
            value=3
        )

    add_road = st.form_submit_button(
        "➕ Add / Update Road Connection",
        use_container_width=True
    )

if add_road:

    if road_start == road_end:

        st.error("Select two different locations.")

    else:

        updated_roads = [
            road for road in st.session_state.roads
            if set(road[:2]) != {road_start, road_end}
        ]

        updated_roads.append((
            road_start,
            road_end,
            int(road_distance)
        ))

        st.session_state.roads = updated_roads

        invalidate_results()

        st.success("Road connection updated.")

        st.rerun()


# =====================================================
# REMOVE ROAD
# =====================================================

if st.session_state.roads:

    road_options = [
        f"{a} ↔ {b} ({distance} KM)"
        for a, b, distance in st.session_state.roads
    ]

    selected_road = st.selectbox(
        "Select Road to Remove",
        range(len(road_options)),
        format_func=lambda index: road_options[index],
        key="remove_road_choice"
    )

    if st.button(
        "➖ Remove Road Connection",
        use_container_width=True
    ):

        st.session_state.roads.pop(selected_road)

        invalidate_results()

        st.success("Road connection removed.")

        st.rerun()


road_df = pd.DataFrame(
    st.session_state.roads,
    columns=[
        "Starting Point",
        "Ending Point",
        "Distance (KM)"
    ]
)

st.dataframe(
    road_df,
    use_container_width=True,
    hide_index=True
)


# =====================================================
# ROUTE OPTIMIZATION
# =====================================================

st.markdown("---")
st.subheader("🚀 Smart Route Optimization")

st.write(
    "Dijkstra calculates shortest road paths. "
    "Greedy creates an initial route, while Ant Colony "
    "Optimization searches for a shorter visiting order."
)

st.info(
    f"Current collection threshold: "
    f"{st.session_state.threshold}%"
)

ready_bins = selected_locations()

st.write(
    "**Bins selected for collection:**",
    ", ".join(ready_bins) if ready_bins else "No bins ready"
)

if st.button(
    "🚀 Optimize Collection Routes",
    type="primary",
    use_container_width=True
):

    if not ready_bins:

        st.warning(
            "No bins meet the collection threshold. "
            "Increase waste levels or lower the threshold."
        )

        st.session_state.optimization_result = None

    else:

        try:

            with st.spinner(
                "Calculating Dijkstra, Greedy and ACO routes..."
            ):

                result = run_optimization(
                    waste_demand=st.session_state.waste.copy(),
                    number_of_trucks=st.session_state.trucks,
                    roads=st.session_state.roads.copy(),
                    seed=42,
                    threshold=st.session_state.threshold
                )

            st.session_state.optimization_result = result

            st.success(
                "Route optimization completed successfully."
            )

        except Exception as error:

            st.session_state.optimization_result = None

            st.error(
                f"Optimization Error: {error}"
            )


# =====================================================
# OPTIMIZATION RESULTS
# =====================================================

result = st.session_state.optimization_result

if result is not None:

    st.markdown("---")
    st.subheader("📈 Greedy vs ACO Performance")

    r1, r2, r3, r4 = st.columns(4)

    r1.metric(
        "Trucks Used",
        result["trucks_used"]
    )

    r2.metric(
        "Bins Selected",
        len(result["selected_locations"])
    )

    r3.metric(
        "Greedy Distance",
        f'{result["initial_total_distance"]} KM'
    )

    r4.metric(
        "ACO Distance",
        f'{result["improved_total_distance"]} KM'
    )

    a, b = st.columns(2)

    a.metric(
        "Distance Saved",
        f'{result["distance_saved"]} KM'
    )

    b.metric(
        "Improvement",
        f'{result["improvement_percentage"]:.2f}%'
    )

    st.caption(
        "Comparison of the total route distances calculated "
        "by Greedy and Ant Colony Optimization."
    )

    # -------------------------------------------------
    # DISTANCE COMPARISON CHART
    # -------------------------------------------------

    chart_df = pd.DataFrame({
        "Distance (KM)": [
            result["initial_total_distance"],
            result["improved_total_distance"]
        ]
    }, index=[
        "Greedy Algorithm",
        "ACO Algorithm"
    ])

    st.bar_chart(chart_df)

    # -------------------------------------------------
    # SELECTED LOCATIONS
    # -------------------------------------------------

    st.markdown("---")
    st.subheader("📍 Selected Collection Locations")

    st.write(
        ", ".join(result["selected_locations"])
    )

    # -------------------------------------------------
    # INDIVIDUAL TRUCK DETAILS
    # -------------------------------------------------

    st.markdown("---")
    st.subheader("🚚 Individual Truck Routes")

    for truck in result["results"]:

        with st.expander(
            f'Truck {truck["truck"]} — '
            f'{len(truck["locations"])} collection location(s)'
        ):

            st.write(
                "**Assigned Locations:**",
                ", ".join(truck["locations"])
            )

            x1, x2, x3 = st.columns(3)

            x1.metric(
                "Bin Fill Level Sum",
                f'{truck["waste"]:.0f}%'
            )

            x2.metric(
                "Greedy Distance",
                f'{truck["initial_distance"]} KM'
            )

            x3.metric(
                "ACO Distance",
                f'{truck["distance"]} KM'
            )

            st.write("**Greedy Visit Order:**")

            st.code(
                " → ".join(truck["initial_order"])
            )

            st.write("**ACO Visit Order:**")

            st.code(
                " → ".join(truck["optimized_order"])
            )

            st.write("**Greedy Road-by-Road Route:**")

            st.code(
                " → ".join(truck["initial_route"])
            )

            st.write("**ACO Road-by-Road Route:**")

            st.code(
                " → ".join(truck["route"])
            )

            st.metric(
                "Distance Saved",
                f'{truck["distance_saved"]} KM'
            )

    # -------------------------------------------------
    # ROAD NETWORK VISUALIZATION
    # -------------------------------------------------

    st.markdown("---")
    st.subheader("🗺️ Road Network Visualization")

    graph = result["graph"]

    positions = nx.spring_layout(
        graph,
        seed=42,
        weight="weight"
    )

    fig, ax = plt.subplots(figsize=(12, 7))

    # All road connections
    nx.draw_networkx_edges(
        graph,
        positions,
        ax=ax,
        edge_color="#94a3b8",
        width=2
    )

    # Depot
    nx.draw_networkx_nodes(
        graph,
        positions,
        nodelist=[DEPOT],
        node_color="#dc2626",
        node_size=1500,
        ax=ax
    )

    # Collection points
    collection_nodes = [
        node for node in st.session_state.waste
        if node in graph.nodes
    ]

    nx.draw_networkx_nodes(
        graph,
        positions,
        nodelist=collection_nodes,
        node_color="#16a34a",
        node_size=1100,
        ax=ax
    )

    # Highlight ACO truck routes
    route_colors = [
        "#2563eb",
        "#9333ea",
        "#ea580c",
        "#0891b2",
        "#be123c",
        "#4d7c0f"
    ]

    for index, truck in enumerate(result["results"]):

        route = truck["route"]

        route_edges = [
            (route[i], route[i + 1])
            for i in range(len(route) - 1)
        ]

        nx.draw_networkx_edges(
            graph,
            positions,
            edgelist=route_edges,
            edge_color=route_colors[index % len(route_colors)],
            width=3,
            ax=ax
        )

    nx.draw_networkx_labels(
        graph,
        positions,
        ax=ax,
        font_color="white",
        font_weight="bold"
    )

    nx.draw_networkx_edge_labels(
        graph,
        positions,
        edge_labels=nx.get_edge_attributes(
            graph,
            "weight"
        ),
        ax=ax,
        font_color="#1e293b"
    )

    ax.set_title(
        "Waste Collection Road Network",
        color="#123d2d",
        fontsize=15
    )

    ax.axis("off")

    st.pyplot(
        fig,
        use_container_width=True
    )

    plt.close(fig)

    # -------------------------------------------------
    # FINAL TRUCK SUMMARY
    # -------------------------------------------------

    st.markdown("---")
    st.subheader("📋 Final Truck Summary")

    summary = pd.DataFrame([
        {
            "Truck": f'Truck {truck["truck"]}',
            "Locations": ", ".join(truck["locations"]),
            "Greedy Distance (KM)": truck["initial_distance"],
            "ACO Distance (KM)": truck["distance"],
            "Distance Saved (KM)": truck["distance_saved"]
        }
        for truck in result["results"]
    ])

    st.dataframe(
        summary,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "📥 Download CSV Report",
        data=summary.to_csv(
            index=False
        ).encode("utf-8"),
        file_name="waste_collection_report.csv",
        mime="text/csv",
        use_container_width=True
    )

    # -------------------------------------------------
    # COMPLETE COLLECTION
    # -------------------------------------------------

    st.markdown("---")
    st.subheader("✅ Complete Waste Collection")

    st.write(
        "After collection, the selected bins will be reset to 0%."
    )

    if st.button(
        "✅ Complete Collection",
        use_container_width=True
    ):

        for location in result["selected_locations"]:

            if location in st.session_state.waste:
                st.session_state.waste[location] = 0

        st.session_state.waste_revision += 1

        invalidate_results()

        st.success(
            "Collection completed. Selected bins reset to 0%."
        )

        st.rerun()