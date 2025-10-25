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



def comparar_tripleta_input(tripleta_input, bd):
    s_in, r_in, o_in = tripleta_input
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

if __name__ == "__main__":
    main()
