"""
misiones.py - ARBOL de misiones (viene de la exposicion de arboles).

Cada mision es un Nodo. Una mision se desbloquea cuando su padre esta
completado. La raiz es la primera mision del juego.

    Salir de casa
    |-- Conseguir el pase del Estadio
    |   `-- Entrar al backstage
    |       |-- Encontrar la Peluca Dorada
    |       |   `-- Transformarse en Luna Rivera
    |       |       |-- Firmar 3 autógrafos
    |       |       `-- Salir al Escenario
    |       `-- Recuperar el Micrófono de Luna
    `-- Encontrar las Gafas de sol
"""

from collections import deque


class Nodo:
    """Una mision del juego."""

    def __init__(self, nombre, sala, pista, fama=10):
        self.nombre = nombre
        self.fama = fama            # recompensa al completarla
        self.sala = sala            # donde se cumple (la estrella guia apunta ahi)
        self.pista = pista          # que hay que hacer, para mostrarlo en pantalla
        self.hijos = []
        self.padre = None
        self.completada = False

    def es_hoja(self):
        return len(self.hijos) == 0


def agregar_hijo(padre, hijo):
    """Cuelga 'hijo' de 'padre' y le guarda quien es su padre. O(1)."""
    padre.hijos.append(hijo)
    hijo.padre = padre
    return hijo


def crear_arbol_misiones():
    """Arma el arbol de misiones del juego y devuelve la raiz."""
    raiz = Nodo("Salir de casa", "Plaza Estelar", "Sal por la puerta de tu cuarto hacia la Plaza.", fama=5)

    pase = agregar_hijo(raiz, Nodo("Conseguir el pase del Estadio", "Centro Comercial",
                                   "Habla con Sofi en el Centro Comercial (tecla E)."))
    gafas = Nodo("Encontrar las Gafas de sol", "Playa Bahía",
                 "Abre el cofre de la Playa. Con gafas Vic no reconoce a Mia.")
    agregar_hijo(raiz, gafas)

    backstage = agregar_hijo(pase, Nodo("Entrar al backstage", "Puerta de Servicio",
                                        "Entra por la Puerta de Servicio con tu pase."))
    peluca = agregar_hijo(backstage, Nodo("Encontrar la Peluca Dorada", "Camerino de Luna",
                                          "Busca la peluca en el Camerino de Luna.", fama=15))
    agregar_hijo(backstage, Nodo("Recuperar el Micrófono de Luna", "Cabina de Sonido",
                                 "El micrófono quedó en la Cabina de Sonido, en el sótano.", fama=15))
    transformarse = agregar_hijo(peluca, Nodo("Transformarse en Luna Rivera", "Camerino de Luna",
                                              "En el Camerino presiona T. Que Vic no te vea.", fama=20))
    agregar_hijo(transformarse, Nodo("Firmar 3 autógrafos", "Pasillo de Camerinos",
                                     "Atiende la fila de fans del Pasillo (tecla E).", fama=20))
    agregar_hijo(transformarse, Nodo("Salir al Escenario", "Escenario",
                                     "Sube al escenario con tu micrófono. El show te espera.", fama=30))
    return raiz


def buscar_mision(nodo, nombre):
    """Busca una mision por nombre (recorrido en preorden). O(n)."""
    if nodo is None:
        return None
    if nodo.nombre == nombre:
        return nodo
    for hijo in nodo.hijos:
        encontrada = buscar_mision(hijo, nombre)
        if encontrada is not None:
            return encontrada
    return None


def misiones_disponibles(nodo, padre_completado=True, lista=None):
    """
    Devuelve los NODOS de las misiones que se pueden hacer ahora:
    no estan completadas y su padre si. O(n).
    """
    if lista is None:
        lista = []
    if nodo is None:
        return lista
    if not nodo.completada and padre_completado:
        lista.append(nodo)
    for hijo in nodo.hijos:
        misiones_disponibles(hijo, nodo.completada, lista)
    return lista


def completar_mision(raiz, nombre):
    """
    Intenta completar una mision. Devuelve (True, mensaje) o (False, mensaje).
    Revisa en orden: que exista, que no este completada y que su padre si lo este.
    """
    mision = buscar_mision(raiz, nombre)
    if mision is None:
        return False, f"La misión '{nombre}' no existe."
    if mision.completada:
        return False, f"'{nombre}' ya estaba completada."
    if mision.padre is not None and not mision.padre.completada:
        return False, f"'{nombre}' está bloqueada. Primero completa '{mision.padre.nombre}'."

    mision.completada = True
    nuevas = [hijo.nombre for hijo in mision.hijos]
    if nuevas:
        return True, "Misión cumplida. Nueva: " + ", ".join(nuevas) + "."
    return True, "Misión cumplida."


# ---------------------------------------------------------- recorridos

def recorrido_preorden(nodo, nivel=0, lista=None):
    """PREORDEN: primero el nodo y despues sus hijos. Devuelve [(nivel, nodo)]. O(n)."""
    if lista is None:
        lista = []
    if nodo is None:
        return lista
    lista.append((nivel, nodo))
    for hijo in nodo.hijos:
        recorrido_preorden(hijo, nivel + 1, lista)
    return lista


def bitacora(raiz):
    """
    Uso del PREORDEN: la bitacora de misiones con sangria (4 espacios por nivel),
    asi cada mision sale debajo de la que la desbloquea. Se ve en la tecla Q.
    """
    lineas = []
    for nivel, mision in recorrido_preorden(raiz):
        marca = "[X]" if mision.completada else "[ ]"
        lineas.append("    " * nivel + f"{marca} {mision.nombre}")
    return lineas


def recorrido_postorden(nodo, lista=None):
    """POSTORDEN: primero los hijos y al final el nodo. O(n)."""
    if lista is None:
        lista = []
    if nodo is None:
        return lista
    for hijo in nodo.hijos:
        recorrido_postorden(hijo, lista)
    lista.append(nodo)
    return lista


def fama_de_rama(nodo):
    """
    Uso del POSTORDEN: suma la fama de las misiones COMPLETADAS de una rama.
    Primero se suman las ramas de los hijos y al final se agrega el nodo,
    por eso es postorden. La fama total sale en la barra y al ganar.
    """
    total = 0
    for mision in recorrido_postorden(nodo):
        if mision.completada:
            total += mision.fama
    return total


def fama_posible(nodo):
    """Toda la fama que da una rama si se completa entera."""
    total = 0
    for mision in recorrido_postorden(nodo):
        total += mision.fama
    return total


def recorrido_por_niveles(raiz):
    """
    POR NIVELES (BFS en el arbol, con una cola): devuelve una lista de etapas,
    cada una con las misiones de ese nivel. Se usa para mostrar el juego por
    etapas en la tecla Q. O(n).
    """
    if raiz is None:
        return []
    etapas = []
    cola = deque([(raiz, 0)])
    while cola:
        mision, nivel = cola.popleft()
        if nivel == len(etapas):
            etapas.append([])
        etapas[nivel].append(mision)
        for hijo in mision.hijos:
            cola.append((hijo, nivel + 1))
    return etapas


def altura(nodo):
    """Aristas del camino mas largo de 'nodo' a una hoja. Hoja = 0. O(n)."""
    if nodo is None:
        return -1
    mayor = -1
    for hijo in nodo.hijos:
        mayor = max(mayor, altura(hijo))
    return mayor + 1


def contar_misiones(nodo):
    """Cuantas misiones hay en total (recursivo)."""
    if nodo is None:
        return 0
    total = 1
    for hijo in nodo.hijos:
        total += contar_misiones(hijo)
    return total


def contar_completadas(nodo):
    """Cuantas misiones estan completadas (recursivo)."""
    if nodo is None:
        return 0
    total = 1 if nodo.completada else 0
    for hijo in nodo.hijos:
        total += contar_completadas(hijo)
    return total
