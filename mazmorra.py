"""
mazmorra.py - RECURSIVIDAD: el backstage del Estadio Central.

El backstage se genera con una funcion recursiva (viene del Checkpoint 2).
Cada sala es un diccionario:
    {"nombre": str, "nivel": int, "padre": str o None, "objeto": str o None,
     "lado": lado de la puerta que la une con su padre, "hijas": [salas]}

Despues, mundo.py convierte este arbol en parte del grafo del mapa.
"""

from collections import deque

PROFUNDIDAD_MAX = 2
RAMIFICACION = [2, 2]
NOMBRES_POR_NIVEL = {
    0: ["Puerta de Servicio"],
    1: ["Pasillo de Camerinos", "Sótano de Utilería"],
    2: ["Camerino de Luna", "Sala de Maquillaje", "Almacén de Cables", "Cabina de Sonido"],
}
# Donde queda cada hija respecto a su padre, segun el nivel de la hija.
LADOS_POR_NIVEL = {1: ["norte", "sur"], 2: ["oeste", "este"]}
OBJETOS_PROFUNDOS = ["Peluca Dorada", "Estuche de maquillaje", "Cable de micrófono", "Micrófono de Luna"]


def preparar_nombres(nombres_por_nivel):
    """Convierte cada lista de nombres en una cola, para irlos sacando en orden."""
    colas = {}
    for nivel in nombres_por_nivel:
        colas[nivel] = deque(nombres_por_nivel[nivel])
    return colas


def crear_sala(nombre, nivel, padre=None, lado=None):
    """Crea una sala sin objeto y sin hijas."""
    return {"nombre": nombre, "nivel": nivel, "padre": padre, "objeto": None,
            "lado": lado, "hijas": []}


def generar_mazmorra(nombres, nivel=0, padre=None, lado=None):
    """
    Genera el backstage de forma RECURSIVA y devuelve la sala raiz.
    - Caso base: la sala esta en la profundidad maxima, no tiene hijas.
    - Caso recursivo: crea sus hijas llamandose con nivel + 1.
    """
    if nivel not in nombres or not nombres[nivel]:
        raise ValueError(f"Faltan nombres de salas para el nivel {nivel}.")

    sala = crear_sala(nombres[nivel].popleft(), nivel, padre, lado)

    if nivel >= PROFUNDIDAD_MAX:
        return sala

    lados = LADOS_POR_NIVEL[nivel + 1]
    for i in range(RAMIFICACION[nivel]):
        hija = generar_mazmorra(nombres, nivel + 1, sala["nombre"], lados[i])
        sala["hijas"].append(hija)
    return sala


def contar_salas(sala):
    """Cuenta la sala y todas sus descendientes (recursivo)."""
    total = 1
    for hija in sala["hijas"]:
        total += contar_salas(hija)
    return total


def calcular_profundidad(sala):
    """Nivel de la sala mas profunda (recursivo)."""
    mayor = sala["nivel"]
    for hija in sala["hijas"]:
        mayor = max(mayor, calcular_profundidad(hija))
    return mayor


def marcar_salas_profundas(raiz, objetos):
    """
    Esconde un objeto en cada sala del nivel mas profundo, en orden de recorrido.
    Devuelve cuantas salas se marcaron.
    """
    return _marcar(raiz, deque(objetos), calcular_profundidad(raiz))


def _marcar(sala, objetos, profundidad):
    """Parte recursiva de marcar_salas_profundas."""
    marcadas = 0
    if sala["nivel"] == profundidad and objetos:
        sala["objeto"] = objetos.popleft()
        marcadas += 1
    for hija in sala["hijas"]:
        marcadas += _marcar(hija, objetos, profundidad)
    return marcadas


def listar_conexiones(sala, conexiones=None):
    """
    Recorre el arbol (recursivo) y devuelve una lista de tuplas
    (padre, hija, lado), una por cada arista del arbol.
    """
    if conexiones is None:
        conexiones = []
    for hija in sala["hijas"]:
        conexiones.append((sala["nombre"], hija["nombre"], hija["lado"]))
        listar_conexiones(hija, conexiones)
    return conexiones


def objetos_por_sala(sala, resultado=None):
    """Devuelve {nombre de sala: objeto} solo de las salas que tienen objeto (recursivo)."""
    if resultado is None:
        resultado = {}
    if sala["objeto"] is not None:
        resultado[sala["nombre"]] = sala["objeto"]
    for hija in sala["hijas"]:
        objetos_por_sala(hija, resultado)
    return resultado


def crear_backstage():
    """Genera el backstage completo y le pone los objetos. Devuelve la raiz."""
    raiz = generar_mazmorra(preparar_nombres(NOMBRES_POR_NIVEL))
    marcar_salas_profundas(raiz, OBJETOS_PROFUNDOS)
    return raiz
