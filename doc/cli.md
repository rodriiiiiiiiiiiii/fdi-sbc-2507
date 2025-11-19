# SBC-CLI – Sistema Basado en Conocimiento (CLI en español)

Pequeño motor de encadenamiento hacia delante (forward-chaining) escrito en Python con una interfaz interactiva (REPL) 100 % en español. Ideal para responder preguntas sobre alimentación, alergias, dietas, restricciones religiosas, etc.

## Características principales

- Base de conocimiento separada en **hechos** (`kb/Ingredientes.txt`) y **reglas** (`kb/Reglas.txt`)
- Soporte completo de variables (`Mayúsculas`, `?x`, `*`, `_`)
- Sinónimos de “comer” tratados automáticamente: *poder, puede, beber, tomar, consumir, ingerir*
- Política especial de consumo: solo responde “No” si existe evidencia explícita de `evitar` o `prohibido`
- Comandos interactivos: añadir/eliminar hechos, consultas, recargar KB, encadenamiento manual, etc.

## Estructura del proyecto
```
├── kb/
│   ├── Ingredientes.txt    ← hechos (tripletas)
│   └── Reglas.txt          ← reglas de inferencia
└── sbc/
└── cli.py              ← código de la interfaz (el que estás leyendo)
```

## Instalación y ejecución

```bash
#bash
# Clonar o copiar la carpeta

git clone https://github.com/tu-usuario/sbc-cli.git
cd sbc-cli

# (Recomendado) Crear entorno virtual
python -m venv .venv
source .venv/bin/activate        # Linux/Mac
# .venv\Scripts\activate         # Windows

# Ejecutar
python -m sbc.cli
# o con uv:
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

Usa mayúsculas, ?x, * o _

> Persona puede comer cerdo?          ← Persona es variable
> 1) Persona = juan
> 2) Persona = maría
> 
> ?quien evitar marisco?
> 1) quien = juan
> * evitar _ ?                        ← ¿quién evita algo?
> 1)  = juan,   _ = marisco
> 2)  = ana,    _ = cacahuete

### 4.Comandos especiales
```text
descubrir!      → ejecuta encadenamiento hacia delante (deriva nuevos hechos)
cargar!         → recarga la base de conocimiento desde archivos y deriva todo
ayuda / help    → muestra de nuevo la ayuda
salir           → cierra el programa
Ejemplo de sesión completa
text> cargar!
KB cargada: 42 hechos, 15 reglas (desde fichero).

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
Derivados 6 hechos nuevos.

> Quien evitar marisco?
1) Quien = pedro
2) Quien = laura

> salir
```

## Formato de los archivos de la base de conocimiento
### Ingredientes.txt (hechos)
Una tripleta por línea. El objeto puede ir entre comillas si contiene espacios.
```text
juan alergia marisco.
maria vegetariana true.
cerdo carne_prohibida musulmán.
"leche de vaca" contiene lactosa.
```
### Reglas.txt (reglas)
Formato: se CONDICION entonces CONCLUSION (una regla por línea)

```text
se X alergia Y entonces X evitar Y.
se X vegetariana true entonces X evitar carne.
se X evitar Y entonces X prohibido Y.
se X diabético true entonces X evitar azúcar.
```