"""
historial.py - PILA (LIFO): el historial de acciones para DESHACER.

Viene del Checkpoint 2 y sigue funcionando igual: cada accion de Mia se apila
con append() y deshacer es pop() de la ultima. El tope es historial[-1].

Una accion es un diccionario:
    {"tipo": "mover", "descripcion": "texto para mostrar", "datos": {...}}
'datos' guarda lo necesario para revertirla (de donde venia, que objeto era...).

En el juego: Z deshace la ultima accion y X deshace las ultimas 3.
"""

LIMITE_HISTORIAL = 40


def registrar_accion(historial, tipo, descripcion, datos=None):
    """
    Apila (append) una accion y la devuelve. O(1).
    Si la pila pasa del limite se borra la mas vieja (la del fondo), para que
    no crezca sin fin en una partida larga.
    """
    accion = {"tipo": tipo, "descripcion": descripcion, "datos": datos if datos is not None else {}}
    historial.append(accion)
    if len(historial) > LIMITE_HISTORIAL:
        historial.pop(0)
    return accion


def deshacer_ultima(historial):
    """Saca (pop) la ultima accion y la devuelve. Si la pila esta vacia devuelve None. O(1)."""
    if not historial:
        return None
    return historial.pop()


def consultar_ultima(historial):
    """La ultima accion SIN sacarla (peek). None si esta vacia (historial[-1] daria error)."""
    if not historial:
        return None
    return historial[-1]


def deshacer_multiples(historial, cantidad):
    """
    Saca las ultimas 'cantidad' acciones (la mas reciente primero) y las devuelve
    en una lista. Si la cantidad no es mayor que 0 devuelve []. Si pide mas de
    las que hay, saca todas.
    """
    if cantidad <= 0 or not historial:
        return []
    cantidad = min(cantidad, len(historial))
    deshechas = []
    for _ in range(cantidad):
        deshechas.append(historial.pop())
    return deshechas


def contar_acciones_de_tipo(historial, tipo):
    """Cuantas acciones de un tipo hay, por ejemplo cuantos movimientos. O(n)."""
    contador = 0
    for accion in historial:
        if accion["tipo"] == tipo:
            contador += 1
    return contador


def ultimas_acciones(historial, cantidad):
    """Las 'cantidad' acciones de arriba, de la mas reciente a la mas vieja (sin sacarlas)."""
    resultado = []
    posicion = len(historial) - 1
    while posicion >= 0 and len(resultado) < cantidad:
        resultado.append(historial[posicion])
        posicion -= 1
    return resultado
