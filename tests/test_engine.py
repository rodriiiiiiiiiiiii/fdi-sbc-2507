from loguru import logger
from sbc.engine import BaseConocimiento


def main():
    logger.info("Tests del motor SBC")

    kb = BaseConocimiento()
    # Inyectamos hechos directamente (sin leer ficheros)
    kb.afirmar_hecho(("pizza", "contiene", "queso"))
    kb.afirmar_hecho(("queso", "contiene", "leche"))

    # Añadimos una regla de transitividad genérica
    kb.reglas.append((
    [
        ("?a", "contiene", "?b"),
        ("?b", "contiene", "?c")
    ],
    ("?a", "contiene", "?c")
))

    # Ejecutamos inferencia
    kb.encadenar_adelante()

    assert ("pizza", "contiene", "leche") in kb.hechos
    logger.info("Inferencia transitiva OK")

    # Comprobamos que la KB no rompe si se repiten hechos
    kb.afirmar_hecho(("pizza", "contiene", "queso"))
    assert len(kb.hechos) >= 3
    logger.info("Manejo de duplicados OK")

    logger.success("Todos los tests de engine pasados")


if __name__ == "__main__":
    main()
