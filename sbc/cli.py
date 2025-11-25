from __future__ import annotations

from pathlib import Path
import sys
import shlex

from .engine import BaseConocimiento, partir_tripleta, normalizar_palabra, normalizar_relacion, quitar_tildes

KB_DIR = Path("kb")
FACTS_FILE = KB_DIR / "KB.txt"
RULES_FILE = KB_DIR / "Reglas.txt"

# Conjunto de verbos/sinónimos que tratamos como “consumir”
RELACIONES_CONSUMO = {
    "comer", "come", "poder", "puede", "beber", "tomar", "consumir", "ingerir", "puede_comer"
}

AYUDA_TEXTO = """

Hechos:
Para añadir hechos escribe une tripleta seguida de un punto '.'.
Para eliminar hechos pon “no ” delante para eliminar y un punto al final '.'.

Consultas:
Termina con “?” para preguntar
También puedes preguntar sin “?” si hay variables (Mayúscula, ?x, * o _)
- Mayúscula = variable
- ?x = variable explícita
- * o _ = variable anónima

Consultas con razonamiento hacia atrás: razona si 'tripleta'?

Sinónimos de consumo (tratados como “comer”): poder, puede, beber, tomar, consumir, ingerir

Otros comandos:
descubrir!   → encadenamiento hacia delante (derivar nuevos hechos)
cargar!      → recargar KB desde ficheros y derivar
ayuda / help → mostrar la ayuda
salir        → salir del programa
"""

# ---------- util de parsing en CLI ----------

def comillas(token: str) -> bool:
    return (token.startswith('"') and token.endswith('"')) or (token.startswith("'") and token.endswith("'"))

def convertir_linea_a_tripleta_preservando(line: str):
    """Divide en (s, r, o) preservando mayúsculas y comillas (soporta objeto con espacios)."""
    try:
        parts = shlex.split(line)  # maneja comillas y espacios
    except ValueError:
        return None
    if len(parts) < 3:
        return None
    s = parts[0]
    r = parts[1]
    o = " ".join(parts[2:])
    return (s, r, o)

def var_mayuscula(token: str) -> bool:
    """Si NO está entre comillas, NO empieza por '?' y empieza por mayúscula ⇒ variable."""
    if not token:
        return False
    if token.startswith("?"):
        return False
    if comillas(token):
        return False
    return token[0].isupper()

def parsea_comandos(entrada: str):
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
    
    comando = entrada.strip()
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


    # Consulta con encadenamiento hacia atrás: 'razona si'
    if comando_low.startswith('razona si'):
        resto = comando[len('razona si'):].strip()
        if not resto.endswith('?'):
            return None, None
        sin_q = resto[:-1].strip()
        trip = convertir_linea_a_tripleta_preservando(sin_q)
        return ('bquery', trip) if trip else (None, None)

    # Consulta explícita: "... ?"
    if comando.endswith("?"):
        com_sin_int = comando[:-1].strip()
        trip = convertir_linea_a_tripleta_preservando(com_sin_int)
        return ("query", trip) if trip else (None, None)

    # Consulta implícita: presencia de variables sin '?' al final
    trip = convertir_linea_a_tripleta_preservando(comando)
    if trip:
        s, r, o = trip
        hay_vars = (
            s in ("*", "_") or r in ("*", "_") or o in ("*", "_") or
            s.startswith("?") or r.startswith("?") or o.startswith("?") or
            var_mayuscula(s) or var_mayuscula(r) or var_mayuscula(o)
        )
        if hay_vars:
            return ("query", trip)

    return None, None

# ---------- carga KB ----------

def carga_kb():
    kb = BaseConocimiento()

    hechos = kb.cargar_hechos_archivo(FACTS_FILE)
    reglas = kb.cargar_reglas_archivo(RULES_FILE)
    kb.encadenar_adelante()  # tener deducciones listas

    print(
        f"KB cargada: {hechos} hechos, {reglas if reglas else 0} reglas "
        f"({'por defecto' if reglas == 0 else 'desde fichero'}).\n",
        flush=True
    )

    # Banner de ayuda al iniciar
    print(AYUDA_TEXTO, flush=True)
    return kb

# ---------- helpers de impresión / transformación ----------

def print_sustituciones(substs):
    if not substs:            # no hay sustituciones
        print("No.", flush=True)
        return
    only_empty = all(len(d) == 0 for d in substs)
    if only_empty:            # solo sustituciones vacías
        print("Sí.", flush=True)
        return
    for i, theta in enumerate(substs, 1):
        asignaciones = ", ".join(f"{k} = {v}" for k, v in theta.items())
        print(f"{i}) {asignaciones}", flush=True)

def quitar_comillas(token: str) -> str:
    return token[1:-1] if comillas(token) else token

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
        
        if token.startswith("?") or var_mayuscula(token):
            if token.startswith("?"):
                var_name = token[1:]
            else:
                var_name = token
            return "?" + quitar_tildes(quitar_comillas(var_name)).upper()

        if comillas(token):
            return quitar_comillas(token)
        lit = token.lower()
        if idx == 2 and lit not in kb.vocab:
            return "?" + quitar_tildes(token).upper()
        return lit

    return (conv(s, 0), conv(r, 1), conv(o, 2))

# ---------- REPL ----------

def repl():
    kb = carga_kb()

    while True:
        try:
            linea = sys.stdin.readline()
            if not linea:
                break
            linea = linea.strip()

        except (EOFError, KeyboardInterrupt):
            print()
            break

        cmd, payload = parsea_comandos(linea)
        if cmd is None:
            print("Comandos: HECHO., no HECHO., CONSULTA(? o Mayúsculas), razona si TRIPLETA?, descubrir!, cargar!, ayuda, salir")
            continue

        if cmd in ("help", "ayuda"):
            print(AYUDA_TEXTO)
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

        if cmd == "assert":
            trip = payload
            if trip is None:
                print("Formato de hecho inválido.")
                continue
            añadido = kb.afirmar_hecho(trip)
            kb.encadenar_adelante()  # reflejar derivaciones
            print("Añadido." if añadido else "Ya existía.")
            continue

        if cmd == "retract":
            trip = payload
            if trip is None:
                print("Formato de hecho inválido.")
                continue
            ok = kb.eliminar_hecho(trip)
            kb.encadenar_adelante()  # limpiar deducciones dependientes
            print("Eliminado." if ok else "No existía.")
            continue

        if cmd == "query":
            trip = payload  # viene preservando mayúsculas
            if trip is None:
                print("Formato de consulta inválido.")
                continue

            # ---- Política especial para “consumo”: permitir por defecto salvo evidencia ----
            s_raw, r_raw, o_raw = trip

            s_es_var = var_mayuscula(s_raw) or s_raw.startswith("?")
            r_es_var = var_mayuscula(r_raw) or r_raw.startswith("?")
            o_es_var = var_mayuscula(o_raw) or o_raw.startswith("?")

            s = normalizar_palabra(s_raw)
            r = normalizar_relacion(r_raw)
            o = normalizar_palabra(o_raw)

            sin_vars = not (s_es_var or r_es_var or o_es_var)

            if r in RELACIONES_CONSUMO and sin_vars:
                kb.encadenar_adelante()  # idempotente
                evita = kb.consultar((s, "evitar", o))
                prohibe = kb.consultar((s, "prohibido", o))
                print("No." if (evita or prohibe) else "Sí.")
                continue
            # ------------------------------------------------------------------------------

            # Transformar consulta general en patrón (variables flexibles)
            patron = convierte_consulta_a_patron((s_raw, r_raw, o_raw), kb)
            sustituciones = kb.consultar(patron)
            print_sustituciones(sustituciones)
            continue

        if cmd == 'bquery':
            trip = payload
            if trip is None:
                print('Formato de consulta invalido')
                continue
            patron = convierte_consulta_a_patron(trip, kb)
            sustituciones = kb.consultar_atras(patron)
            print_sustituciones(sustituciones)
            continue



def main():
    # Permite: uv run -m sbc.cli
    if not KB_DIR.exists():
        print(f"ERROR: No existe el directorio {KB_DIR}/", file=sys.stderr)
        sys.exit(1)
    repl()


if __name__ == "__main__":
    main()

if __name__ == "__main__":
    main()
