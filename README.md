# 📘 **Sistema Experto Culinario – Proyecto SBC 2025/26**

*(Grupo 07 – fdi-sbc-2507)*

> Sistema experto modular capaz de razonar sobre alimentación, alergias, restricciones dietéticas, ingredientes, recetas, maridajes y despensa.
> Compatible con cualquier base de conocimiento del curso gracias a un motor de inferencia estándar totalmente en español.

---

## 🧠 **1. Descripción del Proyecto**

Este repositorio contiene:

1. **Un motor de inferencia estándar** (`sbc/`) capaz de procesar:

   * Hechos
   * Reglas de producción
   * Encadenamiento hacia delante
   * Encadenamiento hacia atrás
   * Lógica difusa
   * Regla por defecto “si no evita → puede comer”

2. **Una base de conocimiento culinaria avanzada** (`kb/KB.txt`) que cubre 4 grandes dominios:

   * 🥗 Gestión de alergias y restricciones dietéticas
   * 🧅 Composición de ingredientes y recetas
   * 🍷 Maridajes clásicos y modernos (con lógica difusa)
   * 🏡 Gestión básica de despensa y cantidades

3. **Una CLI interactiva** que permite al usuario consultar, añadir hechos, razonarlos y derivar conocimiento.

Todo el proyecto funciona con:

```
uv run -m sbc.cli
```

---

## ⚙️ **2. Arquitectura del Sistema**

```
📦 fdi-sbc-2507
 ┣ 📂 kb/                       # Base de conocimiento (hechos + reglas)
 ┣ 📂 sbc/                      # Motor de inferencia
 │   ┣ cli.py                   # Interfaz de línea de comandos
 │   ┣ engine.py                # Encadenamiento, lógica difusa, reglas por defecto
 │   ┗ unify.py                 # Unificación de tripletas (variables, patrón)
 ┣ 📂 doc/                      # Documentación del proyecto
 ┣ 📂 test/                     # Tests funcionales
 │   ┣ test_cli_integration.py  # Test de funcionamiento del programa completo
 │   ┣ test_engine.py           # Test de funcionamiento del fichero engine
 │   ┗ test_unify.py            # Test de funcionamiento del fichero unify
 ┣ README.md                    # Este documento
 ┗ pyproject.toml               # Configuración para uv
```

---

## 🚀 **3. Cómo ejecutar**

### **Requisitos**

* `uv`
* Python 3.10–3.13

### **Ejecutar el sistema experto**

```bash
uv run -m sbc.cli
```

### **Comandos principales**

| Acción                                | Ejemplo                                      |
| ------------------------------------- | -------------------------------------------- |
| Añadir hecho                          | `pizza contiene queso.`                      |
| Eliminar hecho                        | `no pizza contiene queso.`                   |
| Consulta simple                       | `pizza contiene queso?`                      |
| Consulta con variables                | `X contiene queso?`                          |
| Consulta con razonamiento hacia atrás | `razona si gazpacho es_tipo_comida vegetal?` |
| Consultas combinadas                  | `razona si lasaña contiene ING,`              |
|                                       | `ING es lacteo, usuario evitar ING?`         |                        
| Grado difuso                          | `grado vino_tinto marida estofado_ternera?`  |
| Encadenamiento hacia delante          | `descubrir!`                                 |
| Recargar KB                           | `cargar!`                                    |
| Ayuda                                 | `ayuda`                                      |
| Salir                                 | `salir`                                      |

---

## 🍽️ **4. Ejemplos visuales de uso**

### **✔ Consulta básica**

```
> pizza contiene queso?
Sí.
```

### **✔ Uso de variables**

```
> A contiene queso?
1) A = pizza
2) A = lasaña
3) A = hamburguesa
```

### **✔ Razonamiento hacia atrás**

```
> razona si gazpacho es_tipo_comida vegetal?
Sí.
```

### **✔ Maridaje difuso**

```
> vino_tinto marida estofado_ternera?
Sí. (grado 0.8)
```

### **✔ Obtener grado exacto**

```
> grado cava marida pollo_frito?
Grado: 0.9
```

---

## 📦 **5. Funcionalidades Implementadas**

### 🧩 **Motor de inferencia completo**

* Encadenamiento hacia adelante con propagación de grados
* Encadenamiento hacia atrás con unificación
* Normalización automática de acentos, mayúsculas y comillas
* Filtro especial para consultas de maridaje

---

### 🧪 **Lógica difusa**

Los hechos pueden incluir grados:

```
vino_blanco_seco marida marisco [0.95]
```

El motor:

* Propaga grados con `min()`
* Combina múltiples reglas usando `max()`
* Filtra maridajes con un umbral configurable (por defecto 0.5)

---

## 📚 **6. Base de Conocimiento Culinaria**

Incluye información sobre:

### 🧂 **Alergias y restricciones**

* celiaco, vegetariano, vegano, diabético…
* intolerancias, alergias, restricciones culturales

### 🧅 **Ingredientes y recetas**

* cientos de ingredientes
* 60+ recetas completas
* relaciones contiene / necesita / es

### 🍷 **Maridajes**

* clásicos (vino tinto ↔ carne roja)
* gourmet
* internacionales
* contrastes
* aceptables
* difusos con grados de 0.3 a 1.0

### 🏡 **Despensa**

* `ingrediente hay_unidades cantidad`
* reglas que derivan tipos de stock

---

## 🧪 **7. Tests**

Los tests verifican:

* parsing de tripletas
* unificación
* consultas básicas
* consultas con variables
* encadenamiento hacia adelante
* encadenamiento hacia atrás
* propagación de grados en lógica difusa
* reglas por defecto

---

## 👥 **8. Autores**


| Nombre | Correo UCM | Usuario GitHub |
|--------|------------|----------------|
| Alberto Diez | albdie05@ucm.es | @Alberto10AI |
| Rodrigo Jesús Portanet | rjesuspo@ucm.es | @RodriGh23 |
| Rodrigo Mendoza | rodrimen@ucm.es | @rodriiiiiiiiiiiii |
| Diego Alonso | diegal04@ucm.es | @diegal04 |
| Pablo Sánchez | pablsa22@ucm.es | @pablsa22 |
| João Pereira | joaofras@ucm.es | @joaofspereira2406|

**Grupo:** 7  
**Repositorio:** `fdi-sbc-2507`

