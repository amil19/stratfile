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

                    d3.select("#chart-container").selectAll("svg").remove();
                    d3.select("#table-container").selectAll("svg").remove();

                    // --- 1. CHART GENERATION ---
                    // const margin = {top: 70, right: 60, bottom: 80, left: 60},
                    //       width = 700 - margin.left - margin.right,
                    //       height = 400 - margin.top - margin.bottom;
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
                    svg.append("text").attr("class", "title").attr("x", width/2).attr("y", -35).text("ATTRIBUTE: " + featureVar);
                    svg.append("text").attr("class", "axis-label").attr("x", 0).attr("y", -10).style("text-anchor", "middle").text("Volume");
                    svg.append("text").attr("class", "axis-label").attr("x", width).attr("y", -10).style("text-anchor", "middle").text("Target Rate");


                    // --- 2. SVG TABLE GENERATION (Great Tables Style) ---
                    const tMargin = {top: 20, right: 10, bottom: 20, left: 10};
                    const rowHeight = 35;
                    const colWidths = [180, 90, 110]; // Defines widths for Bin, Volume, Rate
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

                    // Table Titles
                    tGroup.append("text").attr("class", "t-title").attr("x", centerX).attr("y", 20).text(featureVar);
                    tGroup.append("text").attr("class", "t-sub").attr("x", centerX).attr("y", 40).text("Metrics");
                    tGroup.append("line").attr("class", "border-dark").attr("x1", 0).attr("x2", tWidth).attr("y1", 50).attr("y2", 50);

                    // Headers
                    const xPos = [colWidths[0]/2, colWidths[0] + colWidths[1]/2, colWidths[0] + colWidths[1] + colWidths[2]/2];
                    tGroup.append("text").attr("class", "t-header").attr("x", xPos[0]).attr("y", 75).text("Attribute Range");
                    tGroup.append("text").attr("class", "t-header").attr("x", xPos[1]).attr("y", 75).text("Volume");
                    tGroup.append("text").attr("class", "t-header").attr("x", xPos[2]).attr("y", 75).text("Target Rate");
                    tGroup.append("line").attr("class", "border-dark").attr("x1", 0).attr("x2", tWidth).attr("y1", 85).attr("y2", 85);

                    // Color Scale anchored to Average
                    const minRate = Math.min(d3.min(data, d => d.rate), avgRate);
                    const maxRate = Math.max(d3.max(data, d => d.rate), avgRate);
                    // Add tiny padding to domain bounds to prevent zero-range errors if min == max == avg
                    const colorScale = d3.scaleLinear()
                        .domain([minRate - 0.001, avgRate, maxRate + 0.001])
                        .range(["#90ee90", "#ffffff", "#ffb6c1"]);

                    // Rows
                    data.forEach((d, i) => {
                        const yTop = 85 + (i * rowHeight);
                        const yText = yTop + (rowHeight / 2) + 5; 

                        // Background gradient for Target Rate Column
                        tGroup.append("rect")
                            .attr("x", colWidths[0] + colWidths[1])
                            .attr("y", yTop)
                            .attr("width", colWidths[2])
                            .attr("height", rowHeight)
                            .attr("fill", colorScale(d.rate));

                        tGroup.append("line").attr("class", "border").attr("x1", 0).attr("x2", tWidth).attr("y1", yTop + rowHeight).attr("y2", yTop + rowHeight);

                        tGroup.append("text").attr("class", "t-col1").attr("x", xPos[0]).attr("y", yText).text(d.bin);
                        tGroup.append("text").attr("class", "t-col2").attr("x", xPos[1]).attr("y", yText).text(d.volume);
                        tGroup.append("text").attr("class", "t-col2").attr("x", xPos[2]).attr("y", yText).text(d3.format(".0%")(d.rate)); // Whole percentage format
                    });

                    setTimeout(() => { sendToStreamlit("streamlit:setFrameHeight", {height: document.body.scrollHeight + 30}); }, 100);
                });

                // --- 3. EXPORT LOGIC ---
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

                document.getElementById("export-chart").addEventListener("click", function() {
                    downloadSVG("#chart-container", "Interactive_Chart.svg");
                });

                document.getElementById("export-table").addEventListener("click", function() {
                    downloadSVG("#table-container", "Interactive_Table.svg");
                });

                window.addEventListener("load", function() {
                    sendToStreamlit("streamlit:componentReady", {apiVersion: 1});
                });
            </script>
        </body>
        </html>
        """

# html_content = """
#         <!DOCTYPE html>
#         <html>
#         <head>
#             <meta charset="utf-8">
#             <link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;700&family=Oswald:wght@400&display=swap" rel="stylesheet">
#             <script src="https://d3js.org/d3.v7.min.js"></script>
#             <style>
#                 body { font-family: 'Open Sans', sans-serif; display: flex; align-items: flex-start; margin: 0; padding: 10px; overflow: hidden; }
                
#                 /* Added position: relative to table so the export button anchors to it */
#                 #chart-container { flex: 3; position: relative; }
#                 #table-container { flex: 1; margin-left: 20px; margin-top: 40px; overflow-x: auto; position: relative; }
                
#                 .bar { fill: #D1DEEC; cursor: pointer; transition: fill 0.2s; }
#                 .bar:hover { fill: #4076A6; }
#                 .line { fill: none; stroke: #D93636; stroke-width: 2.5px; }
#                 .avg-line { stroke: #F48B24; stroke-width: 2px; stroke-dasharray: 5,5; }
                
#                 .axis-label { font-family: 'Open Sans', sans-serif; font-weight: bold; font-size: 12px; }
#                 .title { font-family: 'Oswald', sans-serif; font-size: 24px; font-weight: normal; text-anchor: middle; }
#                 .tick text { font-size: 14px; font-family: 'Open Sans', sans-serif; }
                
#                 table { width: 100%; border-collapse: collapse; font-size: 12px; text-align: center; }
#                 th { border-bottom: 2px solid #ddd; padding: 8px; font-weight: bold; }
#                 td { padding: 8px; border-bottom: 1px solid #eee; }

#                 /* NEW: Styling for the export buttons */
#                 /* Perfectly mimics Streamlit's native secondary button */
#                 .export-btn {
#                     position: absolute;
#                     top: 750px;
#                     right: 10px;
#                     font-family: "Source Sans Pro", sans-serif;
#                     font-size: 16px; /* Streamlit default button size */
#                     font-weight: 400;
#                     color: rgb(49, 51, 63);
#                     background-color: #ffffff;
#                     border: 1px solid rgba(49, 51, 63, 0.2);
#                     border-radius: 0.5rem;
#                     padding: 0.25rem 0.75rem;
#                     cursor: pointer;
#                     z-index: 10;
#                     transition: border-color 0.15s, color 0.15s;
#                     box-shadow: none;
#                 }

#                 /* Streamlit's signature pink/red hover effect */
#                 .export-btn:hover {
#                     border-color: rgb(255, 75, 75);
#                     color: rgb(255, 75, 75);
#                 }
#             </style>
#         </head>
#         <body>
#             <div id="chart-container">
#                 <button id="export-chart" class="export-btn">💾 Export SVG</button>
#             </div>
#             <div id="table-container">
#                 <button id="export-table" class="export-btn">📋 Copy Table for PPT</button>
#             </div>

#             <script>
#                 function sendToStreamlit(type, payload) {
#                     window.parent.postMessage({
#                         isStreamlitMessage: true,
#                         type: type,
#                         ...payload
#                     }, "*");
#                 }

#                 window.addEventListener("message", function(event) {
#                     if (event.data.type !== "streamlit:render") return;
                    
#                     const args = event.data.args;
#                     const data = args.data;
#                     const avgRate = args.avg_rate;
#                     const featureVar = args.feature_var.toUpperCase();

#                     // Clear previous renders (but keep the buttons)
#                     d3.select("#chart-container").selectAll("svg").remove();
#                     d3.select("#table-container").selectAll("table").remove();

#                     // const margin = {top: 70, right: 60, bottom: 80, left: 60},
#                     //     width = 700 - margin.left - margin.right,
#                     //     height = 400 - margin.top - margin.bottom;
#                     const chartDiv = document.getElementById("chart-container");
#                     const margin = {top: 70, right: 60, bottom: 80, left: 60},
#                         width = chartDiv.clientWidth - margin.left - margin.right,
#                         height = 750 - margin.top - margin.bottom; // Bumped height up slightly so it doesn't look squished when widened


#                     const svg = d3.select("#chart-container").append("svg")
#                         // Adding standard XML namespaces required for valid SVG file exports
#                         .attr("xmlns", "http://www.w3.org/2000/svg")
#                         .attr("width", width + margin.left + margin.right)
#                         .attr("height", height + margin.top + margin.bottom)
#                         .append("g")
#                         .attr("transform", "translate(" + margin.left + "," + margin.top + ")");

#                     // --- Embed Styles directly into the SVG for PPT export ---
#                     // PowerPoint ignores external CSS sheets, so we must embed the font/styling directly in the SVG node
#                     svg.append("style").text(`
#                         @import url('https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;700&family=Oswald:wght@400&display=swap');
#                         .axis-label { font-family: 'Open Sans', sans-serif; font-weight: bold; font-size: 12px; }
#                         .title { font-family: 'Oswald', sans-serif; font-size: 24px; font-weight: normal; text-anchor: middle; }
#                         .tick text { font-size: 14px; font-family: 'Open Sans', sans-serif; }
#                         path.domain { stroke: #000; fill: none; }
#                         .tick line { stroke: #000; }
#                     `);

#                     const x = d3.scaleBand().domain(data.map(d => d.bin)).range([0, width]).padding(0.2);
#                     const yVolume = d3.scaleLinear().domain([0, d3.max(data, d => d.volume) * 1.1]).range([height, 0]);
#                     const yRate = d3.scaleLinear().domain([0, d3.max([d3.max(data, d => d.rate), avgRate]) * 1.2]).range([height, 0]);

#                     svg.append("g")
#                         .attr("transform", "translate(0," + height + ")")
#                         .call(d3.axisBottom(x))
#                         .selectAll(".tick text")
#                         .call(function(textSelection) {
#                             textSelection.each(function(d) {
#                                 const el = d3.select(this);
#                                 const parts = d.split(" - "); 
#                                 el.text(""); 
                                
#                                 if (parts.length === 2) {
#                                     el.append("tspan").attr("x", 0).attr("dy", "0.71em").text(parts[0]);
#                                     el.append("tspan").attr("x", 0).attr("dy", "1.1em").text("- " + parts[1]);
#                                 } else {
#                                     el.append("tspan").attr("x", 0).attr("dy", "0.71em").text(d);
#                                 }
#                             });
#                         });

#                     svg.append("g").call(d3.axisLeft(yVolume));
#                     svg.append("g")
#                         .attr("transform", "translate(" + width + ",0)")
#                         .call(d3.axisRight(yRate).tickFormat(d3.format(".0%")));

#                     svg.selectAll(".bar")
#                         .data(data)
#                         .enter().append("rect")
#                         .attr("class", "bar")
#                         .attr("x", d => x(d.bin))
#                         .attr("width", x.bandwidth())
#                         .attr("y", height) 
#                         .attr("height", 0) 
#                         .style("fill", "#D1DEEC") // Inline styles help with SVG export
#                         .on("click", function(event, d) {
#                             sendToStreamlit("streamlit:setComponentValue", {value: d.bin});
#                         })
#                         .transition() 
#                         .duration(800)
#                         .attr("y", d => yVolume(d.volume))
#                         .attr("height", d => height - yVolume(d.volume));

#                     const line = d3.line()
#                         .x(d => x(d.bin) + x.bandwidth() / 2)
#                         .y(d => yRate(d.rate));

#                     const path = svg.append("path")
#                         .datum(data)
#                         .attr("class", "line")
#                         .attr("d", line)
#                         .style("fill", "none")
#                         .style("stroke", "#D93636")
#                         .style("stroke-width", "2.5px");

#                     const totalLength = path.node().getTotalLength();
#                     path.attr("stroke-dasharray", totalLength + " " + totalLength)
#                         .attr("stroke-dashoffset", totalLength)
#                         .transition().duration(1000).ease(d3.easeCubicOut).attr("stroke-dashoffset", 0);

#                     svg.append("line")
#                         .attr("class", "avg-line")
#                         .attr("x1", 0).attr("x2", width)
#                         .attr("y1", yRate(avgRate)).attr("y2", yRate(avgRate))
#                         .style("stroke", "#F48B24")
#                         .style("stroke-width", "2px")
#                         .style("stroke-dasharray", "5,5");
                        
#                     svg.append("text").attr("x", width).attr("y", yRate(avgRate) - 5).attr("fill", "#F48B24").style("text-anchor", "end").style("font-size", "10px").style("font-family", "'Open Sans', sans-serif").text("Average Target Rate");

#                     svg.append("text").attr("class", "title").attr("x", width/2).attr("y", -35).text("ATTRIBUTE: " + featureVar);
                    
#                     svg.append("text").attr("class", "axis-label").attr("x", 0).attr("y", -10).style("text-anchor", "middle").text("Volume");
#                     svg.append("text").attr("class", "axis-label").attr("x", width).attr("y", -10).style("text-anchor", "middle").text("Target Rate");

#                     // --- TABLE GENERATION ---
#                     const tableContainer = d3.select("#table-container");
#                     const table = tableContainer.append("table").attr("id", "data-table"); // Gave the table an ID
#                     table.append("thead").append("tr").selectAll("th").data(["Bin Range", "Volume", "Target Rate"]).enter().append("th").text(d => d);

#                     const rateExtent = d3.extent(data, d => d.rate);
#                     const colorScale = d3.scaleLinear()
#                         .domain([rateExtent[0] || 0, ((rateExtent[0] || 0)+(rateExtent[1] || 1))/2, rateExtent[1] || 1])
#                         .range(["#90ee90", "#ffffff", "#ffb6c1"]);

#                     const rows = table.append("tbody").selectAll("tr").data(data).enter().append("tr");
#                     rows.append("td").text(d => d.bin);
#                     rows.append("td").text(d => d.volume);
#                     rows.append("td").style("background-color", d => colorScale(d.rate)).text(d => d3.format(".1%")(d.rate));

#                     setTimeout(() => { sendToStreamlit("streamlit:setFrameHeight", {height: document.body.scrollHeight + 20}); }, 100);
#                 });

#                 // --- NEW EXPORT LOGIC ---
                
#                 // 1. Export SVG Logic
#                 document.getElementById("export-chart").addEventListener("click", function() {
#                     const svgNode = document.querySelector("#chart-container svg");
#                     const serializer = new XMLSerializer();
#                     let source = serializer.serializeToString(svgNode);
                    
#                     // Add XML declaration
#                     source = '<?xml version="1.0" standalone="no"?>\\r\\n' + source;
                    
#                     // Create download link
#                     const url = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(source);
#                     const a = document.createElement("a");
#                     a.href = url;
#                     a.download = "Interactive_Chart.svg";
#                     document.body.appendChild(a);
#                     a.click();
#                     document.body.removeChild(a);
#                 });

#                 // 2. Copy Table Rich Text Logic
#                 document.getElementById("export-table").addEventListener("click", function() {
#                     const table = document.getElementById("data-table");
#                     const range = document.createRange();
#                     range.selectNode(table);
#                     window.getSelection().removeAllRanges();
#                     window.getSelection().addRange(range);
                    
#                     try {
#                         document.execCommand('copy');
                        
#                         // Temporary visual feedback
#                         const btn = document.getElementById("export-table");
#                         const originalText = btn.innerText;
#                         btn.innerText = "✅ Copied!";
#                         setTimeout(() => btn.innerText = originalText, 2000);
                        
#                     } catch (err) {
#                         alert("Oops, unable to copy. Your browser might be blocking it.");
#                     }
                    
#                     window.getSelection().removeAllRanges();
#                 });

#                 window.addEventListener("load", function() {
#                     sendToStreamlit("streamlit:componentReady", {apiVersion: 1});
#                 });
#             </script>
#         </body>
#         </html>
#         """