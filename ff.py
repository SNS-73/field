import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime
import io
import textwrap

# Set page config and custom CSS
st.set_page_config(page_title="Oil & Gas Field Prioritization", layout="wide", initial_sidebar_state="expanded")
st.markdown(
    """
    <style>
    .stApp { background-color: #F5F5F5; color: #333333; }
    .stHeader { background-color: #E8ECEF; padding: 10px; border-radius: 5px; border-bottom: 2px solid #4A90E2; }
    .stSlider > div > div > div > div { background-color: #4A90E2; height: 12px; }
    .stButton > button { background-color: #4A90E2; color: #FFFFFF; border-radius: 4px; padding: 5px 15px; font-weight: bold; font-size: 12px; }
    .stButton > button:hover { background-color: #357ABD; }
    </style>
    """,
    unsafe_allow_html=True
)

# Header
current_time = datetime.now().strftime("%I:%M %p CEST, %B %d, %Y")
st.markdown(f'<div class="stHeader"><h1>Oil & Gas Field Prioritization Suite</h1><p>Generated at {current_time}</p></div>', unsafe_allow_html=True)

# Ideal profile and default fields
ideal_field = {
    "Volume of Recoverable Reserves (MMbbl)": 150.0,
    "CAPEX ($M)": 0.0,
    "OPEX ($M)": 0.0,
    "IRR (%)": 100.0,
    "Distance from Pipelines (km)": 0.0,
    "Distance from Roads (km)": 0.0,
    "Distance from Processing Facilities (km)": 0.0,
    "Porosity (%)": 30.0,
    "Permeability (mD)": 100.0,
    "Viscosity of Reservoir Fluid (cP)": 0.0,
    "Technical Risk (0-1)": 0.0,
    "Operational Risk (0-1)": 0.0,
    "Commercial Risk (0-1)": 0.0,
    "Economic Risk (0-1)": 0.0,
    "Political Risk (0-1)": 0.0
}

default_fields = {
    "Field A": {
        "Volume of Recoverable Reserves (MMbbl)": 100.0,
        "CAPEX ($M)": 50.0,
        "OPEX ($M)": 10.0,
        "IRR (%)": 15.0,
        "Distance from Pipelines (km)": 10.0,
        "Distance from Roads (km)": 5.0,
        "Distance from Processing Facilities (km)": 15.0,
        "Porosity (%)": 20.0,
        "Permeability (mD)": 50.0,
        "Viscosity of Reservoir Fluid (cP)": 5.0,
        "Technical Risk (0-1)": 0.2,
        "Operational Risk (0-1)": 0.3,
        "Commercial Risk (0-1)": 0.1,
        "Economic Risk (0-1)": 0.4,
        "Political Risk (0-1)": 0.1
    },
    "Field B": {
        "Volume of Recoverable Reserves (MMbbl)": 80.0,
        "CAPEX ($M)": 40.0,
        "OPEX ($M)": 8.0,
        "IRR (%)": 12.0,
        "Distance from Pipelines (km)": 5.0,
        "Distance from Roads (km)": 3.0,
        "Distance from Processing Facilities (km)": 10.0,
        "Porosity (%)": 18.0,
        "Permeability (mD)": 40.0,
        "Viscosity of Reservoir Fluid (cP)": 3.0,
        "Technical Risk (0-1)": 0.4,
        "Operational Risk (0-1)": 0.2,
        "Commercial Risk (0-1)": 0.3,
        "Economic Risk (0-1)": 0.2,
        "Political Risk (0-1)": 0.3
    }
}

if 'fields' not in st.session_state:
    st.session_state.fields = default_fields.copy()
if 'weights' not in st.session_state:
    st.session_state.weights = {param: 50.0 for param in ideal_field.keys()}

# Sidebar
with st.sidebar:
    st.header("Configuration")
    selected_params = st.multiselect(
        "Select Parameters to Compare",
        options=list(ideal_field.keys()),
        default=list(ideal_field.keys())
    )

# Inputs
with st.expander("Field Data Input", expanded=True):
    for section, params in {
        "General Specifications": ["Volume of Recoverable Reserves (MMbbl)", "CAPEX ($M)", "OPEX ($M)", "IRR (%)"],
        "Distance from Infrastructure": ["Distance from Pipelines (km)", "Distance from Roads (km)", "Distance from Processing Facilities (km)"],
        "Rock and Fluid Quality": ["Porosity (%)", "Permeability (mD)", "Viscosity of Reservoir Fluid (cP)"],
        "Risk Levels": ["Technical Risk (0-1)", "Operational Risk (0-1)", "Commercial Risk (0-1)", "Economic Risk (0-1)", "Political Risk (0-1)"]
    }.items():
        with st.container():
            st.subheader(section)
            for param in params:
                if param in selected_params:
                    col1, col2, col3 = st.columns([1, 1, 1])
                    key_a = f"a_{param.replace(' ', '_')}"
                    key_b = f"b_{param.replace(' ', '_')}"
                    key_w = f"w_{param.replace(' ', '_')}"

                    with col1:
                        st.session_state.fields["Field A"][param] = st.number_input(
                            param,
                            value=st.session_state.fields["Field A"].get(param, 0.0),
                            step=1.0,
                            key=key_a,
                            format="%.1f"
                        )
                    with col2:
                        st.session_state.fields["Field B"][param] = st.number_input(
                            param,
                            value=st.session_state.fields["Field B"].get(param, 0.0),
                            step=1.0,
                            key=key_b,
                            format="%.1f"
                        )
                    with col3:
                        st.session_state.weights[param] = st.slider(
                            "",
                            min_value=0.0,
                            max_value=100.0,
                            value=st.session_state.weights.get(param, 50.0),
                            step=1.0,
                            key=key_w
                        )

# Scoring Function
def calculate_scores(ideal, fields, weights, selected_params):
    scores = {}
    normalized_fields = {}

    for field_name, field_data in fields.items():
        norm_values = []
        for param in selected_params:
            ideal_val = ideal[param]
            field_val = field_data[param]
            if param in ["CAPEX ($M)", "OPEX ($M)", "Distance from Pipelines (km)",
                         "Distance from Roads (km)", "Distance from Processing Facilities (km)",
                         "Viscosity of Reservoir Fluid (cP)", "Technical Risk (0-1)",
                         "Operational Risk (0-1)", "Commercial Risk (0-1)", "Economic Risk (0-1)",
                         "Political Risk (0-1)"]:
                score = 1.0 if ideal_val == 0 and field_val == 0 else max(0.0, 1.0 - abs(field_val - ideal_val) / (ideal_val or 1.0))
            else:
                score = 1.0 if ideal_val == 0 and field_val == 0 else max(0.0, 1.0 - abs(ideal_val - field_val) / (ideal_val or 1.0))
            norm_values.append(score)
        normalized_fields[field_name] = norm_values

    # Convert normalized fields to similarity scores
    for field, values in normalized_fields.items():
        weighted_sum = sum(val * (weights[param] / 100) for val, param in zip(values, selected_params))
        total_weight = sum(weights[param] / 100 for param in selected_params)
        scores[field] = (weighted_sum / total_weight * 100) if total_weight > 0 else 0.0

    return scores, normalized_fields

# Improved Radar Chart
def plot_radar_chart(data_dict, selected_params):
    labels = selected_params
    num_vars = len(labels)
    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()

    labels += labels[:1]
    angles += angles[:1]

    # Larger figure size to preserve font visibility
    fig, ax = plt.subplots(figsize=(4.5, 4.5), subplot_kw=dict(polar=True))

    # Shrink radar chart area inside the figure
    ax.set_position([0.15, 0.15, 0.5, 0.5])  # [left, bottom, width, height]

    for label, values in data_dict.items():
        values += values[:1]
        ax.plot(angles, values, label=label, linewidth=0.5)
        ax.fill(angles, values, alpha=0.2)

    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_ylim(0, 1)
# Customize grid and background
    ax.set_rgrids([0.2, 0.4, 0.6, 0.8, 1.0], fontsize=4)
    ax.grid(True, color='gray', linestyle='--', alpha=0.5)
    ax.set_facecolor('#F8F9FA')
    # Tick labels (axes labels)
    ax.set_thetagrids(
        np.degrees(angles[:-1]),
        labels[:-1],
        fontsize=4,
        ha='center'
    )

    for label in ax.get_xticklabels():
        label.set_horizontalalignment('center')
        label.set_verticalalignment('center')
        label.set_fontsize(4)
        label.set_rotation_mode('anchor')
        label.set_y(label.get_position()[1] + 0)

    ax.set_title("Radar Chart - Field Similarity to Ideal", fontsize=8, pad=20)
    ax.legend(loc='upper right', bbox_to_anchor=(1.35, 1.1), fontsize=3)

    return fig

# Prioritization
if st.button("Calculate Prioritization"):
    scores, norm_data = calculate_scores(ideal_field, st.session_state.fields, st.session_state.weights, selected_params)
    
    # Add Ideal Field
    norm_data["Ideal Field"] = [1.0] * len(selected_params)

    fig = plot_radar_chart(norm_data, selected_params)
    st.pyplot(fig)

    st.subheader("Results")
    for field, score in scores.items():
        st.write(f"**{field}:** {score:.1f}% similarity to Ideal Field")

# Report
if st.button("Generate Decision Report"):
    scores, _ = calculate_scores(ideal_field, st.session_state.fields, st.session_state.weights, selected_params)
    report = io.StringIO()
    report.write("Oil & Gas Field Development Prioritization Report\n")
    report.write("=" * 50 + "\n\n")
    report.write(f"Date: {current_time}\n\n")
    report.write("Ideal Field Profile:\n")
    for param, value in ideal_field.items():
        if param in selected_params:
            report.write(f"{param}: {value}\n")
    report.write("\nField Data:\n")
    for field, data in st.session_state.fields.items():
        report.write(f"{field}:\n")
        for param, value in data.items():
            if param in selected_params:
                report.write(f"  {param}: {value}\n")
    report.write("\nParameter Weights:\n")
    for param, weight in st.session_state.weights.items():
        if param in selected_params:
            report.write(f"{param}: {weight}%\n")
    report.write("\nPrioritization Results:\n")
    for field, score in scores.items():
        report.write(f"{field}: {score:.1f}% similarity to Ideal Field\n")
    st.download_button("📄 Download Report", report.getvalue(), file_name="Field_Prioritization_Report.txt")
