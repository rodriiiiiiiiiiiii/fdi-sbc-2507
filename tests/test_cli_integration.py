import pytest
import sys

from sbc.engine import BaseConocimiento, normalizar_palabra, normalizar_relacion
from sbc.cli import (
    FACTS_AND_RULES_FILE,
    parsea_comandos,
    convierte_consulta_a_patron,
    var_mayuscula,
    print_sustituciones,
)


def crear_kb():
    """
    Carga la base de conocimiento completa desde los ficheros y
    realiza un encadenamiento hacia adelante inicial, igual que hace el CLI.
    """
    kb = BaseConocimiento()
    kb.cargar_hechos_y_reglas(FACTS_AND_RULES_FILE)
    kb.encadenar_adelante()
    return kb


def ejecutar_linea(kb, linea: str):
    """
    Ejecuta UNA línea de comando como haría el REPL, pero sin bucle
    interactivo. No gestiona 'salir' ni 'cargar!', porque aquí no hacen falta.
    Imprime por stdout igual que el CLI, así que pytest puede capturarlo.
    """
    cmd, payload = parsea_comandos(linea)

    if cmd is None:
        print("Comando no reconocido")
        return

    if cmd == "forward":
        n = kb.encadenar_adelante()
        print(f"Derivados {n} hechos nuevos.")
        return

    if cmd == "assert":
        trip = payload
        if trip is None:
            print("Formato de hecho inválido.")
            return
        añadido = kb.afirmar_hecho(trip)
        kb.encadenar_adelante()
        print("Añadido." if añadido else "Ya existía.")
        return

    if cmd == "retract":
        trip = payload
        if trip is None:
            print("Formato de hecho inválido.")
            return
        ok = kb.eliminar_hecho(trip)
        kb.encadenar_adelante()
        print("Eliminado." if ok else "No existía.")
        return

    if cmd == "fuzzy":
        trip = payload
        s_raw, r_raw, o_raw = trip
        s = normalizar_palabra(s_raw)
        r = normalizar_relacion(r_raw)
        o = normalizar_palabra(o_raw)
        certeza = kb.obtener_grado((s, r, o))
        print(f"Grado: {certeza}")
        return

    if cmd == "query":
        trip = payload  # viene preservando mayúsculas/comillas
        if trip is None:
            print("Formato de consulta inválido.")
            return

        s_raw, r_raw, o_raw = trip

        # ¿son variables?
        s_es_var = var_mayuscula(s_raw)
        r_es_var = var_mayuscula(r_raw)
        o_es_var = var_mayuscula(o_raw)

        sin_vars = not (s_es_var or r_es_var or o_es_var)

        # Política especial de consumo: Sí por defecto salvo que haya "evitar/prohibido"
        if sin_vars:
            # Normalización igual que en el CLI
            s = normalizar_palabra(s_raw)
            r = normalizar_relacion(r_raw)
            o = normalizar_palabra(o_raw)
            sustituciones = kb.consultar((s, r, o))
            print_sustituciones(sustituciones)
            return

        # Consulta general con patrón flexible (variables, comodines, etc.)
        patron = convierte_consulta_a_patron((s_raw, r_raw, o_raw), kb)
        sustituciones = kb.consultar(patron)
        print_sustituciones(sustituciones)
        return

    if cmd == "bquery":
        lista_tripletas = payload # Ahora es lista
        if not lista_tripletas:
            print("Formato de consulta invalido")
            return
        
        patrones = []
        vars_interes = set()
        
        for trip in lista_tripletas:
            pat = convierte_consulta_a_patron(trip, kb)
            patrones.append(pat)
            vars_interes.update({x for x in pat if x[0].isupper()})

        soluciones = []
        visited = set()
        kb._buscar_atras(patrones, {}, soluciones, visited)
        
        print_sustituciones(soluciones, vars_interes)
        return

    # Otros comandos (ayuda, salir, reload) no se usan en estos tests
    print("Comando no soportado en este test de integración")


@pytest.fixture
def kb_preparada():
    """
    Fixture que da una KB lista para usar en cada test.
    """
    return crear_kb()


# --- TESTS ORIGINALES DE INTEGRACIÓN ---


@pytest.mark.parametrize(
    "linea, esperado",
    [
        # El usuario es celíaco / intolerante al gluten, y la pizza contiene gluten
        ("usuario evitar pizza?", "Sí."),
        # El arroz no tiene nada problemático para el usuario → permitido
        ("razona si usuario comer arroz?", "Sí."),
        # Test de Negación (Comer lasaña -> No porque evita)
        ("razona si usuario comer lasaña?", "No."),
    ],
)
def test_politica_consumo_basica(kb_preparada, capsys, linea, esperado):
    ejecutar_linea(kb_preparada, linea)
    out = capsys.readouterr().out
    assert esperado in out

def test_logica_difusa_grados(kb_preparada, capsys):
    # Test de Grado Explícito
    ejecutar_linea(kb_preparada, "grado vino_tinto marida carne_roja?")
    out = capsys.readouterr().out
    assert "Grado: 1.0" in out
    
    # Test de Grado Medio/Bajo
    ejecutar_linea(kb_preparada, "grado agua marida todo?")
    out_b = capsys.readouterr().out
    assert "Grado: 0.5" in out_b

def test_consultas_compuestas(kb_preparada, capsys):
    # Prueba de la "Lista de la Compra" (Gazpacho: Ingredientes + Cantidad)
    # Esta prueba verifica que el parser de comas y la unificación múltiple funcionan
    ejecutar_linea(kb_preparada, "razona si gazpacho contiene ?I, ?I necesita ?C?")
    out = capsys.readouterr().out
    
    # Verificar que salen resultados con las variables instanciadas
    assert "?I = tomate_gazpacho" in out
    assert "?C = 500g" in out

def test_assert_retract(kb_preparada, capsys):
    ejecutar_linea(kb_preparada, "pepino cortar cubos.")
    capsys.readouterr()
    
    ejecutar_linea(kb_preparada, "X cortar cubos?")
    out = capsys.readouterr().out
    assert "pepino" in out
    
    ejecutar_linea(kb_preparada, "no pepino cortar cubos.")
    capsys.readouterr()
    
    ejecutar_linea(kb_preparada, "X cortar cubos?")
    out_final = capsys.readouterr().out
    assert "pepino" not in out_final


# --- TESTS EXTRA PARA REDONDEAR (assert, retract, descubrir!) ---

@pytest.fixture
def kb_sin_encadenar():
    """
    Fixture con KB cargada pero SIN encadenar_adelante todavía,
    para poder comprobar que 'descubrir!' realmente deriva hechos nuevos.
    """
    kb = BaseConocimiento()
    kb.cargar_hechos_y_reglas(FACTS_AND_RULES_FILE)
    # Ojo: aquí NO llamamos kb.encadenar_adelante()
    return kb


def test_descubrir_encadena_hechos(kb_sin_encadenar, capsys):
    """
    'descubrir!' debe lanzar el encadenamiento hacia adelante y
    derivar al menos un hecho nuevo (n > 0).
    """
    ejecutar_linea(kb_sin_encadenar, "descubrir!")
    out = capsys.readouterr().out

    assert "Derivados " in out
    # Queremos asegurarnos de que no ha dicho "Derivados 0 hechos nuevos."
    assert "Derivados 0 hechos nuevos." not in out


if __name__ == "__main__":
    # Esto permite ejecutar el archivo directamente con python
    # python tests/test_integration.py
    # Y llama a pytest para que ejecute los tests definidos arriba.
    sys.exit(pytest.main(["-v", __file__]))
