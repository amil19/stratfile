import pandas as pd
import numpy as np
import os
import streamlit as st
import streamlit.components.v1 as components
from renderings import html_content

st.set_page_config(layout="wide")

# --- 1. SETUP THE STATIC COMPONENT ---
def setup_d3_component(html_content):
    """Writes the HTML template and registers the Streamlit component."""
    base_path = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
    build_dir = os.path.join(base_path, "d3_static_component")
    os.makedirs(build_dir, exist_ok=True)
    
    html_file = os.path.join(build_dir, "index.html")

    # Overwrite the file on every run
    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html_content)
        
    return components.declare_component("d3_interactive_binner", path=build_dir)

# Initialize the component function
d3_component = setup_d3_component(html_content=html_content)

# --- 2. PYTHON DATA PROCESSING CLASS ---
class FeatureBinnerData:
    def __init__(self, df, target_var: str, feature_var: str, max_bins: int = 10):
        self.target_var = target_var
        self.feature_var = feature_var
        self.max_bins = max_bins
        
        self.raw_df = self._convert_to_pandas(df)
        self.binned_df = self._process_data()
        self.avg_rate = self.raw_df[self.target_var].mean() if len(self.raw_df) > 0 else 0

    def _convert_to_pandas(self, df):
        if hasattr(df, "toPandas"): 
            return df.select(self.feature_var, self.target_var).toPandas()
        elif hasattr(df, "to_pandas"): 
            return df.select([self.feature_var, self.target_var]).to_pandas()
        return df[[self.feature_var, self.target_var]].copy()

    def _process_data(self):
        df = self.raw_df.dropna(subset=[self.feature_var, self.target_var]).copy()
        if len(df) == 0: 
            return pd.DataFrame(columns=['Bin_Label', 'Volume', 'Rate'])

        unique_vals = df[self.feature_var].nunique()
        if unique_vals > self.max_bins:
            df['Bin'] = pd.qcut(df[self.feature_var], q=self.max_bins, duplicates='drop')
            df['Bin_Label'] = df['Bin'].apply(lambda x: f"{x.left} - {x.right}".replace('-inf', '-∞').replace('inf', '∞'))
        else:
            df['Bin_Label'] = df[self.feature_var].astype(str)
            df['Bin'] = df[self.feature_var]

        agg_df = df.groupby('Bin_Label', observed=False).agg(
            Volume=(self.target_var, 'size'), Rate=(self.target_var, 'mean')
        ).reset_index()

        if unique_vals > self.max_bins:
            sort_map = df[['Bin_Label', 'Bin']].drop_duplicates().set_index('Bin_Label')
            agg_df['sort_key'] = agg_df['Bin_Label'].map(sort_map['Bin'])
            agg_df = agg_df.sort_values('sort_key').drop(columns=['sort_key'])
        else:
            agg_df = agg_df.sort_values('Bin_Label')
        return agg_df

    def get_component_payload(self):
        # Convert df to a list of dicts that JS can easily consume natively
        return self.binned_df.rename(columns={'Bin_Label': 'bin', 'Volume': 'volume', 'Rate': 'rate'}).to_dict(orient='records')


# --- 3. STREAMLIT APP LOGIC ---
def filter_dataframe_by_bin(df, feature_var, bin_label):
    if " - " not in bin_label: return df[df[feature_var].astype(str) == bin_label]
    left_str, right_str = bin_label.split(" - ")
    left = float('-inf') if left_str == '-∞' else float(left_str)
    right = float('inf') if right_str == '∞' else float(right_str)
    return df[(df[feature_var] > left) & (df[feature_var] <= right)]

# Dummy Data Init
if "full_df" not in st.session_state:
    np.random.seed(42)
    st.session_state.full_df = pd.DataFrame({
        "CFSCORE": np.random.normal(550, 50, 20000),
        "CO_MOB12": np.random.binomial(1, 0.35, 20000)
    })

if "current_df" not in st.session_state:
    st.session_state.current_df = st.session_state.full_df.copy()
if "drill_path" not in st.session_state:
    st.session_state.drill_path = [] 

target, feature = "CO_MOB12", "CFSCORE"
st.title("Interactive D3 Drill-Down")

if len(st.session_state.drill_path) > 0:
    st.info(f"Currently viewing subset: {' -> '.join(st.session_state.drill_path)}")
    if st.button("Reset / Go Back to Full Data"):
        st.session_state.current_df = st.session_state.full_df.copy()
        st.session_state.drill_path = []
        st.rerun()

# Get processed data dictionaries (Streamlit will auto-serialize this to JSON for the JS frontend)
processor = FeatureBinnerData(st.session_state.current_df, target_var=target, feature_var=feature, max_bins=10)

# Call the component, passing the data as keyword arguments
clicked_bin = d3_component(
    data=processor.get_component_payload(), 
    avg_rate=processor.avg_rate, 
    feature_var=feature,
    key=f"d3_chart_{len(st.session_state.drill_path)}" # Changing the key remounts the component so the animation plays again
)

# Handle the click
if clicked_bin:
    st.session_state.current_df = filter_dataframe_by_bin(st.session_state.current_df, feature, clicked_bin)
    st.session_state.drill_path.append(clicked_bin)
    st.rerun()