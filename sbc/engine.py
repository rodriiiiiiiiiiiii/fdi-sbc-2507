from __future__ import annotations
from pathlib import Path
from typing import Dict, Tuple

class KnowledgeBase:
    """
    Carga kb/Ingredientes.txt con líneas:
      Ingrediente Accion <Herramienta o texto con espacios>

    Guarda un diccionario clave (ingrediente_lower, accion_lower) -> herramienta_original
    """
    def __init__(self, kb_dir: Path | str = "kb") -> None:
        self.kb_dir = Path(kb_dir)
        self.rules: Dict[Tuple[str, str], str] = {}

    def load_ingredients_actions(self, filename: str = "Ingredientes.txt") -> None:
        file = self.kb_dir / filename
        if not file.exists():
            raise FileNotFoundError(f"No existe la KB en: {file}")

        self.rules.clear()

        with file.open("r", encoding="utf-8") as fh:
            for raw in fh:
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                parts = line.split()
                if len(parts) < 3:
                    # Línea mal formada
                    continue

                ingrediente = parts[0]
                accion = parts[1]
                herramienta = " ".join(parts[2:])  # puede llevar espacios

                key = (ingrediente.lower(), accion.lower())
                self.rules[key] = herramienta

    def query_tool(self, ingrediente: str, accion: str) -> str | None:
        """Devuelve la herramienta/lugar para (ingrediente, acción), o None si no existe."""
        return self.rules.get((ingrediente.lower(), accion.lower()))