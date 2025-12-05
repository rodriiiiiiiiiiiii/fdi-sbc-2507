# Base de Conocimiento `KB.txt`

Este archivo es el corazón del sistema. Define los hechos fundamentales utilizando una sintaxis de tripletas, soportando opcionalmente grados de certeza para la lógica difusa.

**Sintaxis:** `sujeto relación objeto [grado]`

```text
Por ejemplo:
pan contiene harina              (Hecho simple, certeza 1.0)
ternera es carne_roja            (Jerarquía)
vino_rosado marida pasta [0.8]   (Hecho difuso con grado)

---

## Tipos de hechos incluidos

| Categoría | Ejemplo | Significado |
|------------|----------|-------------|
| Ingredientes y acciones | `tomate cortar rodajas` | Cómo se manipula el ingrediente |
| Relaciones de contenido | `pizza contiene queso` | Composición de alimentos |
| Restricciones del usuario | `usuario es vegetariano` | Atributos personales |
| Reglas de alergias | `celiaco alérgico gluten` | Propiedades de grupos de usuarios |

---

# Reglas de Inferencia `Reglas`

Las reglas permiten al sistema **deducir nuevo conocimiento** a partir de los hechos existentes. Siguen la estructura lógica inversa (tipo Prolog):

`CONCLUSIÓN <- PREMISA_1, PREMISA_2, ...`

> **Nota:** Las palabras que empiezan por **Mayúscula** se interpretan como **Variables** (ej: `PLATO`, `INGREDIENTE`).

## Tipos de reglas implementadas

| Categoría | Ejemplo de Regla | Lógica que aplica |
|:---|:---|:---|
| **Transitividad** | `A contiene C <- A contiene B...` | Si *Lasaña* tiene *Pasta*, y *Pasta* tiene *Harina* → *Lasaña* tiene *Harina*. |
| **Herencia de Tipos** | `A es C <- A es B, B es C.` | Si *Buey* es *Carne Roja*, y *Carne Roja* es *Carne* → *Buey* es *Carne*. |
| **Negación por Fallo** | `U comer P <- not U evitar P.` | Si no hay ninguna regla que prohíba el plato *P* al usuario *U* → El usuario puede comerlo. |
| **Propagación** | `U evitar P <- U evitar I...` | Si usuario evita *Gluten*, y *Pizza* tiene *Gluten* → Usuario evita *Pizza*. |
| **Maridaje Difuso** | `V marida P <- P contiene I...` | Si el plato contiene un ingrediente (ej. *Carne*) que marida con *Vino*, el plato marida con *Vino*. |

---

## Ejemplo de razonamiento completo

Gracias a la combinación de hechos y reglas, el sistema realiza inferencias complejas como esta:

1.  **Hecho:** `usuario es celiaco`
2.  **Regla:** `celiaco evitar gluten`
3.  **Hecho:** `lasaña contiene pasta`
4.  **Hecho:** `pasta contiene harina`
5.  **Hecho:** `harina contiene gluten`
6.  **Regla Transitiva:** Se deduce que `lasaña contiene gluten`.
7.  **Regla Propagación:** Se deduce que **`usuario evitar lasaña`**.
