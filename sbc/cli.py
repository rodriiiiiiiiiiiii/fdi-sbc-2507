from __future__ import annotations

from pathlib import Path
import sys
import shlex

from .engine import BaseConocimiento, partir_tripleta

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
  • s - r -> o.                            
        Ej: juan comer pizza.
  • Usa “no ” delante para eliminar uno    
        Ej: no juan comer pizza.

Consultas:
  • Termina con “?” para preguntar         
        Ej: juan comer pizza?
  • Sin “?” si hay variables (Mayúscula, ?x, * o _)
     - Mayúscula = variable
     - ?x = variable explícita
     - * o _ = variable anónima
        Ej: ?x comer pizza?
  • Literales con mayúscula entre comillas
        Ej: "Juan" comer "Pizza"?

Variables:
  • ?x (explícita)  |  Mayúscula (implícita: X, Persona, Alimento, …)
  • '*' o '_' ⇒ variable anónima.

Sinónimos de consumo (tratados como “comer”):
  • poder, puede, beber, tomar, consumir, ingerir
        Ej: juan poder pizza?

Política especial para consumo (sin variables):
        Ej: 'juan comer pizza?' responde Sí/No

Otros comandos:
  • descubrir!   → encadenamiento hacia delante (derivar nuevos hechos)
  • cargar!      → recargar KB desde ficheros y derivar
  • razona si    → encadenamiento hacia atrás (responde preguntas)
        Ej: razona si juan comer pizza?
  • ayuda / help → mostrar la ayuda
  • salir        → salir del programa
──────────────────────────────────────────────────────────────────────────
"""


def comillas(token):
    return (token.startswith('"') and token.endswith('"')) or (token.startswith("'") and token.endswith("'"))

def convierte_lineas_tripletas_preserva(line):
    """Divide en (s, r, o) preservando mayúsculas y comillas (soporta objeto con espacios)."""
    try:
        parts = shlex.split(line) # maneja comillas y espacios
    except ValueError:
        return None
    
    if len(parts) < 3:
        return None
    
    s = parts[0]
    r = parts[1]
    o = " ".join(parts[2:])

    return (s, r, o)

def var_masyucula(token):
    """Si NO está entre comillas, NO empieza por '?' y empieza por mayúscula ⇒ variable."""
    if not token:
        return False
    
    if token.startswith("?"):
        return False
    
    if comillas(token):
        return False
    
    return token[0].isupper()

def parsea_comandos(input):
    """
    Detecta el tipo de comando:
      - Hecho que termina en '.'           -> ('assert', tripleta)
      - 'no ' + hecho que termina en '.'   -> ('retract', tripleta)
      - Consulta que termina en '?'        -> ('query', tripleta)
      - Línea SIN '.' ni '?' pero con variables (Mayúscula/?/*/_) -> ('query', tripleta)
      - 'descubrir!'                       -> ('forward', None)
      - 'razona si ...?'                   -> ('backward', tripleta)
      - 'cargar!'                          -> ('reload', None)
      - 'ayuda'/'help'                     -> ('help', None)
      - 'salir'                            -> ('exit', None)
    """
    comando = input.strip()
    if not comando:

        return None, None
    comando_low = comando.lower()

    if comando_low in ("salir",):
        return "exit", None
    if comando_low in ("descubrir!",):
        return "forward", None
    if comando_low in ("cargar!",):
        return "reload", None
    if comando_low in ("ayuda", "help"):
        return "help", None

    # Hecho: "... ."
    if comando.endswith("."):
        com_sin_punto = comando[:-1].strip()
        if com_sin_punto.lower().startswith("no "):
            trip = partir_tripleta(com_sin_punto[3:].strip())
            return ("retract", trip) if trip else (None, None)
        trip = partir_tripleta(com_sin_punto)
        return ("assert", trip) if trip else (None, None)
    
    # Razonar hacia atrás
    if comando_low.startswith("razona si") and comando_low.endswith("?"):
        com_sin_razona = comando[9:].strip()
        trip = convierte_lineas_tripletas_preserva(com_sin_razona)
        return ("backward", trip) if trip else (None, None)

    # Consulta explícita: "... ?"
    if comando.endswith("?"):
        com_sin_int = comando[:-1].strip()
        trip = convierte_lineas_tripletas_preserva(com_sin_int)
        return ("query", trip) if trip else (None, None)

    # Consulta implícita: presencia de variables sin '?' al final
    trip = convierte_lineas_tripletas_preserva(comando)
    if trip:
        s, r, o = trip
        has_vars = (
            s in ("*", "_") or r in ("*", "_") or o in ("*", "_") or
            s.startswith("?") or r.startswith("?") or o.startswith("?") or
            var_masyucula(s) or var_masyucula(r) or var_masyucula(o)
        )
        if has_vars:
            return ("query", trip)
        
    return None, None


def carga_kb():
    kb = BaseConocimiento()
    hechos = kb.cargar_hechos_archivo(FACTS_FILE)
    rules = kb.cargar_reglas_archivo(RULES_FILE)
    kb.cargar_por_defecto_si_faltan()
    kb.encadenar_adelante()  # tener deducciones listas

    print(
        f"KB cargada: {hechos} hechos, {rules if rules else 0} reglas "
        f"({'por defecto' if rules == 0 else 'desde fichero'}).\n"
    )

    # Banner de ayuda al iniciar
    print(HELP_TEXT)
    return kb


def print_sustituciones(substs):
    # no hay sustituciones
    if not substs:
        print("No.")
        return
    
    # solo sustituciones vacías
    only_empty = all(len(d) == 0 for d in substs)
    if only_empty:
        print("Sí.")
        return
    
    # mostrar sustituciones
    for i, theta in enumerate(substs, 1):
        asignaciones = ", ".join(f"{k} = {v}" for k, v in theta.items())
        print(f"{i}) {asignaciones}")

def quitar_comillas(token):
    return token[1:-1] if comillas(token) else token

def literales_a_minusc(token):
    """Minúsculas para literales (no variables, no entrecomillados) para encajar con KB."""
    if token.startswith("?") or comillas(token):
        return quitar_comillas(token)
    return token.lower()

def convierte_consulta_a_patron(trip, kb):
    """
    Convierte consulta en patrón:
      */_  ⇒ variable anónima
      Mayúscula o ?x ⇒ variable
      "literal" ⇒ literal (sin comillas)
      En OBJETO, si literal no está en vocab → variable
      Literales se minúsculizan para encajar con KB.
    """
    s, r, o = trip

    def conv(token, idx):
        token = token.strip()
        if token in ("*", "_"):
            return f"?_{idx}"
        if var_masyucula(token):
            return f"?{token}"
        if token.startswith("?"):
            return token
        if comillas(token):
            return quitar_comillas(token)
        lit = token.lower()
        if idx == 2 and lit not in kb.vocab:
            return f"?{token}"
        return lit

    return (conv(s, 0), conv(r, 1), conv(o, 2))


def repl():
    kb = carga_kb()
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        cmd, trip = parsea_comandos(line)
        if cmd is None:
            print("Comandos: añadir hecho: . // eliminar hecho: no. // hacer consulta: (? o Mayúsculas) // descubrir! // cargar! // ayuda // salir")
            continue

        if cmd == "help" or cmd == "ayuda":
            print(HELP_TEXT)
            continue

        if cmd == "exit":
            break

        if cmd == "reload":
            kb = carga_kb()
            continue

        if cmd == "forward":
            n = kb.encadenar_adelante()
            print(f"Derivados {n} hechos nuevos.")
            continue

        if cmd == "backward":
            objetivo = trip
            if objetivo is None:
                print("Formato de consulta inválido.")
                continue
            substs = kb.encadenar_hacia_atras(objetivo)
            print_sustituciones(substs)
            continue

        if cmd == "assert":
            hecho = trip
            if hecho is None:
                print("Formato de hecho inválido.")
                continue
            added = kb.afirmar_hecho(hecho)
            kb.encadenar_adelante()  # reflejar derivaciones
            print("Añadido." if added else "Ya existía.")
            continue

        if cmd == "retract":
            hecho = trip
            if hecho is None:
                print("Formato de hecho inválido.")
                continue
            ok = kb.eliminar_hecho(hecho)
            kb.encadenar_adelante()  # limpiar deducciones dependientes
            print("Eliminado." if ok else "No existía.")
            continue

        if cmd == "query":
            cons = trip  # viene preservando mayúsculas
            if cons is None:
                print("Formato de consulta inválido.")
                continue

            # ---- Política especial para “consumir”: permitir por defecto salvo evidencia ----
            s_ini, r_ini, o_ini = cons

            s_is_var = var_masyucula(s_ini) or s_ini.startswith("?")
            r_is_var = var_masyucula(r_ini) or r_ini.startswith("?")
            o_is_var = var_masyucula(o_ini) or o_ini.startswith("?")

            s = literales_a_minusc(s_ini)
            r = literales_a_minusc(r_ini)
            o = literales_a_minusc(o_ini)

            no_vars = not (s_is_var or r_is_var or o_is_var)

            if r in CONSUME_RELATIONS and no_vars:
                kb.encadenar_adelante()  # idempotente
                evita = kb.consultar((s, "evitar", o))
                prohibe = kb.consultar((s, "prohibido", o))
                print("No." if (evita or prohibe) else "Sí.")
                continue
            # ------------------------------------------------------------------------------

            # Transformar consulta general en patrón (variables flexibles)
            pattern = convierte_consulta_a_patron((s_ini, r_ini, o_ini), kb)
            if pattern is None:
                print("Error: no se pudo crear patrón de consulta.")
                continue

            substs = kb.consultar(pattern)
            if not substs:
                print("No hay resultados.")
                continue
            
            print_sustituciones(substs)


def main():
    # Permite: uv run -m sbc.cli
    if not KB_DIR.exists():
        print(f"ERROR: No existe el directorio {KB_DIR}/", file=sys.stderr)
        sys.exit(1)
    repl()


if __name__ == "__main__":
    main()
