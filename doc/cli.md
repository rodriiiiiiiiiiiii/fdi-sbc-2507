# SBC-CLI – Sistema Basado en Conocimiento (CLI en español)

Un motor de inferencia avanzado escrito en Python con interfaz de línea de comandos (REPL). Este sistema combina Lógica Clásica (Booleana) con Lógica Difusa (Fuzzy Logic) y Razonamiento por Negación (Negation as Failure).

Está diseñado específicamente para el dominio culinario: gestión de recetas, alérgenos, inventario de despensa y recomendaciones de maridaje ponderadas.

## Características principales

- Arquitectura Híbrida:
    -Encadenamiento hacia adelante (Forward Chaining): Para derivar todo el conocimiento posible y calcular certezas (descubrir!).
    -Encadenamiento hacia atrás (Backward Chaining): Para resolver consultas complejas bajo demanda (razona si).
- Lógica Difusa (Fuzzy): Soporte para grados de certeza en los hechos (ej: [0.8]). Cálculo de grados mediante Media Ponderada o Máximo (según configuración interna). Comando específico grado ...? para consultar la certeza. Filtrado automático de maridajes "malos" (umbral < 0.5).
- Consultas Avanzadas: Soporte para Consultas Compuestas: Resolver múltiples metas en una sola línea (ej: Ingredientes + Cantidad).
- Política especial de consumo: solo responde “No” si existe evidencia explícita de `evitar`.
- Comandos interactivos: añadir/eliminar hechos, consultas, recargar KB, encadenamiento manual, etc.
- Sintaxis Estricta:
    - Variables: Deben empezar por Mayúscula (ej: Vino).
    - Literales: En minúscula o normalizados automáticamente.

## Estructura del proyecto
```
├── kb/
│   └── KB.txt          ← Archivo unificado de Hechos y Reglas
└── sbc/
    └── cli.py          ← código de la interfaz (el que estás leyendo)
```

## Ejecución

```bash
#bash
# Ejecutar
uv run -m sbc.cli
```

## Cómo usarlo – Guía rápida
Al iniciar aparece la ayuda completa. Estos son los comandos más importantes:
### 1. Añadir un hecho
Termina con punto .
text> juan alergia marisco.
> marisco contiene crustáceos.

> cerdo carne_prohibida musulmán.
### 2. Eliminar un hecho
Escribe no  delante del hecho y termina con punto .
text
> no juan alergia marisco.
### 3.  Hacer una consulta
Pregunta directa (sí/no)
Termina con ?
> juan puede comer atún? Sí.

> juan puede comer gambas?
No.                 ← existe alergia → evitar

### Consulta con variables (devuelve todas las respuestas posibles)

Usa mayúsculas

> Persona puede comer cerdo?          ← Persona es variable
> 1) Persona = juan
> 2) Persona = maría
> 
> Quien evitar marisco?
> 1) Quien = juan


### 4.Comandos especiales
```text
grado           → devuelve el grado de una tripleta [0.0 - 1.0]
descubrir!      → ejecuta encadenamiento hacia delante (deriva nuevos hechos)
cargar!         → recarga la base de conocimiento desde archivos y deriva todo
ayuda / help    → muestra de nuevo la ayuda
salir           → cierra el programa
Ejemplo de sesión completa
text> cargar!
KB cargada: 950 hechos, 63 reglas (desde fichero).

Hechos:
Para añadir hechos escribe una tripleta seguida de un punto '.'.
...

> pedro puede comer bacon?
Sí.

> pedro alergia marisco.
Añadido.

> pedro puede comer camarones?
No.

> descubrir!
Derivados 4200 hechos nuevos.

> Quien evitar marisco?
1) Quien = pedro
2) Quien = laura

> salir
```

## Formato del archivo de la base de conocimiento
### Parte de hechos
Una tripleta por línea. El objeto puede ir con "_" si contiene espacios.
```text
juan alergico marisco.
maria es vegetariana.
musulman evitar cerdo.
tarta_de_chocolate contiene lactosa.
```
### Parte de reglas
Formato: Sujeto Relación Objeto <- Sujeto Relacion Objeto (puede haber varias tripletas en la condición, separadas por ,)

```text
U evitar P <- U evitar A, P contiene A.
U evitar S <- U alergico S.
P es_tipo_comida postre <- P es dulce.
PLATO sugerencia_maridaje ron <- PLATO contiene I, I es dulce.

```
