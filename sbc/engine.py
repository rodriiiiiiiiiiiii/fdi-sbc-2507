from pathlib import Path
import unicodedata
import ast
import operator as _op
from collections import defaultdict

from .unify import unificar_tripleta, aplicar_sustituciones

DEFAULT_GRADO = 1.0


# ============================================================================
# NORMALIZACIÓN DE TEXTO
# ============================================================================

def quitar_tildes(texto: str) -> str:
    """Elimina acentos y diacríticos de un texto."""
    texto_norm = unicodedata.normalize("NFD", texto)
    return "".join(c for c in texto_norm if unicodedata.category(c) != "Mn")


def normalizar_palabra(palabra: str) -> str:
    """
    Normaliza una palabra:
    - Variables (mayúscula inicial, no "?X") -> MAYÚSCULAS sin tildes
    - Literales -> minúsculas sin tildes
    """
    if not palabra:
        return ""
    
    token = palabra.strip()
    if token and token[0].isupper() and not token.startswith("?"):
        return quitar_tildes(token).upper()
    
    return quitar_tildes(token).lower()


def normalizar_relacion(relacion: str) -> str:
    """Normaliza una relación a minúsculas sin tildes."""
    return quitar_tildes(relacion).strip().lower()


def normalizar_relacion_o_variable(tok: str) -> str:
    """
    Normaliza una relación que puede ser variable:
    - Variable (mayúscula) -> MAYÚSCULAS
    - Literal -> minúsculas
    """
    tok = quitar_tildes(tok).strip()
    if tok and tok[0].isupper() and not tok.startswith("?"):
        return tok.upper()
    return tok.lower()


# ============================================================================
# PARSING DE HECHOS
# ============================================================================

def partir_tripleta(linea: str):
    """
    Parsea un hecho: S r O [grado].
    Devuelve (s, r, o, grado) o None si no es válido.
    """
    if not linea:
        return None
    
    linea = linea.strip()
    if not linea or linea.startswith("#") or linea.startswith("-"):
        return None
    
    grado = DEFAULT_GRADO
    
    # Extraer grado opcional [valor]
    if "]" in linea and "[" in linea:
        try:
            idx_inicio = linea.rfind("[")
            idx_fin = linea.rfind("]")
            if idx_inicio != -1 and idx_fin != -1 and idx_inicio < idx_fin:
                contenido = linea[idx_inicio + 1:idx_fin].strip()
                grado = float(contenido)
                linea = linea[:idx_inicio].strip()
        except ValueError:
            pass
    
    if linea.endswith("."):
        linea = linea[:-1].strip()
    
    partes = linea.split()
    if len(partes) < 3:
        return None
    
    s = normalizar_palabra(partes[0])
    r = normalizar_relacion_o_variable(partes[1])
    o = normalizar_palabra(" ".join(partes[2:]))
    
    return (s, r, o, grado)


# ============================================================================
# PARSING DE REGLAS
# ============================================================================

_OPS_COMPARACION = ["<=", ">=", "!=", "==", "<", ">"]


def _clasificar_corchete(contenido: str):
    """
    Clasifica el contenido entre corchetes:
    - condicion: si contiene operadores de comparación
    - peso: si es float entre 0 y 1
    - precedencia: si es int/float > 1
    """
    c = contenido.strip()
    
    if any(op in c for op in _OPS_COMPARACION):
        return ("condicion", c)
    
    try:
        x = float(c)
        if 0.0 <= x <= 1.0:
            return ("peso", x)
        return ("precedencia", int(x))
    except ValueError:
        return ("ignorar", None)


def parsear_regla(linea: str):
    """
    Parsea una regla: cabeza <- p1, p2, ... [condicion] ... [peso|precedencia].
    Devuelve (premisas, conclusion, peso, precedencia, condiciones) o None.
    """
    if not linea:
        return None
    
    linea = linea.split("#", 1)[0].strip()
    if not linea or "<-" not in linea:
        return None
    
    if linea.endswith("."):
        linea = linea[:-1].strip()
    
    peso = DEFAULT_GRADO
    precedencia = 0
    condiciones_finales = []
    
    # Extraer corchetes finales (peso/precedencia)
    while linea.endswith("]") and "[" in linea:
        idx_inicio = linea.rfind("[")
        idx_fin = linea.rfind("]")
        if idx_inicio == -1 or idx_fin == -1 or idx_inicio > idx_fin:
            break
        
        contenido = linea[idx_inicio + 1:idx_fin].strip()
        tipo, valor = _clasificar_corchete(contenido)
        linea = (linea[:idx_inicio] + linea[idx_fin + 1:]).strip()
        
        if tipo == "peso":
            peso = float(valor)
        elif tipo == "precedencia":
            precedencia = int(valor)
        elif tipo == "condicion":
            condiciones_finales.append(valor)
    
    # Separar cabeza y cuerpo
    cabeza_txt, cuerpo_txt = linea.split("<-", 1)
    cabeza_txt = cabeza_txt.strip()
    cuerpo_txt = cuerpo_txt.strip()
    
    # Parsear conclusión
    res = partir_tripleta(cabeza_txt)
    if not res:
        return None
    conclusion = (res[0], res[1], res[2])
    
    # Parsear premisas y condiciones del cuerpo
    premisas = []
    condiciones = list(condiciones_finales)
    
    for parte in cuerpo_txt.split(","):
        parte = parte.strip()
        if not parte:
            continue
        
        # Condición aritmética en el cuerpo
        if parte.startswith("[") and parte.endswith("]"):
            contenido = parte[1:-1].strip()
            tipo, valor = _clasificar_corchete(contenido)
            if tipo == "condicion":
                condiciones.append(valor)
            continue
        
        # Premisa normal
        t = partir_tripleta(parte)
        if not t:
            return None
        premisas.append((t[0], t[1], t[2]))
    
    if not premisas:
        return None
    
    return (premisas, conclusion, peso, precedencia, condiciones)


# ============================================================================
# EVALUACIÓN SEGURA DE CONDICIONES ARITMÉTICAS
# ============================================================================

_ALLOWED_BINOPS = {
    ast.Add: _op.add,
    ast.Sub: _op.sub,
    ast.Mult: _op.mul,
    ast.Div: _op.truediv,
    ast.Pow: _op.pow,
    ast.Mod: _op.mod,
}

_ALLOWED_UNARYOPS = {
    ast.UAdd: lambda x: +x,
    ast.USub: lambda x: -x,
}

_ALLOWED_CMPOPS = {
    ast.Lt: _op.lt,
    ast.LtE: _op.le,
    ast.Gt: _op.gt,
    ast.GtE: _op.ge,
    ast.Eq: _op.eq,
    ast.NotEq: _op.ne,
}


def _to_number(v):
    """Convierte un valor a número si es posible."""
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        try:
            return float(v)
        except ValueError:
            return None
    return None


def _eval_expr(node, env):
    """Evalúa recursivamente un AST de expresión aritmética."""
    if isinstance(node, ast.Constant):
        return _to_number(node.value)
    
    if isinstance(node, ast.Name):
        val = env.get(node.id)
        return _to_number(val) if val is not None else None
    
    if isinstance(node, ast.BinOp):
        left = _eval_expr(node.left, env)
        right = _eval_expr(node.right, env)
        if left is None or right is None:
            return None
        op_func = _ALLOWED_BINOPS.get(type(node.op))
        if not op_func:
            return None
        try:
            return op_func(left, right)
        except (ZeroDivisionError, OverflowError):
            return None
    
    if isinstance(node, ast.UnaryOp):
        operand = _eval_expr(node.operand, env)
        if operand is None:
            return None
        op_func = _ALLOWED_UNARYOPS.get(type(node.op))
        if not op_func:
            return None
        return op_func(operand)
    
    return None


def evaluar_condicion(cond_str: str, theta: dict) -> bool:
    """
    Evalúa una condición aritmética (ej: "X >= Y") con las sustituciones.
    Devuelve True si se cumple, False en caso contrario.
    """
    try:
        tree = ast.parse(cond_str, mode="eval")
        node = tree.body
        
        if not isinstance(node, ast.Compare) or len(node.ops) != 1:
            return False
        
        left = _eval_expr(node.left, theta)
        right = _eval_expr(node.comparators[0], theta)
        
        if left is None or right is None:
            return False
        
        op_func = _ALLOWED_CMPOPS.get(type(node.ops[0]))
        if not op_func:
            return False
        
        return op_func(left, right)
    
    except Exception:
        return False


# ============================================================================
# BASE DE CONOCIMIENTO
# ============================================================================

class BaseConocimiento:
    """
    Motor de inferencia con:
    - Hechos (tripletas con grado y precedencia)
    - Reglas (forward y backward chaining)
    - Lógica difusa (grados de verdad)
    """
    
    def __init__(self):
        self.hechos = set()
        self.hechos_base = set()
        self.reglas = []
        self.grados = {}
        self.precedencias = {}
        self.vocab = set()
        
        # Índices para búsqueda eficiente
        self.idx_r = defaultdict(set)    # relacion -> {tripletas}
        self.idx_sr = defaultdict(set)   # (sujeto, relacion) -> {tripletas}
    
    # ========================================================================
    # GESTIÓN DE VOCABULARIO E ÍNDICES
    # ========================================================================
    
    def _reconstruir_vocabulario(self):
        """Reconstruye el vocabulario desde los hechos actuales."""
        self.vocab = set()
        for s, r, o in self.hechos:
            self.vocab.add(s)
            self.vocab.add(r)
            self.vocab.add(o)
    
    def _reconstruir_indices(self):
        """Reconstruye los índices de búsqueda."""
        self.idx_r.clear()
        self.idx_sr.clear()
        for trip in self.hechos:
            s, r, o = trip
            self.idx_r[r].add(trip)
            self.idx_sr[(s, r)].add(trip)
    
    def _eliminar_trip(self, trip):
        """Elimina una tripleta del sistema."""
        if trip in self.hechos:
            self.hechos.discard(trip)
            s, r, o = trip
            self.idx_r[r].discard(trip)
            self.idx_sr[(s, r)].discard(trip)
            self.grados.pop(trip, None)
            self.precedencias.pop(trip, None)
    
    # ========================================================================
    # CARGA DESDE ARCHIVOS
    # ========================================================================
    
    def cargar_hechos_y_reglas(self, ruta: Path):
        """Carga hechos y reglas desde un archivo."""
        hechos_nuevos = 0
        reglas_nuevas = 0
        
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if not linea or linea.startswith("#"):
                continue
            
            # Intentar parsear como regla
            regla = parsear_regla(linea)
            if regla:
                self.reglas.append(regla)
                reglas_nuevas += 1
                continue
            
            # Intentar parsear como hecho
            hecho = partir_tripleta(linea)
            if hecho:
                s, r, o, grado = hecho
                trip = (s, r, o)
                
                if trip not in self.hechos_base:
                    self.hechos_base.add(trip)
                    self.hechos.add(trip)
                    self.grados[trip] = grado
                    self.precedencias[trip] = 0
                    hechos_nuevos += 1
        
        self._reconstruir_vocabulario()
        self._reconstruir_indices()
        
        return hechos_nuevos, reglas_nuevas
    
    # ========================================================================
    # AFIRMACIÓN Y RETRACCIÓN DE HECHOS
    # ========================================================================
    
    def afirmar_hecho(self, dato):
        """Añade un hecho nuevo a la base."""
        if not dato or len(dato) < 3:
            return False
        
        s, r, o = dato[0], dato[1], dato[2]
        grado = dato[3] if len(dato) > 3 else DEFAULT_GRADO
        
        s = normalizar_palabra(s)
        r = normalizar_relacion(r)
        o = normalizar_palabra(o)
        trip = (s, r, o)
        
        if trip in self.hechos:
            return False
        
        self.hechos.add(trip)
        self.hechos_base.add(trip)
        self.grados[trip] = grado
        self.precedencias[trip] = 0
        self.idx_r[r].add(trip)
        self.idx_sr[(s, r)].add(trip)
        self.vocab.update([s, r, o])
        
        return True
    
    def eliminar_hecho(self, dato):
        """Elimina un hecho de la base."""
        if not dato or len(dato) < 3:
            return False
        
        s = normalizar_palabra(dato[0])
        r = normalizar_relacion(dato[1])
        o = normalizar_palabra(dato[2])
        trip = (s, r, o)
        
        if trip not in self.hechos_base:
            return False
        
        self.hechos_base.discard(trip)
        self._eliminar_trip(trip)
        self._reconstruir_vocabulario()
        
        return True
    
    # ========================================================================
    # CONSULTAS
    # ========================================================================
    
    def consultar(self, patron):
        """
        Consulta con patrón (puede contener variables).
        Devuelve lista de sustituciones que unifican.
        """
        soluciones = []
        
        for hecho in self.hechos:
            theta = unificar_tripleta(patron, hecho)
            if theta is not None:
                soluciones.append(theta)
        
        return soluciones
    
    def obtener_grado(self, trip):
        """Devuelve el grado de verdad de una tripleta."""
        return self.grados.get(trip, 0.0)
    
    # ========================================================================
    # RENOMBRADO DE VARIABLES EN REGLAS
    # ========================================================================
    
    def _renombrar_regla(self, premisas, conclusion, peso, prec, condiciones):
        """Renombra variables en una regla para evitar colisiones."""
        import random
        sufijo = f"_{random.randint(100000, 999999)}"
        
        def renombrar_token(t):
            if isinstance(t, str) and t and t[0].isupper():
                return t + sufijo
            return t
        
        def renombrar_trip(trip):
            return tuple(renombrar_token(x) for x in trip)
        
        premisas_nuevas = [renombrar_trip(p) for p in premisas]
        conclusion_nueva = renombrar_trip(conclusion)
        condiciones_nuevas = []
        
        for cond in condiciones:
            cond_nueva = cond
            # Reemplazar variables en condición
            try:
                tree = ast.parse(cond, mode="eval")
                
                class VariableCollector(ast.NodeVisitor):
                    def __init__(self):
                        self.variables = set()
                    
                    def visit_Name(self, node):
                        self.variables.add(node.id)
                
                collector = VariableCollector()
                collector.visit(tree)
                
                for var in collector.variables:
                    cond_nueva = _repl_word(cond_nueva, var, var + sufijo)
            except Exception:
                pass
            
            condiciones_nuevas.append(cond_nueva)
        
        return premisas_nuevas, conclusion_nueva, peso, prec, condiciones_nuevas
    
    # ========================================================================
    # INSERCIÓN DE HECHOS DEDUCIDOS
    # ========================================================================
    
    def _insertar_deducido(self, trip, grado_final, precedencia_regla):
        """
        Inserta un hecho deducido respetando precedencia y grado.
        Devuelve 1 si se añade algo nuevo, 0 en caso contrario.
        """
        s, r, o = trip
        
        # Sin precedencia: solo actualizar si mejora el grado
        if precedencia_regla <= 0:
            g_old = self.grados.get(trip, 0.0)
            if trip not in self.hechos or grado_final > g_old:
                self.hechos.add(trip)
                self.grados[trip] = grado_final
                self.precedencias.setdefault(trip, 0)
                self.idx_r[r].add(trip)
                self.idx_sr[(s, r)].add(trip)
                return 1
            return 0
        
        # Con precedencia: competir dentro del mismo (s, r)
        existentes = list(self.idx_sr.get((s, r), set()))
        best_prec = max((self.precedencias.get(t, 0) for t in existentes), default=-1)
        
        # Si ya hay algo con mayor precedencia, rechazar
        if best_prec > precedencia_regla:
            return 0
        
        # Actualizar si existe con igual o menor precedencia
        if trip in self.hechos:
            old_p = self.precedencias.get(trip, 0)
            if precedencia_regla > old_p:
                self.precedencias[trip] = precedencia_regla
            
            g_old = self.grados.get(trip, 0.0)
            if grado_final > g_old:
                self.grados[trip] = grado_final
        
        # Si nuestra precedencia es mayor, eliminar las menores
        if precedencia_regla > best_prec:
            for t in existentes:
                if self.precedencias.get(t, 0) < precedencia_regla:
                    self._eliminar_trip(t)
        
        # Asegurar inserción
        if trip not in self.hechos:
            self.hechos.add(trip)
            self.idx_r[r].add(trip)
            self.idx_sr[(s, r)].add(trip)
        
        self.precedencias[trip] = precedencia_regla
        
        g_old = self.grados.get(trip, 0.0)
        if grado_final > g_old:
            self.grados[trip] = grado_final
        
        return 1
    
    def _estado_canonico(self):
        """Representación inmutable del estado para detectar punto fijo."""
        return frozenset(
            (s, r, o, self.precedencias.get((s, r, o), 0), self.grados.get((s, r, o), 1.0))
            for (s, r, o) in self.hechos
        )
    
    # ========================================================================
    # ENCADENAMIENTO HACIA ADELANTE (FORWARD CHAINING)
    # ========================================================================
    
    def encadenar_adelante(self):
        """
        Aplica todas las reglas hasta alcanzar punto fijo.
        Devuelve el número de hechos nuevos derivados.
        """
        self.hechos = set(self.hechos_base)
        for hb in self.hechos_base:
            self.precedencias.setdefault(hb, 0)
            self.grados.setdefault(hb, DEFAULT_GRADO)
        
        self._reconstruir_indices()
        estado_anterior = None
        
        while True:
            estado_actual = self._estado_canonico()
            if estado_actual == estado_anterior:
                break
            
            estado_anterior = estado_actual
            
            for premisas, conclusion, peso, prec, condiciones in self.reglas:
                self._retroceso(0, premisas, conclusion, peso, prec, condiciones, {}, 1.0)
        
        self._reconstruir_vocabulario()
        self._reconstruir_indices()
        
        return len(self.hechos) - len(self.hechos_base)
    
    def _retroceso(self, indice, premisas, conclusion, peso_regla, prec_regla, condiciones, sustitucion, grado_acc):
        """Proceso recursivo de búsqueda y unificación para forward chaining."""
        if indice == len(premisas):
            # Evaluar condiciones
            for cond in condiciones:
                if not evaluar_condicion(cond, sustitucion):
                    return 0
            
            hecho_nuevo = aplicar_sustituciones(sustitucion, conclusion)
            grado_final = min(grado_acc, peso_regla)  # Mamdani: min
            
            return self._insertar_deducido(hecho_nuevo, grado_final, prec_regla)
        
        total_añadidos = 0
        patron = premisas[indice]
        rel = patron[1]
        
        # Optimización: usar índice si la relación es literal
        candidatos = self.idx_r.get(rel, []) if rel.islower() else self.hechos
        
        for hecho in list(candidatos):
            nueva_sust = unificar_tripleta(patron, hecho, sustitucion)
            if nueva_sust is not None:
                g_h = self.grados.get(hecho, DEFAULT_GRADO)
                g_new = min(grado_acc, g_h)
                total_añadidos += self._retroceso(
                    indice + 1,
                    premisas,
                    conclusion,
                    peso_regla,
                    prec_regla,
                    condiciones,
                    nueva_sust,
                    g_new,
                )
        
        return total_añadidos
    
    # ========================================================================
    # ENCADENAMIENTO HACIA ATRÁS (BACKWARD CHAINING)
    # ========================================================================
    
    def _canon_objetivo(self, trip):
        """Canoniza un objetivo para detección de ciclos."""
        return tuple("_VAR_" if (isinstance(t, str) and t and t[0].isupper()) else t for t in trip)
    
    def _buscar_atras(self, metas, sustitucion_actual, soluciones, metas_visitadas):
        """Búsqueda recursiva hacia atrás con detección de ciclos."""
        if not metas:
            soluciones.append(sustitucion_actual)
            return
        
        objetivo = metas[0]
        resto_metas = metas[1:]
        objetivo_inst = aplicar_sustituciones(sustitucion_actual, objetivo)
        
        # Detección de ciclos
        objetivo_hash = self._canon_objetivo(objetivo_inst)
        if objetivo_hash in metas_visitadas:
            return
        metas_visitadas.add(objetivo_hash)
        
        try:
            # Buscar en hechos
            for hecho in self.hechos:
                nueva_sustitucion = unificar_tripleta(objetivo_inst, hecho, sustitucion_actual)
                if nueva_sustitucion is not None:
                    self._buscar_atras(resto_metas, nueva_sustitucion, soluciones, metas_visitadas)
            
            # Buscar en reglas
            for premisas, conclusion, peso, prec, condiciones in self.reglas:
                prem2, concl2, peso_regla, prec_regla, cond2 = self._renombrar_regla(
                    premisas, conclusion, peso, prec, condiciones
                )
                
                nueva_sust_cab = unificar_tripleta(concl2, objetivo_inst, sustitucion_actual)
                if nueva_sust_cab is None:
                    continue
                
                # Evaluar condiciones si es posible
                ok = True
                for cond in cond2:
                    if _condicion_totalmente_evaluable(cond, nueva_sust_cab):
                        if not evaluar_condicion(cond, nueva_sust_cab):
                            ok = False
                            break
                
                if not ok:
                    continue
                
                nuevas_metas = [aplicar_sustituciones(nueva_sust_cab, p) for p in prem2] + resto_metas
                self._buscar_atras(nuevas_metas, nueva_sust_cab, soluciones, metas_visitadas)
        
        finally:
            metas_visitadas.discard(objetivo_hash)
    
    def consultar_atras(self, patron):
        """Consulta usando backward chaining."""
        soluciones = []
        metas_visitadas = set()
        self._buscar_atras([patron], {}, soluciones, metas_visitadas)
        return soluciones


# ============================================================================
# HELPERS PARA BACKWARD CHAINING
# ============================================================================

def _repl_word(text: str, word: str, repl: str) -> str:
    """Reemplaza una palabra completa en un texto."""
    import re
    pattern = r"\b" + re.escape(word) + r"\b"
    return re.sub(pattern, repl, text)


def _condicion_totalmente_evaluable(cond: str, theta: dict) -> bool:
    """
    Verifica si todas las variables en una condición tienen valor numérico.
    """
    try:
        tree = ast.parse(cond, mode="eval")
    except Exception:
        return False
    
    names = set()
    
    class VariableCollector(ast.NodeVisitor):
        def visit_Name(self, node):
            names.add(node.id)
    
    VariableCollector().visit(tree)
    
    for n in names:
        if n not in theta:
            return False
        if _to_number(theta[n]) is None:
            return False
    
    return True