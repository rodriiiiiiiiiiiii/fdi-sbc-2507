# Base de Conocimiento: `Ingredientes.txt`

Este archivo define hechos simples del tipo:

"sujeto relación objeto"

```
Por ejemplo:
pan contiene harina
harina contiene gluten
usuario alérgico gluten
```

---

## Tipos de hechos incluidos

| Categoría | Ejemplo | Significado |
|------------|----------|-------------|
| Ingredientes y acciones | `tomate cortar rodajas` | Cómo se manipula el ingrediente |
| Relaciones de contenido | `pizza contiene queso` | Composición de alimentos |
| Restricciones del usuario | `usuario es vegetariano` | Atributos personales |
| Reglas de alergias | `celiaco alérgico gluten` | Propiedades de grupos de usuarios |

---

## Integración con reglas

Gracias a las reglas del motor, la KB puede inferir nuevos hechos, como:
```
usuario evitar pan
usuario evitar pizza
```
cuando detecta intolerancias o alergias compatibles.
