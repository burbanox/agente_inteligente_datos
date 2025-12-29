from app.agent import build_graph

def main():
    graph = build_graph()
    print("Agente de análisis de ventas (escribe 'salir' para terminar)\n")

    while True:
        user_message = input("Tú: ")
        if user_message.lower() in ("salir", "exit", "quit"):
            break

        state = {
            "user_message": user_message,
            "sql_query": None,
            "action": None,
            "result_df": None,
            "output_message": None,
            "generated_file": None,
        }

        result = graph.invoke(state)
        print("\nAgente:\n", result["output_message"])
        if result.get("generated_file"):
            print("Archivo generado:", result["generated_file"])
        print("-" * 60)

if __name__ == "__main__":
    main()
