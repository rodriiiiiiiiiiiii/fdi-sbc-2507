from typing import Dict, Optional, Tuple

Tripleta = Tuple[str, str, str]
Sust = Dict[str, str]


def es_variable(x: str) -> bool:
    """Una variable es cualquier token que empiece por mayuscula, solo por mayuscula."""
    if not isinstance(x, str) or not x:
        return False

    return x.isupper() and x.isalpha()


def unificar_termino(pat: str, val: str, theta: Sust) -> Optional[Sust]:
    """Unifica un término del patrón con un valor concreto bajo sustituciones theta."""
    if es_variable(pat):
        # Conflicto: la variable ya estaba ligada a otro valor
        if pat in theta and theta[pat] != val:
            return None
        # Extiende/coopera con la sustitución actual
        nuevo = dict(theta)
        nuevo[pat] = val
        return nuevo
    # Si no es variable: debe coincidir exactamente
    return theta if pat == val else None


def unificar_tripleta(
    pat: Tripleta, hecho: Tripleta, theta: Optional[Sust] = None
) -> Optional[Sust]:
    """Unificación de una tripleta patrón con una tripleta hecho."""
    theta = {} if theta is None else dict(theta)
    for p, v in zip(pat, hecho):
        theta = unificar_termino(p, v, theta)
        if theta is None:
            return None
    return theta


def aplicar_sustituciones(theta: Sust, trip: Tripleta) -> Tripleta:
    """Aplica una sustitución a una tripleta (solo reemplaza variables presentes en theta)."""
    s, r, o = trip
    return (
        theta.get(s, s),
        theta.get(r, r),
        theta.get(o, o),
    )
