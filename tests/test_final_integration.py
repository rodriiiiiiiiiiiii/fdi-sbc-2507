import pytest
import sys
from io import StringIO
from unittest.mock import patch

# Ajusta los imports según tu estructura de carpetas
from sbc.engine import BaseConocimiento
from sbc.cli import (
    FACTS_AND_RULES_FILE, 
    parsea_comandos,
    convierte_consulta_a_patron,
    repl
)

# -------------------------------------------------------------------------
# FIXTURES Y UTILIDADES
# -------------------------------------------------------------------------

@pytest.fixture
def kb_real():
    """Carga la KB real desde los archivos del proyecto."""
    kb = BaseConocimiento()
    # Carga unificada desde el archivo KB.txt
    kb.cargar_hechos_y_reglas(FACTS_AND_RULES_FILE) 
    kb.encadenar_adelante()
    return kb

def ejecutar_comando(kb, entrada, capsys):
    """Simula la ejecución de un comando replicando la lógica exacta del CLI."""
    cmd, payload = parsea_comandos(entrada)
    
    if cmd == "query":
        # Lógica de QUERY (Existencia o Variables)
        s, r, o = payload
        
        # Simulamos la lógica de cli.py:
        # 1. Convertimos a patrón (detecta variables en Mayúsculas)
        patron = convierte_consulta_a_patron(payload, kb)
        
        # 2. Consultamos
        sustituciones = kb.consultar(patron)
        
        # 3. Imprimimos
        if not sustituciones:
            print("No.")
        elif all(len(d) == 0 for d in sustituciones):
            print("Sí.")
        else:
            for i, theta in enumerate(sustituciones, 1):
                l = ", ".join(f"{k} = {v}" for k, v in theta.items())
                print(f"{i}) {l}")

    elif cmd == "bquery":
        # Lógica de BQUERY (Razona si)
        patron = convierte_consulta_a_patron(payload, kb)
        sustituciones = kb.consultar_atras(patron)
        if not sustituciones:
            print("No.")
        elif all(len(d) == 0 for d in sustituciones):
            print("Sí.")
        else:
            for i, theta in enumerate(sustituciones, 1):
                l = ", ".join(f"{k} = {v}" for k, v in theta.items())
                print(f"{i}) {l}")

    elif cmd == "assert":
        kb.afirmar_hecho(payload)
        kb.encadenar_adelante()
        print("Añadido.")

    elif cmd == "retract":
        kb.eliminar_hecho(payload)
        kb.encadenar_adelante()
        print("Eliminado.")
        
    elif cmd == "forward":
        n = kb.encadenar_adelante()
        print(f"Derivados {n} hechos nuevos.")

# -------------------------------------------------------------------------
# TESTS DE COMANDOS
# -------------------------------------------------------------------------

def test_assert_y_retract(kb_real, capsys):
    # 1. ASSERT: Añadir un hecho nuevo
    ejecutar_comando(kb_real, "manzana roja color.", capsys)
    out = capsys.readouterr().out
    assert "Añadido." in out
    
    # Verificar que existe
    ejecutar_comando(kb_real, "manzana roja color?", capsys)
    assert "Sí." in capsys.readouterr().out

    # 2. RETRACT: Eliminar el hecho
    ejecutar_comando(kb_real, "no manzana roja color.", capsys)
    assert "Eliminado." in capsys.readouterr().out
    
    # Verificar que ya no existe
    ejecutar_comando(kb_real, "manzana roja color?", capsys)
    assert "No." in capsys.readouterr().out

def test_query_existencia_simple(kb_real, capsys):
    # Hecho que sabemos que existe en tu KB
    ejecutar_comando(kb_real, "tomate cortar rodajas?", capsys)
    assert "Sí." in capsys.readouterr().out
    
    # Hecho falso
    ejecutar_comando(kb_real, "tomate cortar cubos?", capsys)
    assert "No." in capsys.readouterr().out

def test_query_con_variables(kb_real, capsys):
    # ¿Qué herramienta se usa para cortar rodajas? (Variable X en mayúscula)
    ejecutar_comando(kb_real, "X cortar rodajas?", capsys)
    out = capsys.readouterr().out
    
    # Debe encontrar tomate, zanahoria, fresas...
    assert "tomate" in out
    assert "zanahoria" in out

def test_descubrir_forward_chaining(kb_real, capsys):
    # Ejecutar descubrimiento explícito
    ejecutar_comando(kb_real, "descubrir!", capsys)
    out = capsys.readouterr().out
    
    # Debe decir cuántos hechos nuevos
    # Forzamos un hecho nuevo para ver que el contador sube
    kb_real.afirmar_hecho(("usuario", "alergico", "manzana"))
    ejecutar_comando(kb_real, "descubrir!", capsys)
    out = capsys.readouterr().out
    
    assert "Derivados" in out
    
    # Verificar la deducción (usuario evitar manzana)
    ejecutar_comando(kb_real, "usuario evitar manzana?", capsys)
    assert "Sí." in capsys.readouterr().out

def test_razona_si_backward_chaining(kb_real, capsys):
    # Prueba compleja: Evitación transitiva (Lasaña -> Pasta -> Harina -> Gluten)
    ejecutar_comando(kb_real, "razona si usuario evitar lasana?", capsys)
    out = capsys.readouterr().out
    assert "Sí." in out

def test_razona_si_con_variables(kb_real, capsys):
    # ¿Qué debe evitar el usuario? (Variable P)
    ejecutar_comando(kb_real, "razona si usuario evitar P?", capsys)
    out = capsys.readouterr().out
    
    # Debe listar cosas prohibidas
    assert "cerdo" in out or "gluten" in out or "pizza" in out

def test_carga_kb_inicial(capsys):
    # Prueba la función de carga real del CLI.
    # Usamos StringIO para simular que el usuario escribe "salir" inmediatamente.
    with patch('sys.stdin', new=StringIO("salir\n")):
        try:
            repl()
        except SystemExit:
            pass
        except StopIteration:
            pass
            
    out = capsys.readouterr().out
    # Verificar que imprime el resumen
    assert "KB cargada:" in out
    assert "hechos" in out
    assert "reglas" in out

# -------------------------------------------------------------------------
# MAIN (PARA EJECUTAR DIRECTAMENTE)
# -------------------------------------------------------------------------

if __name__ == "__main__":
    # Llama a pytest programáticamente sobre este mismo archivo
    # -v: verbose (muestra cada test)
    sys.exit(pytest.main(["-v", __file__]))
