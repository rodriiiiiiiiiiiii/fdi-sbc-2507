from pathlib import Path


def sacar_ingredientes():
    # Construir la ruta al archivo
    kb = Path("KB") / "Ingredientes.txt"
    # Leer el contenido y separar por líneas
    lineas = kb.read_text(encoding="utf-8").splitlines()
    lineas = [linea.strip().lower() for linea in lineas]
    print(lineas)
    return lineas


def esta_en_bd(tripleta, bd):
    # Comprueba si la tripleta está en la base de datos
    return tripleta in bd


def main():
    ingredientes = sacar_ingredientes()

    while True:
        tripleta = input("Ingrese la relación: ").strip().lower()
        if tripleta.lower() == "salir":
            break
        if esta_en_bd(tripleta, ingredientes):
            print("SI.")
        else:
            print("NO.")


if __name__ == "__main__":
    main()
