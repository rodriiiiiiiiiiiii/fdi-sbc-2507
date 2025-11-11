# Reglas implementadas en el sistema

El sistema incluye un conjunto de reglas por defecto (`DEFAULT_RULES`):

---

### 1) Transitividad de “contiene”
si (?a contiene ?b) y (?b contiene ?c) entonces (?a contiene ?c)

**Significado:** si un ingrediente A contiene B, y B contiene C, entonces A contiene C.

---

### 2) Alergia genérica por clase
si (?u es ?c) y (?c alérgico ?s) y (?a contiene ?s) entonces (?u evitar ?a)

**Significado:** si un usuario pertenece a una clase con alergia (por ejemplo “celíaco”), evita todos los alimentos que contengan esa sustancia.

---

### 3) Alergia directa del usuario


si (?u alérgico ?s) y (?a contiene ?s) entonces (?u evitar ?a)

**Significado:** si el usuario es directamente alérgico a una sustancia, debe evitar todos los alimentos que la contengan.

