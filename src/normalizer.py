def normalize_columns(df):
    df = df.copy()
    df.columns = df.columns.str.lower().str.strip()

    column_map = {
        "bank/fis": "bank_name",
        "bank/fis ": "bank_name",
        "bank fis": "bank_name",
        "bank name": "bank_name",
        "beneficiary bank": "bank_name",
        "beneficiary bank name": "bank_name",
        "account no": "dest_account",
        "account number": "dest_account",
        "beneficiary account no": "dest_account",
        "beneficiary account": "dest_account",
        "destination account": "dest_account",
        "account no./ (wallet /pg/pa) id": "dest_account",
        "ifsc code": "ifsc",
        "beneficiary ifsc": "ifsc",
        "txn date": "txn_date",
        "transaction date": "txn_date",
        "date of transaction": "txn_date",
        "transaction_dt": "txn_date",
        "transaction amount": "amount",
        "txn amount": "amount",
        "amount": "amount",
        "disputed amount": "disputed_amount",
        "disputed amt": "disputed_amount",
        "layer": "layer",
        "layer no": "layer",
        "layer number": "layer",
        "remarks": "remarks",
        "narration": "remarks",
        "description": "remarks"
    }

    df = df.rename(columns=column_map)
    df = df.loc[:, ~df.columns.duplicated()]

    required = [
        "txn_date",
        "amount",
        "disputed_amount",
        "bank_name",
        "ifsc",
        "layer",
        "dest_account",
        "remarks",
    ]

    def first_present(cands):
        for c in cands:
            if c in df.columns:
                return c
        return None

    synonyms = {
        "txn_date": ["txn_date", "transaction date", "txn date", "date of transaction", "transaction_dt", "date"],
        "amount": ["amount", "transaction amount", "txn amount"],
        "disputed_amount": ["disputed_amount", "disputed amount", "disputed amt"],
        "bank_name": ["bank_name", "bank/fis", "bank fis", "bank name", "beneficiary bank", "beneficiary bank name"],
        "ifsc": ["ifsc", "ifsc code", "beneficiary ifsc"],
        "layer": ["layer", "layer no", "layer number"],
        "dest_account": ["dest_account", "account no", "account number", "beneficiary account no", "beneficiary account", "destination account"],
        "remarks": ["remarks", "narration", "description", "transaction remarks"],
    }

    defaults = {
        "txn_date": pd.NaT if "pd" in globals() else None,
        "amount": 0,
        "disputed_amount": 0,
        "bank_name": "unknown",
        "ifsc": "unknown",
        "layer": 1,
        "dest_account": "unknown",
        "remarks": "",
    }

    import pandas as pd

    for col in required:
        if col not in df.columns:
            src = first_present(synonyms[col])
            if src and src != col:
                df[col] = df[src]
            else:
                df[col] = defaults[col]

    return df
