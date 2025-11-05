from __future__ import annotations

from pathlib import Path
import sys
import shlex

from .engine import KnowledgeBase, _split_triplet_line

KB_DIR = Path("kb")
FACTS_FILE = KB_DIR / "Ingredientes.txt"
RULES_FILE = KB_DIR / "Reglas.txt"

# Conjunto de verbos/sinónimos que tratamos como “consumir”
CONSUME_RELATIONS = {
    "comer", "poder", "puede", "beber", "tomar", "consumir", "ingerir"
}

HELP_TEXT = """
──────────────────────────  AYUDA RÁPIDA (SBC)  ──────────────────────────
Hechos (añadir):
  • s r o.                        ej:  juan es celiaco.
  • Prefijo 'no ' para eliminar:  ej:  no juan es celiaco.

Consultas:
  • Forma clásica con '?':        ej:  juan comer pizza?
  • SIN '?' si hay variables por Mayúscula/?, */_ :
       - Mayúscula ⇒ variable     ej:  tomate cortar X     → ?X
       - ?x explícita             ej:  tomate cortar ?x
       - comodines *  o  _        ej:  tomate cortar *
  • Literales con mayúscula: ponlos entre comillas
       ej:  "Juan" comer "Pizza"?

Variables:
  • ?x (explícita)  |  Mayúscula (implícita: X, Persona, Alimento, …)
  • '*' o '_' ⇒ variable anónima.

Sinónimos de consumo (tratados como “comer”):
  • poder, puede, beber, tomar, consumir, ingerir

Política especial para consumo (sin variables):
  • 'juan comer pizza?' responde Sí/No según hechos derivados de:
       juan evitar pizza   |   juan prohibido pizza

Otros comandos:
  • descubrir!   → encadenamiento hacia delante (derivar nuevos hechos)
  • cargar!      → recargar KB desde ficheros y derivar
  • ayuda / help → mostrar esta ayuda
  • salir        → terminar
──────────────────────────────────────────────────────────────────────────
"""

def _is_quoted(tok: str) -> bool:
    return (tok.startswith('"') and tok.endswith('"')) or (tok.startswith("'") and tok.endswith("'"))

def _split_triplet_line_preserve(line: str):
    """Divide en (s, r, o) preservando mayúsculas y comillas (soporta objeto con espacios)."""
    try:
        parts = shlex.split(line)
    except ValueError:
        return None
    if len(parts) < 3:
        return None
    s = parts[0]
    r = parts[1]
    o = " ".join(parts[2:])
    return (s, r, o)

def _uppercase_means_var(tok: str) -> bool:
    """Si NO está entre comillas, NO empieza por '?' y empieza por mayúscula ⇒ variable."""
    if not tok:
        return False
    if tok.startswith("?"):
        return False
    if _is_quoted(tok):
        return False
    return tok[0].isupper()

def parse_command(raw: str):
    """
    Detecta el tipo de comando:
      - Hecho que termina en '.'           -> ('assert', tripleta)
      - 'no ' + hecho que termina en '.'   -> ('retract', tripleta)
      - Consulta que termina en '?'        -> ('query', tripleta)
      - Línea SIN '.' ni '?' pero con variables (Mayúscula/?/*/_) -> ('query', tripleta)
      - 'descubrir!'                       -> ('forward', None)
      - 'cargar!'                          -> ('reload', None)
      - 'ayuda'/'help'                     -> ('help', None)
      - 'salir'                            -> ('exit', None)
    """
    s = raw.strip()
    if not s:
        return None, None
    low = s.lower()

    if low in ("salir",):
        return "exit", None
    if low in ("descubrir!",):
        return "forward", None
    if low in ("cargar!",):
        return "reload", None
    if low in ("ayuda", "help"):
        return "help", None

    # Hecho: "... ."
    if s.endswith("."):
        core = s[:-1].strip()
        if core.lower().startswith("no "):
            trip = _split_triplet_line(core[3:].strip())
            return ("retract", trip) if trip else (None, None)
        trip = _split_triplet_line(core)
        return ("assert", trip) if trip else (None, None)

    # Consulta explícita: "... ?"
    if s.endswith("?"):
        core = s[:-1].strip()
        trip = _split_triplet_line_preserve(core)
        return ("query", trip) if trip else (None, None)

    # Consulta implícita: presencia de variables sin '?'
    trip = _split_triplet_line_preserve(s)
    if trip:
        s0, r0, o0 = trip
        has_vars = (
            s0 in ("*", "_") or r0 in ("*", "_") or o0 in ("*", "_") or
            s0.startswith("?") or r0.startswith("?") or o0.startswith("?") or
            _uppercase_means_var(s0) or _uppercase_means_var(r0) or _uppercase_means_var(o0)
        )
        if has_vars:
            return ("query", trip)

    return None, None


def load_kb() -> KnowledgeBase:
    kb = KnowledgeBase()
    added = kb.load_facts_file(FACTS_FILE)
    rules = kb.load_rules_file(RULES_FILE)
    kb.load_defaults_when_missing()
    kb.forward_chain()  # tener deducciones listas
    print(
        f"KB cargada: {added} hechos, {rules if rules else 0} reglas "
        f"({'por defecto' if rules == 0 else 'desde fichero'}).\n"
    )
    # Banner de ayuda al iniciar
    print(HELP_TEXT)
    return kb


def print_substs(substs):
    if not substs:
        print("No.")
        return
    only_empty = all(len(d) == 0 for d in substs)
    if only_empty:
        print("Sí.")
        return
    for i, theta in enumerate(substs, 1):
        asignaciones = ", ".join(f"{k} = {v}" for k, v in theta.items())
        print(f"{i}) {asignaciones}")

def _strip_quotes(tok: str) -> str:
    return tok[1:-1] if _is_quoted(tok) else tok

def _lower_if_literal(tok: str) -> str:
    """Minúsculas para literales (no variables, no entrecomillados) para encajar con KB."""
    if tok.startswith("?") or _is_quoted(tok):
        return _strip_quotes(tok)
    return tok.lower()

def to_pattern_for_query(trip, kb: KnowledgeBase):
    """
    Convierte consulta en patrón:
      */_  ⇒ variable anónima
      Mayúscula o ?x ⇒ variable
      "literal" ⇒ literal (sin comillas)
      En OBJETO, si literal no está en vocab → variable
      Literales se minúsculizan para encajar con KB.
    """
    s0, r0, o0 = trip

    def conv(tok: str, idx: int) -> str:
        tok = tok.strip()
        if tok in ("*", "_"):
            return f"?_{idx}"
        if _uppercase_means_var(tok):
            return f"?{tok}"
        if tok.startswith("?"):
            return tok
        if _is_quoted(tok):
            return _strip_quotes(tok)
        lit = tok.lower()
        if idx == 2 and lit not in kb.vocab:
            return f"?{tok}"
        return lit

    return (conv(s0, 0), conv(r0, 1), conv(o0, 2))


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
            print("Comandos: HECHO., no HECHO., CONSULTA(? o Mayúsculas), descubrir!, cargar!, ayuda, salir")
            continue

        if cmd == "help" or cmd == "help":
            print(HELP_TEXT)
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue

        if cmd == "help":
            print(HELP_TEXT)
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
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
            kb.forward_chain()  # reflejar derivaciones
            print("Añadido." if added else "Ya existía.")
            continue

        if cmd == "retract":
            trip = payload
            if trip is None:
                print("Formato de hecho inválido.")
                continue
            ok = kb.retract_fact(trip)
            kb.forward_chain()  # limpiar deducciones dependientes
            print("Eliminado." if ok else "No existía.")
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue

        if cmd == "query":
            trip = payload  # viene preservando mayúsculas
            if trip is None:
                print("Formato de consulta inválido.")
                continue

            # ---- Política especial para “consumir”: permitir por defecto salvo evidencia ----
            s_raw, r_raw, o_raw = trip

            s_is_var = _uppercase_means_var(s_raw) or s_raw.startswith("?")
            r_is_var = _uppercase_means_var(r_raw) or r_raw.startswith("?")
            o_is_var = _uppercase_means_var(o_raw) or o_raw.startswith("?")

            s = _lower_if_literal(s_raw)
            r = _lower_if_literal(r_raw)
            o = _lower_if_literal(o_raw)

            no_vars = not (s_is_var or r_is_var or o_is_var)

            if r in CONSUME_RELATIONS and no_vars:
                kb.forward_chain()  # idempotente
                evita = kb.query((s, "evitar", o))
                prohibe = kb.query((s, "prohibido", o))
                print("No." if (evita or prohibe) else "Sí.")
                continue
            # ------------------------------------------------------------------------------

            # Transformar consulta general en patrón (variables flexibles)
            pattern = to_pattern_for_query((s_raw, r_raw, o_raw), kb)
            substs = kb.query(pattern)
            print_substs(substs)
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue


def main():
    # Permite: uv run -m sbc.cli
    if not KB_DIR.exists():
        print(f"ERROR: No existe el directorio {KB_DIR}/", file=sys.stderr)
        sys.exit(1)
    repl()


if __name__ == "__main__":
    main()

