import pandas as pd
import networkx as nx
from pyvis.network import Network


def build_transaction_flow_graph(
    df: pd.DataFrame,
    output_file="outputs/transaction_flow.html"
):
    """
    Builds an interactive transaction flow graph using DISPUTED AMOUNT.
    Nodes  : Accounts
    Edges  : Fund flow between accounts
    Weight : Disputed Amount (Fraud Amount)
    """

    required = {"dest_account", "layer", "disputed_amount"}
    if not required.issubset(df.columns):
        raise ValueError("Required columns missing for graph generation")

    # Keep only disputed transactions
    df = df[df["disputed_amount"] > 0].copy()

    # Count destination repetition
    account_counts = df["dest_account"].value_counts().to_dict()

    G = nx.DiGraph()

    previous_account = None

    for _, row in df.sort_values(["layer", "txn_date"]).iterrows():
        dest = str(row["dest_account"])
        layer = int(row["layer"])
        amount = float(row["disputed_amount"])

        # Add destination node
        if not G.has_node(dest):
            G.add_node(
                dest,
                total_occurrences=account_counts.get(dest, 1),
                layer=layer
            )

        # Add edge from previous account → current account
        if previous_account and previous_account != dest:
            G.add_edge(
                previous_account,
                dest,
                value=amount
            )

        previous_account = dest

    # Build interactive visualization
    net = Network(
        height="750px",
        width="100%",
        directed=True,
        bgcolor="#0f172a",
        font_color="white",
        notebook=False
    )

    for node, data in G.nodes(data=True):
        occurrences = data["total_occurrences"]

        size = 15 + (occurrences * 2)
        color = "#ef4444" if occurrences >= 5 else "#38bdf8"

        net.add_node(
            node,
            label=node,
            size=size,
            color=color,
            title=(
                f"Account: {node}<br>"
                f"Occurrences: {occurrences}"
            )
        )

    for src, dst, data in G.edges(data=True):
        net.add_edge(
            src,
            dst,
            value=data["value"],
            title=f"Disputed Amount: ₹{round(data['value'], 2)}"
        )

    net.write_html(output_file)
    print(f"Transaction flow graph saved at: {output_file}")

