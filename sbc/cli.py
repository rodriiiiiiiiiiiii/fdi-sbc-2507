from pathlib import Path
from dataclasses import dataclass
from typing import Iterator, List, Tuple, Dict


# --- 1️⃣ MODELO DE DATOS ---------------------------------------------------
@dataclass
class Tripleta:
    """Representa una línea de la base de conocimiento."""
    a: str  # ingrediente
    b: str  # acción
    c: str  # resultado


# --- 2️⃣ LECTURA DE LA BASE DE CONOCIMIENTO -------------------------------
def leer_tripletas() -> Iterator[Tripleta]:
    """Lee el archivo de conocimiento y devuelve tripletas una a una usando yield."""
    kb = Path("kb") / "Ingredientes.txt"
    with kb.open(encoding="utf-8") as f:
        for linea in f:
            partes = linea.strip().lower().split()
            if len(partes) == 3:
                yield Tripleta(*partes)


# --- 3️⃣ CONSTRUCCIÓN DE ÍNDICES ------------------------------------------
def construir_indices(tripletas: Iterator[Tripleta]) -> Dict[Tuple[str, str], Tripleta]:
    """
    Devuelve un diccionario con clave (a, b) y valor Tripleta.
    Esto permite búsquedas rápidas por ingrediente y acción.
    """
    indice = {}
    for t in tripletas:
        indice[(t.a, t.b)] = t
    return indice


# --- 4️⃣ MOTOR DE CONSULTA -------------------------------------------------
def buscar(entrada: str, indice: Dict[Tuple[str, str], Tripleta]) -> str:
    """
    Aplica las reglas del comportamiento esperado:
    - Si la entrada está vacía → devuelve la primera tripleta.
    - Si solo tiene 'a' → devuelve la primera tripleta que empiece por ese ingrediente.
    - Si tiene 'a' y 'b' → devuelve la tripleta completa correspondiente si existe.
    - Si tiene 'a', 'b', 'c':
        - Si coincide con una tripleta válida → la devuelve tal cual.
        - Si el ingrediente existe pero (b, c) no son válidos → devuelve la primera tripleta.
    - Si el ingrediente no existe → devuelve 'No encontrado'.
    """
    partes = entrada.strip().lower().split()

    # Leer una vez todas las tripletas (para buscar y devolver la primera si hace falta)
    todas = list(leer_tripletas())
    if not todas:
        return "No hay base de conocimiento cargada"

    match len(partes):
        # 0️⃣ Entrada vacía
        case 0:
            primera = todas[0]
            return f"{primera.a} {primera.b} {primera.c}"

        # 1️⃣ Solo ingrediente
        case 1:
            a = partes[0]
            for t in todas:
                if t.a == a:
                    return f"{t.a} {t.b} {t.c}"
            return "No encontrado"

        # 2️⃣ Ingrediente + acción
        case 2:
            a, b = partes
            if (a, b) in indice:
                t = indice[(a, b)]
                return f"{t.a} {t.b} {t.c}"
            # Si el ingrediente existe pero acción no coincide → primera tripleta
            elif any(t.a == a for t in todas):
                primera = todas[0]
                return f"{primera.a} {primera.b} {primera.c}"
            else:
                return "No encontrado"

        # 3️⃣ Ingrediente + acción + resultado
        case 3:
            a, b, c = partes
            if (a, b) in indice and indice[(a, b)].c == c:
                return f"{a} {b} {c}"
            elif any(t.a == a for t in todas):
                primera = todas[0]
                return f"{primera.a} {primera.b} {primera.c}"
            else:
                return "No encontrado"

        # Cualquier otro caso
        case _:
            return "No encontrado"


# --- 5️⃣ PROGRAMA PRINCIPAL -----------------------------------------------
def main():
    print("=== Sistema experto de cocina (versión final) ===")
    print("Ejemplos:")
    print("  tomate              → primera tripleta con 'tomate'")
    print("  tomate cortar       → devuelve la tripleta de 'tomate cortar'")
    print("  tomate cortar rodajas → devuelve la misma tripleta")
    print("  tomate cortar xyz     → devuelve la primera tripleta")
    print("  pepino cortar         → 'No encontrado'")
    print("  (vacío)               → primera tripleta\n")

    tripletas = list(leer_tripletas())
    indice = construir_indices(tripletas)

    while True:
        entrada = input("Consulta: ").strip().lower()
        if entrada == "salir":
            break

        print(buscar(entrada, indice))


if __name__ == "__main__":
    main()
