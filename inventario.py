"""
inventario.py - LISTA: los objetos que carga Mia.

Viene del Checkpoint 1. En el videojuego cada objeto se ve abajo, en la barra
de inventario, y algunos abren puertas (el Pase) o permiten acciones (la Peluca).
"""

CAPACIDAD_MAXIMA = 6


def agregar_objeto(inventario, objeto):
    """
    Agrega 'objeto' al final de la lista si hay espacio.
    Devuelve (True, mensaje) si se agrego, o (False, mensaje) si no.
    """
    if not isinstance(objeto, str) or not objeto.strip():
        return False, "No se puede guardar un objeto sin nombre."
    if len(inventario) >= CAPACIDAD_MAXIMA:
        return False, f"Inventario lleno ({CAPACIDAD_MAXIMA}/{CAPACIDAD_MAXIMA}). No cabe '{objeto}'."
    inventario.append(objeto)
    return True, f"Guardaste: {objeto}."


def tiene_objeto(inventario, nombre):
    """True si el objeto esta en el inventario. Recorre la lista: O(n)."""
    return buscar_objeto(inventario, nombre) is not None


def buscar_objeto(inventario, nombre):
    """
    Busqueda lineal: revisa posicion por posicion.
    Devuelve el indice donde esta el objeto, o None si no esta.
    """
    for indice in range(len(inventario)):
        if inventario[indice] == nombre:
            return indice
    return None


def quitar_objeto(inventario, nombre):
    """Quita el objeto de la lista. Devuelve True si estaba, False si no."""
    indice = buscar_objeto(inventario, nombre)
    if indice is None:
        return False
    inventario.pop(indice)
    return True
