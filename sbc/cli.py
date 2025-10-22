from pathlib import Path

def sacar_ingredientes():
    # Construir la ruta al archivo
    base_dir = Path(__file__).resolve().parent.parent  # sube desde /sbc a la raíz del proyecto
    kb = base_dir / "kb" / "Ingredientes.txt"
    # Leer el contenido y separar por líneas
    lineas = kb.read_text(encoding="utf-8").splitlines()
    # Preprocesar: quitar espacios, pasar a minúsculas
    lineas = [linea.strip().lower() for linea in lineas]
    # Construir diccionario: clave = (ingr, relacion), valor = (objeto)
    dicc_bd = {}
    for linea in lineas:
        partes = linea.split()
        ingr = partes[0]
        rel = partes[1]
        obj = partes[2]
        dicc_bd[(ingr, rel)] = obj
    
    return dicc_bd


def tupla_en_bd(tupla, bd):
    # Comprueba si la tripleta está en la base de datos
    return bd.get(tupla, None)


def main():
    ingredientes = sacar_ingredientes()
    lista = []

    while True:
        entr = input("Ingrese la relación, para obtener el objeto: ").strip().lower()
        if entr.lower() == "salir":
            print(lista)
            break
           
        else:
            partes = entr.split()
            if len(partes) < 2:
                continue
            
            tupla = (partes[0], partes[1])
            obj = tupla_en_bd(tupla, ingredientes)
            if obj:
                lista.append(ingredientes[tupla])
            else:
                lista.append("-No encontrado-")
            


if __name__ == "__main__":
    main()
