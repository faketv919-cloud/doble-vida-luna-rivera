"""
consola.py - Menu de texto para probar las estructuras sin abrir la ventana.

Se abre con:  python main.py consola
(o solo, si el Python de la computadora no tiene tkinter).

Usa los mismos modulos que el juego: el Grafo del mapa, el arbol de misiones,
el diccionario del estado, la pila del historial, el inventario ordenado
(busqueda binaria), el ranking (ordenamiento) y el duelo (cola de turnos). Cada vez que se pide un
numero se valida: texto, vacio, numeros negativos o fuera de rango muestran un
mensaje claro y se vuelve a preguntar. Ninguna opcion cierra el programa con error.
"""

import combate
import ranking
from estados import (crear_estado_mundo, eliminar_clave, filtrar_estado, resumen_estado, salas_bloqueadas,
                     texto_clave)
from historial import deshacer_multiples, registrar_accion
from inventario import CAPACIDAD_MAXIMA, agregar_objeto, busqueda_binaria, busqueda_lineal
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


def inventario_y_busqueda(datos, entrada):
    inventario = datos["inventario"]
    print(f"Inventario (lista ordenada A-Z): {inventario if inventario else 'vacío'}  {len(inventario)}/{CAPACIDAD_MAXIMA}")
    que = leer_numero("1 = guardar un objeto, 2 = buscar un objeto, 0 = volver: ", 0, 2, entrada)
    if que == 1:
        objeto = elegir_de_lista("¿Qué objeto guardas?", OBJETOS_DEL_JUEGO, entrada)
        if objeto is not None:
            if objeto in inventario:
                print(f"Ya tienes '{objeto}'.")
                return
            _, mensaje = agregar_objeto(inventario, objeto)
            print(mensaje, "Ahora:", inventario)
    elif que == 2:
        nombre = leer_texto("¿Qué objeto buscas? (nombre completo): ", entrada)
        if nombre is None:
            return
        indice_b, comp_b = busqueda_binaria(inventario, nombre)
        indice_l, comp_l = busqueda_lineal(inventario, nombre)
        donde = f"está en la posición {indice_b}" if indice_b is not None else "no está"
        print(f"'{nombre}' {donde}.")
        print(f"  Búsqueda binaria: {comp_b} comparaciones (parte la lista a la mitad, O(log n))")
        print(f"  Búsqueda lineal:  {comp_l} comparaciones (revisa uno por uno, O(n))")


def ver_ranking(datos, entrada):
    partidas, mensaje = ranking.cargar_ranking()
    if mensaje:
        print(mensaje)
    if not partidas:
        print("Todavía no hay partidas guardadas. Juega una partida o agrega una de prueba.")
    else:
        por_insercion, comp_i = ranking.ordenar_insercion(partidas)
        por_mezcla, comp_m = ranking.ordenar_mezcla(partidas)
        for lugar, p in enumerate(por_insercion, start=1):
            print(f"  {lugar}. {p['nombre']:12s} fama {p['fama']:3d}  tiempo {ranking.tiempo_texto(p['segundos'])}"
                  f"  {'ganó' if p['gano'] else 'perdió'}")
        print(f"Inserción: {comp_i} comparaciones · Mezcla (merge sort): {comp_m} comparaciones · "
              f"mismo orden: {por_insercion == por_mezcla}")
    if leer_numero("¿Agregar una partida de prueba? (1 = sí, 0 = no): ", 0, 1, entrada) == 1:
        fama_nueva = leer_numero("Fama (0 a 999): ", 0, 999, entrada)
        segundos = leer_numero("Tiempo en segundos (1 a 36000): ", 1, 36000, entrada)
        if fama_nueva is None or segundos is None:
            return
        nombre = f"Prueba {len(partidas) + 1}"
        ordenado, posicion, comparaciones = ranking.agregar_partida(partidas, nombre, fama_nueva, segundos, False)
        _, aviso = ranking.guardar_ranking(ordenado)
        print(f"'{nombre}' quedó en el lugar {posicion} de {len(ordenado)} ({comparaciones} comparaciones). {aviso}")


def duelo_texto(datos, entrada):
    inventario = datos["inventario"]
    duelo = combate.crear_duelo(100)
    print("¡Vic Flash te alcanzó! Se juega por turnos con una COLA:", list(duelo["turnos"]))
    while duelo["resultado"] is None:
        print(f"\nÁnimo de Luna {duelo['animo']}/{combate.ANIMO_MAXIMO} · batería de Vic {duelo['bateria']}"
              f" · cola: {list(duelo['turnos'])}")
        for numero, texto in combate.OPCIONES.items():
            print(f"  {numero}. {texto}")
        opcion = leer_numero("¿Qué haces? (1 a 4): ", 1, 4, entrada)
        if opcion is None or opcion == 4:
            print("Huiste del duelo. (En el juego huyes a una sala vecina del grafo.)")
            return
        objeto = None
        if opcion == 2:
            if not inventario:
                print("Tu inventario está vacío. Guarda algo con la opción 13.")
                continue
            objeto = elegir_de_lista("¿Qué objeto usas?", inventario, entrada)
            if objeto is None:
                continue
        duelo["registro"].clear()               # solo se muestran los mensajes de esta ronda
        combate.jugar_ronda(duelo, opcion, inventario, objeto)
        for texto in duelo["registro"]:
            print("  >", texto)
    print("¡Ganaste el duelo!" if duelo["resultado"] == "gano" else "Perdiste el duelo: Vic tiene su foto.")


OBJETOS_DEL_JUEGO = ["Cable de micrófono", "Estuche de maquillaje", "Gafas de sol", "Micrófono de Luna",
                     "Pase backstage", "Peluca Dorada"]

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
    ("Inventario: guardar y buscar (binaria vs lineal)", inventario_y_busqueda),
    ("Ranking: ver y agregar (inserción vs mezcla)", ver_ranking),
    ("Duelo contra Vic por turnos (cola)", duelo_texto),
]


def ejecutar(entrada=input):
    grafo, _, objetos, _ = crear_mundo()
    datos = {"grafo": grafo, "estado": crear_estado_mundo(objetos), "misiones": crear_arbol_misiones(), "historial": [],
             "inventario": []}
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
