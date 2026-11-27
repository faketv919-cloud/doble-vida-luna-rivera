"""
combate.py - DUELO POR TURNOS contra Vic Flash, con una COLA de turnos.

Cuando Vic alcanza a Luna Rivera empieza un duelo. Los participantes esperan
su turno en una cola (deque):

    Luna Rivera -> Vic Flash -> Fans -> Luna Rivera -> ...

El del frente actua, sale con popleft() y se forma otra vez al final con
append(). Asi el orden siempre se respeta (FIFO), igual que la cola de turnos
del Checkpoint 2.

- Luna elige: 1 Cantar, 2 Usar un objeto, 3 Posar, 4 Huir.
- Vic dispara su flash (le baja animo a Luna) o se va si su bateria es baja.
- Los fans animan a Luna.
Gana Luna si la bateria de Vic baja de 20: se va a cargar la camara.
Pierde si su animo llega a 0: Vic le toma la foto.
"""

from collections import deque

from inventario import busqueda_binaria, quitar_objeto

ANIMO_MAXIMO = 30
DANO_CANCION = 25
DANO_CANCION_MICROFONO = 40
DANO_FLASH = 12
GASTO_POR_FLASH = 5
ANIMO_DE_FANS = 4
BATERIA_PARA_HUIR = 20

OPCIONES = {1: "Cantar", 2: "Usar un objeto", 3: "Posar para despistar", 4: "Huir"}

# Que hace cada objeto en un duelo y si se gasta al usarlo.
EFECTOS = {
    "Estuche de maquillaje": "Te retocas: +15 de ánimo. (Se gasta)",
    "Gafas de sol": "Te pones las gafas: el próximo flash no te deslumbra.",
    "Cable de micrófono": "Tiras el cable: Vic se tropieza y pierde su turno. (Se gasta)",
    "Micrófono de Luna": "Cantas con tu micrófono: -40 de batería a Vic.",
}


def crear_duelo(bateria_vic):
    """Crea el duelo. La cola empieza con Luna al frente."""
    return {
        "turnos": deque(["Luna Rivera", "Vic Flash", "Fans"]),
        "animo": ANIMO_MAXIMO,
        "bateria": bateria_vic,
        "posando": False,
        "gafas": False,
        "vic_tropieza": False,
        "registro": deque(maxlen=5),     # los ultimos 5 mensajes (tambien es una cola)
        "resultado": None,               # None, "gano", "perdio" o "huyo"
        "eligiendo_objeto": False,
    }


def turno_actual(duelo):
    """Quien esta al frente de la cola (sin sacarlo)."""
    return duelo["turnos"][0]


def pasar_turno(duelo):
    """El del frente sale (popleft) y se forma al final (append). O(1)."""
    actor = duelo["turnos"].popleft()
    duelo["turnos"].append(actor)
    return actor


def anotar(duelo, texto):
    duelo["registro"].append(texto)


def leer_opcion(tecla, minimo, maximo):
    """
    Convierte una tecla en una opcion valida. Devuelve (numero, None) si esta
    bien, o (None, mensaje) si es texto, un numero fuera de rango, 0 o negativo.
    """
    texto = str(tecla).strip()
    if texto == "":
        return None, f"No elegiste nada. Usa un número del {minimo} al {maximo}."
    sin_signo = texto[1:] if texto.startswith("-") else texto
    if not sin_signo.isdigit():
        return None, f"'{texto}' no es una opción. Usa un número del {minimo} al {maximo}."
    numero = int(texto)
    if numero < minimo or numero > maximo:
        return None, f"{numero} está fuera de rango. Usa un número del {minimo} al {maximo}."
    return numero, None


# ---------------------------------------------------------- turno de Luna

def cantar(duelo, inventario):
    con_microfono = busqueda_binaria(inventario, "Micrófono de Luna")[0] is not None
    dano = DANO_CANCION_MICROFONO if con_microfono else DANO_CANCION
    duelo["bateria"] = max(0, duelo["bateria"] - dano)
    extra = " con su micrófono" if con_microfono else ""
    anotar(duelo, f"Luna canta{extra}: Vic pierde {dano} de batería.")


def usar_objeto(duelo, inventario, nombre):
    """
    Usa un objeto del inventario en el duelo. Devuelve True si gasto el turno.
    Un objeto que no sirve en un duelo no gasta el turno.
    """
    indice, _ = busqueda_binaria(inventario, nombre)
    if indice is None:
        anotar(duelo, f"No tienes '{nombre}' en el inventario.")
        return False
    if nombre not in EFECTOS:
        anotar(duelo, f"{nombre} no sirve en un duelo. Elige otra cosa.")
        return False
    anotar(duelo, EFECTOS[nombre])
    if nombre == "Estuche de maquillaje":
        duelo["animo"] = min(ANIMO_MAXIMO, duelo["animo"] + 15)
        quitar_objeto(inventario, nombre)
    elif nombre == "Gafas de sol":
        duelo["gafas"] = True
    elif nombre == "Cable de micrófono":
        duelo["vic_tropieza"] = True
        quitar_objeto(inventario, nombre)
    elif nombre == "Micrófono de Luna":
        duelo["bateria"] = max(0, duelo["bateria"] - DANO_CANCION_MICROFONO)
    return True


def posar(duelo):
    duelo["posando"] = True
    anotar(duelo, "Luna posa para las cámaras: el próximo flash le baja la mitad.")


# ---------------------------------------------------------- turnos de los demas

def turno_vic(duelo):
    if duelo["vic_tropieza"]:
        duelo["vic_tropieza"] = False
        anotar(duelo, "Vic se tropezó con el cable y pierde su turno.")
        return
    if duelo["bateria"] < BATERIA_PARA_HUIR:
        duelo["resultado"] = "gano"
        anotar(duelo, "¡A Vic se le acabó la batería! Se va a cargar la cámara.")
        return
    dano = DANO_FLASH
    if duelo["gafas"]:
        dano = 0
        duelo["gafas"] = False
    elif duelo["posando"]:
        dano = DANO_FLASH // 2
    duelo["posando"] = False
    duelo["animo"] = max(0, duelo["animo"] - dano)
    duelo["bateria"] = max(0, duelo["bateria"] - GASTO_POR_FLASH)
    if dano == 0:
        anotar(duelo, "¡FLASH! Pero las gafas de sol te protegen: no pierdes ánimo.")
    else:
        anotar(duelo, f"¡FLASH! Vic dispara: Luna pierde {dano} de ánimo.")
    if duelo["animo"] == 0:
        duelo["resultado"] = "perdio"
        anotar(duelo, "Luna se quedó sin ánimo: Vic consiguió su foto.")


def turno_fans(duelo):
    duelo["animo"] = min(ANIMO_MAXIMO, duelo["animo"] + ANIMO_DE_FANS)
    anotar(duelo, f"Los fans gritan \"¡Luna!\": +{ANIMO_DE_FANS} de ánimo.")


def jugar_turno_luna(duelo, opcion, inventario, objeto=None):
    """
    Luna hace su accion (opcion ya validada) y pasa al final de la cola.
    La opcion 4 (huir) la resuelve main.py porque usa el grafo del mapa.
    Devuelve True si el turno se jugo.
    """
    if duelo["resultado"] is not None or turno_actual(duelo) != "Luna Rivera":
        return False
    if opcion == 1:
        cantar(duelo, inventario)
    elif opcion == 2:
        if not usar_objeto(duelo, inventario, objeto):
            return False
    elif opcion == 3:
        posar(duelo)
    else:
        return False
    if duelo["bateria"] < BATERIA_PARA_HUIR and duelo["resultado"] is None:
        duelo["resultado"] = "gano"
        anotar(duelo, "¡A Vic se le acabó la batería! Se va a cargar la cámara.")
    pasar_turno(duelo)
    return True


def jugar_turno_siguiente(duelo):
    """Juega el turno de quien este al frente si no es Luna (Vic o los fans) y lo pasa al final."""
    if duelo["resultado"] is not None or turno_actual(duelo) == "Luna Rivera":
        return False
    if turno_actual(duelo) == "Vic Flash":
        turno_vic(duelo)
    else:
        turno_fans(duelo)
    pasar_turno(duelo)
    return True


def jugar_ronda(duelo, opcion, inventario, objeto=None):
    """Turno de Luna y luego los demas hasta que le vuelva a tocar (lo usa el menu de consola)."""
    if not jugar_turno_luna(duelo, opcion, inventario, objeto):
        return False
    while jugar_turno_siguiente(duelo):
        pass
    return True
