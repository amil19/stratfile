import polars as pl
import pandas as pd
import numpy as np
import os
import streamlit as st
import streamlit.components.v1 as components

# 1. Page Config - Must be the first Streamlit command
st.set_page_config(layout="wide", page_title="XForm")

# --- 1. SETUP THE STATIC D3 COMPONENT ---
def setup_d3_component():
    base_path = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
    build_dir = os.path.join(base_path, "d3_static_component")
    os.makedirs(build_dir, exist_ok=True)
    html_file = os.path.join(build_dir, "index.html")
    
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <link href="https://fonts.googleapis.com/css2?family=Courier+Prime&family=Open+Sans:wght@400;700&family=Oswald:wght@400&display=swap" rel="stylesheet">
        <script src="https://d3js.org/d3.v7.min.js"></script>
        <style>
            body { font-family: 'Open Sans', sans-serif; display: flex; flex-direction: column; margin: 0; padding: 10px; overflow: hidden; }
            .main-row { display: flex; flex-direction: row; width: 100%; align-items: flex-start; }
            .button-row { display: flex; flex-direction: row; width: 100%; margin-top: 15px; }
            #chart-container { flex: 3; position: relative; }
            #table-container { flex: 1; margin-left: 20px; margin-top: 15px; overflow-x: auto; display: flex; justify-content: center; }
            .btn-container-chart { flex: 3; display: flex; justify-content: flex-end; padding-right: 60px; }
            .btn-container-table { flex: 1; display: flex; justify-content: center; margin-left: 20px; }
            
            .export-btn {
                font-family: "Source Sans Pro", sans-serif; font-size: 14px; font-weight: 400;
                color: rgb(49, 51, 63); background-color: #ffffff;
                border: 1px solid rgba(49, 51, 63, 0.2); border-radius: 0.5rem;
                padding: 0.25rem 0.75rem; cursor: pointer; transition: border-color 0.15s, color 0.15s;
            }
            .export-btn:hover { border-color: rgb(255, 75, 75); color: rgb(255, 75, 75); }
        </style>
    </head>
    <body>
        <div class="main-row">
            <div id="chart-container"></div>
            <div id="table-container"></div>
        </div>
        
        <div class="button-row">
            <div class="btn-container-chart">
                <button id="export-chart" class="export-btn">💾 Export Chart SVG</button>
            </div>
            <div class="btn-container-table">
                <button id="export-table" class="export-btn">💾 Export Table SVG</button>
            </div>
        </div>

        <script>
            function sendToStreamlit(type, payload) {
                window.parent.postMessage({ isStreamlitMessage: true, type: type, ...payload }, "*");
            }

            window.addEventListener("message", function(event) {
                if (event.data.type !== "streamlit:render") return;
                
                const args = event.data.args;
                const data = args.data;
                const avgRate = args.avg_rate;
                const featureVar = args.feature_var.toUpperCase();
                const targetVar = args.target_var.toUpperCase();

                d3.select("#chart-container").selectAll("svg").remove();
                d3.select("#table-container").selectAll("svg").remove();

                // --- 1. CHART GENERATION ---
                const chartDiv = document.getElementById("chart-container");
                const margin = {top: 70, right: 60, bottom: 80, left: 60},
                    width = chartDiv.clientWidth - margin.left - margin.right,
                    height = 750 - margin.top - margin.bottom; // Bumped height up slightly so it doesn't look squished when widened



                const svg = d3.select("#chart-container").append("svg")
                    .attr("xmlns", "http://www.w3.org/2000/svg")
                    .attr("width", width + margin.left + margin.right)
                    .attr("height", height + margin.top + margin.bottom)
                    .append("g")
                    .attr("transform", "translate(" + margin.left + "," + margin.top + ")");

                svg.append("style").text(`
                    @import url('https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;700&family=Oswald:wght@400&display=swap');
                    .axis-label { font-family: 'Open Sans', sans-serif; font-weight: bold; font-size: 12px; }
                    .title { font-family: 'Oswald', sans-serif; font-size: 24px; font-weight: normal; text-anchor: middle; }
                    .tick text { font-size: 14px; font-family: 'Open Sans', sans-serif; }
                    path.domain { stroke: #000; fill: none; }
                    .tick line { stroke: #000; }
                `);

                const x = d3.scaleBand().domain(data.map(d => d.bin)).range([0, width]).padding(0.2);
                const yVolume = d3.scaleLinear().domain([0, d3.max(data, d => d.volume) * 1.1]).range([height, 0]);
                const yRate = d3.scaleLinear().domain([0, d3.max([d3.max(data, d => d.rate), avgRate]) * 1.2]).range([height, 0]);

                svg.append("g").attr("transform", "translate(0," + height + ")").call(d3.axisBottom(x))
                    .selectAll(".tick text").call(function(textSelection) {
                        textSelection.each(function(d) {
                            const el = d3.select(this);
                            const parts = d.split(" - "); 
                            el.text(""); 
                            if (parts.length === 2) {
                                el.append("tspan").attr("x", 0).attr("dy", "0.71em").text(parts[0]);
                                el.append("tspan").attr("x", 0).attr("dy", "1.1em").text("- " + parts[1]);
                            } else {
                                el.append("tspan").attr("x", 0).attr("dy", "0.71em").text(d);
                            }
                        });
                    });

                svg.append("g").call(d3.axisLeft(yVolume));
                svg.append("g").attr("transform", "translate(" + width + ",0)").call(d3.axisRight(yRate).tickFormat(d3.format(".0%")));

                svg.selectAll(".bar").data(data).enter().append("rect").attr("class", "bar")
                    .attr("x", d => x(d.bin)).attr("width", x.bandwidth()).attr("y", height).attr("height", 0)
                    .style("fill", "#D1DEEC")
                    .on("click", function(event, d) { sendToStreamlit("streamlit:setComponentValue", {value: d.bin}); })
                    .transition().duration(800)
                    .attr("y", d => yVolume(d.volume)).attr("height", d => height - yVolume(d.volume));

                const line = d3.line().x(d => x(d.bin) + x.bandwidth() / 2).y(d => yRate(d.rate));
                const path = svg.append("path").datum(data).attr("class", "line").attr("d", line)
                    .style("fill", "none").style("stroke", "#D93636").style("stroke-width", "2.5px");

                const totalLength = path.node().getTotalLength();
                path.attr("stroke-dasharray", totalLength + " " + totalLength).attr("stroke-dashoffset", totalLength)
                    .transition().duration(1000).ease(d3.easeCubicOut).attr("stroke-dashoffset", 0);

                svg.append("line").attr("class", "avg-line").attr("x1", 0).attr("x2", width)
                    .attr("y1", yRate(avgRate)).attr("y2", yRate(avgRate))
                    .style("stroke", "#F48B24").style("stroke-width", "2px").style("stroke-dasharray", "5,5");
                    
                svg.append("text").attr("x", width).attr("y", yRate(avgRate) - 5).attr("fill", "#F48B24").style("text-anchor", "end").style("font-size", "10px").style("font-family", "'Open Sans', sans-serif").text("Average Target Rate");
                
                // Dynamic Title to show Feature vs Target
                svg.append("text").attr("class", "title").attr("x", width/2).attr("y", -35).text(featureVar + " vs " + targetVar);
                svg.append("text").attr("class", "axis-label").attr("x", 0).attr("y", -10).style("text-anchor", "middle").text("Volume");
                svg.append("text").attr("class", "axis-label").attr("x", width).attr("y", -10).style("text-anchor", "middle").text("Target Rate");

                // --- 2. SVG TABLE GENERATION ---
                const tMargin = {top: 20, right: 10, bottom: 20, left: 10};
                const rowHeight = 35;
                const colWidths = [180, 90, 110];
                const tWidth = colWidths[0] + colWidths[1] + colWidths[2];
                const tHeight = 100 + (data.length * rowHeight);

                const tableSvg = d3.select("#table-container").append("svg")
                    .attr("xmlns", "http://www.w3.org/2000/svg")
                    .attr("width", tWidth + tMargin.left + tMargin.right)
                    .attr("height", tHeight + tMargin.top + tMargin.bottom);

                tableSvg.append("style").text(`
                    @import url('https://fonts.googleapis.com/css2?family=Courier+Prime&family=Open+Sans:wght@400;700&family=Oswald:wght@400&display=swap');
                    .t-title { font-family: 'Oswald', sans-serif; font-size: 20px; font-weight: normal; text-anchor: middle; fill: #000; }
                    .t-sub { font-family: 'Open Sans', sans-serif; font-size: 12px; text-anchor: middle; fill: #555; }
                    .t-header { font-family: 'Open Sans', sans-serif; font-weight: bold; font-size: 16px; text-anchor: middle; fill: #000; }
                    .t-col1 { font-family: 'Open Sans', sans-serif; font-size: 14px; text-anchor: middle; fill: #000; }
                    .t-col2 { font-family: 'Courier Prime', Courier, monospace; font-size: 16px; text-anchor: middle; fill: #000; }
                    line.border { stroke: #eee; stroke-width: 1px; }
                    line.border-dark { stroke: #333; stroke-width: 2px; }
                `);

                const tGroup = tableSvg.append("g").attr("transform", `translate(${tMargin.left},${tMargin.top})`);
                const centerX = tWidth / 2;

                tGroup.append("text").attr("class", "t-title").attr("x", centerX).attr("y", 20).text(featureVar);
                tGroup.append("text").attr("class", "t-sub").attr("x", centerX).attr("y", 40).text("Metrics (" + targetVar + ")");
                tGroup.append("line").attr("class", "border-dark").attr("x1", 0).attr("x2", tWidth).attr("y1", 50).attr("y2", 50);

                const xPos = [colWidths[0]/2, colWidths[0] + colWidths[1]/2, colWidths[0] + colWidths[1] + colWidths[2]/2];
                tGroup.append("text").attr("class", "t-header").attr("x", xPos[0]).attr("y", 75).text("Attribute Range");
                tGroup.append("text").attr("class", "t-header").attr("x", xPos[1]).attr("y", 75).text("Volume");
                tGroup.append("text").attr("class", "t-header").attr("x", xPos[2]).attr("y", 75).text("Target Rate");
                tGroup.append("line").attr("class", "border-dark").attr("x1", 0).attr("x2", tWidth).attr("y1", 85).attr("y2", 85);

                const minRate = Math.min(d3.min(data, d => d.rate), avgRate);
                const maxRate = Math.max(d3.max(data, d => d.rate), avgRate);
                const colorScale = d3.scaleLinear()
                    .domain([minRate - 0.001, avgRate, maxRate + 0.001])
                    .range(["#90ee90", "#ffffff", "#ffb6c1"]);

                data.forEach((d, i) => {
                    const yTop = 85 + (i * rowHeight);
                    const yText = yTop + (rowHeight / 2) + 5; 

                    tGroup.append("rect").attr("x", colWidths[0] + colWidths[1]).attr("y", yTop)
                        .attr("width", colWidths[2]).attr("height", rowHeight).attr("fill", colorScale(d.rate));
                    tGroup.append("line").attr("class", "border").attr("x1", 0).attr("x2", tWidth).attr("y1", yTop + rowHeight).attr("y2", yTop + rowHeight);
                    tGroup.append("text").attr("class", "t-col1").attr("x", xPos[0]).attr("y", yText).text(d.bin);
                    tGroup.append("text").attr("class", "t-col2").attr("x", xPos[1]).attr("y", yText).text(d.volume);
                    tGroup.append("text").attr("class", "t-col2").attr("x", xPos[2]).attr("y", yText).text(d3.format(".0%")(d.rate));
                });

                setTimeout(() => { sendToStreamlit("streamlit:setFrameHeight", {height: document.body.scrollHeight + 30}); }, 100);
            });

            function downloadSVG(containerSelector, fileName) {
                const svgNode = document.querySelector(containerSelector + " svg");
                let source = new XMLSerializer().serializeToString(svgNode);
                source = '<?xml version="1.0" standalone="no"?>\\r\\n' + source;
                const a = document.createElement("a");
                a.href = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(source);
                a.download = fileName;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
            }

            document.getElementById("export-chart").addEventListener("click", function() { downloadSVG("#chart-container", "XForm_Chart.svg"); });
            document.getElementById("export-table").addEventListener("click", function() { downloadSVG("#table-container", "XForm_Table.svg"); });

            window.addEventListener("load", function() { sendToStreamlit("streamlit:componentReady", {apiVersion: 1}); });
        </script>
    </body>
    </html>
    """
    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html_content)
    return components.declare_component("d3_interactive_binner", path=build_dir)

d3_component = setup_d3_component()


# --- 2. PYTHON DATA PROCESSING CLASS (POLARS ENGINE) ---
class FeatureBinnerData:
    def __init__(self, df, target_var: str, feature_var: str, max_bins: int = 10):
        self.target_var = target_var
        self.feature_var = feature_var
        self.max_bins = max_bins
        
        # Ingest whatever data type and immediately convert to a Polars LazyFrame execution plan
        self.lazy_df = self._to_lazyframe(df)
        self.binned_df, self.avg_rate = self._process_data()

    def _to_lazyframe(self, df) -> pl.LazyFrame:
        if isinstance(df, pl.LazyFrame): return df
        elif isinstance(df, pl.DataFrame): return df.lazy()
        elif hasattr(df, "toPandas"): return pl.from_pandas(df.select(self.feature_var, self.target_var).toPandas()).lazy()
        else: return pl.from_pandas(df).lazy()

    def _process_data(self):
        # Subset to only the needed columns and drop nulls purely in the lazy plan
        ldf = self.lazy_df.select([self.feature_var, self.target_var]).drop_nulls()
        
        # We must collect the row count to ensure we don't divide by zero on empty drill-downs
        count = ldf.select(pl.len()).collect().item()
        if count == 0: 
            return pd.DataFrame(columns=['bin', 'volume', 'rate']), 0.0

        # Collect basic stats
        unique_vals = ldf.select(pl.col(self.feature_var).n_unique()).collect().item()
        avg_rate = ldf.select(pl.col(self.target_var).mean()).collect().item()

        if unique_vals > self.max_bins:
            # 1. Calculate precise quantile boundaries
            probs = np.linspace(0, 1, self.max_bins + 1).tolist()
            quantiles_expr = [pl.col(self.feature_var).quantile(p).alias(f"q_{p}") for p in probs]
            breaks_row = ldf.select(quantiles_expr).collect().row(0)
            
            # Deduplicate edges (handles skewed data) and force endpoints to infinity
            breaks = sorted(list(set(breaks_row))) 
            breaks[0], breaks[-1] = float('-inf'), float('inf')
            
            # 2. Build the exact bin labels and Polars conditional (when/then) expressions
            bin_expr = None
            labels_order = []
            
            for i in range(len(breaks) - 1):
                left, right = breaks[i], breaks[i+1]
                
                left_str = '-∞' if left == float('-inf') else str(round(left, 3))
                right_str = '∞' if right == float('inf') else str(round(right, 3))
                label = f"{left_str} - {right_str}"
                labels_order.append(label)
                
                condition = (pl.col(self.feature_var) > left) & (pl.col(self.feature_var) <= right)
                if i == 0: # Ensure absolute minimums aren't dropped
                    condition = (pl.col(self.feature_var) >= left) & (pl.col(self.feature_var) <= right)
                    
                # Chain the conditional statements into a single compute node
                if bin_expr is None: bin_expr = pl.when(condition).then(pl.lit(label))
                else: bin_expr = bin_expr.when(condition).then(pl.lit(label))
                    
            bin_expr = bin_expr.otherwise(pl.lit("Other")).alias("bin")
            
            # 3. Aggregate Lazily and collect ONLY the final ~10 rows to Pandas
            binned = ldf.group_by(bin_expr).agg(
                volume=pl.len(), rate=pl.col(self.target_var).mean()
            ).collect().to_pandas()
            
            # 4. Sort the tiny pandas dataframe using the established label order
            sort_map = {label: i for i, label in enumerate(labels_order)}
            binned['sort_key'] = binned['bin'].map(sort_map)
            binned = binned.sort_values('sort_key').drop(columns=['sort_key'])
            
        else:
            binned = ldf.group_by(self.feature_var).agg(
                volume=pl.len(), rate=pl.col(self.target_var).mean()
            ).collect().to_pandas()
            binned['bin'] = binned[self.feature_var].astype(str)
            binned = binned.sort_values('bin').drop(columns=[self.feature_var])
            
        return binned, avg_rate

    def get_component_payload(self):
        # The frontend expects a simple dictionary
        return self.binned_df.to_dict(orient='records')


# --- 3. STREAMLIT APP LOGIC & UI ---
def filter_lazyframe_by_bin(ldf: pl.LazyFrame, feature_var: str, bin_label: str) -> pl.LazyFrame:
    """Appends a new filter node to the Polars execution plan."""
    if " - " not in bin_label: 
        return ldf.filter(pl.col(feature_var).cast(pl.String) == bin_label)
        
    left_str, right_str = bin_label.split(" - ")
    left = float('-inf') if left_str == '-∞' else float(left_str)
    right = float('inf') if right_str == '∞' else float(right_str)
    
    return ldf.filter((pl.col(feature_var) > left) & (pl.col(feature_var) <= right))

# Initialize Dummy Data directly as a Polars LazyFrame
if "full_ldf" not in st.session_state:
    np.random.seed(42)
    pdf = pd.DataFrame({
        "CFSCORE": np.random.normal(550, 50, 20000),
        "BALANCE": np.random.uniform(100, 15000, 20000),
        "INCOME": np.random.normal(65000, 15000, 20000),
        "CO_MOB12": np.random.binomial(1, 0.35, 20000),
        "CO_MOB24": np.random.binomial(1, 0.45, 20000)
    })
    st.session_state.full_ldf = pl.from_pandas(pdf).lazy()

if "chart_states" not in st.session_state:
    st.session_state.chart_states = {}

# UI Header
st.title("XForm")
st.markdown("### Dynamic Analysis Engine")

all_columns = st.session_state.full_ldf.columns

# Set safe defaults based on what's actually in the dataset
default_target = ["CO_MOB12"] if "CO_MOB12" in all_columns else ([all_columns[0]] if all_columns else [])
default_feature = ["CFSCORE"] if "CFSCORE" in all_columns else ([all_columns[1]] if len(all_columns) > 1 else [])

col1, col2 = st.columns(2)
with col1:
    selected_targets = st.multiselect("Select Target Variable(s)", all_columns, default=default_target)
with col2:
    selected_features = st.multiselect("Select Attribute(s)", all_columns, default=default_feature)

st.divider()

if st.button("Reset ALL Charts"):
    st.session_state.chart_states = {}
    st.rerun()

# --- 4. DYNAMIC RENDER LOOP ---
if selected_targets and selected_features:
    for target in selected_targets:
        for feature in selected_features:
            
            # Prevent users from plotting a feature against itself
            if target == feature:
                st.warning(f"Skipping {feature} vs {target} (cannot plot a variable against itself).")
                continue
                
            chart_id = f"{target}_{feature}"
            
            if chart_id not in st.session_state.chart_states:
                st.session_state.chart_states[chart_id] = {
                    "ldf": st.session_state.full_ldf, 
                    "drill_path": []
                }
            
            state = st.session_state.chart_states[chart_id]

            if len(state["drill_path"]) > 0:
                st.info(f"**Viewing Sub-Population for {feature} vs {target}:** {' ➔ '.join(state['drill_path'])}")
                if st.button(f"Reset {feature} vs {target}", key=f"reset_{chart_id}"):
                    st.session_state.chart_states[chart_id] = {
                        "ldf": st.session_state.full_ldf,
                        "drill_path": []
                    }
                    st.rerun()
            
            # Process data lazily
            processor = FeatureBinnerData(state["ldf"], target_var=target, feature_var=feature, max_bins=10)
            
            unique_key = f"d3_{chart_id}_{len(state['drill_path'])}"
            
            clicked_bin = d3_component(
                data=processor.get_component_payload(), 
                avg_rate=processor.avg_rate, 
                feature_var=feature,
                target_var=target,
                key=unique_key
            )

            if clicked_bin:
                state["ldf"] = filter_lazyframe_by_bin(state["ldf"], feature, clicked_bin)
                state["drill_path"].append(f"{feature} ({clicked_bin})")
                st.rerun()
                
            st.divider()
else:
    st.warning("Please select at least one Target and one Attribute to begin.")