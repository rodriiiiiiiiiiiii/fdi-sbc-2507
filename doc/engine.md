# Explicación del archivo `engine.py` – Motor de Inferencia Simple

Este archivo implementa un **motor de inferencia basado en reglas** con soporte para hechos, reglas de producción y encadenamiento hacia adelante (forward chaining). Está diseñado para trabajar con **tripletas (sujeto, relación, objeto)** normalizadas, y permite cargar conocimiento desde archivos de texto.

---

## Estructura General

```python
from pathlib import Path
import unicodedata
```

Se importan:

Path: para manejar rutas de archivos.

unicodedata: para normalizar texto (quitar tildes, etc.).

## Normalización de Texto

`quitar_tildes(texto)`
Elimina los acentos y diacríticos de un texto usando descomposición Unicode (NFD).

```python
def quitar_tildes(texto):
    texto_norm = unicodedata.normalize("NFD", texto)
    resultado = ""
    for c in texto_norm:
        if unicodedata.category(c) != "Mn":  # Mn = Mark, nonspacing
            resultado += c
    return resultado
```
Ejemplo: "café" → "cafe"

`normalizar_palabra(palabra)`

Convierte a minúsculas.
Elimina espacios al inicio/final.
Quita tildes.
Preserva palabras que empiecen con ? (usadas como variables).

```python
def normalizar_palabra(palabra):
    if palabra.startswith("?"):
        return palabra
    palabra = palabra.strip().lower()
    return quitar_tildes(palabra)
```
`normalizar_relacion(relacion)`

Normaliza relaciones y mapea sinónimos de "comer" a la forma canónica "comer".
```python
verbos_comer = ["comer", "poder", "puede", "beber", "tomar", "consumir", "ingerir", "puede_comer"]

def normalizar_relacion(relacion):
    r = quitar_tildes(relacion).strip().lower()
    if r in verbos_comer:
        return "comer"
    return r
```
Ejemplo: "puede" → "comer", "beber" → "comer"

## Parsing de Tripletas y Reglas
`partir_tripleta(linea)`

Convierte una línea como:
```juan comer manzana ```
en una tupla normalizada:
```("juan", "comer", "manzana")```


Divide por espacios.

Normaliza sujeto y relación.

Une el objeto (puede tener múltiples palabras).

Devuelve None si no hay al menos 3 partes.


`extraer_grupos_parentesis(texto)`

Extrae el contenido dentro de paréntesis en una cadena.
```python
extraer_grupos_parentesis("(a b c)(d e f) -> (x y z)")
```

Útil para separar premisas y conclusión en reglas.

`parsear_regla(linea)`

Parsea una regla del tipo:

`(juan hombre)(hombre mortal) -> (juan mortal)`

Devuelve:
```python
(
  [ ("juan", "es", "hombre"), ("hombre", "es", "mortal") ],
  ("juan", "es", "mortal")
)
```
Divide por ->.

Extrae grupos entre paréntesis.

Usa partir_tripleta en cada grupo.

Devuelve None si el formato es inválido.


## Clase Principal: `BaseConocimiento`

```python
class BaseConocimiento:
    def __init__(self):
        self.hechos_base = set()  # Hechos iniciales
        self.hechos = set()       # Hechos inferidos + base
        self.reglas = []          # Lista de reglas (premisas → conclusión)
```
## Carga de Datos

`cargar_hechos_archivo(ruta)`

Lee un archivo línea por línea y añade tripletas válidas a hechos_base.

`cargar_reglas_archivo(ruta)`
Lee reglas en formato (...)(...) -> (...).

`cargar_por_defecto_si_faltan()`

Carga automáticamente:

`hechos.txt`
`reglas.txt`

Desde el mismo directorio que `engine.py`.
```python
print(f"Cargados {n_hechos} hechos y {n_reglas} reglas por defecto.")
```

## Gestión de Hechos

`afirmar_hecho(tripleta)`

Añade un hecho solo si no existe en la base.

`eliminar_hecho(tripleta)`

Elimina un hecho de la base (y de inferidos si está).

## Consulta (Pattern Matching)`

`consultar(patron)`

Busca hechos que unifiquen con un patrón (usando `unificar_tripleta` del módulo `.unify`).

Devuelve una lista de sustituciones (diccionarios de variables → valores).

Ejemplo: 
```python
consultar(("?x", "comer", "manzana"))
# → [{ "?x": "juan" }, { "?x": "ana" }]
```

## Inferencia: Encadenamiento hacia Adelante

`encadenar_adelante()`

Aplica todas las reglas repetidamente hasta que no se generen nuevos hechos.
```python
def encadenar_adelante(self):
    self.hechos = set(self.hechos_base)
    hubo_cambio = True
    while hubo_cambio:
        hubo_cambio = False
        for premisas, conclusion in self.reglas:
            nuevos = self._retroceso(0, premisas, conclusion, {})
            if nuevos > 0:
                hubo_cambio = True
    return len(self.hechos - self.hechos_base)
```
Devuelve el número de hechos inferidos.

`_retroceso(indice, premisas, conclusion, sustitucion)`

Implementa backtracking para probar todas las combinaciones de hechos que satisfagan las premisas.

Recorre cada premisa.
Prueba unificación con todos los hechos actuales.

Al llegar al final, aplica la sustitución a la conclusión.
Añade el nuevo hecho si no existe.


## Dependencias Externas
```python
from .unify import unificar_tripleta, aplicar_sustituciones
```

Se espera un módulo `unify.py` con:

`unificar_tripleta(patron, hecho, sust_actual=None)` → devuelve nueva sustitución o None.

`aplicar_sustituciones(sust, tripleta)` → aplica variables a la tripleta.


Ejemplo de Uso

`hechos.txt`

```text
juan comer manzana
ana comer pera
manzana fruta
pera fruta
```

reglas.txt

```text
(?x comer ?y)(?y fruta) -> (?x comer fruta)
```

## Código
```python
bc = BaseConocimiento()
bc.cargar_por_defecto_si_faltan()
bc.encadenar_adelante()

print(bc.consultar(("?x", "comer", "fruta")))
# → [{ "?x": "juan" }, { "?x": "ana" }]
```
