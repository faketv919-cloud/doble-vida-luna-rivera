"""
ranking.py - ORDENAMIENTO: el ranking de fama de las partidas.

Cada vez que termina una partida se guarda en ranking.json y se ordena:
primero la que tiene mas fama; si empatan, la que tardo menos.

Hay dos algoritmos para comparar (como en la carrera de algoritmos):
    ordenar_insercion   O(n^2) en el peor caso; muy rapido si casi todo ya esta ordenado
    ordenar_mezcla      O(n log n) siempre (merge sort, recursivo)
El juego usa insercion: el ranking ya esta ordenado y solo entra una partida
nueva, asi que se acomoda en pocos pasos.
"""

import json
import os

ARCHIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ranking.json")
MOSTRAR = 5


def va_antes(a, b):
    """True si la partida 'a' va antes que 'b' en el ranking."""
    if a["fama"] != b["fama"]:
        return a["fama"] > b["fama"]
    return a["segundos"] < b["segundos"]


def ordenar_insercion(partidas):
    """
    Ordenamiento por insercion. Devuelve (lista_nueva, comparaciones).
    Toma cada partida y la va moviendo a la izquierda hasta su lugar.
    """
    lista = list(partidas)
    comparaciones = 0
    for i in range(1, len(lista)):
        actual = lista[i]
        j = i - 1
        while j >= 0:
            comparaciones += 1
            if va_antes(actual, lista[j]):
                lista[j + 1] = lista[j]
                j -= 1
            else:
                break
        lista[j + 1] = actual
    return lista, comparaciones


def ordenar_mezcla(partidas, contador=None):
    """
    Merge sort (recursivo): parte la lista a la mitad, ordena cada mitad y las
    mezcla. Devuelve (lista_nueva, comparaciones).
    """
    if contador is None:
        contador = [0]
    if len(partidas) <= 1:
        return list(partidas), contador[0]
    medio = len(partidas) // 2
    izquierda, _ = ordenar_mezcla(partidas[:medio], contador)
    derecha, _ = ordenar_mezcla(partidas[medio:], contador)
    mezcla = []
    i = j = 0
    while i < len(izquierda) and j < len(derecha):
        contador[0] += 1
        if va_antes(derecha[j], izquierda[i]):
            mezcla.append(derecha[j])
            j += 1
        else:
            mezcla.append(izquierda[i])
            i += 1
    mezcla.extend(izquierda[i:])
    mezcla.extend(derecha[j:])
    return mezcla, contador[0]


def es_partida_valida(partida):
    return (isinstance(partida, dict) and isinstance(partida.get("nombre"), str)
            and isinstance(partida.get("fama"), int) and isinstance(partida.get("segundos"), int))


def cargar_ranking(ruta=None):
    """
    Lee el ranking del archivo. Devuelve (lista, mensaje). Si el archivo no
    existe, esta danado o tiene datos raros, devuelve lo que se pudo leer y un
    mensaje: el juego nunca se cierra por eso.
    """
    ruta = ruta or ARCHIVO
    if not os.path.exists(ruta):
        return [], ""                    # primera vez: todavia no hay ranking
    try:
        with open(ruta, encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except (OSError, ValueError):
        return [], "El archivo del ranking estaba dañado; se empieza uno nuevo."
    if not isinstance(datos, list):
        return [], "El archivo del ranking no tenía una lista; se empieza uno nuevo."
    validas = [p for p in datos if es_partida_valida(p)]
    mensaje = "" if len(validas) == len(datos) else "Se ignoraron partidas con datos incompletos."
    return validas, mensaje


def guardar_ranking(partidas, ruta=None):
    """Guarda el ranking. Devuelve (True, mensaje) o (False, mensaje) si no se pudo escribir."""
    ruta = ruta or ARCHIVO
    try:
        with open(ruta, "w", encoding="utf-8") as archivo:
            json.dump(partidas, archivo, ensure_ascii=False, indent=2)
        return True, "Ranking guardado."
    except OSError as error:
        return False, f"No se pudo guardar el ranking: {error}"


def agregar_partida(partidas, nombre, fama, segundos, gano):
    """
    Agrega una partida, ordena con insercion y devuelve
    (ranking_ordenado, posicion_de_la_nueva_desde_1, comparaciones).
    """
    nueva = {"nombre": nombre, "fama": int(fama), "segundos": int(segundos), "gano": bool(gano)}
    ordenado, comparaciones = ordenar_insercion(partidas + [nueva])
    posicion = 1
    for partida in ordenado:
        if partida is nueva:
            break
        posicion += 1
    return ordenado, posicion, comparaciones


def tiempo_texto(segundos):
    return f"{segundos // 60}:{segundos % 60:02d}"
