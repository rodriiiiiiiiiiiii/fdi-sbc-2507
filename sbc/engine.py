from pathlib import Path
import unicodedata
import re

from .unify import unificar_tripleta, aplicar_sustituciones

DEFAULT_GRADO = 1.0


def quitar_tildes(texto: str) -> str:
    texto_norm = unicodedata.normalize("NFD", texto)
    resultado = ""
    for c in texto_norm:
        if unicodedata.category(c) != "Mn":
            resultado += c
    return resultado


def normalizar_palabra(palabra: str) -> str:
    if not palabra:
        return ""

    token_strip = palabra.strip()
    if token_strip and token_strip[0].isupper() and not token_strip.startswith("?"):
        return quitar_tildes(token_strip).upper()

    return quitar_tildes(token_strip).lower()


def normalizar_relacion(relacion: str) -> str:
    token = quitar_tildes(relacion).strip()
    if not token:
        return ""

    if token[0].isupper():
        return token.upper()
    return token.lower()


def partir_tripleta(linea: str):
    if linea is None:
        return None

    linea = linea.strip()
    if not linea or linea.startswith("#") or linea.startswith("-"):
        return None

    grado = DEFAULT_GRADO
    if "]" in linea and "[" in linea:
        try:
            idx_inicio = linea.rfind("[")
            idx_fin = linea.rfind("]")
            if idx_inicio != -1 and idx_fin != -1 and idx_inicio < idx_fin:
                contenido = linea[idx_inicio + 1 : idx_fin].strip()
                try:
                    grado = float(contenido)
                    linea = linea[:idx_inicio].strip()

                except ValueError:
                    linea = linea[:idx_fin].strip()
        except ValueError:
            # si no se puede convertir a float, ignoramos el grado
            pass

    if linea.endswith("."):
        linea = linea[:-1].strip()

    partes = linea.split()
    if len(partes) < 3:
        return None

    s = normalizar_palabra(partes[0])
    r = normalizar_relacion(partes[1])
    o = normalizar_palabra(" ".join(partes[2:]))
    return (s, r, o, grado)


def parsear_regla(linea: str):
    if linea is None:
        return None

    linea = linea.split("#", 1)[0].strip()
    if linea == "":
        return None

    condicion = None
    grado = DEFAULT_GRADO
    es_difusa = False

    # Puede ser Grado: [0.5], Prioridad: [200] o Condición: [VX >= 0]
    while linea.endswith("]"):
        idx_inicio = linea.rfind("[")
        if idx_inicio == -1:
            break
        
        contenido = linea[idx_inicio+1:-1].strip()
        # Recortamos la línea para la siguiente vuelta
        linea = linea[:idx_inicio].strip()

        # Intentamos interpretar el contenido
        try:
            val = float(contenido)
            grado = val
            # Detectamos si es regla difusa (0 < grado < 1)
            # Prioridades (>1) o certezas (1.0) no son "difusas" para visualización
            if 0.0 < val < 1.0:
                es_difusa = True
        except ValueError:
            # Si no es número, es condición lógica (ej: V > 1000)
            condicion = contenido

    if linea.endswith("."):
        linea = linea[:-1].strip()

    if "<-" not in linea:
        return None

    cabeza_txt, cuerpo_txt = linea.split("<-", 1)
    cabeza_txt = cabeza_txt.strip()
    cuerpo_txt = cuerpo_txt.strip()

    res = partir_tripleta(cabeza_txt)
    if res is None:
        return None
    conclusion = (res[0], res[1], res[2])

    premisas = []
    for parte in cuerpo_txt.split(","):
        parte = parte.strip()
        if not parte:
            continue

        t = partir_tripleta(parte)
        if t is None:
            return None
        premisas.append((t[0], t[1], t[2]))

    if not premisas:
        return None

    return (premisas, conclusion, condicion, grado, es_difusa)


class BaseConocimiento:
    """
    Motor en español:
      - hechos_base: hechos dados por ficheros o afirmados por el usuario
      - hechos: hechos_base ∪ deducidos por reglas
      - grados: dict {(s,r,o): grado ∈ [0,1]}
      - reglas: lista de (premisas, conclusion)
      - vocab: conjunto de tokens vistos en S, R y palabras de O (para el CLI)
    """

    def __init__(self):
        self.hechos_base = set()
        self.hechos = set()
        self.reglas = []
        self.vocab = set()
        self.grados = {}
        self.hechos_graduados = set()

    # ----------------- util interno -----------------
    def _reconstruir_vocabulario(self):
        v = set()
        for s, r, o in self.hechos:
            v.add(s)
            v.add(r)
            for tok in o.split():
                v.add(tok)
        self.vocab = v

    # ----------------- carga ------------------------
    def cargar_hechos_y_reglas(self, ruta: Path):
        self.hechos_base = set()
        self.hechos = set()
        self.reglas = []
        self.grados = {}
        self.hechos_graduados = set()

        if not Path(ruta).exists():
            return 0, 0

        try:
            texto = Path(ruta).read_text(encoding="utf-8")
        except Exception as e:
            return 0, 0

        lineas = texto.splitlines()
        nuevos_hechos = 0
        nuevas_reglas = 0

        for linea in lineas:
            linea_strip = linea.strip()
            if not linea_strip or linea_strip.startswith("#"):
                continue

            # Detectar si es una REGLA (contiene ' <- ')
            if "<-" in linea_strip:
                r = parsear_regla(linea_strip)
                if r is not None:
                    self.reglas.append(r)
                    nuevas_reglas += 1

            # Si NO es una regla, intentar parsear como HECHO
            else:
                t = partir_tripleta(linea_strip)
                if t is not None:
                    s, r, o, grado = t
                    trip = (s, r, o)

                    if trip not in self.hechos_base:
                        self.hechos_base.add(trip)
                        self.grados[trip] = grado
                        nuevos_hechos += 1
                    else:
                        if grado != 1.0:
                            self.grados[trip] = grado

        self.hechos = set(self.hechos_base)
        self._reconstruir_vocabulario()
        return nuevos_hechos, nuevas_reglas

    # ----------------- edición de hechos -------------
    def afirmar_hecho(self, tripleta):
        if len(tripleta) == 4:
            s, r, o, g = tripleta
        else:
            s, r, o = tripleta
            g = DEFAULT_GRADO

        trip = (s, r, o)

        if trip in self.hechos_base:
            return False
        self.hechos_base.add(trip)
        self.hechos.add(trip)
        self.grados[trip] = g
        self._reconstruir_vocabulario()
        return True

    def eliminar_hecho(self, tripleta):
        if len(tripleta) == 4:
            trip = (tripleta[0], tripleta[1], tripleta[2])
        else:
            trip = tripleta

        if trip in self.hechos_base:
            self.hechos_base.remove(trip)
            if trip in self.hechos:
                self.hechos.remove(trip)
            if trip in self.grados:
                del self.grados[trip]
            if trip in self.hechos_graduados:
                self.hechos_graduados.remove(trip)
            self._reconstruir_vocabulario()
            return True
        return False

    # ----------------- consulta / inferencia ---------
    def obtener_grado(self, tripleta, visited=None):
        """
        Devuelve el grado de verdad de una tripleta concreta (s,r,o).

        Si no existe el hecho → 0.0
        Si existe pero no se guardó grado explícito → 1.0
        """
        if len(tripleta) == 4:
            trip = (tripleta[0], tripleta[1], tripleta[2])
        else:
            trip = tripleta

        if trip in self.hechos:
            return self.grados.get(trip, 1.0)
        return 0.0

    def _generar_comer_por_defecto(self):
        """
        Implementa la política por defecto:

          Para cada usuario U y alimento/plato A:
          si NO existe hecho (U evitar A) -> añadimos (U comer A).

        Aquí usamos los hechos ya deducidos de 'evitar' (después
        del encadenamiento positivo) y evitamos llamar a consultar()
        dentro de los bucles.
        """

        # 1) Usuarios = sujetos que en la KB base tienen restricciones
        usuarios = set()
        for s, r, o in self.hechos_base:
            if r in ("intolerante", "alergico", "evitar"):
                usuarios.add(s)
            if r == "es" and o == "persona":
                usuarios.add(s)

        if not usuarios:
            return 0

        # 2) Candidatos a comida = cosas que aparecen como sujeto
        candidatos = set()
        for s, r, o in self.hechos_base:
            if r in ("contiene", "hay_unidades"):
                candidatos.add(s)

        if not candidatos:
            return 0

        # 3) Todas las parejas (U, A) que se deben evitar,
        evitar_pairs = set()
        for s, r, o in self.hechos:
            if r == "evitar":
                evitar_pairs.add((s, o))

        nuevos = 0
        # 4) Regla por defecto: si no hay (U evitar A) -> (U comer A)
        for u in usuarios:
            for a in candidatos:
                if (u, a) in evitar_pairs:
                    continue
                trip = (u, "comer", a)
                if trip not in self.hechos:
                    self.hechos.add(trip)
                    self.grados[trip] = 1.0
                    nuevos += 1

        return nuevos
    
    # --- EVALUADOR ARITMÉTICO ---
    def _check_condition(self, condicion_str, sustitucion):
        """Evalúa expresiones como 'VX >= 0'."""
        if not condicion_str: return True
        try:
            env = {}
            for k, v in sustitucion.items():
                if k[0].isupper(): # Es variable
                    try:
                        # Convertir a float si es número para que >= funcione matemáticamente
                        env[k] = float(v)
                    except ValueError:
                        # Si es texto, se queda texto
                        env[k] = v
            # Ejecutar de forma segura
            return eval(condicion_str, {"__builtins__": {}}, env)
        except Exception:
            return False

    def encadenar_adelante(self):
        self.hechos = set(self.hechos_base)
        self.hechos_graduados = set()
        hubo_cambio = True

        while hubo_cambio:
            hubo_cambio = False
            for r in self.reglas:
                
                # Desempaquetado compatible (por si acaso)
                if len(r) == 5:
                    premisas, conclusion, condicion, grado, es_difusa = r
                elif len(r) == 4:
                    premisas, conclusion, condicion, grado = r
                else:
                    premisas, conclusion = r
                    condicion = None
                    grado = DEFAULT_GRADO

                if self._retroceso(0, premisas, conclusion, condicion, {}, grado) > 0:
                    hubo_cambio = True
        
        self._aplicar_prioridades()
        self._generar_comer_por_defecto()
        self._reconstruir_vocabulario()
        return len(self.hechos) - len(self.hechos_base)
    
    def _aplicar_prioridades(self):
        """Si para un par (S, R) hay hechos con prioridad > 1.0, se eliminan los de menor prioridad."""
        grupos = {}
        # Agrupar
        for (s, r, o) in self.hechos:
            g = self.grados.get((s, r, o), 1.0)
            if (s, r) not in grupos:
                grupos[(s, r)] = []
            grupos[(s, r)].append((o, g))
            
        # Filtrar
        for (s, r), opciones in grupos.items():
            max_g = max(op[1] for op in opciones)
            if max_g > 1.0: # Solo si hay prioridad explícita
                for o, g in opciones:
                    if g < max_g:
                        trip = (s, r, o)
                        if trip in self.hechos:
                            self.hechos.remove(trip)
                            if trip in self.hechos_graduados:
                                self.hechos_graduados.remove(trip)

    def _retroceso(self, indice, premisas, conclusion, condicion, sustitucion, grado_acc):
        if indice == len(premisas):
            if condicion and not self._check_condition(condicion, sustitucion):
                return 0
            
            hecho_nuevo = aplicar_sustituciones(sustitucion, conclusion)
            g_old = self.grados.get(hecho_nuevo, 0.0)

            if hecho_nuevo not in self.hechos or grado_acc > g_old:
                self.hechos.add(hecho_nuevo)
                self.grados[hecho_nuevo] = grado_acc

                if grado_acc < 1.0:
                    self.hechos_graduados.add(hecho_nuevo)
                else:
                    if hecho_nuevo in self.hechos_graduados:
                        self.hechos_graduados.remove(hecho_nuevo)

                return 1
            return 0

        total_añadidos = 0
        patron = premisas[indice]

        for hecho in list(self.hechos):
            nueva_sust = unificar_tripleta(patron, hecho, sustitucion)
            if nueva_sust is not None:
                g_h = self.grados.get(hecho, DEFAULT_GRADO)
                if grado_acc > 1.0:
                    g_new = grado_acc
                else:
                    g_new = min(grado_acc, g_h)
                    
                total_añadidos += self._retroceso(
                    indice + 1, premisas, conclusion, condicion, nueva_sust, g_new
                )
        return total_añadidos
    
    # --- UTILIDADES BACKWARD CHAINING ---
    def _renombrar_vars(self, trip, sufijo):
        """Renombra variables (X -> X_1) para evitar colisiones en recursión."""
        s, r, o = trip
        ns = s + sufijo if s[0].isupper() else s
        nr = r + sufijo if r[0].isupper() else r
        no = o + sufijo if o[0].isupper() else o
        return (ns, nr, no)

    def _buscar_atras(self, metas, sustitucion_actual, soluciones, metas_visitadas, profundidad=0):
        if not metas:
            soluciones.append(sustitucion_actual)
            return

        objetivo = metas[0]
        resto_metas = metas[1:]

        objetivo_inst = aplicar_sustituciones(sustitucion_actual, objetivo)
        objetivo_hash = tuple(objetivo_inst)

        # Si la meta ya está en el historial, Paramos la recursión.
        if objetivo_hash in metas_visitadas:
            return

        for hecho in self.hechos:
            nueva_sustitucion = unificar_tripleta(
                objetivo_inst, hecho, sustitucion_actual
            )
            if nueva_sustitucion is not None:
                self._buscar_atras(
                    resto_metas, nueva_sustitucion, soluciones, metas_visitadas
                )

        metas_visitadas.add(objetivo_hash)

        for r in self.reglas:
            if len(r) == 5: premisas, conclusion, condicion, grado, es_difusa = r
            if len(r) == 4: premisas, conclusion, condicion, grado = r
            else: premisas, conclusion, condicion, grado = r[0], r[1], None, DEFAULT_GRADO
            
            # Renombrar variables de la regla con profundidad actual
            sufijo = f"_{profundidad}"
            conclusion_ren = self._renombrar_vars(conclusion, sufijo)
            premisas_ren = [self._renombrar_vars(p, sufijo) for p in premisas]
            
            # Renombrar variables dentro de la cadena de condición
            condicion_ren = condicion
            if condicion:
                 condicion_ren = re.sub(r'\b([A-Z][A-Za-z0-9_]*)\b', r'\1' + sufijo, condicion)

            nueva_sust_cab = unificar_tripleta(objetivo_inst, conclusion_ren, sustitucion_actual)
            
            if nueva_sust_cab is not None:
                nuevas_metas = [aplicar_sustituciones(nueva_sust_cab, p) for p in premisas_ren] + resto_metas
                
                len_antes = len(soluciones)
                self._buscar_atras(nuevas_metas, nueva_sust_cab, soluciones, metas_visitadas, profundidad + 1)
                
                # Filtrar soluciones a posteriori si hay condición aritmética
                if condicion_ren:
                    validas = []
                    for i in range(len_antes, len(soluciones)):
                        if self._check_condition(condicion_ren, soluciones[i]):
                            validas.append(soluciones[i])
                    # Reemplazar por las válidas
                    soluciones[len_antes:] = validas

        metas_visitadas.remove(objetivo_hash)

    def consultar(self, patron):
        resultados = []
        for hecho in self.hechos:
            sustitucion = unificar_tripleta(patron, hecho)
            if sustitucion is not None:
                resultados.append(sustitucion)
        return resultados

    def consultar_atras(self, patron):
        soluciones = []
        metas_visitadas = set()
        self._buscar_atras([patron], {}, soluciones, metas_visitadas)
        return soluciones
