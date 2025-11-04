from pathlib import Path



def cargar_kb():
    ruta = Path("KB") / "Ingredientes.txt"
    tripletas = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip().lower()
        if not linea:
            continue

        partes = linea.split()
        if len(partes) < 3:
            continue
        
        s = partes[0]
        r = partes[1]
        o = " ".join(partes[2:])
        tripletas.append((s, r, o))
    return tripletas



def existe_en_posicion(valor, tripletas, posicion):
    return any(trip[posicion] == valor for trip in tripletas)



def obtener_restricciones(persona, bd):
    """Obtiene alergias, intolerancias, prohibiciones y condiciones heredadas."""
    restricciones = set()

    # Directas
    for s, r, o in bd:
        if s == persona:
            if r in ("intolerante", "alergico", "evitar", "prohibido"):
                restricciones.add(o)
            elif r == "es":
                # Hereda restricciones de la condición
                restricciones |= set(obtener_restricciones(o, bd))

    return list(restricciones)


def obtener_componentes(alimento, bd):
    return [t[2] for t in bd if t[0] == alimento and t[1] == "contiene"]



def contiene_sustancia(ingrediente, sustancia, bd, visitados=None):
    if visitados is None:
        visitados = set()
    if ingrediente in visitados:
        return False
    visitados.add(ingrediente)

    for t in bd:
        if t[0] == ingrediente and t[1] == "contiene":
            if t[2] == sustancia:
                return True
            if contiene_sustancia(t[2], sustancia, bd, visitados):
                return True
    return False



def puede(persona, alimento, bd):
    restricciones = obtener_restricciones(persona, bd)
    if not restricciones:
        return "puede"  # No tiene alergias ni intolerancias
    
    if alimento in restricciones:
        return f"{alimento} prohibido"  # Alimento prohibido directamente

    componentes = obtener_componentes(alimento, bd)
    if not componentes:
        return "puede"  # No se sabe qué contiene

    # Revisar si algún componente contiene algo a lo que la persona es intolerante
    for comp in componentes:
        for restriccion in restricciones:
            if comp == restriccion or contiene_sustancia(comp, restriccion, bd):
                return f"{alimento} {restriccion}" # No puede por esta restricción
    return "puede"



def comparar_tripleta_input(tripleta_input, bd):
    s_in, r_in, o_in = tripleta_input

    relaciones_especiales = {"intolerante", "alergico", "es", "evitar", "prohibido"}
    if r_in in relaciones_especiales:
        if tripleta_input in bd:
            return [[f"Sí existe"]]
        else:
            return [[f"No existe"]]

    #----------------Lógica para comprobar alergias o intolerancias-----------------#
    if r_in in ["comer", "poder", "beber", "tomar", "consumir", "ingerir"]:
        if not existe_en_posicion(s_in, bd, 0):
            # Persona no registrada
            return [["persona no registrada"]]
        if not existe_en_posicion(o_in, bd, 0):
            # Alimento no registrado
            return [["alimento no registrado"]]

        p = puede(s_in, o_in, bd)
        if p == "puede":
            return [[p]]
        else:
            return [[f"no puede ({p})"]]

    #----Lógica para comparar la tripleta de entrada con las de la base de datos----#
    resultados = []  # Lista de todas las diferencias encontradas

    for trip_bd in bd:
        elementos_bd = list(trip_bd)
        elementos_input = [s_in, r_in, o_in]

        for i in range(3):
            if elementos_input[i] == elementos_bd[i]:
                continue  # Coincide → siguiente elemento
            else:
                # No coincide → comprobar si el valor del input existe en la BD en esa posición
                if existe_en_posicion(elementos_input[i], bd, i):
                    break  # Elemento existe → pasar a siguiente tripleta BD
                else:
                    # No existe → devolver solo los elementos diferentes
                    diferentes = [elementos_bd[j] for j in range(3) if elementos_bd[j] != elementos_input[j]]
                    resultados.append(diferentes)
                    break  # Ya encontramos la diferencia para esta tripleta BD, pasar a siguiente
    return resultados if resultados else None



def main():
    bd = cargar_kb()
    while True:
        entrada = input("Introduce una tripleta para encontrar en la bd: ").strip().lower()
        if entrada == "salir":
            break

        partes = entrada.split()
        if len(partes) < 3:
            continue

        tripleta_input = (partes[0], partes[1], " ".join(partes[2:]))
        entrada_formato = " ".join(tripleta_input)

        resultados = comparar_tripleta_input(tripleta_input, bd)
        if resultados:
            for resultado in resultados:
                bd_formato = " ".join(resultado)
                print(entrada_formato, ":", bd_formato)
        else:
            print("→ No se encontró ninguna sustitución.")



if __name__ == "__main__":
    main()