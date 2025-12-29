import os
import uuid
import pandas as pd

OUTPUT_DIR = "/app/output"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def save_dataframe(df: pd.DataFrame, base_name: str, kind: str = "csv") -> str:
    """
    Guarda un DataFrame como CSV o Excel y devuelve la ruta del archivo.
    """
    safe_name = base_name.replace(" ", "_").lower()
    unique_suffix = uuid.uuid4().hex[:8]

    if kind == "csv":
        file_name = f"{safe_name}_{unique_suffix}.csv"
        path = os.path.join(OUTPUT_DIR, file_name)
        df.to_csv(path, index=False)
    elif kind in ("xls", "xlsx", "excel"):
        file_name = f"{safe_name}_{unique_suffix}.xlsx"
        path = os.path.join(OUTPUT_DIR, file_name)
        df.to_excel(path, index=False)
    else:
        raise ValueError("Formato no soportado. Usa 'csv' o 'excel'.")

    return path
