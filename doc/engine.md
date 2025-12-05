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
        self.grados = {}          # Diccionario {(s,r,o): grado}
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

## Consulta y Lógica Difusa
consultar(patron) Busca hechos que unifiquen con un patrón utilizando unificar_tripleta. Devuelve lista de sustituciones.

obtener_grado(tripleta, visited=None) Cálculo Recursivo Bajo Demanda: Calcula el grado de verdad de una tripleta explorando todas las reglas que pueden derivarla (Backward Chaining).
    - Lógica: Realiza una Media Ponderada de todos los caminos lógicos encontrados.
    - Usa min() para las premisas de una regla (AND difuso).
    - Usa avg() (promedio) para combinar diferentes reglas que llevan a la misma conclusión.

## Inferencia: Encadenamiento hacia Adelante
encadenar_adelante() Motor principal de inferencia:
    - Ejecuta reglas repetidamente hasta que no haya cambios.
    - Llama a _generar_comer_por_defecto() al final.
_retroceso(indice, premisas, conclusion, sustitucion, grado_acc) Motor recursivo para procesar reglas:
    - Propagación: Arrastra el grado_acc calculando el mínimo (min) en cada paso.
    - Agregación: Al llegar a una conclusión, usa MAX para actualizar el grado del hecho si es mayor que el existente (para estabilidad y velocidad).
    - Negación: Ignora reglas con not en esta fase (solo se evalúan en Backward).

_generar_comer_por_defecto() Implementa la política: "Si no está prohibido, se puede comer". Genera hechos (U, comer, A) comparando usuarios y alimentos contra la lista de prohibiciones deducidas.

## Inferencia: Encadenamiento hacia Atrás
consultar_atras(patron) / _buscar_atras(...) Resuelve consultas complejas en tiempo de ejecución.
Soporte de Listas: Puede resolver múltiples metas (A, B).

## Dependencias Externas
```python
from .unify import unificar_tripleta, aplicar_sustituciones
```

Se espera un módulo `unify.py` con:

`unificar_tripleta(patron, hecho, sust_actual=None)` → devuelve nueva sustitución o None.

`aplicar_sustituciones(sust, tripleta)` → aplica variables a la tripleta.


Ejemplo de Uso

`KB.txt`

```text
vino_tinto marida carne_roja [1.0]
chuleton es carne_roja
PLATO sugerencia VINO <- PLATO es TIPO, VINO marida TIPO.
```


## Código
```python
kb = BaseConocimiento()
kb.cargar_hechos_y_reglas("KB.txt")
kb.encadenar_adelante()

# Consulta Difusa
print(kb.obtener_grado(("chuleton", "sugerencia", "vino_tinto")))
# → 1.0 (min(1.0, 1.0))
```
