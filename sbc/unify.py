def es_variable(valor):
    return valor.startswith("?")  or (valor[0].isupper() and not (valor.startswith('"') and valor.endswith('"')))

def unificar_termino(patron, valor, sustituciones):
    if es_variable(patron):
        if patron in sustituciones and sustituciones[patron] != valor:
            return None
        sustituciones[patron] = valor
        return sustituciones
    return sustituciones if patron == valor else None


def unificar_tripleta(patron, hecho, sustituciones=None):
    if sustituciones is None:
        sustituciones = {}
    else:
        sustituciones = dict(sustituciones)

    sujeto_patron, relacion_patron, objeto_patron = patron
    sujeto_hecho, relacion_hecho, objeto_hecho = hecho

    sustituciones = unificar_termino(sujeto_patron, sujeto_hecho, sustituciones)
    if sustituciones is None:
        return None

    sustituciones = unificar_termino(relacion_patron, relacion_hecho, sustituciones)
    if sustituciones is None:
        return None

    sustituciones = unificar_termino(objeto_patron, objeto_hecho, sustituciones)
    if sustituciones is None:
        return None

    return sustituciones


def aplicar_sustituciones(sustituciones, tripleta):
    sujeto, relacion, objeto = tripleta
    return (
        sustituciones.get(sujeto, sujeto),
        sustituciones.get(relacion, relacion),
        sustituciones.get(objeto, objeto),
    )
