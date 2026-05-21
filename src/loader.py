import pandas as pd
import os
from typing import Union, Dict

def load_file(file_path: str) -> Union[pd.DataFrame, Dict[str, pd.DataFrame]]:
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()

    try:
        if ext == ".csv":
            df = pd.read_csv(file_path)
            if df.empty:
                raise ValueError("Uploaded CSV file is empty")
            return df
        elif ext in [".xls", ".xlsx"]:
            # Load all sheets by setting sheet_name=None
            sheets = pd.read_excel(file_path, sheet_name=None, engine="openpyxl")
            if not sheets:
                raise ValueError("Uploaded Excel file has no sheets")
            
            # Remove empty sheets
            sheets = {name: df for name, df in sheets.items() if not df.empty}
            if not sheets:
                raise ValueError("All sheets in the Excel file are empty")
            
            # If only a single sheet exists, return it directly as a DataFrame
            if len(sheets) == 1:
                return list(sheets.values())[0]
            
            return sheets
        else:
            raise ValueError("Unsupported file format. Use CSV or Excel.")
    except Exception as e:
        if isinstance(e, ValueError):
            raise e
        raise RuntimeError(f"Failed to load file: {e}")

