# archivo: buscar_ingrediente.py
from pathlib import Path

def cargar_ingredientes(nombre_archivo):
    """Lee el archivo y devuelve una lista de listas con tres palabras por línea."""
    ruta = Path("kb/Ingredientes.txt")
    if not ruta.exists():
        print(f"No se encontró el archivo '{nombre_archivo}'.")
        return []

    contenido = ruta.read_text(encoding='utf-8')
    ingredientes = []
    for linea in contenido.splitlines():
        partes = linea.strip().lower().split()
        if len(partes) == 3:
            ingredientes.append(partes)
        elif linea.strip():
            print(f"Línea ignorada (no tiene 3 elementos): {linea}")
    return ingredientes


def buscar_linea(ingredientes, consulta):
    """Busca si la combinación exacta (ignorando espacios y mayúsculas) está en la lista."""
    partes = consulta.strip().lower().split()
    if len(partes) != 3:
        print("La consulta debe tener tres palabras (por ejemplo: 'tomate cantidad muchos').")
        return False

    return partes in ingredientes


def main():
    """Lee el archivo y devuelve una lista de listas con tres palabras por línea."""
    ruta = Path("kb/Ingredientes.txt")
    if not ruta.exists():
        print(f"No se encontró el archivo '{"kb/Ingredientes.txt"}'.")
        return []

    contenido = ruta.read_text(encoding='utf-8')
    ingredientes = []
    for linea in contenido.splitlines():
        partes = linea.strip().lower().split()
        if len(partes) == 3:
            ingredientes.append(partes)
        elif linea.strip():
            print(f"Línea ignorada (no tiene 3 elementos): {linea}")

    if not ingredientes:
        return

    while True:
        consulta = input("\nIngresa una línea (o 'salir' para terminar): ")
        if consulta.strip().lower() == 'salir':
            print("Saliendo...")
            break

        if buscar_linea(ingredientes, consulta):
            print("Sí, esa combinación está en el archivo.")
        else:
            print("No, esa combinación no aparece en el archivo.")

if __name__ == "__main__":
    main()
