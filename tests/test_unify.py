from loguru import logger
from sbc import unify


def main():
    logger.info("Tests de unify.py")

    u = unify.unificar_tripleta(("X", "come", "Y"), ("juan", "come", "pizza"))
    assert u == {"X": "juan", "Y": "pizza"}
    logger.info("Unificación básica correcta")

    u = unify.unificar_tripleta(("X", "come", "X"), ("juan", "come", "pizza"))
    assert u is None
    logger.info("Detección de conflicto OK")

    u = unify.unificar_tripleta(("juan", "come", "pizza"), ("juan", "come", "pizza"))
    assert u == {}
    logger.info("Coincidencia exacta OK")

    logger.success("Todos los tests de unify.py pasados")


if __name__ == "__main__":
    main()
