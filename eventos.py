"""
eventos.py - COLAS (FIFO) con deque.

1. Cola de eventos (viene del Checkpoint 2): cada vez que Mia cruza una puerta
   se procesa el siguiente evento (popleft). Si se deshace ese movimiento, el
   evento regresa AL FRENTE de la cola (appendleft) para que vuelva a pasar.
   Varios eventos cambian el diccionario del mundo.
2. Cola de dialogos: lo que dicen los personajes sale en el orden en que llego.
3. Fila de fans: en el Pasillo de Camerinos Luna atiende siempre al primero.
"""

from collections import deque

# Cada evento: texto y, si cambia el mundo, que clave del diccionario y en cuanto.
EVENTOS_INICIALES = [
    {"texto": "Un fan grita \"¡Luna!\"... pero era otra chica. Uf.", "clave": None, "cambio": 0},
    {"texto": "Sofi te manda un mensaje: \"¡Suerte hoy!\" (+5 de fama)", "clave": ("mia", "fama"), "cambio": 5},
    {"texto": "Vic Flash tropieza con un cable: su cámara pierde 20 de batería.", "clave": ("vic", "bateria"), "cambio": -20},
    {"texto": "Se escucha la prueba de sonido del estadio.", "clave": None, "cambio": 0},
    {"texto": "Un chisme le llega a Vic: \"Mia anda cerca del estadio\". Ahora tiene una pista.",
     "clave": ("vic", "chisme"), "cambio": True},
    {"texto": "Una fan te regala una pulsera de estrellas (+5 de fama)", "clave": ("mia", "fama"), "cambio": 5},
    {"texto": "Vic se distrae tomándole fotos a un perrito famoso: -15 de batería.", "clave": ("vic", "bateria"), "cambio": -15},
]


# ---------------------------------------------------------- eventos del mapa

def crear_cola_eventos(eventos):
    """Crea la cola con copias de los eventos, en orden de llegada."""
    cola = deque()
    for evento in eventos:
        cola.append(dict(evento))
    return cola


def procesar_evento(cola):
    """Saca el primer evento (popleft). None si ya no hay eventos. O(1)."""
    if not cola:
        return None
    return cola.popleft()


def devolver_evento(cola, evento):
    """Regresa un evento AL FRENTE de la cola (appendleft), al deshacer. O(1)."""
    if evento is not None:
        cola.appendleft(evento)


# ---------------------------------------------------------- dialogos

def crear_cola():
    """Devuelve una cola vacia."""
    return deque()


def encolar_dialogo(cola, quien, texto):
    """Mete un dialogo al final de la cola. O(1)."""
    cola.append({"quien": quien, "texto": texto})


def siguiente_dialogo(cola):
    """Saca el primer dialogo de la cola (popleft). None si esta vacia. O(1)."""
    if not cola:
        return None
    return cola.popleft()


# ---------------------------------------------------------- fila de fans

def crear_fila_fans(fans):
    """
    Crea la fila de fans. 'fans' es una lista de (nombre, color de playera).
    Cada fan es un diccionario para poder guardarle mas datos despues.
    """
    fila = deque()
    for nombre, color in fans:
        fila.append({"nombre": nombre, "color": color})
    return fila


def atender_fan(fila):
    """Atiende al primero de la fila (popleft). None si ya no hay fans. O(1)."""
    if not fila:
        return None
    return fila.popleft()
