from typing import TypedDict, Literal, Optional
import textwrap
import pandas as pd

from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI

from app.config import OPENAI_API_KEY, MODEL_NAME
from app.tools.sql_tool import run_sql_query
from app.tools.viz_tool import dataframe_to_barplot
from app.tools.file_tool import save_dataframe


class AgentState(TypedDict):
    user_message: str
    sql_query: Optional[str]
    action: Optional[Literal["tabla", "grafico", "csv", "excel", "texto"]]
    result_df: Optional[pd.DataFrame]
    output_message: Optional[str]
    generated_file: Optional[str]


def _llm():
    return ChatOpenAI(
        api_key=OPENAI_API_KEY,
        model=MODEL_NAME,
        temperature=0.2,
    )


def plan_node(state: AgentState) -> AgentState:
    """
    Decide:
    - Qué SQL ejecutar
    - Qué tipo de salida: tabla, gráfico, csv, excel o solo texto
    """
    llm = _llm()
    system_prompt = textwrap.dedent("""
        Eres un asistente para análisis de ventas con acceso a una base de datos SQL.
        Tabla principal: ventas(id, vendedor, sede, producto, cantidad, precio, fecha).

        Tareas:
        1. A partir de una pregunta en lenguaje natural, decide:
           - La consulta SQL adecuada (usa SQL estándar para Postgres).
           - El tipo de salida:
             * "tabla": cuando el usuario quiere ver datos o un "top" pero NO pidió explícitamente un gráfico.
             * "grafico": SOLO si el usuario menciona explícitamente cosas como
               "gráfico", "grafica", "gráfico de barras", "visualízalo", "visual".
             * "csv": cuando quiere guardar en CSV (por ejemplo "guarda en csv", "exporta a csv").
             * "excel": cuando quiere guardar en Excel.
             * "texto": cuando solo quiere una respuesta textual simple sin tabla detallada.

        2. Regla importante:
           - SI EL USUARIO NO DICE "gráfico", "gráfica", "barras" o palabras similares,
             NO uses "grafico". En esos casos prefiere "tabla" o "texto".

        3. Devuelve tu respuesta en JSON con las claves:
           - sql_query: string o null si no hace falta.
           - action: una de ["tabla", "grafico", "csv", "excel", "texto"].

        IMPORTANTE:
        - Para valores monetarios, puedes usar SUM(cantidad*precio) como total_ventas.
        - No inventes columnas que no existen.
    """)

    user_message = state["user_message"]

    msg = llm.invoke(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ]
    )

    import json
    # Intentamos parsear como JSON
    content = msg.content
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        # fallback super simple
        data = {
            "sql_query": None,
            "action": "texto",
        }

    state["sql_query"] = data.get("sql_query")
    state["action"] = data.get("action")
    return state


def run_sql_node(state: AgentState) -> AgentState:
    sql = state.get("sql_query")
    if not sql:
        state["result_df"] = None
        return state

    df = run_sql_query(sql)
    state["result_df"] = df
    return state


def postprocess_node(state: AgentState) -> AgentState:
    action = state.get("action")
    df = state.get("result_df")
    user_message = state["user_message"]

    # Sin datos para acciones que dependen de consulta
    if action in ("tabla", "grafico", "csv", "excel") and (df is None or df.empty):
        state["output_message"] = "No se obtuvieron resultados de la consulta."
        return state

    # TABLA: siempre explicación contextual + tabla
    if action == "tabla":
        llm = _llm()
        summary_prompt = f"""
        Explica en lenguaje natural estos resultados de ventas para responder al usuario.

        Pregunta del usuario:
        {user_message}

        Datos (primeras filas de la tabla):
        {df.head().to_markdown(index=False)}

        Requisitos:
        - Responde en español.
        - Sé claro y breve (2–4 frases).
        - Si hay montos de dinero (por ejemplo total_ventas), indícalos en pesos colombianos.
        - Menciona explícitamente qué significa el dato principal
          (por ejemplo: "En total se han vendido X pesos en Bogotá").
        """
        msg = llm.invoke(summary_prompt)

        tabla = df.head().to_markdown(index=False)
        state["output_message"] = (
            msg.content
            + "\n\nTabla (primeras filas):\n\n"
            + tabla
        )
        return state

    # GRAFICO: explicación contextual + ruta del gráfico
    if action == "grafico":
        llm = _llm()
        prompt = f"""
        Tengo el siguiente DataFrame con columnas: {list(df.columns)}.
        El usuario preguntó: "{user_message}".

        Decide qué columna usar para el eje X y cuál para el eje Y en un gráfico de barras.
        - Elige una columna categórica (por ejemplo "producto" o "vendedor") para X.
        - Elige una columna numérica (por ejemplo "total_vendido" o "total_ventas") para Y.

        Responde en JSON: {{"x_col": "...", "y_col": "..."}} sin nada más.
        """
        msg = llm.invoke(prompt)
        import json
        try:
            cols = json.loads(msg.content)
            x_col = cols["x_col"]
            y_col = cols["y_col"]
        except Exception:
            # fallback: tomamos 1ª columna no numérica y 1ª numérica
            x_col = None
            y_col = None
            for c in df.columns:
                if df[c].dtype == "object" and x_col is None:
                    x_col = c
                elif df[c].dtype != "object" and y_col is None:
                    y_col = c

        img_path = dataframe_to_barplot(df, x_col, y_col, title=user_message)
        state["generated_file"] = img_path

        # Explicación contextual de los datos + mención del gráfico
        summary_prompt = f"""
        Resume y explica estos datos de ventas para responder al usuario
        y menciona que se generó un gráfico de barras.

        Pregunta del usuario:
        {user_message}

        Datos (primeras filas):
        {df.head().to_markdown(index=False)}

        Requisitos:
        - Responde en español.
        - Deja claro el dato principal (top de productos, vendedor con más ventas, etc.).
        - Si hay montos de dinero, menciona los valores en pesos colombianos.
        - Indica que el gráfico de barras contiene la misma información de forma visual.
        """
        summary_msg = llm.invoke(summary_prompt)
        state["output_message"] = (
            summary_msg.content
            + f"\n\n(Gráfico de barras generado en: {img_path})"
        )
        return state

    # CSV / EXCEL: guardar archivo + explicación contextual
    if action in ("csv", "excel"):
        kind = "csv" if action == "csv" else "excel"
        path = save_dataframe(df, base_name="ventas", kind=kind)
        state["generated_file"] = path

        llm = _llm()
        summary_prompt = f"""
        Explica en lenguaje natural qué información se ha guardado en un archivo de ventas.

        Pregunta del usuario:
        {user_message}

        Datos que se han exportado (primeras filas):
        {df.head().to_markdown(index=False)}

        Requisitos:
        - Responde en español.
        - Resume qué contiene el archivo (por ejemplo ventas por vendedor, por sede, por producto, etc.).
        - Si hay montos de dinero, menciona que son valores en pesos colombianos.
        - Indica que el usuario puede abrir el archivo para ver el detalle completo.
        """
        msg = llm.invoke(summary_prompt)

        state["output_message"] = (
            msg.content
            + f"\n\nArchivo generado en: {path}"
        )
        return state

    # TEXTO: siempre respuesta contextual en lenguaje natural, sin tablas
    if action == "texto" or action is None:
        if df is None or df.empty:
            state["output_message"] = "No encontré datos para esa consulta."
            return state

        llm = _llm()
        summary_prompt = f"""
        A partir de estos datos de ventas, responde a la pregunta del usuario
        con una explicación clara en lenguaje natural.

        Pregunta del usuario:
        {user_message}

        Datos (primeras filas):
        {df.head().to_markdown(index=False)}

        Requisitos:
        - Responde en español.
        - Deja muy claro el dato principal que responde la pregunta (por ejemplo:
          total de ventas, vendedor con mayores ventas, producto más vendido, etc.).
        - Si se trata de dinero, menciona el valor en pesos colombianos.
        - No devuelvas tablas ni código, solo texto.
        - Sé conciso (2–4 frases).
        """
        msg = llm.invoke(summary_prompt)
        state["output_message"] = msg.content
        return state

    # fallback
    state["output_message"] = "No entendí qué acción realizar."
    return state


def build_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("plan", plan_node)
    workflow.add_node("run_sql", run_sql_node)
    workflow.add_node("postprocess", postprocess_node)

    workflow.set_entry_point("plan")
    workflow.add_edge("plan", "run_sql")
    workflow.add_edge("run_sql", "postprocess")
    workflow.add_edge("postprocess", END)

    return workflow.compile()
