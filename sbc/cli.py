from pathlib import Path

def main():
    # Ruta al archivo de ingredientes (va una carpeta arriba)
    #ruta_kb = Path(__file__).resolve().parents[1] / "kb" / "ingredientes.txt"
    kb = Path("kb/Ingredientes.txt")
    lineas = kb.read_text().split("\n")

    # Leer los ingredientes
    #with ruta_kb.open("r", encoding="utf-8") as f:
     #   ingredientes = [linea.strip().lower() for linea in f if linea.strip()]
    ingredientes = [i.strip().lower() for i in lineas if i.strip()]

    # Bucle de preguntas
    print("Sistema experto de cocina (escribe 'salir' para terminar)")
    while True:
        consulta = input("Ingrediente: ").strip().lower()

        if consulta in {"salir", "exit", "quit"}:
            break
        if consulta in ingredientes:
            print("Sí")
        else:
            print("No")

if __name__ == "__main__":
    main()
