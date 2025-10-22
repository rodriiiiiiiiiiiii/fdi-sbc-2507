from pathlib import Path
from dataclasses import dataclass
from typing import Iterator, List, Tuple, Dict


# --- 1️⃣ Modelo de datos ---------------------------------------------------
@dataclass
class Tripleta:
    ingrediente: str
    accion: str
    forma: str


# --- 2️⃣ Lectura de la base de conocimiento --------------------------------
def leer_tripletas() -> Iterator[Tripleta]:
    """Lee el archivo y genera tripletas una a una (usando yield)."""
    kb = Path("kb") / "Ingredientes.txt"
    with kb.open(encoding="utf-8") as f:
        for linea in f:
            partes = linea.strip().lower().split()
            if len(partes) == 3:
                yield Tripleta(*partes)


# --- 3️⃣ Construcción de diccionarios --------------------------------------
def construir_indices(tripletas: Iterator[Tripleta]) -> Tuple[Dict[str, List[Tripleta]], Dict[Tuple[str, str], str]]:
    """
    Crea:
    - Un índice por ingrediente: { 'tomate': [Tripleta(...), ...] }
    - Un índice ingrediente+acción: { ('tomate', 'cortar'): 'rodajas' }
    """
    por_ingrediente = {}
    por_accion = {}

    for t in tripletas:
        por_ingrediente.setdefault(t.ingrediente, []).append(t)
        por_accion[(t.ingrediente, t.accion)] = t.forma

    return por_ingrediente, por_accion


# --- 4️⃣ Motor de consulta --------------------------------------------------
def buscar(entrada: str, por_ingrediente: Dict[str, List[Tripleta]], por_accion: Dict[Tuple[str, str], str]) -> str:
    """Responde según la cantidad de palabras en la entrada del usuario."""
    partes = entrada.strip().lower().split()

    match len(partes):
        case 0:
            # Entrada vacía → mostrar la primera tripleta como ayuda
            primer = next(leer_tripletas())
            return f"{primer.ingrediente} {primer.accion} {primer.forma}"

        case 1:
            # Solo ingrediente
            ingr = partes[0]
            if ingr in por_ingrediente:
                t = por_ingrediente[ingr][0]
                return f"{t.ingrediente} {t.accion} {t.forma}"
            else:
                return "No encontrado"

        case 2:
            # Ingrediente + acción
            ingr, acc = partes
            if (ingr, acc) in por_accion:
                return por_accion[(ingr, acc)]
            else:
                return "No encontrado"

        case 3:
            # Tripleta completa
            ingr, acc, forma = partes
            if (ingr, acc) in por_accion and por_accion[(ingr, acc)] == forma:
                return f"{ingr} {acc} {forma}"
            else:
                return "No encontrado"

        case _:
            return "No encontrado"


# --- 5️⃣ Programa principal -------------------------------------------------
def main():
    print("=== Sistema experto de cocina ===")
    print("Ejemplos:")
    print("  tomate              → tomate cortar rodajas")
    print("  tomate cortar       → rodajas")
    print("  tomate cortar rodajas → tomate cortar rodajas")
    print("  alimento accion como  → No encontrado")
    print("  (entrada vacía)       → primera tripleta de la base\n")

    tripletas = list(leer_tripletas())
    por_ingrediente, por_accion = construir_indices(tripletas)

    while True:
        entrada = input("Consulta: ").strip().lower()
        if entrada == "salir":
            break

        respuesta = buscar(entrada, por_ingrediente, por_accion)
        print(respuesta)


if __name__ == "__main__":
    main()
