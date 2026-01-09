"""
Script para analizar qué aves se clasifican y cuáles no
según las reglas actuales de tipo_ave
"""

# Aves en la KB
aves = [
    "tucan_pico_iris",
    "guacamayo_azul_amarillo", 
    "trogon",
    "avestruz",
    "secretario",
    "carraca_lila",
    "correcaminos",
    "alondra_cornuda",
    "ganga_dama",
    "abubilla",
    "jilguero",
    "perdiz_roja",
    "petirrojo_europeo",
    "pajaro_carpintero_verde",
    "mirlo_comun",
    "urogallo",
    "pico_tridactilo",
    "buho_lapon",
    "charran_artico",
    "ganso_nival",
    "escribano_lapon"
]

# Características de cada ave (bioma, tamano, tamano_alas, dieta)
caracteristicas = {
    "tucan_pico_iris": ("selva_tropical", "grande", "mediano", "frugivoro"),
    "guacamayo_azul_amarillo": ("selva_tropical", "grande", "grande", "frugivoro"),
    "trogon": ("selva_tropical", "pequeno", "mediano", "omnivoro"),
    "avestruz": ("sabana", "grande", "pequeno", "herbivoro"),
    "secretario": ("sabana", "grande", "grande", "carnivoro"),
    "carraca_lila": ("sabana", "mediano", "mediano", "omnivoro"),
    "correcaminos": ("desierto", "mediano", "pequeno", "omnivoro"),
    "alondra_cornuda": ("desierto", "pequeno", "mediano", "herbivoro"),
    "ganga_dama": ("desierto", "pequeno", "grande", "herbivoro"),
    "abubilla": ("mediterraneo", "mediano", "mediano", "insectivoro"),
    "jilguero": ("mediterraneo", "pequeno", "mediano", "herbivoro"),
    "perdiz_roja": ("mediterraneo", "mediano", "mediano", "herbivoro"),
    "petirrojo_europeo": ("bosque_templado", "pequeno", "mediano", "omnivoro"),
    "pajaro_carpintero_verde": ("bosque_templado", "mediano", "mediano", "omnivoro"),
    "mirlo_comun": ("bosque_templado", "mediano", "mediano", "omnivoro"),
    "urogallo": ("taiga", "grande", "mediano", "herbivoro"),
    "pico_tridactilo": ("taiga", "mediano", "mediano", "omnivoro"),
    "buho_lapon": ("taiga", "grande", "grande", "carnivoro"),
    "charran_artico": ("tundra", "mediano", "grande", "carnivoro"),
    "ganso_nival": ("tundra", "grande", "grande", "herbivoro"),
    "escribano_lapon": ("tundra", "pequeno", "mediano", "omnivoro")
}

# Reglas actuales (simplificadas)
def clasificar_ave(bioma, tamano, tamano_alas, dieta):
    tipos = []
    
    # VOLADORAS
    if tamano_alas == "mediano" and tamano == "pequeno" and bioma == "selva_tropical":
        tipos.append("voladora")
    if tamano_alas == "mediano" and tamano == "pequeno" and bioma == "bosque_templado":
        tipos.append("voladora")
    if tamano_alas == "mediano" and tamano == "pequeno" and bioma == "taiga":
        tipos.append("voladora")
    if tamano_alas == "grande" and tamano == "mediano" and bioma == "selva_tropical":
        tipos.append("voladora")
    if tamano_alas == "grande" and tamano == "mediano" and bioma == "tundra":
        tipos.append("voladora")
    if tamano_alas == "grande" and tamano == "mediano" and bioma == "bosque_templado":
        tipos.append("voladora")
    if tamano_alas == "grande":
        tipos.append("voladora")
    
    # TERRESTRES
    if tamano == "grande" and tamano_alas == "grande" and dieta == "carnivoro" and bioma == "sabana":
        tipos.append("terrestre")
    if tamano == "grande" and tamano_alas == "grande" and dieta == "carnivoro" and bioma == "desierto":
        tipos.append("terrestre")
    if tamano == "mediano" and tamano_alas == "mediano" and dieta == "carnivoro" and bioma == "mediterraneo":
        tipos.append("terrestre")
    if tamano == "grande" and tamano_alas == "mediano":
        tipos.append("terrestre")
    
    # CORREDORAS
    if tamano == "grande" and tamano_alas == "pequeno" and dieta == "herbivoro" and bioma == "desierto":
        tipos.append("corredora")
    if tamano == "grande" and tamano_alas == "pequeno" and dieta == "herbivoro" and bioma == "sabana":
        tipos.append("corredora")
    if tamano == "grande" and tamano_alas == "pequeno" and dieta == "omnivoro" and bioma == "sabana":
        tipos.append("corredora")
    if tamano == "grande" and tamano_alas == "pequeno":
        tipos.append("corredora")
    if tamano == "mediano" and tamano_alas == "pequeno":
        tipos.append("corredora")
    
    return list(set(tipos))  # eliminar duplicados

# Análisis
print("=" * 70)
print("ANÁLISIS DE CLASIFICACIÓN DE AVES")
print("=" * 70)

sin_clasificar = []
multiples = []
clasificadas = []

for ave in aves:
    bioma, tamano, tamano_alas, dieta = caracteristicas[ave]
    tipos = clasificar_ave(bioma, tamano, tamano_alas, dieta)
    
    info = f"{ave:25} | {bioma:16} | {tamano:7} | {tamano_alas:7} | {dieta:11}"
    
    if len(tipos) == 0:
        sin_clasificar.append((ave, bioma, tamano, tamano_alas, dieta))
        print(f"❌ {info} | SIN CLASIFICAR")
    elif len(tipos) > 1:
        multiples.append((ave, tipos, bioma, tamano, tamano_alas, dieta))
        print(f"⚠️  {info} | MÚLTIPLES: {', '.join(tipos)}")
    else:
        clasificadas.append((ave, tipos[0]))
        print(f"✅ {info} | {tipos[0]}")

print("\n" + "=" * 70)
print(f"RESUMEN:")
print("=" * 70)
print(f"✅ Clasificadas correctamente: {len(clasificadas)}/21")
print(f"❌ Sin clasificar: {len(sin_clasificar)}/21")
print(f"⚠️  Con múltiples tipos: {len(multiples)}/21")

if sin_clasificar:
    print("\n🔴 AVES SIN CLASIFICAR:")
    for ave, bioma, tamano, tamano_alas, dieta in sin_clasificar:
        print(f"  - {ave}: {tamano} / {tamano_alas} / {bioma} / {dieta}")

if multiples:
    print("\n🟡 AVES CON MÚLTIPLES CLASIFICACIONES:")
    for ave, tipos, bioma, tamano, tamano_alas, dieta in multiples:
        print(f"  - {ave}: {', '.join(tipos)} ({tamano}/{tamano_alas}/{bioma})")