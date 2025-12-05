# 📘 **Sistema Experto Culinario – Proyecto SBC 2025/26**

*(Grupo 07 – fdi-sbc-2507)*

> Sistema experto modular capaz de razonar sobre alimentación, alergias, restricciones dietéticas, ingredientes, recetas, maridajes y despensa.
> Compatible con cualquier base de conocimiento del curso gracias a un motor de inferencia estándar totalmente en español.

---

# 📄 **Documentación del Proyecto**

Toda la documentación detallada del sistema, sus implementaciones opcionales y la explicación de la KB y del motor está disponible en `/doc`.

### 📑 **Documentación oficial (PDF):**

* 👉 **[Memoria Completa del Proyecto – Sistema Experto Culinario (PDF)](doc/Sistema%20Experto%20Culinario.pdf)**

### 📚 **Documentación técnica por módulos:**

* 🔧 **[engine.md](doc/engine.md)** — Documentación del motor de inferencia
* 💬 **[cli.md](doc/cli.md)** — Funcionamiento de la interfaz CLI
* 🧠 **[KB.md](doc/KB.md)** — Explicación completa de la base de conocimiento

---

## 🧠 **1. Descripción del Proyecto**

Este repositorio contiene:

### **1. Motor de inferencia estándar (`sbc/`)**

Capaz de procesar:

* Hechos
* Reglas de producción
* Encadenamiento hacia delante
* Encadenamiento hacia atrás
* Concatenación de metas para consultas complejas
* Lógica difusa
* Reglas por defecto (comer / clasificación vegetal)
* Normalización avanzada (acentos, mayúsculas, comillas)

### **2. Base de conocimiento culinaria avanzada (`kb/KB.txt`)**

Incluye 4 grandes dominios:

* 🥗 Gestión de alergias y restricciones dietéticas
* 🧅 Composición de ingredientes y recetas
* 🍷 Maridajes clásicos y modernos (difusos)
* 🏡 Gestión básica de despensa

### **3. CLI interactiva**

Permite consultar, añadir hechos, inferir nuevos conocimientos, obtener grados difusos y realizar razonamiento hacia atrás.

### **Ejecución del proyecto**

```bash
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
 │   ┗ unify.py                 # Unificación de tripletas
 ┣ 📂 doc/                      # Documentación del proyecto (PDF + .md)
 ┣ 📂 test/                     # Tests funcionales y unitarios
 │   ┣ test_cli_integration.py
 │   ┣ test_engine.py
 │   ┗ test_unify.py
 ┣ README.md                    # Este documento
 ┗ pyproject.toml               # Configuración para uv
```

---

## 🚀 **3. Cómo ejecutar**

### **Requisitos**

* `uv`
* Python 3.10–3.13

### **Comando principal**

```bash
uv run -m sbc.cli
```

---

## 🧾 **Comandos de la CLI**

| Acción                       | Ejemplo                                         |
| ---------------------------- | ----------------------------------------------- |
| Añadir hecho                 | `pizza contiene queso.`                         |
| Eliminar hecho               | `no pizza contiene queso.`                      |
| Consulta simple              | `pizza contiene queso?`                         |
| Consulta con variables       | `X contiene queso?`                             |
| Razonamiento hacia atrás     | `razona si gazpacho es_tipo_comida vegetal?`    |
| Consultas compuestas         | `razona si lasaña contiene ING, ING es gluten?` |
| Grado difuso                 | `grado vino_tinto marida estofado_ternera?`     |
| Encadenamiento hacia delante | `descubrir!`                                    |
| Recargar KB                  | `cargar!`                                       |
| Ayuda                        | `ayuda`                                         |
| Salir                        | `salir`                                         |

---

## 🍽️ **4. Ejemplos de uso**

### ✔ Consulta básica

```
> pizza contiene queso?
Sí.
```

### ✔ Uso de variables

```
> A contiene queso?
1) A = pizza
2) A = lasaña
3) A = hamburguesa
```

### ✔ Backward chaining

```
> razona si gazpacho es_tipo_comida vegetal?
Sí.
```

### ✔ Maridajes difusos

```
> grado vino_tinto marida estofado_ternera?
Grado: 0.8
```

---

## 📦 **5. Funcionalidades Implementadas**

### 🧩 Motor de inferencia

* Encadenamiento hacia delante con propagación difusa
* Encadenamiento hacia atrás con múltiples metas
* Normalización lingüística exhaustiva
* Reglas por defecto:

  * “si no evita → puede comer”
  * clasificación vegetal automática
* Filtrado de maridajes por umbral configurable

### 🧪 Lógica difusa

Ejemplo:

```
vino_blanco_seco marida marisco [0.95]
```

Se aplica:

* `min()` para propagar grados en reglas
* `max()` para combinar conclusiones de varias reglas

---

## 📚 **6. Base de Conocimiento Culinaria**

Incluye:

### 🧂 Alergias y restricciones

* intolerancias, alergias, dietas (vegano, vegetariano, celiaco…)

### 🧅 Ingredientes y recetas

* cientos de ingredientes
* recetas completas con composición

### 🍷 Maridajes

* clásicos
* gourmet
* internacionales
* con grados difusos (0.3–1.0)

### 🏡 Despensa

* `ingrediente hay_unidades cantidad`
* reglas derivadas

---

## 🧪 **7. Tests**

Los tests validan:

* parsing de tripletas
* unificación
* consultas simples y variables
* forward chaining
* backward chaining
* propagación difusa
* reglas por defecto

---

## 👥 **8. Autores**

| Nombre                 | Correo UCM                                | Usuario GitHub     |
| ---------------------- | ----------------------------------------- | ------------------ |
| Alberto Diez           | [albdie05@ucm.es](mailto:albdie05@ucm.es) | @Alberto10AI       |
| Rodrigo Jesús Portanet | [rjesuspo@ucm.es](mailto:rjesuspo@ucm.es) | @RodriGh23         |
| Rodrigo Mendoza        | [rodrimen@ucm.es](mailto:rodrimen@ucm.es) | @rodriiiiiiiiiiiii |
| Diego Alonso           | [diegal04@ucm.es](mailto:diegal04@ucm.es) | @diegal04          |
| Pablo Sánchez          | [pablsa22@ucm.es](mailto:pablsa22@ucm.es) | @pablsa22          |
| João Pereira           | [joaofras@ucm.es](mailto:joaofras@ucm.es) | @joaofspereira2406 |

**Grupo:** 7
**Repositorio:** `fdi-sbc-2507`

¿Quieres mejorarlo aún más?
