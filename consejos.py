"""
consejos.py - Lo que dice el panel "¿Qué hago ahora?" y el aviso de peligro.

Usa las mismas estructuras del juego para dar pistas:
- el ARBOL de misiones dice que mision sigue,
- BFS dice por que puerta salir,
- el DICCIONARIO del mundo dice que ya se tiene (puertas, vidas, forma de Mia).
"""

from estados import salas_bloqueadas
from inventario import tiene_objeto
from mundo import SALAS_CON_CANDADO, puerta_hacia

FLECHAS = {"norte": "▲ de arriba", "sur": "▼ de abajo", "oeste": "◀ de la izquierda", "este": "▶ de la derecha"}

ACCION_FINAL = {
    "Salir de casa": "Al llegar a la Plaza Estelar se cumple sola.",
    "Conseguir el pase del Estadio": "Acércate a Sofi (playera verde) y presiona E.",
    "Encontrar las Gafas de sol": "Acércate al cofre rosa de la playa y presiona E.",
    "Entrar al backstage": "Cruza la puerta de SOLO PERSONAL (derecha de la Entrada). Se abre con el Pase.",
    "Encontrar la Peluca Dorada": "Acércate a la peluca que brilla y presiona E.",
    "Recuperar el Micrófono de Luna": "Acércate al micrófono que brilla y presiona E.",
    "Transformarse en Luna Rivera": "Presiona T aquí. Antes revisa que Vic NO esté en la sala.",
    "Firmar 3 autógrafos": "Párate junto al PRIMER fan de la fila y presiona E. Repite 3 veces.",
    "Salir al Escenario": "Su puerta está en la Sala de Maquillaje y en la Cabina de Sonido (▶).",
}


def plural(numero, palabra):
    return f"{numero} {palabra}" if numero == 1 else f"{numero} {palabra}s"


def pasos_mision(juego):
    """Devuelve (titulo, [pasos]) para la mision que sigue la estrella guia."""
    objetivo, ruta = juego.ruta_objetivo()
    if objetivo is None:
        return "¡Todo listo!", ["Ya cumpliste todas las misiones."]
    pasos = []
    if ruta is None:
        pasos.append(f"No hay camino a {objetivo.sala} todavía: falta abrir una puerta.")
    elif len(ruta) > 1:
        puerta = puerta_hacia(juego.puertas, juego.sala, ruta[1])
        pasos.append(f"Ve a {objetivo.sala} ({plural(len(ruta) - 1, 'puerta')}).")
        pasos.append(f"Sal por la puerta {FLECHAS[puerta['lado']]}: {ruta[1]}. Sigue la estrella dorada.")
        if juego.ruta_es_alternativa:
            pasos.append("Te marco una ruta alternativa para no pasar por donde está Vic.")
    else:
        pasos.append(f"Ya estás en {objetivo.sala}.")
    pasos.append(ACCION_FINAL.get(objetivo.nombre, objetivo.pista))

    estado = juego.estado
    if objetivo.nombre == "Entrar al backstage" and not tiene_objeto(juego.inventario, "Pase backstage"):
        pasos.append("Te falta el Pase: primero habla con Sofi en el Centro Comercial.")
    if objetivo.nombre == "Firmar 3 autógrafos" and estado.get(("mia", "forma")) != "Luna":
        pasos.append("Tienes que ser Luna: transfórmate en el Camerino (T).")
    if objetivo.nombre == "Salir al Escenario":
        marca = {True: "✓", False: "✗"}
        firmados = estado.get(("fans", "firmados"))
        pasos.append(f"{marca[estado.get(('mia', 'forma')) == 'Luna']} ser Luna   "
                     f"{marca[tiene_objeto(juego.inventario, 'Micrófono de Luna')]} micrófono   "
                     f"{marca[firmados >= 3]} autógrafos {firmados}/3")
    return objetivo.nombre, pasos


def aviso_peligro(juego):
    """Devuelve (texto, color) con lo que conviene saber de Vic Flash ahora."""
    estado = juego.estado
    if not estado.get(("vic", "activo")):
        return "Vic Flash todavía no aparece. Llega cuando Sofi te da el pase.", "#bfa2db"
    sala_vic = estado.get(("vic", "sala"))
    es_luna = estado.get(("mia", "forma")) == "Luna"
    gafas = tiene_objeto(juego.inventario, "Gafas de sol")
    if sala_vic == juego.sala:
        situacion = juego.situacion_vic()
        if es_luna:
            if situacion["guardia"]:
                return "Vic está aquí, pero hay un guardia: se esconde. Aquí estás a salvo.", "#7cf5c8"
            if situacion["bateria"] < 20:
                return "A Vic se le acabó la batería: va a cargarla. ¡Aprovecha!", "#7cf5c8"
            return "¡Vic quiere fotografiar a Luna! Aléjate: cruza una puerta o presiona Z.", "#ff6b6b"
        if gafas:
            return "Vic no te reconoce con las gafas. Pero NO te transformes frente a él.", "#ffd23f"
        return "Vic te sigue. No te transformes aquí. Con las Gafas de sol (cofre de la Playa) no te reconoce.", "#ffb86b"
    bloqueadas = salas_bloqueadas(estado, SALAS_CON_CANDADO)
    lejos = juego.grafo.distancia(sala_vic, juego.sala, bloqueadas)
    if lejos == 1:
        texto = f"Vic está en la sala de al lado ({sala_vic}). ¡Cuidado al cruzar!"
        return texto, "#ffb86b"
    texto = f"Vic está en {sala_vic}" + (f", a {lejos} salas." if lejos else ".") + " Vas bien."
    if es_luna:
        texto += " Si se acerca, ve con el guardia del Pasillo."
    elif not gafas:
        texto += " Tip: las Gafas de sol hacen que no te reconozca."
    return texto, "#7cf5c8"
