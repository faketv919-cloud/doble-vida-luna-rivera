"""
consola.py - Menu de texto para probar las estructuras sin abrir la ventana.

Se abre con:  python main.py consola
(o solo, si el Python de la computadora no tiene tkinter).

Usa los mismos modulos que el juego: el Grafo del mapa, el arbol de misiones,
el diccionario del estado y la pila del historial. Cada vez que se pide un
numero se valida: texto, vacio, numeros negativos o fuera de rango muestran un
mensaje claro y se vuelve a preguntar. Ninguna opcion cierra el programa con error.
"""

from estados import (crear_estado_mundo, eliminar_clave, filtrar_estado, resumen_estado, salas_bloqueadas,
                     texto_clave)
from historial import deshacer_multiples, registrar_accion
from misiones import (bitacora, completar_mision, crear_arbol_misiones, fama_de_rama, fama_posible,
                      recorrido_por_niveles, recorrido_preorden)
from mundo import SALAS_CON_CANDADO, crear_mundo

# Al completar estas misiones se abre una puerta: el arbol cambia el diccionario y eso cambia BFS y DFS.
PUERTA_QUE_ABRE = {"Conseguir el pase del Estadio": "Puerta de Servicio", "Salir al Escenario": "Escenario"}


# ---------------------------------------------------------- leer datos sin errores

def leer_numero(mensaje, minimo, maximo, entrada=input):
    """
    Pide un numero entero entre minimo y maximo y no sale hasta que es valido.
    Devuelve None si ya no hay mas entrada (por ejemplo, Ctrl+Z / Ctrl+D).
    """
    while True:
        try:
            texto = entrada(mensaje).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        if texto == "":
            print(f"  No escribiste nada. Escribe un número del {minimo} al {maximo}.")
            continue
        sin_signo = texto[1:] if texto.startswith("-") else texto
        if not sin_signo.isdigit():
            print(f"  '{texto}' no es un número. Escribe un número del {minimo} al {maximo}.")
            continue
        numero = int(texto)
        if numero < minimo or numero > maximo:
            print(f"  {numero} está fuera de rango. Elige del {minimo} al {maximo}.")
            continue
        return numero


def leer_texto(mensaje, entrada=input):
    """Pide un texto que no este vacio. Devuelve None si ya no hay entrada."""
    while True:
        try:
            texto = entrada(mensaje).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        if texto:
            return texto
        print("  No escribiste nada. Intenta otra vez.")


def elegir_de_lista(titulo, opciones, entrada=input):
    """Muestra una lista numerada y devuelve el elemento elegido, o None si elige 0 (volver)."""
    print(titulo)
    for i, opcion in enumerate(opciones):
        print(f"  {i + 1:2d}. {opcion}")
    numero = leer_numero(f"Elige (1 a {len(opciones)}, 0 para volver): ", 0, len(opciones), entrada)
    if numero is None or numero == 0:
        return None
    return opciones[numero - 1]


# ---------------------------------------------------------- opciones del menu

def ver_mapa(datos, entrada):
    grafo = datos["grafo"]
    print(f"Mapa: {grafo.cantidad_vertices()} salas y {grafo.cantidad_aristas()} puertas (lista de adyacencia)")
    for sala in grafo.vertices():
        candado = "  [cerrada]" if datos["estado"].get(("puerta", sala)) == "cerrada" else ""
        print(f"  {sala}{candado}: {', '.join(grafo.vecinos(sala))}")


def ruta_bfs(datos, entrada):
    salas = datos["grafo"].vertices()
    origen = elegir_de_lista("¿Desde qué sala?", salas, entrada)
    if origen is None:
        return
    destino = elegir_de_lista("¿Hasta qué sala?", salas, entrada)
    if destino is None:
        return
    bloqueadas = salas_bloqueadas(datos["estado"], SALAS_CON_CANDADO)
    ruta = datos["grafo"].bfs_ruta(origen, destino, bloqueadas)
    if ruta is None:
        print(f"No hay ruta de {origen} a {destino}: hay una puerta cerrada en medio ({', '.join(bloqueadas)}).")
    else:
        print(f"Ruta más corta ({len(ruta) - 1} puertas): " + " -> ".join(ruta))


def alcanzables_dfs(datos, entrada):
    origen = elegir_de_lista("¿Desde qué sala?", datos["grafo"].vertices(), entrada)
    if origen is None:
        return
    bloqueadas = salas_bloqueadas(datos["estado"], SALAS_CON_CANDADO)
    if origen in bloqueadas:
        print(f"{origen} está cerrada: primero hay que abrir su puerta (opción 5).")
        return
    orden = datos["grafo"].dfs_alcanzables(origen, bloqueadas)
    print(f"Desde {origen} se llega a {len(orden)} salas (orden de DFS): " + ", ".join(orden))


def zonas(datos, entrada):
    bloqueadas = salas_bloqueadas(datos["estado"], SALAS_CON_CANDADO)
    lista = datos["grafo"].zonas_aisladas(bloqueadas)
    print(f"Puertas cerradas: {', '.join(bloqueadas) if bloqueadas else 'ninguna'}")
    print(f"El mapa queda en {len(lista)} zona(s):")
    for i, zona in enumerate(lista):
        print(f"  Zona {i + 1}: {', '.join(zona)}")


def abrir_o_cerrar(datos, entrada):
    sala = elegir_de_lista("¿Qué puerta con candado?", SALAS_CON_CANDADO, entrada)
    if sala is None:
        return
    clave = ("puerta", sala)
    antes = datos["estado"].get(clave)
    nuevo = "abierta" if antes == "cerrada" else "cerrada"
    datos["estado"][clave] = nuevo
    registrar_accion(datos["historial"], "puerta", f"{sala}: {antes} -> {nuevo}", {"clave": clave, "antes": antes})
    print(f"estado[{clave!r}] = '{nuevo}'. (Se guardó en la pila: la opción 12 lo puede deshacer.)")


def ver_misiones(datos, entrada):
    print("Bitácora (recorrido PREORDEN con sangría):")
    for linea in bitacora(datos["misiones"]):
        print("  " + linea)
    print("Etapas (recorrido POR NIVELES):")
    for numero, etapa in enumerate(recorrido_por_niveles(datos["misiones"])):
        print(f"  Etapa {numero + 1}: " + ", ".join(m.nombre for m in etapa))


def completar(datos, entrada):
    nombres = [m.nombre for _, m in recorrido_preorden(datos["misiones"])]
    nombre = elegir_de_lista("¿Qué misión quieres completar?", nombres, entrada)
    if nombre is None:
        return
    logrado, mensaje = completar_mision(datos["misiones"], nombre)
    print(("OK: " if logrado else "No se pudo: ") + mensaje)
    if logrado and nombre in PUERTA_QUE_ABRE:
        sala = PUERTA_QUE_ABRE[nombre]
        datos["estado"][("puerta", sala)] = "abierta"
        print(f"Efecto en el mundo: estado[('puerta', '{sala}')] = 'abierta'. BFS y DFS ya pueden pasar por ahí.")


def fama(datos, entrada):
    raiz = datos["misiones"]
    print("Fama por rama (recorrido POSTORDEN: primero los hijos y al final el nodo):")
    for hijo in raiz.hijos:
        print(f"  {hijo.nombre}: {fama_de_rama(hijo)} de {fama_posible(hijo)}")
    print(f"  Total: {fama_de_rama(raiz)} de {fama_posible(raiz)}")


def consultar(datos, entrada):
    tipo = leer_texto("Tipo (puerta, cofre, objeto, visitada, mia, vic, fans, sofi): ", entrada)
    if tipo is None:
        return
    nombre = leer_texto("Nombre (por ejemplo Escenario, forma, bateria): ", entrada)
    if nombre is None:
        return
    clave = (tipo.lower(), nombre)
    if clave in datos["estado"]:
        print(f"estado.get({clave!r}) = {datos['estado'].get(clave)!r}")
    else:
        print(f"La clave {clave!r} no existe. estado.get() devuelve None en vez de dar KeyError.")
        parecidas = filtrar_estado(datos["estado"], clave[0])
        if parecidas:
            print(f"  Claves del tipo '{clave[0]}': {', '.join(parecidas)}")


def resumen(datos, entrada):
    for nombre, valor in resumen_estado(datos["estado"]).items():
        print(f"  {nombre}: {valor}")
    tipo = leer_texto("¿Qué tipo quieres filtrar? (puerta, objeto, vic...): ", entrada)
    if tipo is None:
        return
    grupo = filtrar_estado(datos["estado"], tipo.lower())
    if not grupo:
        print(f"No hay claves del tipo '{tipo}'.")
    for nombre, valor in grupo.items():
        print(f"  {texto_clave((tipo.lower(), nombre))} = {valor!r}")


def eliminar(datos, entrada):
    tipo = leer_texto("Tipo de la clave a eliminar: ", entrada)
    if tipo is None:
        return
    nombre = leer_texto("Nombre de la clave a eliminar: ", entrada)
    if nombre is None:
        return
    clave = (tipo.lower(), nombre)
    antes = datos["estado"].get(clave)
    if eliminar_clave(datos["estado"], clave):
        registrar_accion(datos["historial"], "eliminar", f"eliminar {texto_clave(clave)}", {"clave": clave, "antes": antes})
        print(f"Se eliminó {clave!r}. (Se puede deshacer con la opción 12.)")
    else:
        print(f"La clave {clave!r} no existe: no se eliminó nada.")


def deshacer(datos, entrada):
    historial = datos["historial"]
    if not historial:
        print("No hay cambios que deshacer: el historial está vacío.")
        return
    cantidad = leer_numero(f"¿Cuántos cambios deshacer? (1 a {len(historial)}, 0 para volver): ", 0, len(historial),
                           entrada)
    if not cantidad:
        return
    for accion in deshacer_multiples(historial, cantidad):
        datos["estado"][accion["datos"]["clave"]] = accion["datos"]["antes"]
        print(f"  Deshecho: {accion['descripcion']}")


OPCIONES = [
    ("Ver el mapa (lista de adyacencia)", ver_mapa),
    ("Ruta más corta entre dos salas (BFS)", ruta_bfs),
    ("Salas alcanzables desde una sala (DFS)", alcanzables_dfs),
    ("Zonas aisladas con las puertas cerradas (DFS)", zonas),
    ("Abrir o cerrar una puerta con candado (diccionario + pila)", abrir_o_cerrar),
    ("Ver las misiones (preorden con sangría y por niveles)", ver_misiones),
    ("Completar una misión (árbol)", completar),
    ("Fama por rama (postorden)", fama),
    ("Consultar una clave del estado (.get)", consultar),
    ("Resumen y filtro del estado", resumen),
    ("Eliminar una clave del estado", eliminar),
    ("Deshacer cambios (pila)", deshacer),
]


def ejecutar(entrada=input):
    grafo, _, objetos, _ = crear_mundo()
    datos = {"grafo": grafo, "estado": crear_estado_mundo(objetos), "misiones": crear_arbol_misiones(), "historial": []}
    print("=== Doble Vida: Luna Rivera · menú de consola ===")
    while True:
        print()
        for i, (texto, _) in enumerate(OPCIONES):
            print(f"{i + 1:2d}. {texto}")
        print(" 0. Salir")
        opcion = leer_numero("Opción: ", 0, len(OPCIONES), entrada)
        if opcion is None or opcion == 0:
            print("¡Hasta luego!")
            return
        texto, funcion = OPCIONES[opcion - 1]
        print(f"\n--- {texto} ---")
        funcion(datos, entrada)
