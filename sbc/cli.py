from pathlib import Path

KB_PATH = Path("KB") / "Ingredientes.txt"

# ---- Carga KB y vocabulario ----
def cargar_kb(ruta):
    tripletas = []
    vocab = set()
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea:
            continue
        partes = linea.split()
        if len(partes) < 3:
            continue
        s, r = partes[0], partes[1]
        o = " ".join(partes[2:])
        tripletas.append({"orig": (s, r, o)})
        for tok in [s, r] + o.split():
            vocab.add(tok)
    return tripletas, vocab

def es_comodin(palabra, vocab):
    return palabra not in vocab

# ---- Solo entradas de 3 palabras ----
def parsear_input(entrada):
    partes = entrada.strip().split()
    match len(partes):
        case 3:
            s, r, o = partes[0], partes[1], " ".join(partes[2:])
        case _:
            raise ValueError("La entrada debe tener exactamente 3 palabras.")
    return s, r, o

def flags_comodin(s_in, r_in, o_in, vocab):
    """
    Regla en cascada:
      - si S es comodín => R y O también lo son
      - si S NO es comodín y R sí => O también lo es
      - solo si S y R NO son comodín, evaluamos O palabra a palabra
    """
    s_wc = es_comodin(s_in, vocab)
    if s_wc:
        return True, True, True

    r_wc = es_comodin(r_in, vocab)
    if r_wc:
        return False, True, True  # S fijo, R y O comodín

    # Llegados aquí, S y R están en la KB ⇒ decidir O
    o_wc = any(es_comodin(t, vocab) for t in o_in.split()) if o_in else False
    return False, False, o_wc

def coincide(inp, bd, vocab):
    s_in, r_in, o_in = inp
    s_bd, r_bd, o_bd = bd

    s_wc, r_wc, o_wc = flags_comodin(s_in, r_in, o_in, vocab)

    if not s_wc and s_in != s_bd:
        return False
    if not r_wc and r_in != r_bd:
        return False
    if not o_wc and o_in != o_bd:
        return False
    return True

def salida(inp, bd, vocab):
    s_in, r_in, o_in = inp
    s_bd, r_bd, o_bd = bd
    s_wc, _, _ = flags_comodin(s_in, r_in, o_in, vocab)
    # Si el sujeto fue comodín ⇒ muestra la línea completa. Si no ⇒ "sujeto: relación objeto"
    return f"{s_bd} {r_bd} {o_bd}" if s_wc else f"{s_bd}: {r_bd} {o_bd}"

# ---- Generador: clave = comodines (tupla), valor = salida ----
def consultar_3palabras(entrada, kb, vocab):
    s_in, r_in, o_in = parsear_input(entrada)

    s_wc, r_wc, o_wc = flags_comodin(s_in, r_in, o_in, vocab)
    comodines = []
    if s_wc: comodines.append(s_in)
    if r_wc: comodines.append(r_in)
    if o_wc and o_in: comodines.append(o_in)

    for item in kb:
        s_bd, r_bd, o_bd = item["orig"]
        if coincide((s_in, r_in, o_in), (s_bd, r_bd, o_bd), vocab):
            yield {tuple(comodines): salida((s_in, r_in, o_in), (s_bd, r_bd, o_bd), vocab)}

# ---- CLI mínima (muestra la primera coincidencia) ----
def main():
    kb, vocab = cargar_kb(KB_PATH)
    print("Escribe exactamente 3 palabras: 'sujeto relacion objeto'.")
    print("Toda palabra que NO esté en la KB actúa como comodín. 'salir' para terminar.")
    while True:
        q = input("> ").strip()
        if q.lower() == "salir":
            break
        try:
            gen = consultar_3palabras(q, kb, vocab)
            res = next(gen) 
            for k, v in res.items():
                print(f"{k}: {v}")
        except ValueError as e:
            print(f"Error: {e}")
        except StopIteration:
            print("No se encontró ninguna coincidencia.")

if __name__ == "__main__":
    main()
