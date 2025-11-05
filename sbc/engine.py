from pathlib import Path
import unicodedata

verbos_comer = ["comer", "poder", "puede", "beber", "tomar", "consumir", "ingerir", "puede_comer"]

def quitar_tildes(texto):
    texto_norm = unicodedata.normalize("NFD", texto)
    resultado = ""
    for c in texto_norm:
        if unicodedata.category(c) != "Mn":
            resultado += c
    return resultado

def normalizar_palabra(palabra):
    if palabra.startswith("?"):
        return palabra
    palabra = palabra.strip().lower()
    return quitar_tildes(palabra)

def normalizar_relacion(relacion):
    r = quitar_tildes(relacion).strip().lower().replace(" ", "_")
    if r in verbos_comer:
        return "comer"
    return r

def partir_tripleta(linea):
    if linea is None:
        return None
    linea = linea.strip()
    if linea == "":
        return None
    partes = linea.split()
    if len(partes) < 3:
        return None
    s = normalizar_palabra(partes[0])
    r = normalizar_relacion(partes[1])
    o = normalizar_palabra(" ".join(partes[2:]))
    return (s, r, o)

def extraer_grupos_parentesis(texto):
    grupos = []
    actual = ""
    dentro = False
    for ch in texto:
        if ch == "(":
            dentro = True
            actual = ""
        elif ch == ")":
            if dentro:
                grupos.append(actual.strip())
                dentro = False
        else:
            if dentro:
                actual += ch
    return grupos


def parsear_regla(linea):
    if linea is None:
        return None
    linea = linea.strip()
    if linea == "":
        return None
    if "->" not in linea:
        return None

    partes = linea.split("->", 1)
    izquierda = partes[0].strip()
    derecha = partes[1].strip()

    grupos_izq = extraer_grupos_parentesis(izquierda)
    grupos_der = extraer_grupos_parentesis(derecha)

    premisas = []
    for g in grupos_izq:
        t = partir_tripleta(g)
        if t is None:
            return None
        premisas.append(t)

    if len(grupos_der) == 0:
        return None
    conclusion = partir_tripleta(grupos_der[0])
    if conclusion is None:
        return None

    return (premisas, conclusion)

from .unify import unify_triplet, apply

class BaseConocimiento:
    def __init__(self):
        self.hechos_base = set()
        self.hechos = set()
        self.reglas = []
        self.archivos_hechos = []

    def cargar_hechos_archivo(self, ruta):
        nuevos = 0
        if not Path(ruta).exists():
            return 0
        self.archivos_hechos.append(Path(ruta))
        texto = Path(ruta).read_text(encoding="utf-8")
        lineas = texto.splitlines()
        for linea in lineas:
            t = partir_tripleta(linea)
            if t is None:
                continue
            if t not in self.hechos_base:
                self.hechos_base.add(t)
                nuevos += 1
        self.hechos = set(self.hechos_base)
        return nuevos

    def cargar_reglas_archivo(self, ruta):
        nuevas = 0
        if not Path(ruta).exists():
            return 0
        texto = Path(ruta).read_text(encoding="utf-8")
        lineas = texto.splitlines()
        for linea in lineas:
            r = parsear_regla(linea)
            if r is None:
                continue
            self.reglas.append(r)
            nuevas += 1
        return nuevas

    def afirmar_hecho(self, tripleta):
        if tripleta in self.hechos_base:
            return False
        self.hechos_base.add(tripleta)
        self.hechos.add(tripleta)
        return True

    def eliminar_hecho(self, tripleta):
        if tripleta in self.hechos_base:
            self.hechos_base.remove(tripleta)
            if tripleta in self.hechos:
                self.hechos.remove(tripleta)
            return True
        return False

    def consultar(self, patron):
        resultados = []
        for hecho in self.hechos:
            sustitucion = unify_triplet(patron, hecho)
            if sustitucion is not None:
                resultados.append(sustitucion)
        return resultados

    def encadenar_adelante(self):
        self.hechos = set(self.hechos_base)
        hubo_cambio = True
        while hubo_cambio:
            hubo_cambio = False
            for regla in self.reglas:
                premisas = regla[0]
                conclusion = regla[1]
                nuevos = self._retroceso(0, premisas, conclusion)
                if nuevos > 0:
                    hubo_cambio = True
        derivados = 0
        for h in self.hechos:
            if h not in self.hechos_base:
                derivados += 1
        return derivados

    def _retroceso(self, indice, premisas, conclusion, sustitucion):
        if indice == len(premisas):
            hecho_nuevo = apply(sustitucion, conclusion)
            if hecho_nuevo not in self.hechos:
                self.hechos.add(hecho_nuevo)
                return 1
            return 0

        total_añadidos = 0
        patron = premisas[indice]
        hechos_lista = list(self.hechos)
        for hecho in hechos_lista:
            nueva_sust = unify_triplet(patron, hecho, sustitucion)
            if nueva_sust is not None:
                total_añadidos += self._retroceso(indice + 1, premisas, conclusion, nueva_sust)
        return total_añadidos