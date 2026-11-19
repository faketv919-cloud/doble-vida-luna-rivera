"""
estados.py - DICCIONARIO: el estado del mundo.

Todo lo que cambia mientras se juega y el juego necesita consultar rapido:
puertas, el cofre, objetos que siguen en su sala, salas visitadas, la forma de
Mia, sus corazones, la sala y la bateria de Vic...

La CLAVE es una tupla (tipo, nombre), por ejemplo ("puerta", "Escenario").
Una tupla no cambia, por eso puede ser clave; una lista no podria (no es hashable).
Asi dos cosas con el mismo nombre no chocan: ("objeto", "Cabina de Sonido") y
("visitada", "Cabina de Sonido") son claves distintas.

Por que diccionario y no lista: el diccionario calcula el hash de la clave y va
directo a donde esta el valor, O(1) en promedio. En una lista de pares habria
que revisar uno por uno, O(n).

Operaciones que usa el juego:
    consulta      estado.get(clave, por_defecto)   (nunca estado[clave] sin saber si existe)
    actualizacion estado[clave] = nuevo_valor      (abrir puerta, perder corazon)
    insercion     estado[clave_nueva] = valor      (marcar una sala visitada)
    eliminacion   eliminar_clave(estado, clave)    (el objeto se recoge y sale de la sala)
"""


def crear_estado_mundo(objetos):
    """Diccionario con el estado inicial. 'objetos' es {sala: objeto} del backstage."""
    estado = {
        ("puerta", "Puerta de Servicio"): "cerrada",
        ("puerta", "Escenario"): "cerrada",
        ("cofre", "Playa Bahía"): "cerrado",
        ("visitada", "Casa de Mia"): True,
        ("mia", "forma"): "Mia",
        ("mia", "secreto"): 3,
        ("mia", "fama"): 0,
        ("fans", "firmados"): 0,
        ("sofi", "hablo"): False,
        ("vic", "activo"): False,
        ("vic", "sala"): "Entrada del Estadio",
        ("vic", "bateria"): 100,
        ("vic", "chisme"): False,
    }
    for sala in objetos:
        estado[("objeto", sala)] = objetos[sala]
    return estado


def eliminar_clave(estado, clave):
    """Borra una clave si existe. Devuelve True si la borro y False si no estaba (sin KeyError)."""
    if clave in estado:
        del estado[clave]
        return True
    return False


def texto_clave(clave):
    """('puerta', 'Escenario') -> 'puerta:Escenario', para mostrarla en pantalla."""
    return f"{clave[0]}:{clave[1]}"


# ---------------------------------------------------------- funciones propias

def filtrar_estado(estado, tipo):
    """Solo los estados de un tipo: filtrar_estado(estado, "puerta") -> {"Escenario": "cerrada", ...}."""
    resultado = {}
    for clave, valor in estado.items():
        if clave[0] == tipo:
            resultado[clave[1]] = valor
    return resultado


def resumen_estado(estado):
    """Cuenta lo importante del mundo en un recorrido: O(n), n = cantidad de claves."""
    resumen = {"puertas abiertas": 0, "puertas cerradas": 0, "objetos sin recoger": 0, "salas visitadas": 0}
    for clave, valor in estado.items():
        tipo = clave[0]
        if tipo == "puerta":
            if valor == "abierta":
                resumen["puertas abiertas"] += 1
            else:
                resumen["puertas cerradas"] += 1
        elif tipo == "objeto":
            resumen["objetos sin recoger"] += 1
        elif tipo == "visitada" and valor:
            resumen["salas visitadas"] += 1
    resumen["forma"] = estado.get(("mia", "forma"), "Mia")
    resumen["corazones"] = estado.get(("mia", "secreto"), 0)
    resumen["autógrafos"] = estado.get(("fans", "firmados"), 0)
    return resumen


def salas_bloqueadas(estado, salas_con_candado):
    """Las salas cuya puerta sigue cerrada. BFS y DFS no pueden pasar por ellas."""
    bloqueadas = []
    for sala in salas_con_candado:
        if estado.get(("puerta", sala)) == "cerrada":
            bloqueadas.append(sala)
    return bloqueadas
