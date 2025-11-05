from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Set, Tuple

from .unify import Triplet, Subst, unify_triplet, apply
import unicodedata

REL_CANON = {
    # verbos de “consumo”
    "comer": "comer",
    "poder": "comer",
    "puede": "comer",
    "beber": "comer",
    "tomar": "comer",
    "consumir": "comer",
    "ingerir": "comer",
    # por si aparece “puede comer”
    "puede_comer": "comer",

    # otras relaciones equivalentes
    "alergico": "alérgico",   # sin tilde → con tilde
}

def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")

def _canon_rel(r: str) -> str:
    r0 = _strip_accents(r.strip().lower())
    r0 = r0.replace(" ", "_")  # “puede comer” → “puede_comer” si viniera así
    return REL_CANON.get(r0, r.strip().lower())

def _canon_token(tok: str) -> str:
    # normaliza acentos PERO respeta variables ?x
    if tok.startswith("?"):
        return tok
    return _strip_accents(tok.strip().lower())

# Tipos
Rule = Tuple[List[Triplet], Triplet]  # (premisas, conclusión)


def _norm_token(tok: str) -> str:
    return _canon_token(tok)


def _split_triplet_line(line: str) -> Optional[Triplet]:
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    parts = line.split()
    if len(parts) < 3:
        return None
    s_raw, r_raw = parts[0], parts[1]
    o_raw = " ".join(parts[2:])

    s = _canon_token(s_raw)
    r = _canon_rel(r_raw)          
    o = _canon_token(o_raw)        
    return (s, r, o)



def _parse_rule_line(line: str) -> Optional[Rule]:
    """
    Formato simple de reglas en kb/Reglas.txt (opcional):
      (?a contiene ?b) (?b contiene ?c) -> (?a contiene ?c)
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
    # Alergia genérica por pertenencia a clase
    ([("?u", "es", "?c"), ("?c", "alérgico", "?s"), ("?a", "contiene", "?s")], ("?u", "evitar", "?a")),
    # Alergia directa del usuario
    ([("?u", "alérgico", "?s"), ("?a", "contiene", "?s")], ("?u", "evitar", "?a")),
]


@dataclass
class KnowledgeBase:
    # Hechos base (lo que carga el usuario o añade con '.')
    base_facts: Set[Triplet] = field(default_factory=set)
    # Memoria actual = base_facts + derivados (se recalcula en forward_chain)
    facts: Set[Triplet] = field(default_factory=set)
    rules: List[Rule] = field(default_factory=list)
    fact_files: List[Path] = field(default_factory=list)

    # ---------- Carga ----------
    def load_facts_file(self, path: Path) -> int:
        """Carga hechos desde un fichero de texto (tripletas 's r o...' por línea)."""
        added = 0
        if not path.exists():
            return 0
        self.fact_files.append(path)
        for raw in path.read_text(encoding="utf-8").splitlines():
            t = _split_triplet_line(raw)
            if t is None:
                continue
            if t not in self.base_facts:
                self.base_facts.add(t)
                added += 1
        # Sin derivar aún: reflejamos en facts para consultas triviales antes de encadenar
        self.facts = set(self.base_facts)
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

    @property
    def vocab(self) -> Set[str]:
        """
        Vocabulario aproximado de la KB: tokens de sujeto, relación
        y palabras del objeto (se separa por espacios). Se recalcula
        desde los hechos *actuales* (incluye derivados).
        """
        v: Set[str] = set()
        for s, r, o in self.facts:
            v.add(s)
            v.add(r)
            for tok in o.split():
                v.add(tok)
        return v

    # ---------- Operaciones básicas ----------
    def assert_fact(self, trip: Triplet) -> bool:
        """Añade un hecho base. Devuelve True si es nuevo."""
        if trip in self.base_facts:
            return False
        self.base_facts.add(trip)
        self.facts.add(trip)
        return True

    def retract_fact(self, trip: Triplet) -> bool:
        """Elimina un hecho base (si existe). Los derivados se recalcularán en forward_chain."""
        if trip in self.base_facts:
            self.base_facts.remove(trip)
            # También lo quitamos de la vista actual; los derivados se limpiarán al encadenar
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
        Recalcula la clausura desde *cero*:
          - Resetea facts = base_facts
          - Aplica reglas hasta punto fijo
        Devuelve el número de hechos *nuevos derivados* añadidos respecto a base_facts.
        """
        # Reiniciar memoria actual con los hechos base
        self.facts = set(self.base_facts)

        added_total = 0
        changed = True
        while changed:
            changed = False
            for premisas, concl in self.rules:
                # backtracking sobre premisas
                def backtrack(i: int, theta: Subst) -> int:
                    if i == len(premisas):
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

        # Solo cuenta como “derivados” lo que no está en base_facts
        return sum(1 for f in self.facts if f not in self.base_facts)
