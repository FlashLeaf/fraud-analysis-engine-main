import pandas as pd
import networkx as nx
import json
from pathlib import Path


def json_for_script(obj) -> str:
    """Serialise obj as JSON that is safe to place inside an HTML <script> block.

    json.dumps alone leaves "</script>" intact, so an account number such as
    "</script><script>...</script>" taken from an uploaded spreadsheet could end
    the script block early and run its own code in the report. Escaping <, >, &
    and the two JavaScript line separators keeps the JSON valid and identical
    once parsed, while making it impossible to break out of the block.
    """
    return (
        json.dumps(obj)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def build_transaction_flow_graph(
    df: pd.DataFrame,
    output_file: str = "outputs/transaction_flow.html",
    source_col: str = "source_account",   # set to None if you don't have this column
):
    """
    Builds a police-readable interactive transaction flow graph.

    Nodes  : Accounts  (sized by total disputed ₹, colored by layer)
    Edges  : Fund flow (thickness = disputed amount)
    Layout : Accounts are horizontally grouped by LAYER so the
             layering/structuring pattern is immediately obvious.

    Required columns : dest_account, layer, disputed_amount, txn_date
    Optional column  : source_account  (strongly recommended for accuracy)
    """

    # ── 1. Validate & clean ──────────────────────────────────────────────────
    required = {"dest_account", "layer", "disputed_amount", "txn_date"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df = df[df["disputed_amount"] > 0].copy()
    df["txn_date"] = pd.to_datetime(df["txn_date"], errors="coerce")
    df = df.sort_values(["layer", "txn_date"])

    has_source = source_col and source_col in df.columns

    # ── 2. Build directed graph ───────────────────────────────────────────────
    G = nx.DiGraph()

    # Node metadata: track total disputed amount received and layer
    node_meta: dict = {}

    def ensure_node(account: str, layer: int):
        a = str(account)
        if a not in node_meta:
            node_meta[a] = {"layer": layer, "total_received": 0.0, "total_sent": 0.0, "txn_count": 0}
        return a

    if has_source:
        # ── Accurate mode: use explicit source → dest edges ──────────────────
        for _, row in df.iterrows():
            src  = ensure_node(str(row[source_col]),      int(row["layer"]))
            dst  = ensure_node(str(row["dest_account"]),  int(row["layer"]))
            amt  = float(row["disputed_amount"])
            date = str(row["txn_date"])[:10]

            node_meta[dst]["total_received"] += amt
            node_meta[src]["total_sent"]     += amt
            node_meta[dst]["txn_count"]      += 1

            # Aggregate parallel edges
            if G.has_edge(src, dst):
                G[src][dst]["total_amount"] += amt
                G[src][dst]["txn_count"]    += 1
                G[src][dst]["dates"].append(date)
            else:
                G.add_edge(src, dst, total_amount=amt, txn_count=1, dates=[date])

    else:
        # ── Fallback: sequential chain within each layer ──────────────────────
        # NOTE: This is approximate. Provide source_account for exact flows.
        prev: dict[int, str | None] = {}
        for _, row in df.iterrows():
            layer = int(row["layer"])
            dst   = ensure_node(str(row["dest_account"]), layer)
            amt   = float(row["disputed_amount"])
            date  = str(row["txn_date"])[:10]

            node_meta[dst]["total_received"] += amt
            node_meta[dst]["txn_count"]      += 1

            src = prev.get(layer)
            if src and src != dst:
                node_meta[src]["total_sent"] += amt
                if G.has_edge(src, dst):
                    G[src][dst]["total_amount"] += amt
                    G[src][dst]["txn_count"]    += 1
                    G[src][dst]["dates"].append(date)
                else:
                    G.add_edge(src, dst, total_amount=amt, txn_count=1, dates=[date])

            prev[layer] = dst

    # ── 3. Assign x positions by layer (hierarchical layout) ─────────────────
    # Group nodes per layer → spread them vertically within each column
    layer_buckets: dict[int, list] = {}
    for node, meta in node_meta.items():
        l = meta["layer"]
        layer_buckets.setdefault(l, []).append(node)

    max_layers = max(layer_buckets.keys(), default=1)

    node_positions: dict[str, tuple] = {}
    LAYER_SPACING  = 250   # px between layers  (x axis)
    ACCOUNT_SPACING = 120  # px between accounts (y axis)

    for layer, accounts in sorted(layer_buckets.items()):
        x = (layer - 1) * LAYER_SPACING
        total_height = (len(accounts) - 1) * ACCOUNT_SPACING
        for i, acc in enumerate(accounts):
            y = -total_height / 2 + i * ACCOUNT_SPACING
            node_positions[acc] = (x, y)

    # ── 4. Color palette per layer ────────────────────────────────────────────
    LAYER_COLORS = [
        "#38bdf8",  # L1 – sky blue   (originator / placement)
        "#fb923c",  # L2 – orange     (layering / structuring)
        "#a78bfa",  # L3 – purple     (integration)
        "#34d399",  # L4 – green
        "#f472b6",  # L5 – pink
        "#facc15",  # L6 – yellow
        "#f87171",  # L7 – red
    ]

    def layer_color(layer: int) -> str:
        return LAYER_COLORS[(layer - 1) % len(LAYER_COLORS)]

    # ── 5. Normalise node sizes (log scale so big nodes don't dominate) ───────
    import math
    amounts = [m["total_received"] + m["total_sent"] for m in node_meta.values()]
    max_amt  = max(amounts) if amounts else 1
    min_size, max_size = 18, 60

    def node_size(meta: dict) -> float:
        total = meta["total_received"] + meta["total_sent"]
        if max_amt == 0:
            return min_size
        norm = math.log1p(total) / math.log1p(max_amt)
        return min_size + norm * (max_size - min_size)

    # ── 6. Normalise edge widths ──────────────────────────────────────────────
    edge_amounts = [d["total_amount"] for _, _, d in G.edges(data=True)]
    max_edge_amt = max(edge_amounts) if edge_amounts else 1
    MIN_EDGE, MAX_EDGE = 1, 12

    def edge_width(amount: float) -> float:
        norm = math.log1p(amount) / math.log1p(max_edge_amt)
        return MIN_EDGE + norm * (MAX_EDGE - MIN_EDGE)

    # ── 7. Serialise graph to JSON for vis.js ─────────────────────────────────
    nodes_js = []
    for node, meta in node_meta.items():
        color = layer_color(meta["layer"])
        size  = node_size(meta)
        nodes_js.append({
            "id":    node,
            "label": node,
            "size":  round(size, 1),
            "level": meta["layer"],
            "color": {
                "background": color,
                "border":     "#ffffff",
                "highlight":  {"background": "#ffffff", "border": color},
                "hover":      {"background": "#ffffff", "border": color},
            },
            "font":  {"color": "#ffffff", "size": 11, "face": "monospace"},
            "borderWidth": 2,
            "title": (
                f"Account {node}\n"
                f"------------------------\n"
                f"Layer: {meta['layer']}\n"
                f"Total Received: ₹{meta['total_received']:,.2f}\n"
                f"Total Sent:     ₹{meta['total_sent']:,.2f}\n"
                f"Transactions:   {meta['txn_count']}"
            ),
            "layer": meta["layer"],
        })

    edges_js = []
    for src, dst, data in G.edges(data=True):
        width = edge_width(data["total_amount"])
        edges_js.append({
            "from":  src,
            "to":    dst,
            "width": round(width, 1),
            "color": {"color": "#94a3b8", "highlight": "#ffffff", "hover": "#ffffff"},
            "arrows": {"to": {"enabled": True, "scaleFactor": 0.8}},
            "title": (
                f"{src} → {dst}\n"
                f"Total: ₹{data['total_amount']:,.2f}\n"
                f"Transactions: {data['txn_count']}\n"
                f"Dates: {', '.join(sorted(set(data['dates']))[:5])}"
                f"{'…' if data['txn_count'] > 5 else ''}"
            ),
            "total_amount": data["total_amount"],
        })

    # Legend data for the HTML
    unique_layers = sorted(layer_buckets.keys())
    legend_items  = [
        {"layer": l, "color": layer_color(l), "count": len(layer_buckets[l])}
        for l in unique_layers
    ]

    # Summary stats
    total_disputed = df["disputed_amount"].sum()
    total_accounts = len(node_meta)
    total_edges    = len(edges_js)

    # ── 8. Write HTML ─────────────────────────────────────────────────────────
    Path(output_file).parent.mkdir(parents=True, exist_ok=True)

    # Pre-build legend rows to avoid nested f-string quotes (Python < 3.12)
    legend_rows_html = ""
    for item in legend_items:
        legend_rows_html += (
            f'\n    <div class="legend-row" id="leg-{item["layer"]}" onclick="filterLayer({item["layer"]})">'
            f'\n      <div class="legend-dot" style="background:{item["color"]}"></div>'
            f'\n      <span class="legend-label">Layer {item["layer"]}</span>'
            f'\n      <span class="legend-count">{item["count"]}</span>'
            f'\n    </div>'
        )

    # Embed vis.js directly to avoid CDN/CSP blocks
    vis_js_path = Path(__file__).parent / "assets" / "vis-network.min.js"
    if vis_js_path.exists():
        with open(vis_js_path, "r", encoding="utf-8") as f:
            vis_source = f.read()
    else:
        vis_source = "/* vis.js missing */"

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Transaction Flow – Fraud Investigation</title>
<script>{vis_source}</script>
<style>
  html, body {{ width: 100%; height: 100%; margin: 0; padding: 0; }}
  body{{background:#0b1120;color:#e2e8f0;font-family:'Courier New',monospace;overflow:hidden;position:relative;}}

  /* ── Top bar ── */
  #topbar{{
    position:absolute; top:0; left:0; right:0; height:40px;
    background:#0f172a;border-bottom:1px solid #1e293b;
    padding:0 16px;display:flex;align-items:center;gap:16px;flex-wrap:wrap;z-index:10;
  }}
  #topbar h1{{font-size:14px;letter-spacing:.1em;color:#38bdf8;text-transform:uppercase;white-space:nowrap}}
  .stat-pill{{
    background:#1e293b;border:1px solid #334155;border-radius:4px;
    padding:4px 10px;font-size:11px;color:#94a3b8;white-space:nowrap
  }}
  .stat-pill span{{color:#f8fafc;font-weight:bold}}

  /* ── Controls ── */
  #controls{{
    position:absolute; top:40px; left:0; right:0; height:40px;
    background:#0f172a;border-bottom:1px solid #1e293b;
    padding:0 16px;display:flex;align-items:center;gap:12px;flex-wrap:wrap;z-index:10;
  }}
  #controls label{{font-size:11px;color:#64748b;text-transform:uppercase;letter-spacing:.05em}}
  input[type=range]{{accent-color:#38bdf8;width:100px}}
  input[type=text]{{
    background:#1e293b;border:1px solid #334155;border-radius:4px;
    color:#e2e8f0;font-family:monospace;font-size:12px;padding:4px 8px;width:160px
  }}
  input[type=text]::placeholder{{color:#475569}}
  .btn{{
    background:#1e293b;border:1px solid #334155;border-radius:4px;color:#94a3b8;
    font-family:monospace;font-size:11px;padding:4px 10px;cursor:pointer;
    text-transform:uppercase;letter-spacing:.05em;transition:all .15s
  }}
  .btn:hover{{background:#334155;color:#e2e8f0}}
  .btn.active{{background:#0ea5e9;border-color:#0ea5e9;color:#fff}}

  /* ── Main layout ── */
  #main{{position:absolute; top:80px; left:0; right:0; bottom:0; display:flex;}}
  #graph{{flex:1; height:100%; position:relative; min-height: 400px;}}
  #legend-panel{{
    width:200px; height:100%; background:#0f172a;border-left:1px solid #1e293b;
    padding:12px;overflow-y:auto;flex-shrink:0;
  }}
  #legend-panel h2{{font-size:10px;text-transform:uppercase;letter-spacing:.1em;color:#475569;margin-bottom:10px}}

  .legend-row{{display:flex;align-items:center;gap:8px;margin-bottom:8px;cursor:pointer;padding:4px 6px;border-radius:4px;transition:background .1s}}
  .legend-row:hover{{background:#1e293b}}
  .legend-row.dimmed{{opacity:.35}}
  .legend-dot{{width:12px;height:12px;border-radius:50%;flex-shrink:0}}
  .legend-label{{font-size:11px;color:#94a3b8;flex:1}}
  .legend-count{{font-size:10px;color:#475569}}

  .legend-divider{{border:none;border-top:1px solid #1e293b;margin:10px 0}}

  .size-legend{{margin-bottom:6px}}
  .size-legend-row{{display:flex;align-items:center;gap:8px;margin-bottom:6px}}
  .size-dot{{border-radius:50%;background:#64748b;flex-shrink:0}}
  .size-label{{font-size:10px;color:#64748b}}

  /* ── Tooltip override ── */
  .vis-tooltip{{
    background:#0f172a !important;border:1px solid #334155 !important;
    color:#e2e8f0 !important;font-family:monospace !important;font-size:12px !important;
    border-radius:6px !important;box-shadow:0 4px 20px rgba(0,0,0,.5) !important
  }}

  /* ── Highlight state ── */
  #search-info{{font-size:11px;color:#38bdf8;white-space:nowrap}}
</style>
</head>
<body>

<!-- ── Top bar ── -->
<div id="topbar">
  <h1>🔍 Transaction Flow · Fraud Investigation</h1>
  <div class="stat-pill">Accounts <span id="s-accounts">{total_accounts}</span></div>
  <div class="stat-pill">Flows <span id="s-flows">{total_edges}</span></div>
  <div class="stat-pill">Total Disputed <span id="s-total">₹{total_disputed:,.2f}</span></div>
  <div class="stat-pill">Layers <span>{len(unique_layers)}</span></div>
</div>

<!-- ── Controls ── -->
<div id="controls">
  <label>Search account</label>
  <input type="text" id="search" placeholder="e.g. 9876543210">
  <span id="search-info"></span>

  <label style="margin-left:8px">Min flow ₹</label>
  <input type="range" id="edge-filter" min="0" max="100" value="0">
  <span id="edge-val" style="font-size:11px;color:#94a3b8;min-width:60px">₹0</span>

  <button class="btn" onclick="resetView()">Reset View</button>
  <button class="btn" id="physics-btn" onclick="togglePhysics()">Physics: OFF</button>
</div>

<!-- ── Main area ── -->
<div id="main">
  <div id="graph"></div>

  <div id="legend-panel">
    <h2>Layer Legend</h2>
    {legend_rows_html}

    <hr class="legend-divider">
    <h2>Node Size = ₹ Flow</h2>
    <div class="size-legend">
      <div class="size-legend-row"><div class="size-dot" style="width:20px;height:20px"></div><span class="size-label">High value</span></div>
      <div class="size-legend-row"><div class="size-dot" style="width:12px;height:12px"></div><span class="size-label">Med value</span></div>
      <div class="size-legend-row"><div class="size-dot" style="width:6px;height:6px"></div><span class="size-label">Low value</span></div>
    </div>

    <hr class="legend-divider">
    <h2>Edge Width = ₹ Amount</h2>
    <svg width="160" height="40">
      <line x1="10" y1="10" x2="150" y2="10" stroke="#94a3b8" stroke-width="1"/>
      <line x1="10" y1="25" x2="150" y2="25" stroke="#94a3b8" stroke-width="4"/>
      <line x1="10" y1="38" x2="150" y2="38" stroke="#94a3b8" stroke-width="8"/>
      <text x="10" y="22" fill="#475569" font-size="8" font-family="monospace">low</text>
      <text x="10" y="37" fill="#475569" font-size="8" font-family="monospace">high</text>
    </svg>

    <hr class="legend-divider">
    <h2>Interaction</h2>
    <p style="font-size:10px;color:#475569;line-height:1.6">
      Click node → highlight connections<br>
      Hover → see details<br>
      Scroll → zoom<br>
      Drag → pan<br>
      Use search to isolate an account
    </p>
  </div>
</div>

<script>
window.onerror = function(msg, url, lineNo, columnNo, error) {{
  const box = document.createElement("div");
  box.style.cssText = "color:red; padding:20px; font-family:monospace; z-index:9999; position:relative; background:#1e293b;";
  box.textContent = "JavaScript error: " + msg + " (line " + lineNo + ")";
  document.getElementById("graph").replaceChildren(box);
  return false;
}};

const ALL_NODES = {json_for_script(nodes_js)};
const ALL_EDGES = {json_for_script(edges_js)};
const MAX_EDGE_AMT = {max_edge_amt};

let nodesDS, edgesDS, network;

function initGraph() {{
  nodesDS = new vis.DataSet(ALL_NODES);
  edgesDS = new vis.DataSet(ALL_EDGES.map((e,i) => ({{...e, id:i}})));

const options = {{
  layout: {{
    hierarchical: {{
      enabled: true,
      direction: "LR",
      sortMethod: "directed",
      nodeSpacing: 150,
      levelSeparation: 300
    }}
  }},
  physics: {{ 
    enabled: true,
    hierarchicalRepulsion: {{ nodeDistance: 150 }}
  }},
  interaction: {{
    hover: true,
    tooltipDelay: 100,
    navigationButtons: false,
    keyboard: {{ enabled: true }}
  }},
  nodes: {{ shape: "dot", borderWidth: 2, shadow: {{ enabled:true, size:8, color:"rgba(0,0,0,.6)" }} }},
  edges: {{ smooth: {{ type:"cubicBezier", forceDirection:"horizontal", roundness:0.4 }}, shadow: false }},
}};

const container = document.getElementById("graph");
const network = new vis.Network(container, {{ nodes: nodesDS, edges: edgesDS }}, options);

// ── Highlight on click ────────────────────────────────────────────────────
network.on("click", function(params) {{
  if (params.nodes.length === 0) {{ clearHighlight(); return; }}
  const nodeId = params.nodes[0];
  highlightNode(nodeId);
}});

function highlightNode(nodeId) {{
  const connected = new Set([nodeId]);
  edgesDS.get().forEach(e => {{
    if (e.from === nodeId) connected.add(e.to);
    if (e.to   === nodeId) connected.add(e.from);
  }});
  nodesDS.update(nodesDS.get().map(n => ({{
    id: n.id,
    opacity: connected.has(n.id) ? 1 : 0.12
  }})));
  edgesDS.update(edgesDS.get().map(e => ({{
    id: e.id,
    color: {{
      color: (e.from===nodeId||e.to===nodeId) ? "#ffffff" : "rgba(100,100,100,.08)",
      highlight:"#ffffff", hover:"#ffffff"
    }}
  }})));
}}

function clearHighlight() {{
  nodesDS.update(nodesDS.get().map(n => ({{ id:n.id, opacity:1 }})));
  edgesDS.update(edgesDS.get().map(e => ({{ id:e.id, color:{{ color:"#94a3b8", highlight:"#ffffff", hover:"#ffffff" }} }})));
  document.getElementById("search-info").textContent = "";
}}

// ── Search ────────────────────────────────────────────────────────────────
document.getElementById("search").addEventListener("input", function() {{
  const q = this.value.trim().toLowerCase();
  if (!q) {{ clearHighlight(); return; }}
  const matches = nodesDS.get().filter(n => n.id.toString().toLowerCase().includes(q));
  if (matches.length === 0) {{
    document.getElementById("search-info").textContent = "No match";
    clearHighlight(); return;
  }}
  document.getElementById("search-info").textContent = matches.length + " found";
  if (matches.length === 1) {{
    network.focus(matches[0].id, {{ scale:1.4, animation:{{ duration:600, easingFunction:"easeInOutQuad" }} }});
    highlightNode(matches[0].id);
  }} else {{
    const highlighted = new Set(matches.map(n=>n.id));
    nodesDS.update(nodesDS.get().map(n => ({{ id:n.id, opacity: highlighted.has(n.id)?1:0.1 }})));
  }}
}});

// ── Edge amount filter ────────────────────────────────────────────────────
const slider = document.getElementById("edge-filter");
const edgeVal = document.getElementById("edge-val");
slider.addEventListener("input", function() {{
  const pct   = this.value / 100;
  const minAmt = pct * MAX_EDGE_AMT;
  edgeVal.textContent = "₹" + Math.round(minAmt).toLocaleString("en-IN");
  edgesDS.update(edgesDS.get().map(e => ({{
    id: e.id,
    hidden: e.total_amount < minAmt
  }})));
}});

// ── Layer filter ──────────────────────────────────────────────────────────
const activeLayerFilters = new Set();
window.filterLayer = function(layer) {{
  const el = document.getElementById("leg-" + layer);
  if (activeLayerFilters.has(layer)) {{
    activeLayerFilters.delete(layer);
    el.classList.remove("dimmed");
  }} else {{
    activeLayerFilters.add(layer);
    el.classList.add("dimmed");
  }}
  nodesDS.update(nodesDS.get().map(n => ({{
    id: n.id,
    hidden: activeLayerFilters.has(n.layer)
  }})));
}};

// ── Physics toggle ────────────────────────────────────────────────────────
let physicsOn = false;
window.togglePhysics = function() {{
  physicsOn = !physicsOn;
  network.setOptions({{ physics: {{ enabled: physicsOn }} }});
  const btn = document.getElementById("physics-btn");
  btn.textContent = "Physics: " + (physicsOn ? "ON" : "OFF");
  btn.classList.toggle("active", physicsOn);
}};

// ── Reset ─────────────────────────────────────────────────────────────────
window.resetView = function() {{
  clearHighlight();
  slider.value = 0;
  edgeVal.textContent = "₹0";
  edgesDS.update(edgesDS.get().map(e => ({{ id:e.id, hidden:false }})));
  activeLayerFilters.clear();
  nodesDS.update(nodesDS.get().map(n => ({{ id:n.id, hidden:false }})));
  document.querySelectorAll(".legend-row").forEach(r => r.classList.remove("dimmed"));
  document.getElementById("search").value = "";
  document.getElementById("search-info").textContent = "";
  network.fit({{ animation:{{ duration:800, easingFunction:"easeInOutQuad" }} }});
}};

// ── Fit on load ───────────────────────────────────────────────────────────
  const doFit = () => {{
    if (!network) return;
    network.setSize("100%", "100%");
    network.redraw();
    network.fit({{ animation:{{ duration:600, easingFunction:"easeInOutQuad" }} }});
  }};
  network.once("afterDrawing", doFit);
  setTimeout(doFit, 100);
  setTimeout(doFit, 500);
  setTimeout(doFit, 1000);
  window.addEventListener("resize", doFit);

}} // end initGraph()

// Initialize instantly since script is embedded
initGraph();
</script>
</body>
</html>"""

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"[SUCCESS] Transaction flow graph saved -> {output_file}")
    print(f"    Nodes: {total_accounts}  |  Edges: {total_edges}  |  Total disputed: INR {total_disputed:,.2f}")
