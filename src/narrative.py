def generate_executive_narrative(layer_summary: dict, integrated_leads: list) -> str:
    lines = []

    # --------------------------------------------------
    # 1. Executive Summary
    # --------------------------------------------------
    total_layers = len(layer_summary)
    total_amount = sum(v["total_amount"] for v in layer_summary.values())
    total_disputed = sum(v["total_disputed"] for v in layer_summary.values())

    lines.append("EXECUTIVE SUMMARY")
    lines.append("-" * 60)
    lines.append(
        f"The analysis of bank transaction records reveals a multi-layered "
        f"financial fraud involving {total_layers} transaction layers. "
        f"A total amount of ₹{round(total_amount, 2)} was traced across the layers, "
        f"out of which ₹{round(total_disputed, 2)} remains under dispute or recovery."
    )
    lines.append(
        "The transaction patterns indicate rapid fund movement, systematic layering, "
        "and eventual cash-out through multiple banking and payment channels."
    )
    lines.append("")

    # --------------------------------------------------
    # 2. Fund Flow & Layering
    # --------------------------------------------------
    lines.append("FUND FLOW AND LAYERING ANALYSIS")
    lines.append("-" * 60)

    for layer, data in layer_summary.items():
        lines.append(
            f"Layer {layer} involved {data['total_transactions']} transactions "
            f"amounting to ₹{round(data['total_amount'], 2)}, "
            f"with disputed funds of ₹{round(data['total_disputed'], 2)}."
        )

    lines.append(
        "Early layers primarily reflect fund transfers between accounts, "
        "while deeper layers show a sharp increase in transaction count, "
        "indicating fund dispersion and laundering behavior."
    )
    lines.append("")

    # --------------------------------------------------
    # 3. Peak Activity Windows
    # --------------------------------------------------
    lines.append("PEAK LAUNDERING WINDOWS")
    lines.append("-" * 60)

    for lead in integrated_leads:
        lines.append(
            f"On {lead['time_window']}, a total of {lead['total_transactions']} transactions "
            f"were recorded involving ₹{lead['total_amount']}, "
            f"with disputed funds of ₹{lead['disputed_amount']}."
        )

    lines.append(
        "These dates represent peak activity windows where coordinated fund movement "
        "and cash-out operations were most prominent."
    )
    lines.append("")

    # --------------------------------------------------
    # 4. Exit Mechanisms
    # --------------------------------------------------
    lines.append("EXIT MECHANISMS IDENTIFIED")
    lines.append("-" * 60)

    for lead in integrated_leads:
        atm = lead["exit_channels"].get("ATM", 0)
        pos = lead["exit_channels"].get("POS", 0)

        if atm + pos > 0:
            lines.append(
                f"On {lead['time_window']}, cash-out activity was observed "
                f"through ATM withdrawals ({atm}) and POS transactions ({pos})."
            )

    lines.append(
        "The presence of ATM and POS withdrawals confirms physical cash-out "
        "and merchant-based laundering mechanisms."
    )
    lines.append("")

    # --------------------------------------------------
    # 5. Recovery vs Loss Assessment
    # --------------------------------------------------
    lines.append("RECOVERY VS LOSS ASSESSMENT")
    lines.append("-" * 60)

    loss_estimate = total_amount - total_disputed

    lines.append(
        f"Based on the disputed and traced amounts, approximately ₹{round(loss_estimate, 2)} "
        f"appears to have been successfully withdrawn or laundered."
    )
    lines.append(
        "The declining disputed amounts across deeper layers indicate that "
        "the recovery window significantly reduced as the fraud progressed."
    )
    lines.append("")

    # --------------------------------------------------
    # 6. Recommended Way Forward
    # --------------------------------------------------
    lines.append("RECOMMENDED WAY FORWARD")
    lines.append("-" * 60)

    for lead in integrated_leads:
        lines.append(
            f"For the date {lead['time_window']}, it is recommended to "
            f"{lead['recommended_action'].lower()}."
        )

    lines.append(
        "Immediate coordination with the identified banks and payment service providers, "
        "along with retrieval of CCTV footage, ATM logs, POS terminal records, "
        "and beneficiary KYC details, is essential to identify and apprehend the perpetrators."
    )

    return "\n".join(lines)
