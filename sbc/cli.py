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


# ============================================================================
# CONFIGURACIÓN
# ============================================================================

FUZZY_UMBRAL_MARIDAJE = 0.5

AYUDA_TEXTO = """
Hechos:
- Añadir hecho:        sujeto relacion objeto.
- Eliminar hecho:      no sujeto relacion objeto.

Consultas:
- Consulta simple:     sujeto relacion objeto?
- Variables:           Mayúscula inicial ⇒ variable

Consultas con razonamiento hacia atrás:
- razona si TRIPLETA?

Lógica difusa:
- grado TRIPLETA?   → devuelve el grado (0.0 - 1.0)
  Se considera "buen maridaje" si grado ≥ 0.5

Otros comandos:
- descubrir!   → encadenamiento hacia delante
- cargar!      → recargar KB desde ficheros
- ayuda / help → mostrar ayuda
- salir        → salir del programa
"""


# ============================================================================
# UTILIDADES DE PARSING
# ============================================================================

def entre_comillas(token: str) -> bool:
    """Verifica si un token está entre comillas."""
    return (
        (token.startswith('"') and token.endswith('"')) or
        (token.startswith("'") and token.endswith("'"))
    )


def es_variable(token: str) -> bool:
    """
    Determina si un token es una variable:
    - No empieza por '?'
    - No está entre comillas
    - Empieza por mayúscula
    """
    return (
        isinstance(token, str)
        and token
        and not token.startswith("?")
        and not entre_comillas(token)
        and token[0].isupper()
    )


def quitar_comillas(token: str) -> str:
    """Elimina comillas de un token."""
    return token[1:-1] if entre_comillas(token) else token


def linea_a_tripleta_preservando(linea: str):
    """
    Convierte una línea en (s, r, o) preservando mayúsculas y comillas.
    Soporta objetos con espacios.
    """
    try:
        partes = shlex.split(linea)
    except ValueError:
        return None

    if len(partes) < 3:
        return None

    s, r = partes[0], partes[1]
    o = " ".join(partes[2:])
    return (s, r, o)


# ============================================================================
# PARSING DE COMANDOS
# ============================================================================

def parsea_comando(entrada: str):
    """
    Analiza la entrada del usuario y devuelve (tipo_comando, payload).
    """
    if not entrada:
        return None, None

    comando = entrada.strip()
    low = comando.lower()

    # Comandos básicos
    if low == "salir":
        return "exit", None
    if low == "descubrir!":
        return "forward", None
    if low == "cargar!":
        return "reload", None
    if low in ("ayuda", "help"):
        return "help", None

    # Hechos (afirmación / retracción)
    if "." in comando and not comando.endswith("?"):
        if low.startswith("no "):
            trip = partir_tripleta(comando[3:].strip())
            return ("retract", trip) if trip else (None, None)

        trip = partir_tripleta(comando)
        return ("assert", trip) if trip else (None, None)

    # Lógica difusa (comando explícito para ver grado)
    if low.startswith("grado "):
        resto = comando[len("grado "):].strip()
        if resto.endswith("?"):
            trip = linea_a_tripleta_preservando(resto[:-1])
            return ("fuzzy", trip) if trip else (None, None)

    # Backward chaining
    if low.startswith("razona si"):
        resto = comando[len("razona si"):].strip()
        if not resto.endswith("?"):
            return None, None

        metas = []
        for parte in resto[:-1].split(","):
            trip = linea_a_tripleta_preservando(parte.strip())
            if not trip:
                return None, None
            metas.append(trip)

        return ("bquery", metas)

    # Consulta normal
    if comando.endswith("?"):
        trip = linea_a_tripleta_preservando(comando[:-1])
        return ("query", trip) if trip else (None, None)

    return None, None


# ============================================================================
# CONVERSIÓN DE CONSULTAS
# ============================================================================

def consulta_a_patron(tripleta, kb):
    """
    Convierte una consulta del usuario en patrón interno:
    - Variable → MAYÚSCULAS
    - "literal" → literal exacto
    - Objeto desconocido → variable
    """
    def conv(token, idx):
        token = token.strip()

        if es_variable(token):
            return quitar_tildes(quitar_comillas(token)).upper()

        if entre_comillas(token):
            return quitar_tildes(quitar_comillas(token))

        literal = quitar_tildes(token).lower()

        # Si es el objeto (idx==2) y no está en el vocabulario, tratar como variable
        if idx == 2 and literal not in kb.vocab:
            return quitar_tildes(token).upper()

        return literal

    s, r, o = tripleta
    return (conv(s, 0), conv(r, 1), conv(o, 2))


# ============================================================================
# IMPRESIÓN DE RESULTADOS
# ============================================================================

def imprimir_sustituciones(sustituciones, vars_interes=None):
    """
    Imprime las sustituciones de variables encontradas.
    """
    if not sustituciones:
        print("No.")
        return

    if all(not s for s in sustituciones):
        print("Sí.")
        return

    vistos = set()

    def resolver(theta, k):
        """Resuelve cadenas de sustituciones."""
        v = theta[k]
        for _ in range(10):
            if v in theta and v[0].isupper():
                v = theta[v]
            else:
                break
        return v

    for theta in sustituciones:
        pares = []
        for k in theta:
            if vars_interes and k not in vars_interes:
                continue

            if k[0].isupper():
                v = resolver(theta, k)
                if not v[0].isupper():
                    pares.append(f"{k} = {v}")

        pares.sort()
        salida = ", ".join(pares)

        if salida and salida not in vistos:
            print(f"{len(vistos)+1}) {salida}")
            vistos.add(salida)


# ============================================================================
# CARGA DE BASE DE CONOCIMIENTO
# ============================================================================

def cargar_kb(kb_dir: Path) -> BaseConocimiento:
    """Carga la base de conocimiento desde un directorio."""
    kb = BaseConocimiento()

    total_hechos = total_reglas = 0
    for archivo in sorted(kb_dir.glob("*.txt")):
        if archivo.name.lower() in ("readme.txt", "kb_info.txt"):
            continue
        h, r = kb.cargar_hechos_y_reglas(archivo)
        total_hechos += h
        total_reglas += r

    print(f"KB cargada desde '{kb_dir}': {total_hechos} hechos, {total_reglas} reglas.\n")
    print(AYUDA_TEXTO)
    return kb


# ============================================================================
# REPL (Read-Eval-Print Loop)
# ============================================================================

def repl(kb_dir: Path):
    """Bucle principal de interacción con el usuario."""
    kb = cargar_kb(kb_dir)

    while True:
        try:
            linea = sys.stdin.readline()
            if not linea:
                break
            linea = linea.strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        cmd, payload = parsea_comando(linea)
        if cmd is None:
            print("Comando no reconocido. Escribe 'ayuda'.")
            continue

        # Comandos de ayuda y control
        if cmd == "help":
            print(AYUDA_TEXTO)
            continue

        if cmd == "exit":
            print("Gracias por usar el sistema.")
            break

        if cmd == "reload":
            kb = cargar_kb(kb_dir)
            continue

        # Encadenamiento hacia adelante
        if cmd == "forward":
            n = kb.encadenar_adelante()
            print(f"Derivados {n} hechos nuevos.")
            continue

        # Afirmar y retraer hechos
        if cmd == "assert":
            print("Añadido." if kb.afirmar_hecho(payload) else "Ya existía.")
            continue

        if cmd == "retract":
            print("Eliminado." if kb.eliminar_hecho(payload) else "No existía.")
            continue

        # Consulta de grado (comando explícito)
        if cmd == "fuzzy":
            s, r, o = payload
            grado = kb.obtener_grado((
                normalizar_palabra(s),
                normalizar_relacion(r),
                normalizar_palabra(o),
            ))
            estado = "Buen maridaje" if grado >= FUZZY_UMBRAL_MARIDAJE else "Mal maridaje"
            print(f"{estado} (Grado: {grado})")
            continue

        # Consulta normal
        if cmd == "query":
            s, r, o = payload

            # Consulta sin variables: verificar existencia
            if not any(es_variable(x) for x in payload):
                trip_normalizado = (
                    normalizar_palabra(s),
                    normalizar_relacion(r),
                    normalizar_palabra(o),
                )
                grado = kb.obtener_grado(trip_normalizado)
                
                if grado <= 0.0:
                    print("No.")
                elif grado == 1.0:
                    print("Sí.")  # Lógica booleana: no mostrar grado
                else:
                    print(f"Sí. (Grado: {grado})")  # Lógica difusa: mostrar grado
                
                continue

            # Consulta con variables: buscar sustituciones
            patron = consulta_a_patron(payload, kb)
            imprimir_sustituciones(kb.consultar(patron))
            continue

        # Backward chaining
        if cmd == "bquery":
            patrones = []
            vars_interes = set()

            for trip in payload:
                pat = consulta_a_patron(trip, kb)
                patrones.append(pat)
                vars_interes |= {x for x in pat if x[0].isupper()}

            soluciones = []
            kb._buscar_atras(patrones, {}, soluciones, set())

            if not vars_interes:
                print("Sí." if soluciones else "No.")
            else:
                imprimir_sustituciones(soluciones, vars_interes)


# ============================================================================
# PUNTO DE ENTRADA
# ============================================================================

def main():
    """Punto de entrada del programa."""
    kb_dir = Path(sys.argv[1]) if len(sys.argv) == 2 else Path("kb")

    if not kb_dir.is_dir():
        print(f"ERROR: No existe el directorio KB: {kb_dir}", file=sys.stderr)
        sys.exit(1)

    repl(kb_dir)


if __name__ == "__main__":
    main()