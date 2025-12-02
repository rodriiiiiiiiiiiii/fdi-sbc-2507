from pathlib import Path
import unicodedata

from .unify import unificar_tripleta, aplicar_sustituciones
# OJO: usamos el unify normal, porque solo trabaja con tripletas (s,r,o)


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
    return quitar_tildes(relacion).strip().lower()


def partir_tripleta(linea: str):
    """
    Devuelve (s, r, o, grado)

    - Si no hay [x] al final, grado = 1.0
    - Si hay [0.8], lo parsea como float y lo quita de la línea.
    """
    if linea is None:
        return None

    linea = linea.strip()
    if not linea or linea.startswith("#") or linea.startswith("-"):
        return None

    grado = 1.0
    if "]" in linea and "[" in linea:
        try:
            idx_inicio = linea.rfind("[")
            idx_fin = linea.rfind("]")
            if idx_inicio != -1 and idx_fin != -1 and idx_inicio < idx_fin:
                contenido = linea[idx_inicio + 1: idx_fin]
                grado = float(contenido)
                # nos quedamos solo con la tripleta sin la parte de [grado]
                linea = linea[:idx_inicio].strip()
        except ValueError:
            # si no se puede convertir a float, ignoramos el grado
            pass

    partes = linea.split()
    if len(partes) < 3:
        return None

    s = normalizar_palabra(partes[0])
    r = normalizar_relacion(partes[1])
    o = normalizar_palabra(" ".join(partes[2:]))
    return (s, r, o, grado)


def parsear_regla(linea: str):
    """
    Las reglas se parsean como antes, ignorando cualquier [grado] al final.
    Devuelve (premisas, conclusion), donde premisas y conclusión son tripletas (s,r,o).
    """
    if linea is None:
        return None

    linea = linea.split("#", 1)[0].strip()
    if linea == "":
        return None

    # Quitamos posible [ ... ] de la regla (de momento no usamos grados en reglas)
    if "[" in linea:
        linea = linea.split("[", 1)[0].strip()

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
    conclusion = (res[0], res[1], res[2])  # ignoramos el grado

    premisas = []
    for parte in cuerpo_txt.split(","):
        parte = parte.strip()
        if not parte:
            continue

        t = partir_tripleta(parte)
        if t is None:
            return None
        premisas.append((t[0], t[1], t[2]))  # otra vez solo (s,r,o)

    if not premisas:
        return None

    return (premisas, conclusion)


class BaseConocimiento:
    """
    Motor en español con lógica difusa:

      - hechos_base: set de tripletas (s,r,o) dadas por fichero o usuario
      - hechos:      set de tripletas (s,r,o) base ∪ deducidas por reglas
      - grados:      dict {(s,r,o): grado ∈ [0,1]}
      - reglas:      lista de (premisas, conclusion)
      - vocab:       conjunto de tokens vistos en S, R y palabras de O (para el CLI)
    """

    def __init__(self):
        self.hechos_base = set()      # (s,r,o)
        self.hechos = set()           # (s,r,o)
        self.reglas = []              # [(premisas, conclusion)]
        self.vocab = set()
        self.grados = {}              # {(s,r,o): float}

    # ----------------- util interno -----------------
    def _reconstruir_vocabulario(self):
        v = set()
        for s, r, o in self.hechos:   # ahora hechos siempre son tripletas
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

        if not Path(ruta).exists():
            return 0, 0

        try:
            texto = Path(ruta).read_text(encoding="utf-8")
        except Exception:
            return 0, 0

        lineas = texto.splitlines()
        nuevos_hechos = 0
        nuevas_reglas = 0

        for linea in lineas:
            linea_strip = linea.strip()
            if not linea_strip or linea_strip.startswith("#"):
                continue

            # Detectar si es una REGLA
            if "<-" in linea_strip:
                r = parsear_regla(linea_strip)
                if r is not None:
                    self.reglas.append(r)
                    nuevas_reglas += 1
            else:
                # HECHO difuso
                t = partir_tripleta(linea_strip)
                if t is not None:
                    s, r, o, grado = t
                    trip = (s, r, o)
                    if trip not in self.hechos_base:
                        self.hechos_base.add(trip)
                        self.grados[trip] = grado
                        nuevos_hechos += 1

        # Inicialmente, hechos = hechos_base
        self.hechos = set(self.hechos_base)
        self._reconstruir_vocabulario()
        return nuevos_hechos, nuevas_reglas

    # ----------------- edición de hechos -------------
    def afirmar_hecho(self, tripleta):
        """
        tripleta puede venir como:
          - (s,r,o)
          - (s,r,o,grado)
        Por defecto usamos grado 1.0 si no se especifica.
        """
        if len(tripleta) == 4:
            s, r, o, g = tripleta
        else:
            s, r, o = tripleta
            g = 1.0

        trip = (s, r, o)

        if trip in self.hechos_base:
            return False
        self.hechos_base.add(trip)
        self.hechos.add(trip)
        self.grados[trip] = g
        self._reconstruir_vocabulario()
        return True

    def eliminar_hecho(self, tripleta):
        """
        tripleta puede venir con o sin grado; siempre trabajamos internamente
        con (s,r,o).
        """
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
            self._reconstruir_vocabulario()
            return True
        return False

    # ----------------- consulta / inferencia ---------
    def consultar(self, patron):
        """
        patron es una tripleta (s,r,o) con posibles variables.
        Devuelve lista de sustituciones como antes (sin grados).
        """
        resultados = []
        for hecho in self.hechos:  # hechos son tripletas (s,r,o)
            sustitucion = unificar_tripleta(patron, hecho)
            if sustitucion is not None:
                resultados.append(sustitucion)
        return resultados

    def obtener_grado(self, tripleta):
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

    # ------------------------------------------------
    #  Regla por defecto U comer A <- not (U evitar A)
    #  implementada de forma procedimental y eficiente
    # ------------------------------------------------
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
        #    (intolerante / alergico / evitar). Esto incluye:
        #    - usuario
        #    - musulman, judio
        #    - celiaco, vegano, vegetariano, diabetico, ...
        usuarios = set()
        for s, r, o in self.hechos_base:
            if r in ("intolerante", "alergico", "evitar"):
                usuarios.add(s)

        if not usuarios:
            return 0

        # 2) Candidatos a comida = cosas que aparecen como sujeto
        #    de 'contiene' o 'hay_unidades' en la KB base.
        candidatos = set()
        for s, r, o in self.hechos_base:
            if r in ("contiene", "hay_unidades"):
                candidatos.add(s)

        if not candidatos:
            return 0

        # 3) Todas las parejas (U, A) que se deben evitar,
        #    usando los hechos YA deducidos (base + reglas).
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

    def _generar_vegetales_por_defecto(self):
        # 1) posibles platos: cualquier cosa que contenga algo
        platos = set()
        for s, r, o in self.hechos:
            if r == "contiene":
                platos.add(s)

        nuevos = 0

        for p in platos:
            # ¿Alguna evidencia de carne / pescado / marisco?
            tiene_carne = bool(self.consultar((p, "tiene_presencia_de", "carne")))
            tiene_pescado = bool(self.consultar((p, "tiene_presencia_de", "pescado")))
            tiene_marisco = bool(self.consultar((p, "tiene_presencia_de", "marisco")))

            es_carne = bool(self.consultar((p, "es", "carne")))
            es_pescado = bool(self.consultar((p, "es", "pescado")))
            es_marisco = bool(self.consultar((p, "es", "marisco")))

            if tiene_carne or tiene_pescado or tiene_marisco or es_carne or es_pescado or es_marisco:
                # No es vegetal, saltamos
                continue

            trip = (p, "es_tipo_comida", "vegetal")
            if trip not in self.hechos:
                self.hechos.add(trip)
                self.grados[trip] = 1.0
                nuevos += 1

        return nuevos

    # =====================================================
    #  Encadenamiento hacia delante (solo reglas positivas)
    # =====================================================
    def encadenar_adelante(self):
        """
        Encadenamiento hacia delante difuso.

        - Se parte de los hechos_base.
        - Cada vez que se disparan reglas, se propaga el grado:
            grado_conclusion = min(grados_premisas)
        - Si una conclusión se obtiene varias veces, se queda con el máximo.
        """
        self.hechos = set(self.hechos_base)
        hubo_cambio = True
        total_nuevos = 0

        while hubo_cambio:
            hubo_cambio = False
            for premisas, conclusion in self.reglas:
                añadidos = self._retroceso(0, premisas, conclusion, {}, 1.0)
                if añadidos > 0:
                    total_nuevos += añadidos
                    hubo_cambio = True
            if not hubo_cambio and total_nuevos == 0:
                break

        # Reglas por defecto (comer + vegetal)
        total_nuevos += self._generar_comer_por_defecto()
        total_nuevos += self._generar_vegetales_por_defecto()

        self._reconstruir_vocabulario()
        return total_nuevos

    def _retroceso(self, indice, premisas, conclusion, sustitucion, grado_acc):
        """
        Versión difusa de la búsqueda hacia delante:

        - grado_acc acumula el "mínimo" de los grados de las premisas vistas.
        """
        if indice == len(premisas):
            hecho_nuevo = aplicar_sustituciones(sustitucion, conclusion)  # (s,r,o)
            g_old = self.grados.get(hecho_nuevo, 0.0)
            if hecho_nuevo not in self.hechos or grado_acc > g_old:
                self.hechos.add(hecho_nuevo)
                self.grados[hecho_nuevo] = grado_acc
                return 1
            return 0

        total_añadidos = 0
        patron = premisas[indice]

        for hecho in list(self.hechos):
            nueva_sust = unificar_tripleta(patron, hecho, sustitucion)
            if nueva_sust is not None:
                g_h = self.grados.get(hecho, 1.0)
                g_new = min(grado_acc, g_h)
                total_añadidos += self._retroceso(
                    indice + 1, premisas, conclusion, nueva_sust, g_new
                )
        return total_añadidos

    # ---------- encadenamiento hacia atrás (sin difusa) ----------
    def _buscar_atras(self, metas, sustitucion_actual, soluciones, metas_visitadas):
        if not metas:
            soluciones.append(sustitucion_actual)
            return

        objetivo = metas[0]
        resto_metas = metas[1:]

        objetivo_inst = aplicar_sustituciones(sustitucion_actual, objetivo)
        objetivo_hash = tuple(objetivo_inst)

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

        for premisas, conclusion in self.reglas:
            nueva_sustitucion_cabecera = unificar_tripleta(
                objetivo_inst, conclusion, sustitucion_actual
            )
            if nueva_sustitucion_cabecera is not None:
                nuevas_metas = [
                    aplicar_sustituciones(nueva_sustitucion_cabecera, p)
                    for p in premisas
                ] + resto_metas
                self._buscar_atras(
                    nuevas_metas,
                    nueva_sustitucion_cabecera,
                    soluciones,
                    metas_visitadas,
                )

        metas_visitadas.remove(objetivo_hash)

    def consultar_atras(self, patron):
        soluciones = []
        metas_visitadas = set()
        self._buscar_atras([patron], {}, soluciones, metas_visitadas)
        return soluciones
