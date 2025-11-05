from typing import Dict, Optional, Tuple

Triplet = Tuple[str, str, str]
Subst = Dict[str, str]


def is_var(x: str) -> bool:
    """Una variable es cualquier token que empiece por '?', por ejemplo '?x'."""
    return isinstance(x, str) and x.startswith("?")


def unify_term(pat: str, val: str, theta: Subst) -> Optional[Subst]:
    """Unifica un término del patrón con un valor concreto bajo sustituciones theta."""
    if is_var(pat):
        # Conflicto: la variable ya estaba ligada a otro valor
        if pat in theta and theta[pat] != val:
            return None
        # Extiende/coopera con la sustitución actual
        new_theta = dict(theta)
        new_theta[pat] = val
        return new_theta
    # Si no es variable: debe coincidir exactamente
    return theta if pat == val else None


def unify_triplet(pat: Triplet, fact: Triplet, theta: Optional[Subst] = None) -> Optional[Subst]:
    """Unificación de una tripleta patrón con una tripleta hecho."""
    theta = {} if theta is None else dict(theta)
    for p, v in zip(pat, fact):
        theta = unify_term(p, v, theta)
        if theta is None:
            return None
    return theta


def apply(theta: Subst, trip: Triplet) -> Triplet:
    """Aplica una sustitución a una tripleta (solo reemplaza variables presentes en theta)."""
    s, r, o = trip
    return (
        theta.get(s, s),
        theta.get(r, r),
        theta.get(o, o),
    )
