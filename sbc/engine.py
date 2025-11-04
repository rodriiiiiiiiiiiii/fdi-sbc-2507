from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .unify import Triplet, Subst, unify_triplet, apply

# Tipos
Rule = Tuple[List[Triplet], Triplet]  # (premisas, conclusión)


def _norm_token(tok: str) -> str:
    """Normaliza un token de KB/CLI: a minúsculas y sin espacios laterales."""
    return tok.strip().lower()


def _split_triplet_line(line: str) -> Optional[Triplet]:
    """
    Convierte una línea 'a b c...'
    a tripleta (a, b, c_rest). Devuelve None si la línea no tiene >=3 tokens.
    """
    line = _norm_token(line)
    if not line or line.startswith("#"):
        return None
    parts = line.split()
    if len(parts) < 3:
        return None
    s, r = parts[0], parts[1]
    o = " ".join(parts[2:])
    return (s, r, o)


def _parse_rule_line(line: str) -> Optional[Rule]:
    """
    Formato muy simple de reglas en kb/Reglas.txt (opcional):
      (?a contiene ?b) (?b contiene ?c) -> (?a contiene ?c)

    Las premisas se escriben como varias tripletas entre paréntesis,
    separadas por espacios, y '->' antes de la conclusión.
    Variables empiezan por '?'. Objetos con espacios deben ir con '_' en KB.
    """
    line = _norm_token(line)
    if not line or line.startswith("#"):
        return None
    if "->" not in line:
        return None
    left, right = [x.strip() for x in line.split("->", 1)]
    if not left or not right:
        return None

    def parse_trip_group(txt: str) -> List[Triplet]:
        trips: List[Triplet] = []
        buf = ""
        depth = 0
        for ch in txt:
            if ch == "(":
                depth += 1
                if depth == 1:
                    buf = ""
                else:
                    buf += ch
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    parts = buf.strip().split()
                    if len(parts) >= 3:
                        trips.append((parts[0], parts[1], " ".join(parts[2:])))
                else:
                    buf += ch
            else:
                if depth >= 1:
                    buf += ch
        return trips

    premisas = parse_trip_group(left)
    concls = parse_trip_group(right)
    if not premisas or not concls:
        return None
    return (premisas, concls[0])


DEFAULT_RULES: List[Rule] = [
    # Transitividad de 'contiene'
    ([("?a", "contiene", "?b"), ("?b", "contiene", "?c")], ("?a", "contiene", "?c")),
    # Alergia genérica: (u es c) & (c alérgico s) & (a contiene s) -> (u evitar a)
    (
        [("?u", "es", "?c"), ("?c", "alérgico", "?s"), ("?a", "contiene", "?s")],
        ("?u", "evitar", "?a"),
    ),
]


@dataclass
class KnowledgeBase:
    facts: Set[Triplet] = field(default_factory=set)     # Base de hechos (incluye memoria de trabajo)
    rules: List[Rule] = field(default_factory=list)      # Reglas de producción
    fact_files: List[Path] = field(default_factory=list) # Rutas usadas para carga (informativo)

    # ---------- Carga ----------
    def load_facts_file(self, path: Path) -> int:
        """Carga hechos desde un fichero de texto con tripletas 's r o...' (una por línea)."""
        added = 0
        if not path.exists():
            return 0
        self.fact_files.append(path)
        for raw in path.read_text(encoding="utf-8").splitlines():
            t = _split_triplet_line(raw)
            if t is None:
                continue
            if t not in self.facts:
                self.facts.add(t)
                added += 1
        return added

    def load_rules_file(self, path: Path) -> int:
        """Carga reglas desde un fichero; si no existe, no falla."""
        added = 0
        if not path.exists():
            return 0
        for raw in path.read_text(encoding="utf-8").splitlines():
            r = _parse_rule_line(raw)
            if r is None:
                continue
            self.rules.append(r)
            added += 1
        return added

    def load_defaults_when_missing(self) -> None:
        """Añade reglas por defecto si no hay ninguna cargada."""
        if not self.rules:
            self.rules.extend(DEFAULT_RULES)

    # ---------- Operaciones básicas ----------
    def assert_fact(self, trip: Triplet) -> bool:
        """Añade un hecho a la memoria de trabajo. Devuelve True si es nuevo."""
        if trip in self.facts:
            return False
        self.facts.add(trip)
        return True

    def retract_fact(self, trip: Triplet) -> bool:
        """Elimina un hecho (si existe)."""
        if trip in self.facts:
            self.facts.remove(trip)
            return True
        return False

    # ---------- Consultas ----------
    def query(self, pattern: Triplet) -> List[Subst]:
        """
        Devuelve todas las sustituciones que hacen cierto el patrón frente a los hechos actuales.
        Si el patrón no tiene variables y el hecho exacto existe, devolverá [{}] como 'sí'.
        """
        results: List[Subst] = []
        for f in self.facts:
            theta = unify_triplet(pattern, f)
            if theta is not None:
                results.append(theta)
        return results

    # ---------- Encadenamiento hacia delante ----------
    def forward_chain(self) -> int:
        """
        Aplica reglas hasta punto fijo. Devuelve el número de hechos NUEVOS derivados.
        Algoritmo de join/backtracking simple; suficiente para el tamaño de la práctica.
        """
        added_total = 0
        changed = True
        while changed:
            changed = False
            for premisas, concl in self.rules:
                # backtracking sobre premisas
                def backtrack(i: int, theta: Subst) -> int:
                    if i == len(premisas):
                        # Instanciar conclusión y añadir si es nueva
                        h = apply(theta, concl)
                        if h not in self.facts:
                            self.facts.add(h)
                            return 1
                        return 0

                    added_here = 0
                    pat = premisas[i]
                    for f in list(self.facts):
                        theta2 = unify_triplet(pat, f, theta)
                        if theta2 is not None:
                            added_here += backtrack(i + 1, theta2)
                    return added_here

                n_new = backtrack(0, {})
                if n_new > 0:
                    added_total += n_new
                    changed = True
        return added_total
