from __future__ import annotations

from pathlib import Path
import sys

from .engine import KnowledgeBase, _split_triplet_line

KB_DIR = Path("kb")
FACTS_FILE = KB_DIR / "Ingredientes.txt"
RULES_FILE = KB_DIR / "Reglas.txt"


def parse_command(raw: str):
    """
    Detecta el tipo de comando por su terminación:
      - Hecho que termina en '.'           -> ('assert', tripleta)
      - 'no ' + hecho que termina en '.'   -> ('retract', tripleta)
      - Consulta que termina en '?'        -> ('query', tripleta)
      - 'descubrir!'                       -> ('forward', None)
      - 'cargar!'                          -> ('reload', None)
      - 'salir'                            -> ('exit', None)
    Devuelve (cmd, payload) o (None, None) si no se pudo parsear.
    """
    s = raw.strip()
    if not s:
        return None, None
    low = s.lower()

    if low == "salir":
        return "exit", None
    if low == "descubrir!":
        return "forward", None
    if low == "cargar!":
        return "reload", None

    # Hecho: "... ."
    if low.endswith("."):
        core = s[:-1].strip()
        if core.lower().startswith("no "):
            trip = _split_triplet_line(core[3:].strip())
            return ("retract", trip) if trip else (None, None)
        trip = _split_triplet_line(core)
        return ("assert", trip) if trip else (None, None)

    # Consulta: "... ?"
    if low.endswith("?"):
        core = s[:-1].strip()
        trip = _split_triplet_line(core)
        return ("query", trip) if trip else (None, None)

    return None, None


def load_kb() -> KnowledgeBase:
    kb = KnowledgeBase()
    added = kb.load_facts_file(FACTS_FILE)
    rules = kb.load_rules_file(RULES_FILE)
    kb.load_defaults_when_missing()
    print(f"KB cargada: {added} hechos, {rules if rules else 0} reglas "
          f"({'por defecto' if rules == 0 else 'desde fichero'}).")
    return kb


def print_substs(substs):
    if not substs:
        print("No.")
        return
    # ¿Consulta sin variables? Si el patrón exacto existía, recibimos al menos un {}.
    only_empty = all(len(d) == 0 for d in substs)
    if only_empty:
        print("Sí.")
        return
    # Mostrar sustituciones en forma amigable
    for i, theta in enumerate(substs, 1):
        asignaciones = ", ".join(f"{k} = {v}" for k, v in theta.items())
        print(f"{i}) {asignaciones}")


def repl():
    kb = load_kb()
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        cmd, payload = parse_command(line)
        if cmd is None:
            print("Comandos: HECHO., no HECHO., CONSULTA?, descubrir!, cargar!, salir")
            continue

        if cmd == "exit":
            break

        if cmd == "reload":
            kb = load_kb()
            continue

        if cmd == "forward":
            n = kb.forward_chain()
            print(f"Derivados {n} hechos nuevos.")
            continue

        if cmd == "assert":
            trip = payload
            if trip is None:
                print("Formato de hecho inválido.")
                continue
            added = kb.assert_fact(trip)
            print("Añadido." if added else "Ya existía.")
            continue

        if cmd == "retract":
            trip = payload
            if trip is None:
                print("Formato de hecho inválido.")
                continue
            ok = kb.retract_fact(trip)
            print("Eliminado." if ok else "No existía.")
            continue

        if cmd == "query":
            trip = payload
            if trip is None:
                print("Formato de consulta inválido.")
                continue
            substs = kb.query(trip)
            print_substs(substs)
            continue


def main():
    # Permite: uv run -m sbc.cli
    if not KB_DIR.exists():
        print(f"ERROR: No existe el directorio {KB_DIR}/", file=sys.stderr)
        sys.exit(1)
    repl()


if __name__ == "__main__":
    main()
