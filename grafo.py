"""
grafo.py - GRAFO generico con lista de adyacencia.

Esta clase no sabe nada del juego: sirve para cualquier grafo (el mapa de
Bahia Estelar, una red de personajes, ciudades...). El mapa del juego es solo
UNA instancia de Grafo, creada en mundo.py.

Lista de adyacencia: un diccionario {vertice: [vecinos]}.
Ocupa O(V + A) de memoria, y recorrer los vecinos de un vertice cuesta lo que
tenga de vecinos (una matriz de adyacencia gastaria V x V casillas).

Operaciones:
    agregar_vertice, agregar_arista       O(1)
    vecinos                               O(1) (devuelve la lista)
    bfs_ruta, distancia                   O(V + A)
    dfs_alcanzables, zonas_aisladas       O(V + A)
"""

from collections import deque


class Grafo:
    def __init__(self, dirigido=False):
        self.adyacencia = {}
        self.dirigido = dirigido

    # ---------------------------------------------------------- construir

    def agregar_vertice(self, vertice):
        """Agrega un vertice sin vecinos. Si ya existia no hace nada."""
        if vertice not in self.adyacencia:
            self.adyacencia[vertice] = []

    def agregar_arista(self, a, b):
        """Une a con b. Si el grafo no es dirigido tambien une b con a. No repite aristas."""
        self.agregar_vertice(a)
        self.agregar_vertice(b)
        if b not in self.adyacencia[a]:
            self.adyacencia[a].append(b)
        if not self.dirigido and a not in self.adyacencia[b]:
            self.adyacencia[b].append(a)

    # ---------------------------------------------------------- consultar

    def existe(self, vertice):
        return vertice in self.adyacencia

    def vecinos(self, vertice):
        """Vecinos de un vertice. Si el vertice no existe devuelve [] (sin KeyError)."""
        return self.adyacencia.get(vertice, [])

    def vertices(self):
        return list(self.adyacencia.keys())

    def cantidad_vertices(self):
        return len(self.adyacencia)

    def cantidad_aristas(self):
        total = 0
        for vertice in self.adyacencia:
            total += len(self.adyacencia[vertice])
        return total if self.dirigido else total // 2

    # ---------------------------------------------------------- BFS

    def bfs_ruta(self, origen, destino, bloqueados=()):
        """
        Ruta con MENOS saltos de origen a destino, o None si no hay.
        BFS revisa por niveles (primero los vecinos, luego los vecinos de los
        vecinos), asi la primera vez que llega al destino es por el camino mas corto.
        No se puede PASAR por un vertice bloqueado, pero si puede ser el destino.
        """
        if not self.existe(origen) or not self.existe(destino):
            return None
        if origen == destino:
            return [origen]
        cola = deque([origen])
        padre = {origen: None}          # guarda de donde llegue a cada vertice
        while cola:
            actual = cola.popleft()
            for vecino in self.adyacencia[actual]:
                if vecino in padre:
                    continue
                if vecino in bloqueados and vecino != destino:
                    continue
                padre[vecino] = actual
                if vecino == destino:
                    return self._reconstruir(padre, destino)
                cola.append(vecino)
        return None

    def _reconstruir(self, padre, destino):
        """Sigue los padres desde el destino hasta el origen y voltea la lista."""
        ruta = []
        vertice = destino
        while vertice is not None:
            ruta.append(vertice)
            vertice = padre[vertice]
        ruta.reverse()
        return ruta

    def distancia(self, origen, destino, bloqueados=()):
        """Cantidad de aristas del camino mas corto, o None si no hay camino."""
        ruta = self.bfs_ruta(origen, destino, bloqueados)
        if ruta is None:
            return None
        return len(ruta) - 1

    def ruta_alternativa(self, origen, destino, bloqueados=(), evitar=()):
        """
        Intenta una ruta que no pase por los vertices de 'evitar' (por ejemplo,
        donde esta un enemigo). Si no existe, devuelve la ruta normal.
        Devuelve (ruta, True si es alternativa).
        """
        evitar = [v for v in evitar if v not in (origen, destino)]
        normal = self.bfs_ruta(origen, destino, bloqueados)
        if not evitar or normal is None or not any(v in normal for v in evitar):
            return normal, False
        otra = self.bfs_ruta(origen, destino, list(bloqueados) + evitar)
        if otra is None:
            return normal, False
        return otra, True

    # ---------------------------------------------------------- DFS

    def dfs_alcanzables(self, origen, bloqueados=()):
        """
        DFS: lista de vertices a los que se llega desde 'origen' sin entrar a
        los bloqueados, en el orden en que DFS los visita (se va al fondo de
        una rama antes de regresar). Si el origen no existe devuelve [].
        """
        orden = []
        if self.existe(origen):
            self._dfs(origen, set(bloqueados), orden, set())
        return orden

    def _dfs(self, vertice, bloqueados, orden, vistos):
        """Parte RECURSIVA del DFS. 'vistos' es un set para revisar en O(1)."""
        vistos.add(vertice)
        orden.append(vertice)
        for vecino in self.adyacencia[vertice]:
            if vecino not in vistos and vecino not in bloqueados:
                self._dfs(vecino, bloqueados, orden, vistos)

    def zonas_aisladas(self, bloqueados=()):
        """
        Separa el grafo en zonas (componentes conexas) si los vertices bloqueados
        se quitan. Cada zona se encuentra con un DFS desde un vertice sin visitar.
        """
        zonas = []
        vistos = set(bloqueados)
        for vertice in self.adyacencia:
            if vertice not in vistos:
                zona = self.dfs_alcanzables(vertice, bloqueados)
                for v in zona:
                    vistos.add(v)
                zonas.append(zona)
        return zonas
