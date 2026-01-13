from __future__ import annotations

from pathlib import Path
import sys
import shlex

from .engine import (
    BaseConocimiento,
    partir_tripleta,
    normalizar_palabra,
    normalizar_relacion,
    quitar_tildes,
)
from .unify import aplicar_sustituciones

KB_DIR = Path("kb")
FACTS_AND_RULES_FILE = KB_DIR / "KB.txt"

FUZZY_UMBRAL = 0.5

AYUDA_TEXTO = """

Hechos:
Para añadir hechos escribe une tripleta seguida de un punto '.'.
Para eliminar hechos pon “no ” delante para eliminar y un punto al final '.'.

Consultas:
Termina con “?” para preguntar por una tripleta.
Si usas mayúsculas al inicio de un token, se interpreta como variable.
- Mayúscula = variable

Consultas con razonamiento hacia atrás: razona si 'tripleta'?

Lógica difusa:
grado TRIPLETA?   → devuelve el grado de verdad (0.0 - 1.0) de la tripleta.
Para maridajes, el sistema considera "bueno" si grado ≥ 0.5.

Otros comandos:
descubrir!   → encadenamiento hacia delante (derivar nuevos hechos)
cargar!      → recargar KB desde ficheros y derivar
ayuda / help → mostrar la ayuda
salir        → salir del programa
"""

# ---------- util de parsing en CLI ----------


def comillas(token: str) -> bool:
    return (token.startswith('"') and token.endswith('"')) or (
        token.startswith("'") and token.endswith("'")
    )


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
      - 'grado ' + tripleta '?'            -> ('fuzzy', tripleta)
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
    es_hecho_difuso = comando.endswith("]") and "[" in comando
    es_hecho_simple = comando.endswith(".")
    
    if es_hecho_simple or es_hecho_difuso:
        raw = comando
        
        # --- CORRECCIÓN: Limpieza del punto ---
        if es_hecho_difuso:
            # El input es tipo "t_pinguino t_tipo t_pez . [0.5]"
            # Eliminamos " . " antes del corchete para que "t_pez" quede limpio.
            # Reemplazamos " . [" por " ["
            raw = raw.replace(" . [", " [").replace(". [", " [")
        elif es_hecho_simple:
            # Si es simple, quitamos el punto final
            raw = comando[:-1].strip()

        if raw.lower().startswith("no "):
            # Retract
            clean = raw[3:].strip()
            clean = clean.replace(" . ", " ").replace(".", "") 
            trip = partir_tripleta(clean)
            return ("retract", trip) if trip else (None, None)
        
        trip = partir_tripleta(raw)
        # Al estar 'raw' limpio, trip será ('t_pinguino', 't_tipo', 't_pez', 0.5)
        # engine.py guardará la tripleta en self.hechos y el grado en self.grados
        return ("assert", trip) if trip else (None, None)

    # --- LÓGICA DIFUSA: comando 'grado ... ?' ---
    if comando_low.startswith("grado "):
        resto = comando[len("grado ") :].strip()
        if not resto.endswith("?"):
            return None, None
        sin_q = resto[:-1].strip()
        trip = convertir_linea_a_tripleta_preservando(sin_q)
        return ("fuzzy", trip) if trip else (None, None)

    # Consulta con encadenamiento hacia atrás: 'razona si'
    if comando_low.startswith("razona si"):
        resto = comando[len("razona si") :].strip()
        if not resto.endswith("?"):
            return None, None
        sin_q = resto[:-1].strip()

        partes_consulta = sin_q.split(",")
        metas = []
        for parte in partes_consulta:
            trip = convertir_linea_a_tripleta_preservando(parte.strip())
            if trip:
                metas.append(trip)
            else:
                return None, None

        return ("bquery", metas) if metas else (None, None)

    # Consulta explícita: "... ?"
    if comando.endswith("?"):
        com_sin_int = comando[:-1].strip()
        trip = convertir_linea_a_tripleta_preservando(com_sin_int)
        return ("query", trip) if trip else (None, None)

    return None, None


# ---------- carga KB ----------


def carga_kb():
    kb = BaseConocimiento()

    hechos, reglas = kb.cargar_hechos_y_reglas(FACTS_AND_RULES_FILE)
    kb.encadenar_adelante()  # tener deducciones listas

    print(
        f"KB cargada: {hechos} hechos, {reglas if reglas else 0} reglas "
        f"({'por defecto' if reglas == 0 else 'desde fichero'}).\n",
        flush=True,
    )

    # Banner de ayuda al iniciar
    print(AYUDA_TEXTO, flush=True)
    return kb


# ------------------ Formateo de Salida -------------------
def unir_natural(lista: list[str]) -> str:
    """Une una lista de palabras usando comas y una 'y' final."""
    if not lista: return ""
    if len(lista) == 1: return lista[0]
    # Ejemplo: [A, B] -> A y B
    # Ejemplo: [A, B, C] -> A, B y C
    return ", ".join(lista[:-1]) + " y " + lista[-1]


def print_sustituciones(substs, vars_interes=None, kb=None, query_original=None):
    if not substs:  # no hay sustituciones
        print("No.", flush=True)
        return
    
    # --- CASO VERDAD SIMPLE (Sin variables en la respuesta) ---
    if all(len(d) == 0 for d in substs):
        salida = "Si."
        
        if kb and query_original:
             trip = query_original
             # Solo mostramos el grado si el hecho está marcado como graduado (derivado < 1.0)
             if trip in kb.hechos_graduados:
                 grado = kb.obtener_grado(trip)
                 # Formato simple numérico para consultas de existencia
                 salida = f"!{grado}."
                 if 0.0 <= grado <= 0.2:
                    salida += " Muy poco fiable."
                 elif 0.2 < grado <= 0.4:
                    salida += " Poco fiable."
                 elif 0.4 < grado <= 0.6:   
                    salida += " Medianamente fiable."
                 elif 0.6 < grado <= 0.8:
                    salida += " Bastante fiable."
                 elif 0.8 < grado <= 1.0:
                    salida += " Muy fiable."

        print(salida, flush=True)
        return

    # Obtener las claves de las variables
    vars_list = list(vars_interes) if vars_interes else list(substs[0].keys())
    num_vars = len(vars_list)

    # Pre-procesar todos los datos resolviendo variables y quitando comillas
    datos = []
    for theta in substs:
        fila_visual = []
        for k in vars_list:
            v = theta.get(k, k)
            # Resolución de variables encadenadas
            limit = 0
            while v in theta and v[0].isupper() and limit < 10:
                v = theta[v]
                limit += 1
            if comillas(v): v = v[1:-1]
            fila_visual.append(v)

        if kb and query_original:
            fact_concreto = aplicar_sustituciones(theta, query_original)
            if fact_concreto in kb.hechos_graduados:
                grado = kb.obtener_grado(fact_concreto)
                fila_visual[0] = f"!{grado} {fila_visual[0]}"

        datos.append(fila_visual)

    # --- CASO 1 VARIABLE ---
    # Salida: val1, val2, val3
    if num_vars == 1:
        valores = []
        seen = set()
        for fila in datos:
            val = fila[0]
            if val not in seen:
                seen.add(val)
                valores.append(val)
        
        print(", ".join(valores), flush=True)
        return

    # --- CASO 2 VARIABLES (Agrupación) ---
    # Salida: valA1 y valA2 valB1, valC1 valD1
    if num_vars == 2:
        grupos = {}
        for fila in datos:
            sujeto = fila[0]
            objeto = fila[1]
            if objeto not in grupos: grupos[objeto] = []
            if sujeto not in grupos[objeto]: grupos[objeto].append(sujeto)
        
        salidas = []
        for obj in grupos:
            sujetos = grupos[obj]
            parte_izq = unir_natural(sujetos)
            frase = f"{parte_izq} {obj}"
            salidas.append(frase)
            
        print(", ".join(salidas), flush=True)
        return

    # --- CASO 3+ VARIABLES (Fallback) ---
    filas_str = []
    seen = set()
    for fila in datos:
        s = " ".join(fila)
        if s not in seen:
            seen.add(s)
            filas_str.append(s)
    print(", ".join(filas_str), flush=True)


def quitar_comillas(token: str) -> str:
    return token[1:-1] if comillas(token) else token


def convierte_consulta_a_patron(trip, kb):
    """
    Convierte consulta en patrón:
      Mayúscula ⇒ variable
      "literal" ⇒ literal (sin comillas)
      En OBJETO, si literal no está en vocab → variable
      Literales se minúsculizan para encajar con KB.
    """
    s, r, o = trip

    def conv(token, idx):
        token = token.strip()

        if var_mayuscula(token):
            return quitar_tildes(token).upper()

        if comillas(token):
            return quitar_tildes(token[1:-1]).lower()

        lit = quitar_tildes(token).lower()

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
            print("Comando no reconocido.")
            print(
                "Comandos: HECHO (.), (no) HECHO (.), CONSULTA (Mayúsculas), razona si TRIPLETA?, descubrir!, cargar!, ayuda, salir"
            )
            continue

        if cmd in ("help", "ayuda"):
            print(AYUDA_TEXTO)
            continue

        if cmd == "exit":
            print("Gracias por usar el sistema. ¡Hasta luego!")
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

        if cmd == "fuzzy":
            s_raw, r_raw, o_raw = payload
            s = normalizar_palabra(s_raw)
            r = normalizar_relacion(r_raw)
            o = normalizar_palabra(o_raw)

            patron = convierte_consulta_a_patron((s, r, o), kb)
            certeza = kb.obtener_grado((s, r, o))
            if certeza >= FUZZY_UMBRAL:
                print(f"Buen maridaje (Grado: {certeza})", flush=True)
            else:
                print(f"Mal maridaje (Grado: {certeza})", flush=True)
            continue

        if cmd == "query":
            trip = payload  # viene preservando mayúsculas
            if trip is None:
                print("Formato de consulta inválido.")
                continue

            # ---- Política especial para “consumo”: permitir por defecto salvo evidencia ----
            s_raw, r_raw, o_raw = trip

            s_es_var = var_mayuscula(s_raw)
            r_es_var = var_mayuscula(r_raw)
            o_es_var = var_mayuscula(o_raw)

            sin_vars = not (s_es_var or r_es_var or o_es_var)

            # CASO SIN VARIABLES (Consulta de Existencia de Hecho Simple)
            if sin_vars:
                vars_en_orden = []
                s = normalizar_palabra(s_raw)
                r = normalizar_relacion(r_raw)
                o = normalizar_palabra(o_raw)
                vars_en_orden.append(s)
                vars_en_orden.append(r)
                vars_en_orden.append(o)
                
                sustituciones = kb.consultar((s, r, o))
                print_sustituciones(
                    sustituciones,
                    vars_interes=vars_en_orden if vars_en_orden else None,
                    kb=kb,
                    query_original=(s, r, o)
                )
                continue

            # CASO CON VARIABLES (Transformar consulta general y buscar sustituciones)
            patron = convierte_consulta_a_patron((s_raw, r_raw, o_raw), kb)
            sustituciones = kb.consultar(patron)
            print_sustituciones(sustituciones)
            continue

        if cmd == "bquery":
            lista_tripletas = payload
            if not lista_tripletas:
                print("Formato de consulta invalido")
                continue

            patrones = []
            vars_interes = set()

            for trip in lista_tripletas:
                pat = convierte_consulta_a_patron(trip, kb)
                patrones.append(pat)
                # Recolectamos variables de todos los patrones
                vars_interes.update({x for x in pat if x[0].isupper()})

            soluciones = []
            visited = set()
            kb._buscar_atras(patrones, {}, soluciones, visited)

            print_sustituciones(soluciones, vars_interes)
            continue


def main():
    # Permite: uv run -m sbc.cli
    if not KB_DIR.exists():
        print(f"ERROR: No existe el directorio {KB_DIR}/", file=sys.stderr)
        sys.exit(1)
    repl()


if __name__ == "__main__":
    main()

