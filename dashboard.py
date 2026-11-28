
import streamlit as st
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt

from waste_optimizer import (
    run_optimization,
    WASTE_DEMAND,
    ROADS,
    TRUCK_CAPACITY,
    DEPOT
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

if "waste" not in st.session_state:
    st.session_state.waste = WASTE_DEMAND.copy()

if "roads" not in st.session_state:
    st.session_state.roads = ROADS.copy()

if "trucks" not in st.session_state:
    st.session_state.trucks = 4

if "optimization_result" not in st.session_state:
    st.session_state.optimization_result = None


def total_waste():
    return sum(st.session_state.waste.values())


def minimum_trucks():
    if total_waste() == 0:
        return 0

    return (
        total_waste() + TRUCK_CAPACITY - 1
    ) // TRUCK_CAPACITY


def invalidate_results():
    st.session_state.optimization_result = None


def remove_location(location):
    st.session_state.waste.pop(location, None)

    st.session_state.roads = [
        road for road in st.session_state.roads
        if location not in road[:2]
    ]

    invalidate_results()


# =====================================================
# PROFESSIONAL CSS THEME
# =====================================================

st.markdown("""
<style>

/* MAIN BACKGROUND */

.stApp {
    background-color: #f4f8f5 !important;
    color: #1e293b !important;
}

.main .block-container {
    max-width: 1500px;
    padding: 2rem;
}

/* HEADINGS */

h1, h2, h3, h4 {
    color: #14532d !important;
}

/* NORMAL TEXT */

p, li, label {
    color: #334155 !important;
}

/* SIDEBAR */

section[data-testid="stSidebar"] {
    background-color: #103b2e !important;
}

section[data-testid="stSidebar"] * {
    color: #ffffff !important;
}

/* SIDEBAR METRICS */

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

/* MAIN METRICS */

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

/* TEXT INPUT */

.stTextInput input,
.stNumberInput input {
    background-color: #ffffff !important;
    color: #1e293b !important;
    border: 1px solid #94a3b8 !important;
}

/* SELECT BOX */

div[data-baseweb="select"] > div {
    background-color: #ffffff !important;
    border: 1px solid #94a3b8 !important;
}

div[data-baseweb="select"] * {
    color: #1e293b !important;
}

/* SELECT MENU */

div[role="listbox"] {
    background-color: #ffffff !important;
}

div[role="option"] {
    color: #1e293b !important;
}

/* ALL BUTTONS */

.stButton button,
.stDownloadButton button,
.stFormSubmitButton button {
    background-color: #15803d !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
    opacity: 1 !important;
}

/* BUTTON CHILD TEXT */

.stButton button *,
.stDownloadButton button *,
.stFormSubmitButton button * {
    color: #ffffff !important;
}

/* BUTTON HOVER */

.stButton button:hover,
.stDownloadButton button:hover,
.stFormSubmitButton button:hover {
    background-color: #166534 !important;
}

/* DISABLED BUTTON */

.stButton button:disabled {
    background-color: #94a3b8 !important;
    color: #ffffff !important;
    opacity: 0.7 !important;
}

/* ALERT BOXES - READABILITY FIX */

div[data-testid="stAlert"] {
    background-color: #ffffff !important;
    border: 1px solid #cbd5e1 !important;
    border-radius: 10px !important;
    padding: 14px !important;
    opacity: 1 !important;
}

/* ALERT TEXT */

div[data-testid="stAlert"] p,
div[data-testid="stAlert"] span,
div[data-testid="stAlert"] li {
    color: #1e293b !important;
    font-weight: 600 !important;
}

/* ERROR ALERT */

div[data-testid="stAlert"]:has(
    [data-testid="stIconError"]
) {
    background-color: #fee2e2 !important;
    border: 1px solid #fca5a5 !important;
}

div[data-testid="stAlert"]:has(
    [data-testid="stIconError"]
) p,
div[data-testid="stAlert"]:has(
    [data-testid="stIconError"]
) span {
    color: #991b1b !important;
}

/* SUCCESS ALERT */

div[data-testid="stAlert"]:has(
    [data-testid="stIconSuccess"]
) {
    background-color: #dcfce7 !important;
    border: 1px solid #86efac !important;
}

div[data-testid="stAlert"]:has(
    [data-testid="stIconSuccess"]
) p,
div[data-testid="stAlert"]:has(
    [data-testid="stIconSuccess"]
) span {
    color: #166534 !important;
}

/* INFO ALERT */

div[data-testid="stAlert"]:has(
    [data-testid="stIconInfo"]
) {
    background-color: #dbeafe !important;
    border: 1px solid #93c5fd !important;
}

div[data-testid="stAlert"]:has(
    [data-testid="stIconInfo"]
) p,
div[data-testid="stAlert"]:has(
    [data-testid="stIconInfo"]
) span {
    color: #1e40af !important;
}

/* DATAFRAME */

[data-testid="stDataFrame"] {
    background-color: #ffffff !important;
    border-radius: 10px;
}

/* EXPANDER */

[data-testid="stExpander"] {
    background-color: #ffffff !important;
    border: 1px solid #d5e5da !important;
    border-radius: 12px !important;
}

/* HEADER */

.dashboard-header {
    background: linear-gradient(
        120deg,
        #103b2e,
        #16a34a
    );
    padding: 30px;
    border-radius: 16px;
    margin-bottom: 25px;
}

.dashboard-header h1 {
    color: #ffffff !important;
}

.dashboard-header p {
    color: #dcfce7 !important;
}

/* FOOTER */

.footer-box {
    background: #103b2e;
    padding: 25px;
    border-radius: 14px;
    text-align: center;
}

.footer-box h3 {
    color: #ffffff !important;
    margin: 0 !important;
}

/* PROGRESS BAR */

.stProgress > div > div > div {
    background-color: #16a34a !important;
}

/* CAPTION */

.stCaption,
[data-testid="stCaptionContainer"] {
    color: #475569 !important;
}

/* DIVIDER */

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
    <p>Intelligent Truck Allocation and Route Optimization System</p>
</div>
""", unsafe_allow_html=True)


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

st.sidebar.markdown("""
<div style="
    background:#1b5943;
    padding:20px;
    border-radius:12px;
    border:1px solid #32775b;
">
    <p style="color:#d1fae5 !important;">
        MAXIMUM CAPACITY PER TRUCK
    </p>
    <h1 style="color:white !important;">100 KG</h1>
</div>
""", unsafe_allow_html=True)

st.sidebar.metric(
    "Total Waste",
    f"{total_waste()} KG"
)

st.sidebar.metric(
    "Collection Places",
    len(st.session_state.waste)
)

st.sidebar.metric(
    "Minimum Trucks Required",
    minimum_trucks()
)


# =====================================================
# OVERVIEW
# =====================================================

st.subheader("📊 Waste Collection Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Waste",
    f"{total_waste()} KG"
)

c2.metric(
    "Collection Places",
    len(st.session_state.waste)
)

c3.metric(
    "Minimum Trucks",
    minimum_trucks()
)

c4.metric(
    "Selected Trucks",
    st.session_state.trucks
)


# =====================================================
# WASTE MANAGEMENT
# =====================================================

st.markdown("---")
st.subheader("♻️ Waste Management")

st.caption(
    "Edit waste quantity for each collection location."
)

with st.form("waste_edit_form"):

    edited_waste = {}

    for location, demand in list(
        st.session_state.waste.items()
    ):

        edited_waste[location] = st.number_input(
            f"Location {location} - Waste (KG)",
            min_value=1,
            max_value=100,
            value=int(demand),
            step=5,
            key=f"waste_edit_{location}"
        )

    save_waste = st.form_submit_button(
        "💾 Save Waste Changes",
        use_container_width=True
    )

if save_waste:

    st.session_state.waste = edited_waste

    invalidate_results()

    st.success("Waste details updated successfully.")

    st.rerun()

st.metric(
    "Updated Total Waste",
    f"{total_waste()} KG"
)


# =====================================================
# COLLECTION PLACE MANAGEMENT
# =====================================================

st.markdown("---")
st.subheader("📍 Collection Place Management")

with st.form("add_place_form"):

    place_name = st.text_input(
        "New Collection Place Name",
        placeholder="Example: K"
    ).strip().upper()

    place_waste = st.number_input(
        "Waste Demand (KG)",
        min_value=1,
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

        st.error("Enter a location name.")

    elif place_name == DEPOT:

        st.error("D is reserved for the depot.")

    elif place_name in st.session_state.waste:

        st.error("This location already exists.")

    else:

        st.session_state.waste[place_name] = int(
            place_waste
        )

        invalidate_results()

        st.success(
            f"Location {place_name} added. "
            "Connect it to the road network."
        )

        st.rerun()


# REMOVE COLLECTION PLACE

if st.session_state.waste:

    remove_choice = st.selectbox(
        "Select Place to Remove",
        list(st.session_state.waste.keys())
    )

    if st.button(
        "🗑️ Remove Selected Place",
        use_container_width=True
    ):

        remove_location(remove_choice)

        st.success(
            f"Location {remove_choice} removed."
        )

        st.rerun()


# CURRENT COLLECTION POINTS

st.markdown("---")
st.subheader("📋 Current Collection Points")

waste_df = pd.DataFrame([
    {
        "Location": location,
        "Waste Demand (KG)": demand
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
    "Distance is in KM."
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

        st.success("Road connection added or updated.")

        st.rerun()


# REMOVE ROAD

if st.session_state.roads:

    road_options = [
        f"{a} ↔ {b} ({distance} KM)"
        for a, b, distance in st.session_state.roads
    ]

    selected_road = st.selectbox(
        "Select Road to Remove",
        range(len(road_options)),
        format_func=lambda index: road_options[index]
    )

    if st.button(
        "➖ Remove Road Connection",
        use_container_width=True
    ):

        st.session_state.roads.pop(selected_road)

        invalidate_results()

        st.success("Road removed.")

        st.rerun()


# CURRENT ROAD TABLE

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
    "Dijkstra calculates shortest paths between locations. "
    "Genetic Algorithm searches for a better visiting order "
    "for each truck."
)

ga_col1, ga_col2, ga_col3 = st.columns(3)

with ga_col1:

    population_size = st.number_input(
        "GA Population Size",
        min_value=10,
        max_value=300,
        value=60,
        step=10
    )

with ga_col2:

    generations = st.number_input(
        "GA Generations",
        min_value=10,
        max_value=1000,
        value=180,
        step=10
    )

with ga_col3:

    mutation_rate = st.slider(
        "Mutation Rate",
        min_value=0.01,
        max_value=0.80,
        value=0.15,
        step=0.01
    )


if st.button(
    "🚀 Optimize Collection Routes",
    type="primary",
    use_container_width=True
):

    try:

        with st.spinner(
            "Running Dijkstra and Genetic Algorithm..."
        ):

            result = run_optimization(
                number_of_trucks=st.session_state.trucks,
                waste_demand=st.session_state.waste.copy(),
                roads=st.session_state.roads.copy(),
                ga_population=int(population_size),
                ga_generations=int(generations),
                mutation_rate=float(mutation_rate)
            )

        st.session_state.optimization_result = result

        st.success("Optimization completed successfully.")

    except Exception as error:

        st.session_state.optimization_result = None

        st.error(f"Optimization Error: {error}")


# =====================================================
# OPTIMIZATION RESULTS
# =====================================================

result = st.session_state.get(
    "optimization_result"
)

if result is not None:

    st.markdown("---")

    st.subheader(
        "📈 Initial vs Genetic Algorithm Results"
    )

    r1, r2, r3, r4 = st.columns(4)

    r1.metric(
        "Trucks Used",
        result["trucks_used"]
    )

    r2.metric(
        "Total Waste",
        f'{result["total_waste"]} KG'
    )

    r3.metric(
        "Initial Distance",
        f'{result["initial_total_distance"]} KM'
    )

    r4.metric(
        "Optimized Distance",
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

    # DISTANCE CHART

    chart_df = pd.DataFrame(
        {
            "Distance (KM)": [
                result["initial_total_distance"],
                result["improved_total_distance"]
            ]
        },
        index=[
            "Initial Route",
            "Genetic Algorithm"
        ]
    )

    st.bar_chart(chart_df)

    st.caption(
        "The percentage compares the initial feasible route "
        "order with the best route order found by the Genetic "
        "Algorithm. It is not a proof of a global optimum."
    )

    # =================================================
    # INDIVIDUAL TRUCK DETAILS
    # =================================================

    st.markdown("---")
    st.subheader("🚚 Individual Truck Details")

    for truck in result["results"]:

        with st.expander(
            f'Truck {truck["truck"]} — {truck["waste"]} KG'
        ):

            x1, x2, x3 = st.columns(3)

            x1.metric(
                "Collected Waste",
                f'{truck["waste"]} KG'
            )

            x2.metric(
                "Remaining Capacity",
                f'{truck["capacity"] - truck["waste"]} KG'
            )

            x3.metric(
                "Optimized Distance",
                f'{truck["distance"]} KM'
            )

            st.write(
                "**Assigned Collection Locations:**",
                ", ".join(truck["locations"])
            )

            st.write("**Initial Visit Order:**")

            st.code(
                " → ".join(truck["initial_order"])
            )

            st.write("**Genetic Algorithm Visit Order:**")

            st.code(
                " → ".join(truck["optimized_order"])
            )

            st.write("**Initial Expanded Road Route:**")

            st.code(
                " → ".join(truck["initial_route"])
            )

            st.write("**Optimized Expanded Road Route:**")

            st.code(
                " → ".join(truck["route"])
            )

            st.metric(
                "Truck Distance Saved",
                f'{truck["distance_saved"]} KM'
            )

            st.progress(
                truck["waste"] / truck["capacity"],
                text=(
                    f'Capacity Used: '
                    f'{truck["waste"] / truck["capacity"] * 100:.1f}%'
                )
            )


    # =================================================
    # GRAPH VISUALIZATION
    # =================================================

    st.markdown("---")
    st.subheader("🗺️ Updated Road Network")

    graph = result["graph"]

    positions = nx.spring_layout(
        graph,
        seed=42,
        weight="weight"
    )

    fig, ax = plt.subplots(figsize=(12, 7))

    nx.draw_networkx_edges(
        graph,
        positions,
        ax=ax,
        edge_color="#94a3b8",
        width=2
    )

    nx.draw_networkx_nodes(
        graph,
        positions,
        nodelist=[DEPOT],
        node_color="#dc2626",
        node_size=1400,
        ax=ax
    )

    collection_nodes = list(
        st.session_state.waste.keys()
    )

    visible_nodes = [
        node for node in collection_nodes
        if node in graph.nodes
    ]

    nx.draw_networkx_nodes(
        graph,
        positions,
        nodelist=visible_nodes,
        node_color="#16a34a",
        node_size=1000,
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
        color="#123d2d"
    )

    ax.axis("off")

    st.pyplot(
        fig,
        use_container_width=True
    )

    plt.close(fig)


    # =================================================
    # CSV REPORT
    # =================================================

    st.markdown("---")
    st.subheader("📋 Final Truck Summary")

    summary = pd.DataFrame([
        {
            "Truck": f'Truck {truck["truck"]}',
            "Capacity (KG)": truck["capacity"],
            "Collected (KG)": truck["waste"],
            "Remaining (KG)": (
                truck["capacity"] - truck["waste"]
            ),
            "Initial Distance (KM)": truck["initial_distance"],
            "Optimized Distance (KM)": truck["distance"],
            "Locations": ", ".join(truck["locations"])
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


else:

    st.info(
        "Update trucks, waste, locations or roads, then click "
        "'Optimize Collection Routes'."
    )


# =====================================================
# FOOTER
# =====================================================

st.markdown("---")

st.markdown("""
<div class="footer-box">
    <h3>♻️ Smart Waste Collection Optimizer</h3>
</div>
""", unsafe_allow_html=True)
