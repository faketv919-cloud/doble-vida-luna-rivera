"""
mundo.py - GRAFO: el mapa de Bahia Estelar.

Cada sala es un vertice y cada puerta es una arista (no dirigida: si puedes ir
de A a B, tambien puedes regresar de B a A). Se usa la clase generica Grafo de
grafo.py (lista de adyacencia); aqui solo se dice QUE salas hay y como se unen.

A diferencia del backstage (que es un arbol), el mapa completo tiene CICLOS:
por ejemplo Plaza -> Centro Comercial -> Entrada -> Plaza. Por eso es un grafo.

- BFS (por niveles, con cola) encuentra la ruta mas corta: la usan Vic Flash
  para perseguir a Mia y la estrella guia que marca la siguiente puerta.
- DFS (recursivo, se va al fondo) encuentra todas las salas alcanzables
  con las puertas que estan abiertas y las zonas que quedan aisladas por los
  candados: lo usa el mapa (tecla M).
"""

from grafo import Grafo
from mazmorra import crear_backstage, listar_conexiones, objetos_por_sala

OPUESTO = {"norte": "sur", "sur": "norte", "este": "oeste", "oeste": "este"}

# Posicion de cada sala en el dibujo del mapa (columna, fila).
POSICION_MAPA = {
    "Casa de Mia": (0, 1),
    "Plaza Estelar": (1.15, 1),
    "Centro Comercial": (1.15, 0),
    "Playa Bahía": (1.15, 2),
    "Entrada del Estadio": (2.3, 1),
    "Puerta de Servicio": (3.5, 1),
    "Pasillo de Camerinos": (3.5, 0),
    "Camerino de Luna": (2.6, 0),
    "Sala de Maquillaje": (4.4, 0),
    "Sótano de Utilería": (3.5, 2),
    "Almacén de Cables": (2.6, 2),
    "Cabina de Sonido": (4.4, 2),
    "Escenario": (5.3, 1),
}

# Salas con candado: para entrar hace falta abrir su puerta (su estado esta en el diccionario del mundo).
SALAS_CON_CANDADO = ["Puerta de Servicio", "Escenario"]


def conectar(grafo, puertas, sala_a, lado_a, pos_a, sala_b, lado_b, pos_b):
    """
    Agrega la arista A - B al grafo y guarda donde se dibuja cada puerta:
    en que pared (lado) y en que parte de la pared (pos, de 0 a 1).
    """
    grafo.agregar_arista(sala_a, sala_b)
    puertas.setdefault(sala_a, []).append({"lado": lado_a, "pos": pos_a, "destino": sala_b})
    puertas.setdefault(sala_b, []).append({"lado": lado_b, "pos": pos_b, "destino": sala_a})


def crear_mundo():
    """
    Construye el mapa y devuelve (grafo, puertas, objetos, raiz_backstage).
    - grafo: un objeto Grafo (lista de adyacencia, no dirigido)
    - puertas: {sala: [{"lado", "pos", "destino"}]}
    - objetos: {sala: objeto} de las salas del backstage que esconden algo
    """
    grafo = Grafo()
    puertas = {}

    # Afuera del estadio
    conectar(grafo, puertas, "Casa de Mia", "este", 0.55, "Plaza Estelar", "oeste", 0.55)
    conectar(grafo, puertas, "Plaza Estelar", "norte", 0.5, "Centro Comercial", "sur", 0.3)
    conectar(grafo, puertas, "Plaza Estelar", "sur", 0.5, "Playa Bahía", "norte", 0.3)
    conectar(grafo, puertas, "Plaza Estelar", "este", 0.55, "Entrada del Estadio", "oeste", 0.55)
    conectar(grafo, puertas, "Centro Comercial", "sur", 0.8, "Entrada del Estadio", "norte", 0.82)
    conectar(grafo, puertas, "Playa Bahía", "norte", 0.8, "Entrada del Estadio", "sur", 0.5)
    conectar(grafo, puertas, "Entrada del Estadio", "este", 0.5, "Puerta de Servicio", "oeste", 0.5)

    # El backstage sale del arbol recursivo de mazmorra.py (un arbol es un grafo sin ciclos)
    raiz = crear_backstage()
    for padre, hija, lado in listar_conexiones(raiz):
        conectar(grafo, puertas, padre, lado, 0.5, hija, OPUESTO[lado], 0.5)

    # Dos aristas extra: el backstage deja de ser arbol y tiene un camino alternativo
    conectar(grafo, puertas, "Sala de Maquillaje", "este", 0.5, "Escenario", "oeste", 0.3)
    conectar(grafo, puertas, "Cabina de Sonido", "este", 0.5, "Escenario", "oeste", 0.7)

    return grafo, puertas, objetos_por_sala(raiz), raiz


def puerta_hacia(puertas, sala, destino):
    """Devuelve la puerta de 'sala' que lleva a 'destino', o None."""
    for puerta in puertas[sala]:
        if puerta["destino"] == destino:
            return puerta
    return None
