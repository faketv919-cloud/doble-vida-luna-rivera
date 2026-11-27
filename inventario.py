"""
inventario.py - LISTA ordenada: los objetos que carga Mia.

Viene del Checkpoint 1. Ahora la lista siempre esta en orden alfabetico:
cada objeto nuevo se mete en su lugar (como en el ordenamiento por insercion).
Como esta ordenada, para saber si Mia tiene algo se usa BUSQUEDA BINARIA:
se revisa el objeto de en medio y se descarta la mitad que no sirve.

    busqueda lineal   O(n)       revisa uno por uno
    busqueda binaria  O(log n)   cada comparacion parte la lista a la mitad
    agregar ordenado  O(n)       hay que recorrer los objetos hasta su lugar
"""

CAPACIDAD_MAXIMA = 6


def agregar_objeto(inventario, objeto):
    """
    Mete 'objeto' en su lugar alfabetico si hay espacio.
    Devuelve (True, mensaje) si se agrego, o (False, mensaje) si no.
    """
    if not isinstance(objeto, str) or not objeto.strip():
        return False, "No se puede guardar un objeto sin nombre."
    if len(inventario) >= CAPACIDAD_MAXIMA:
        return False, f"Inventario lleno ({CAPACIDAD_MAXIMA}/{CAPACIDAD_MAXIMA}). No cabe '{objeto}'."
    posicion = 0
    while posicion < len(inventario) and inventario[posicion].lower() < objeto.lower():
        posicion += 1
    inventario.insert(posicion, objeto)
    return True, f"Guardaste: {objeto}."


def busqueda_binaria(inventario, nombre):
    """
    Busca 'nombre' en la lista ORDENADA. Devuelve (indice, comparaciones);
    el indice es None si no esta. O(log n).
    """
    izquierda = 0
    derecha = len(inventario) - 1
    comparaciones = 0
    buscado = nombre.lower() if isinstance(nombre, str) else ""
    while izquierda <= derecha:
        medio = (izquierda + derecha) // 2
        comparaciones += 1
        actual = inventario[medio].lower()
        if actual == buscado:
            return medio, comparaciones
        if actual < buscado:
            izquierda = medio + 1      # lo buscado esta en la mitad derecha
        else:
            derecha = medio - 1        # lo buscado esta en la mitad izquierda
    return None, comparaciones


def busqueda_lineal(inventario, nombre):
    """Revisa posicion por posicion. Devuelve (indice, comparaciones). O(n)."""
    comparaciones = 0
    buscado = nombre.lower() if isinstance(nombre, str) else ""
    for indice in range(len(inventario)):
        comparaciones += 1
        if inventario[indice].lower() == buscado:
            return indice, comparaciones
    return None, comparaciones


def tiene_objeto(inventario, nombre):
    """True si el objeto esta en el inventario (con busqueda binaria)."""
    return busqueda_binaria(inventario, nombre)[0] is not None


def buscar_objeto(inventario, nombre):
    """Indice del objeto o None (con busqueda binaria)."""
    return busqueda_binaria(inventario, nombre)[0]


def quitar_objeto(inventario, nombre):
    """Quita el objeto de la lista. Devuelve True si estaba, False si no."""
    indice = buscar_objeto(inventario, nombre)
    if indice is None:
        return False
    inventario.pop(indice)
    return True
