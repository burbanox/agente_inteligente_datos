import os
import uuid
import matplotlib.pyplot as plt
import pandas as pd

OUTPUT_DIR = "/app/output"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def dataframe_to_barplot(df: pd.DataFrame, x_col: str, y_col: str, title: str = "") -> str:
    """
    Genera un gráfico de barras a partir de un DataFrame.
    Devuelve la ruta del archivo PNG generado.
    """
    if x_col not in df.columns or y_col not in df.columns:
        raise ValueError(f"Columnas {x_col} o {y_col} no encontradas en DataFrame")

    plt.figure()
    plt.bar(df[x_col].astype(str), df[y_col])
    plt.xticks(rotation=45, ha="right")
    plt.title(title)
    plt.tight_layout()

    file_name = f"{uuid.uuid4().hex}.png"
    output_path = os.path.join(OUTPUT_DIR, file_name)
    plt.savefig(output_path)
    plt.close()
    return output_path
