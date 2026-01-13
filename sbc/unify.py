from typing import Dict, Optional, Tuple

Tripleta = Tuple[str, str, str]
Sustitucion = Dict[str, str]


# -------------------------------------------------
# Utilidades
# -------------------------------------------------

def es_variable(token: str) -> bool:
    """
    Una variable es cualquier string no vacío que empieza por mayúscula.
    El motor ya normaliza variables antes de llegar aquí.
    """
    return isinstance(token, str) and bool(token) and token[0].isupper()


# -------------------------------------------------
# Unificación
# -------------------------------------------------

def unificar_termino(
    patron: str,
    valor: str,
    theta: Sustitucion
) -> Optional[Sustitucion]:
    """
    Unifica un término del patrón con un valor bajo la sustitución actual.

    Reglas:
    - Si el patrón es una variable:
        - Si ya está ligada y no coincide → fallo
        - Si no está ligada → se liga
    - Si no es variable:
        - Debe coincidir exactamente con el valor
    """
    if es_variable(patron):
        ligado = theta.get(patron)
        if ligado is not None and ligado != valor:
            return None

        nueva = dict(theta)
        nueva[patron] = valor
        return nueva

    return theta if patron == valor else None


def unificar_tripleta(
    patron: Tripleta,
    hecho: Tripleta,
    theta: Optional[Sustitucion] = None
) -> Optional[Sustitucion]:
    """
    Unifica una tripleta patrón (con variables) con una tripleta hecho (literal).
    """
    sustitucion = {} if theta is None else dict(theta)

    for p, v in zip(patron, hecho):
        sustitucion = unificar_termino(p, v, sustitucion)
        if sustitucion is None:
            return None

    return sustitucion


# -------------------------------------------------
# Aplicación de sustituciones
# -------------------------------------------------

def aplicar_sustituciones(
    theta: Sustitucion,
    tripleta: Tripleta
) -> Tripleta:
    """
    Aplica una sustitución a una tripleta.
    Solo reemplaza los tokens presentes en theta.
    """
    s, r, o = tripleta
    return (
        theta.get(s, s),
        theta.get(r, r),
        theta.get(o, o),
    )
