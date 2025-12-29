# 🧠 Agente de análisis de ventas con LangGraph + Docker

Este proyecto implementa un **agente inteligente** para analizar datos de ventas
utilizando:

- **LangGraph** como framework de agentes.
- Una base de datos **PostgreSQL** con la tabla `ventas`.
- Herramientas para:
  - Ejecutar consultas SQL.
  - Generar gráficos (Matplotlib).
  - Exportar resultados a CSV/Excel.
- Todo empaquetado en **Docker** con `docker-compose`.

---

## 🧩 Objetivo

El agente debe ser capaz de:

- Recibir **preguntas en lenguaje natural** sobre ventas.
- Traducir la pregunta a **consultas SQL** sobre la tabla `ventas`.
- Responder con:
  - **Texto contextual** en lenguaje natural.
  - **Tablas** (renderizadas como markdown en consola).
  - **Gráficos** de barras.
  - **Archivos CSV o Excel** con los resultados.
- Permitir iterar consultas en una sesión interactiva.

Ejemplos de preguntas:

- `Top 5 productos más vendidos en Medellín`
- `Qué productos se vendieron en Bogota`
- `Cuánto dinero se ha vendido en Bogotá`
- `Guarda las ventas por vendedor en un archivo CSV`
- `Haz un gráfico de barras con las ventas por sede`

---

## 🏗️ Arquitectura

Servicios principales (vía `docker-compose`):

- `db_agente`: contenedor con **PostgreSQL 16**
  - Inicializa la base de datos `ventas_db`.
  - Ejecuta `db/init.sql` para:
    - Crear la tabla `ventas`.
    - Cargar datos desde `data/ventas_ejemplo.csv`.

- `app`: contenedor con **Python 3.11**
  - Ejecuta el agente definido con **LangGraph**.
  - Se conecta a la BD usando `psycopg2`.
  - Ofrece un **CLI interactivo** en consola.

---

## 🗂️ Estructura de carpetas

```bash
agent-ventas/
├── app/
│   ├── agent.py          # Lógica del agente LangGraph (nodos y workflow)
│   ├── main.py           # CLI para interactuar con el agente
│   ├── config.py         # Configuración (DB, modelo LLM, API key)
│   ├── tools/
│   │   ├── sql_tool.py   # Herramienta para ejecutar consultas SQL (Postgres)
│   │   ├── viz_tool.py   # Herramienta para generar gráficos de barras (Matplotlib)
│   │   └── file_tool.py  # Herramienta para exportar DataFrames a CSV/Excel
│   └── __init__.py
├── db/
│   └── init.sql          # Script de creación de tabla y carga inicial de datos
├── data/
│   └── ventas_ejemplo.csv  # Datos de ejemplo de la tabla `ventas`
├── output/               # (Se crea en runtime) Gráficos y archivos generados
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md


