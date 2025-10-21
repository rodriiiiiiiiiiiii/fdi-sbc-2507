from pathlib import Path

def cargar_ingredientes(nombre_archivo):
    """Lee el archivo usando pathlib y devuelve una lista de ingredientes en minúsculas."""
    ruta = Path(nombre_archivo)
    if not ruta.exists():
        print(f"No se encontró el archivo '{nombre_archivo}'.")
        return []

    # Leer todo el contenido del archivo
    contenido = ruta.read_text(encoding='utf-8')
    # Separar líneas y limpiar
    ingredientes = [line.strip().lower() for line in contenido.splitlines() if line.strip()]
    return ingredientes

def buscar_ingrediente(ingredientes, nombre):
    """Verifica si un ingrediente está en la lista."""
    return nombre.lower() in ingredientes

def main():
    archivo = "ingredientes.txt"
    ingredientes = cargar_ingredientes(archivo)

    if not ingredientes:
        return

    while True:
        consulta = input("\n Ingresa un ingrediente (o 'salir' para terminar): ").strip()
        if consulta.lower() == 'salir':
            print("Saliendo...")
            break

        if buscar_ingrediente(ingredientes, consulta):
            print(f"'{consulta}' está en la lista de ingredientes.")
        else:
            print(f" '{consulta}' NO está en la lista.")

if __name__ == "__main__":
    main()
