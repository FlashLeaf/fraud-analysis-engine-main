"""The transaction flow report must not let spreadsheet data run as script."""
import json
import re

import pandas as pd

from src.Transaction_flow import build_transaction_flow_graph, json_for_script

HOSTILE = "</script><script>document.title='pwned'</script>"


def _case_df():
    return pd.DataFrame(
        {
            "source_account": ["111111111111", HOSTILE],
            "dest_account": [HOSTILE, "222222222222"],
            "layer": [1, 2],
            "disputed_amount": [50000.0, 25000.0],
            "txn_date": ["2026-01-05", "2026-01-06"],
        }
    )


def _embedded(html: str, name: str):
    match = re.search(rf"^const {name} = (.*);$", html, re.MULTILINE)
    assert match, f"{name} not found in report"
    return json.loads(match.group(1))


def test_json_for_script_escapes_html_and_round_trips():
    data = [{"id": HOSTILE + " & more"}]
    out = json_for_script(data)
    assert "<" not in out and ">" not in out and "&" not in out
    assert json.loads(out) == data


def test_hostile_account_number_cannot_break_out_of_script(tmp_path):
    out_file = tmp_path / "transaction_flow.html"
    build_transaction_flow_graph(_case_df(), output_file=str(out_file))
    html = out_file.read_text(encoding="utf-8")

    # The raw payload must not appear anywhere in the page.
    assert HOSTILE not in html

    # The account number still reaches the graph unchanged once parsed.
    node_ids = {n["id"] for n in _embedded(html, "ALL_NODES")}
    assert HOSTILE in node_ids
    edge_ends = {(e["from"], e["to"]) for e in _embedded(html, "ALL_EDGES")}
    assert ("111111111111", HOSTILE) in edge_ends


def test_report_has_content_security_policy(tmp_path):
    out_file = tmp_path / "transaction_flow.html"
    build_transaction_flow_graph(_case_df(), output_file=str(out_file))
    html = out_file.read_text(encoding="utf-8")
    assert 'http-equiv="Content-Security-Policy"' in html
    assert "default-src 'none'" in html
