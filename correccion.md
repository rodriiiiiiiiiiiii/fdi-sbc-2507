# CORRECCION

- Reparto de trabajo: muy desequilibrado. Penalización a algunos, ver moodle.
- Entrega: 2 días tarde. Penalización del 25%.

Comentario: no deberíais llamar encadenar hacia delante al iniciar el programa,
o en realidad en ningún momento salvo cuando lo pida el usuario. Ralentiza mucho
la ejecución, pero no sólo eso: como hablamos en clase, el encadenamiento hacia
delante puede no terminar. -1 punto

## Test básico común

`corregir.sh tests/comun.txt`

Puntos: 9/10

Con bonus y penalizaciones: 0.75*(9-1) = 6

## Test integración

Creado `tests/integracion`

+2 puntos por buena base de conocimiento

Puntos: 12/15

Con bonus y penalizaciones: 0.75*(12+2)*10/15 = 7

## Test especial

Revisad que mi test o vuestro código se estén entendiendo para la parte de
lógica difusa, que pensaba que os saldría mejor.

-1 porque vuestro codigo no carga `kb/*.txt`, solo `kb/KB.txt`.

```
sudo mount --bind test/kb_especial kb
corregir.sh test/especial.txt
```

Puntos: 3/10

Con bonus y penalizaciones: 0.75*(3-1) = 1.50
