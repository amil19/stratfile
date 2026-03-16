import numpy as np
import pandas as pd
import polars as pl
import json
import math
import re
import pyspark.sql.functions as F
import ipywidgets as widgets
from IPython.display import display, HTML, clear_output

# ==========================================
# 1. BASE D3 HTML GENERATOR (Engine Agnostic)
# ==========================================
class BaseFeatureBinner:
    """Handles all D3.js and HTML generation. Relies on subclasses to populate self.binned_df."""
    def get_html(self, container_id: str) -> str:
        chart_data = self.binned_df.to_dict(orient='records')
        json_data = json.dumps(chart_data)

        safe_feature_var = json.dumps(self.feature_var.upper())
        safe_target_var = json.dumps(self.target_var.upper())

        chart_id = f"chart_{container_id}"
        table_id = f"table_{container_id}"

        return f"""
        <div style="display: flex; flex-direction: column; width: 100%; font-family: 'Open Sans', sans-serif;">
            <div style="display: flex; flex-direction: row; width: 100%;">
                <div id="{chart_id}" style="flex: 3; position: relative;"></div>
                <div id="{table_id}" style="flex: 1; margin-left: 20px; overflow-x: auto; display: flex; justify-content: center;"></div>
            </div>
            <div style="display: flex; flex-direction: row; width: 100%; margin-top: 10px;">
                <div style="flex: 3; display: flex; justify-content: flex-end; padding-right: 60px;">
                    <button onclick="downloadSVG_{container_id}('#{chart_id}', 'XForm_Chart_{container_id}.svg')" style="cursor:pointer; padding:4px 8px; border-radius:4px; border:1px solid #ccc; background:#fff;">💾 Export Chart SVG</button>
                </div>
                <div style="flex: 1; display: flex; justify-content: center; margin-left: 20px;">
                    <button onclick="downloadSVG_{container_id}('#{table_id}', 'XForm_Table_{container_id}.svg')" style="cursor:pointer; padding:4px 8px; border-radius:4px; border:1px solid #ccc; background:#fff;">💾 Export Table SVG</button>
                </div>
            </div>
        </div>

        <script>
            (function() {{
                const data = {json_data};
                const avgRate = {self.avg_rate};
                const featureVar = {safe_feature_var};
                const targetVar = {safe_target_var};

                setTimeout(() => {{
                    const chartDiv = document.getElementById("{chart_id}");
                    let rawWidth = chartDiv ? chartDiv.clientWidth : 800;
                    if (!rawWidth || rawWidth < 100) {{ rawWidth = 800; }}

                    const margin = {{top: 70, right: 60, bottom: 80, left: 60}},
                          width = rawWidth - margin.left - margin.right,
                          height = 750 - margin.top - margin.bottom;

                    const svg = d3.select("#{chart_id}").append("svg")
                        .attr("xmlns", "http://www.w3.org/2000/svg")
                        .attr("width", width + margin.left + margin.right)
                        .attr("height", height + margin.top + margin.bottom)
                        .append("g")
                        .attr("transform", "translate(" + margin.left + "," + margin.top + ")");

                    svg.append("style").text(`
                        @import url('https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;700&family=Oswald:wght@400&display=swap');
                        .axis-label {{ font-family: 'Open Sans', sans-serif; font-weight: bold; font-size: 12px; }}
                        .title {{ font-family: 'Oswald', sans-serif; font-size: 24px; font-weight: normal; text-anchor: middle; }}
                        .tick text {{ font-size: 14px; font-family: 'Open Sans', sans-serif; }}
                        path.domain {{ stroke: #000; fill: none; }}
                        .tick line {{ stroke: #000; }}
                    `);

                    const x = d3.scaleBand().domain(data.map(d => d.bin)).range([0, width]).padding(0.4);
                    const yVolume = d3.scaleLinear().domain([0, d3.max(data, d => d.volume) * 1.1]).range([height, 0]);
                    const yRate = d3.scaleLinear().domain([0, d3.max([d3.max(data, d => d.rate), avgRate]) * 1.2]).range([height, 0]);

                    svg.append("g").attr("transform", "translate(0," + height + ")").call(d3.axisBottom(x))
                        .selectAll(".tick text").call(function(textSelection) {{
                            textSelection.each(function(d) {{
                                const el = d3.select(this);
                                const parts = d.split(" - ");
                                el.text("");
                                if (parts.length === 2) {{
                                    el.append("tspan").attr("x", 0).attr("dy", "0.71em").text(parts[0]);
                                    el.append("tspan").attr("x", 0).attr("dy", "1.1em").text("- " + parts[1]);
                                }} else {{
                                    el.append("tspan").attr("x", 0).attr("dy", "0.71em").text(d);
                                }}
                            }});
                        }});

                    svg.append("g").call(d3.axisLeft(yVolume));
                    svg.append("g").attr("transform", "translate(" + width + ",0)").call(d3.axisRight(yRate).tickFormat(d3.format(".0%")));

                    svg.selectAll(".bar").data(data).enter().append("rect").attr("class", "bar")
                        .attr("x", d => x(d.bin)).attr("width", x.bandwidth()).attr("y", height).attr("height", 0)
                        .style("fill", "#D1DEEC")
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
                    svg.append("text").attr("class", "title").attr("x", width/2).attr("y", -35).text(featureVar + " vs " + targetVar);
                    svg.append("text").attr("class", "axis-label").attr("x", 0).attr("y", -10).style("text-anchor", "middle").text("Volume");
                    svg.append("text").attr("class", "axis-label").attr("x", width).attr("y", -10).style("text-anchor", "middle").text("Target Rate");

                    // --- 2. SVG TABLE GENERATION ---
                    const tMargin = {{top: 20, right: 10, bottom: 20, left: 10}};
                    const rowHeight = 35;
                    const colWidths = [180, 90, 110];
                    const tWidth = colWidths[0] + colWidths[1] + colWidths[2];
                    const tHeight = 100 + (data.length * rowHeight);

                    const tableSvg = d3.select("#{table_id}").append("svg")
                        .attr("xmlns", "http://www.w3.org/2000/svg")
                        .attr("width", tWidth + tMargin.left + tMargin.right)
                        .attr("height", tHeight + tMargin.top + tMargin.bottom);

                    tableSvg.append("style").text(`
                        @import url('https://fonts.googleapis.com/css2?family=Courier+Prime&family=Open+Sans:wght@400;700&family=Oswald:wght@400&display=swap');
                        .t-title {{ font-family: 'Oswald', sans-serif; font-size: 20px; font-weight: normal; text-anchor: middle; fill: #000; }}
                        .t-sub {{ font-family: 'Open Sans', sans-serif; font-size: 12px; text-anchor: middle; fill: #555; }}
                        .t-header {{ font-family: 'Open Sans', sans-serif; font-weight: bold; font-size: 16px; text-anchor: middle; fill: #000; }}
                        .t-col1 {{ font-family: 'Open Sans', sans-serif; font-size: 14px; text-anchor: middle; fill: #000; }}
                        .t-col2 {{ font-family: 'Courier Prime', Courier, monospace; font-size: 16px; text-anchor: middle; fill: #000; }}
                        line.border {{ stroke: #eee; stroke-width: 1px; }}
                        line.border-dark {{ stroke: #333; stroke-width: 2px; }}
                    `);

                    const tGroup = tableSvg.append("g").attr("transform", `translate(${{tMargin.left}},${{tMargin.top}})`);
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
                    const colorScale = d3.scaleLinear().domain([minRate - 0.001, avgRate, maxRate + 0.001]).range(["#90ee90", "#ffffff", "#ffb6c1"]);

                    data.forEach((d, i) => {{
                        const yTop = 85 + (i * rowHeight);
                        const yText = yTop + (rowHeight / 2) + 5;

                        tGroup.append("rect").attr("x", colWidths[0] + colWidths[1]).attr("y", yTop)
                            .attr("width", colWidths[2]).attr("height", rowHeight).attr("fill", colorScale(d.rate));
                        tGroup.append("line").attr("class", "border").attr("x1", 0).attr("x2", tWidth).attr("y1", yTop + rowHeight).attr("y2", yTop + rowHeight);
                        tGroup.append("text").attr("class", "t-col1").attr("x", xPos[0]).attr("y", yText).text(d.bin);
                        tGroup.append("text").attr("class", "t-col2").attr("x", xPos[1]).attr("y", yText).text(d.volume);
                        tGroup.append("text").attr("class", "t-col2").attr("x", xPos[2]).attr("y", yText).text(d3.format(".0%")(d.rate));
                    }});
                }}, 100);

                window.downloadSVG_{container_id} = function(containerSelector, fileName) {{
                    const svgNode = document.querySelector(containerSelector + " svg");
                    let source = new XMLSerializer().serializeToString(svgNode);
                    source = '<?xml version="1.0" standalone="no"?>\\r\\n' + source;
                    const a = document.createElement("a");
                    a.href = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(source);
                    a.download = fileName;
                    document.body.appendChild(a);
                    a.click();
                    document.body.removeChild(a);
                }};
            }})();
        </script>
        """

# ==========================================
# 2. PYSPARK ENGINE (Distributed)
# ==========================================
class SparkFeatureBinner(BaseFeatureBinner):
    def __init__(self, spark_df, target_var: str, feature_var: str, max_bins: int = 10):
        self.target_var = target_var
        self.feature_var = feature_var
        self.max_bins = max_bins
        self.spark_df = spark_df.dropna(subset=[feature_var, target_var])

        avg_row = self.spark_df.select(F.avg(self.target_var)).collect()[0][0]
        self.avg_rate = avg_row if avg_row is not None and not math.isnan(avg_row) else 0.0
        self.binned_df = self._process_data()

    def _process_data(self) -> pd.DataFrame:
        unique_vals = self.spark_df.select(self.feature_var).distinct().count()
        if unique_vals == 0: return pd.DataFrame(columns=['bin', 'volume', 'rate'])

        if unique_vals > self.max_bins:
            probs = np.linspace(0, 1, self.max_bins + 1).tolist()
            splits = self.spark_df.approxQuantile(self.feature_var, probs, 0.01)
            breaks = sorted(list(set(splits)))
            breaks[0], breaks[-1] = float('-inf'), float('inf')

            bin_expr = F.lit("Other")
            labels_order = []

            for i in range(len(breaks) - 1):
                left, right = breaks[i], breaks[i+1]
                left_str = '-∞' if left == float('-inf') else str(round(left, 3))
                right_str = '∞' if right == float('inf') else str(round(right, 3))
                label = f"{left_str} - {right_str}"
                labels_order.append(label)

                condition = (F.col(self.feature_var) > left) & (F.col(self.feature_var) <= right)
                if i == 0:
                    condition = (F.col(self.feature_var) >= left) & (F.col(self.feature_var) <= right)
                bin_expr = F.when(condition, label).otherwise(bin_expr)

            binned = self.spark_df.withColumn("bin", bin_expr).groupBy("bin") \
                .agg(F.count("*").alias("volume"), F.avg(self.target_var).alias("rate")).toPandas()

            sort_map = {label: i for i, label in enumerate(labels_order)}
            binned['sort_key'] = binned['bin'].map(sort_map)
            binned = binned.sort_values('sort_key').drop(columns=['sort_key'])
        else:
            binned = self.spark_df.groupBy(self.feature_var) \
                .agg(F.count("*").alias("volume"), F.avg(self.target_var).alias("rate")).toPandas()
            binned['bin'] = binned[self.feature_var].astype(str)
            binned = binned.sort_values('bin').drop(columns=[self.feature_var])

        return binned.fillna(0)

def filter_spark_df(df, feature_var, bin_label):
    if " - " not in bin_label: return df.filter(F.col(feature_var).cast("string") == bin_label)
    left_str, right_str = bin_label.split(" - ")
    left = float('-inf') if left_str == '-∞' else float(left_str)
    right = float('inf') if right_str == '∞' else float(right_str)
    return df.filter((F.col(feature_var) > left) & (F.col(feature_var) <= right))


# ==========================================
# 3. POLARS ENGINE (Native Python/LazyFrame)
# ==========================================
class PolarsFeatureBinner(BaseFeatureBinner):
    def __init__(self, ldf: pl.LazyFrame, target_var: str, feature_var: str, max_bins: int = 10):
        self.target_var = target_var
        self.feature_var = feature_var
        self.max_bins = max_bins
        self.ldf = ldf.select([self.feature_var, self.target_var]).drop_nulls()

        count = self.ldf.select(pl.len()).collect().item()
        if count == 0:
            self.avg_rate = 0.0
            self.binned_df = pd.DataFrame(columns=['bin', 'volume', 'rate'])
        else:
            self.avg_rate = self.ldf.select(pl.col(self.target_var).mean()).collect().item()
            if math.isnan(self.avg_rate): self.avg_rate = 0.0
            self.binned_df = self._process_data()

    def _process_data(self) -> pd.DataFrame:
        unique_vals = self.ldf.select(pl.col(self.feature_var).n_unique()).collect().item()

        if unique_vals > self.max_bins:
            # Polars 0.20.0 compliant quantile calculation
            probs = np.linspace(0, 1, self.max_bins + 1).tolist()
            quant_exprs = [pl.col(self.feature_var).quantile(p).alias(f"q_{i}") for i, p in enumerate(probs)]
            breaks_row = self.ldf.select(quant_exprs).collect().row(0)

            breaks = sorted(list(set(breaks_row)))
            breaks[0], breaks[-1] = float('-inf'), float('inf')

            bin_expr = None
            labels_order = []

            for i in range(len(breaks) - 1):
                left, right = breaks[i], breaks[i+1]
                left_str = '-∞' if left == float('-inf') else str(round(left, 3))
                right_str = '∞' if right == float('inf') else str(round(right, 3))
                label = f"{left_str} - {right_str}"
                labels_order.append(label)

                condition = (pl.col(self.feature_var) > left) & (pl.col(self.feature_var) <= right)
                if i == 0:
                    condition = (pl.col(self.feature_var) >= left) & (pl.col(self.feature_var) <= right)

                if bin_expr is None:
                    bin_expr = pl.when(condition).then(pl.lit(label))
                else:
                    bin_expr = bin_expr.when(condition).then(pl.lit(label))

            bin_expr = bin_expr.otherwise(pl.lit("Other")).alias("bin")

            # Polars 0.20.0 compliant group_by
            binned = self.ldf.group_by(bin_expr).agg(
                volume=pl.len(), rate=pl.col(self.target_var).mean()
            ).collect().to_pandas()

            sort_map = {label: i for i, label in enumerate(labels_order)}
            binned['sort_key'] = binned['bin'].map(sort_map)
            binned = binned.sort_values('sort_key').drop(columns=['sort_key'])

        else:
            binned = self.ldf.group_by(self.feature_var).agg(
                volume=pl.len(), rate=pl.col(self.target_var).mean()
            ).collect().to_pandas()
            binned['bin'] = binned[self.feature_var].astype(str)
            binned = binned.sort_values('bin').drop(columns=[self.feature_var])

        return binned.fillna(0)

def filter_polars_df(ldf: pl.LazyFrame, feature_var: str, bin_label: str) -> pl.LazyFrame:
    if " - " not in bin_label:
        return ldf.filter(pl.col(feature_var).cast(pl.String) == bin_label)
    left_str, right_str = bin_label.split(" - ")
    left = float('-inf') if left_str == '-∞' else float(left_str)
    right = float('inf') if right_str == '∞' else float(right_str)
    return ldf.filter((pl.col(feature_var) > left) & (pl.col(feature_var) <= right))


# ==========================================
# 4. UNIFIED JUPYTER DASHBOARD (Controller)
# ==========================================
class XFormJupyter:
    def __init__(self, data_frame, target_cols, feature_cols):
        # Determine the backend engine automatically
        df_type_str = str(type(data_frame)).lower()

        if "pyspark" in df_type_str:
            self.engine = "spark"
            self.base_df = data_frame
        else:
            self.engine = "polars"
            # Ensure native Python df is converted to a Polars LazyFrame
            if "lazyframe" in df_type_str:
                self.base_df = data_frame
            elif "dataframe" in df_type_str and "polars" in df_type_str:
                self.base_df = data_frame.lazy()
            else:
                self.base_df = pl.from_pandas(data_frame).lazy()

        self.chart_states = {}
        self.chart_outputs = {}

        engine_label = "PySpark" if self.engine == "spark" else "Polars LazyFrame"
        self.title = widgets.HTML(f"<h2>XForm ({engine_label} Backend)</h2><hr>")

        self.target_selector = widgets.SelectMultiple(
            options=target_cols, value=[target_cols[0]] if target_cols else [], description='Targets:'
        )
        self.feature_selector = widgets.SelectMultiple(
            options=feature_cols, value=[feature_cols[0]] if feature_cols else [], description='Attributes:'
        )

        self.render_btn = widgets.Button(description="Generate Dashboard", button_style='primary')
        self.render_btn.on_click(self.build_dashboard)

        self.controls = widgets.HBox([self.target_selector, self.feature_selector, self.render_btn])
        self.dashboard_area = widgets.VBox()

        display(HTML('<script src="https://d3js.org/d3.v7.min.js"></script>'))
        display(widgets.VBox([self.title, self.controls, self.dashboard_area]))

    def build_dashboard(self, b=None):
        self.dashboard_area.children = []
        chart_widgets = []
        self.chart_outputs = {}

        for target in self.target_selector.value:
            for feature in self.feature_selector.value:
                if target == feature: continue

                chart_id = f"{target}_{feature}"
                if chart_id not in self.chart_states:
                    self.chart_states[chart_id] = {
                        "df": self.base_df,
                        "drill_path": []
                    }

                out = widgets.Output()
                self.chart_outputs[chart_id] = out
                chart_widgets.append(out)

                self.render_chart_ui(chart_id, target, feature)

        self.dashboard_area.children = chart_widgets

    def render_chart_ui(self, chart_id, target, feature):
        out = self.chart_outputs[chart_id]
        state = self.chart_states[chart_id]

        safe_id = re.sub(r'[^a-zA-Z0-9]', '_', chart_id)

        # Route processing to the correct backend engine
        if self.engine == "spark":
            processor = SparkFeatureBinner(state["df"], target, feature)
        else:
            processor = PolarsFeatureBinner(state["df"], target, feature)

        html_string = processor.get_html(container_id=safe_id)
        bins = processor.binned_df['bin'].tolist() if not processor.binned_df.empty else []

        drill_dropdown = widgets.Dropdown(options=["-- Select Bin to Drill Down --"] + bins, description='Drill:')
        reset_btn = widgets.Button(description="Reset Chart", button_style='warning')

        ui_row = widgets.HBox([drill_dropdown, reset_btn])
        if state["drill_path"]:
            path_str = ' ➔ '.join(state["drill_path"])
            ui_row = widgets.HBox([widgets.HTML(f"<b>Path:</b> {path_str}"), drill_dropdown, reset_btn])

        def on_drill_change(change):
            if change['new'] != "-- Select Bin to Drill Down --":
                if self.engine == "spark":
                    state["df"] = filter_spark_df(state["df"], feature, change['new'])
                else:
                    state["df"] = filter_polars_df(state["df"], feature, change['new'])

                state["drill_path"].append(f"{feature} ({change['new']})")
                self.render_chart_ui(chart_id, target, feature)

        def on_reset(b):
            self.chart_states[chart_id] = {"df": self.base_df, "drill_path": []}
            self.render_chart_ui(chart_id, target, feature)

        drill_dropdown.observe(on_drill_change, names='value')
        reset_btn.on_click(on_reset)

        with out:
            clear_output(wait=True)
            display(ui_row)
            display(HTML(html_string))