# Sistema Experto – Proyecto SBC 2025/26

Este repositorio contiene el desarrollo del proyecto de la asignatura **Sistemas Basados en Conocimiento** (curso 2025/26). El objetivo es construir:

1. **Un motor de inferencia estándar** capaz de ejecutar cualquier base de conocimiento definida con la sintaxis indicada en la asignatura.
2. **Una base de conocimiento** específica para un dominio concreto, compatible con los motores de otros grupos.

---

## 👥 Equipo 7

| Nombre | Correo UCM | Usuario GitHub |
|--------|------------|----------------|
| Alberto Diez | albdie05@ucm.es | @Alberto10AI |
| Rodrigo Jesús Portanet | rjesuspo@ucm.es | @RodriGh23 |
| Rodrigo Mendoza | rodrimen@ucm.es | @rodriiiiii |
| Diego Alonso | diegal04@ucm.es | @diegal04 |
| Pablo Sánchez | pablsa22@ucm.es | @pablsa22 |
| João Pereira | joaofras@ucm.es | @joaofspereira2406|

**Grupo:** 7  
**Repositorio:** `fdi-sbc-2507`

---

## 🎯 Objetivo del Proyecto

Diseñar e implementar un **sistema experto en Python**, capaz de:

- Cargar y procesar bases de conocimiento (`kb/`)
- Ejecutar consultas con encadenamiento hacia atrás
- Descubrir nueva información mediante encadenamiento hacia adelante
- Permitir interacción mediante CLI (`uv run -m sbc.cli`)
- Mantener memoria de trabajo de hechos
- Gestionar reglas, consultas, negaciones y extensiones opcionales

---

## 🍽️ Dominio del proyecto: Culinario

La base de conocimiento desarrollada se centra en el **dominio culinario**, permitiendo al sistema experto razonar sobre alimentos, ingredientes, dietas, recetas y alergias.

Tareas abordadas dentro del dominio:

- **Gestión de alérgenos y restricciones dietéticas**  
- **Composición de ingredientes y recetas**

El sistema será capaz de responder a consultas como:

> *¿Un plato es apto para una persona celiaca?*  
> *¿Qué ingredientes contiene una receta?*  

Además, podrá generar nuevo conocimiento mediante reglas culinarias previamente definidas.

---

## 📂 Estructura del repositorio
```
├── kb/                        # Base de conocimiento del dominio
│   ├── ingredientes.txt
├── sbc/                       # Motor del sistema experto (paquete Python)
│   ├── cli.py                # Interfaz CLI
│   ├── engine.py             # Encadenamiento hacia adelante y atrás
│   ├── __init__.py
│   └── unify.py              # Unificación / parser sintaxis EBNF
├── doc/                      # Documentación del proyecto
├── test/                     # Tests funcionales
├── README.md                 # Descripción del proyecto
└── pyproject.toml            # Configuración de proyecto + uv
```

