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


FUZZY_UMBRAL_MARIDAJE = 0.5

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

    # Hecho: "... ." (puede tener espacios y [grado] después del punto)
    # Detectamos si tiene un punto que NO sea parte de una consulta
    if "." in comando and not comando.endswith("?"):
        # Si tiene punto, es un hecho (afirmación o retracción)
        if comando.lower().startswith("no "):
            # Retracción: quitamos "no " y procesamos el resto
            resto = comando[3:].strip()
            resultado = partir_tripleta(resto)
            if resultado:
                return ("retract", resultado)
            return (None, None)
        else:
            # Afirmación normal
            resultado = partir_tripleta(comando.strip())
            if resultado:
                return ("assert", resultado)
            return (None, None)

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


def carga_kb(kb_dir: Path):
    kb = BaseConocimiento()
    
    # Buscar TODOS los archivos .txt en el directorio
    archivos_txt = sorted(kb_dir.glob("*.txt"))
    
    total_hechos = 0
    total_reglas = 0
    
    for archivo in archivos_txt:
        if archivo.name.lower() in ("readme.txt", "kb_info.txt"):
            continue
            
        hechos, reglas = kb.cargar_hechos_y_reglas(archivo)
        total_hechos += hechos
        total_reglas += reglas
    
    
    print(
        f"KB cargada desde '{kb_dir}': {total_hechos} hechos, "
        f"{total_reglas} reglas.\n",
        flush=True,
    )

    print(AYUDA_TEXTO, flush=True)
    return kb


# ---------- helpers de impresión / transformación ----------


def print_sustituciones(substs, vars_interes=None):
    if not substs:  # no hay sustituciones
        print("No.", flush=True)
        return
    only_empty = all(len(d) == 0 for d in substs)
    if only_empty:  # solo sustituciones vacías
        print("Sí.", flush=True)
        return

    seen_results = set()
    for theta in substs:
        # Función para resolver el valor final (A->B->valor)
        def resolver(k):
            v = theta[k]
            limit = 0
            # Mientras el valor sea otra variable (Mayúscula)
            while v in theta and v[0].isupper() and limit < 10:
                v = theta[v]
                limit += 1
            return v

        linea_partes = []
        for k in theta:
            if vars_interes is not None and k not in vars_interes:
                continue

            if k[0].isupper():
                val_final = resolver(k)
                # Solo imprimimos si el valor final es un literal (minúscula)
                if not val_final[0].isupper():
                    pair = f"{k} = {val_final}"
                    linea_partes.append(pair)

        linea_partes.sort()
        if not linea_partes:
            continue

        output_str = ", ".join(linea_partes)

        if output_str and output_str not in seen_results:
            print(f"{len(seen_results) + 1}) {output_str}", flush=True)
            seen_results.add(output_str)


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
            return quitar_tildes(quitar_comillas(token)).upper()

        if comillas(token):
            return quitar_tildes(quitar_comillas(token))

        lit = quitar_tildes(token).lower()

        if idx == 2 and lit not in kb.vocab:
            return quitar_tildes(token).upper()
        return lit

    return (conv(s, 0), conv(r, 1), conv(o, 2))


# ---------- REPL ----------


def repl(kb_dir: Path):
    kb = carga_kb(kb_dir)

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
            kb = carga_kb(kb_dir)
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
            print("Añadido." if añadido else "Ya existía.")
            continue

        if cmd == "retract":
            trip = payload
            if trip is None:
                print("Formato de hecho inválido.")
                continue
            ok = kb.eliminar_hecho(trip)
            print("Eliminado." if ok else "No existía.")
            continue

        if cmd == "fuzzy":
            s_raw, r_raw, o_raw = payload
            s = normalizar_palabra(s_raw)
            r = normalizar_relacion(r_raw)
            o = normalizar_palabra(o_raw)

            certeza = kb.obtener_grado((s, r, o))
            if certeza >= FUZZY_UMBRAL_MARIDAJE:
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
                s = normalizar_palabra(s_raw)
                r = normalizar_relacion(r_raw)
                o = normalizar_palabra(o_raw)

                sustituciones = kb.consultar((s, r, o))
                print_sustituciones(sustituciones)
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
    # Uso:
    #   python -m sbc.cli              -> usa kb/
    #   python -m sbc.cli ruta_kb      -> usa ruta_kb/

    if len(sys.argv) > 2:
        print("Uso: python -m sbc.cli [ruta_kb]", file=sys.stderr)
        sys.exit(1)

    if len(sys.argv) == 2:
        kb_dir = Path(sys.argv[1])
    else:
        kb_dir = Path("kb")

    if not kb_dir.exists() or not kb_dir.is_dir():
        print(f"ERROR: No existe el directorio de KB: {kb_dir}", file=sys.stderr)
        sys.exit(1)

    repl(kb_dir)
if __name__ == "__main__":
    main()
