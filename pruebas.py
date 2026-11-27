"""
pruebas.py - Casos normales, casos de ERROR y casos limite de cada estructura.

No abre la ventana: prueba solo la logica (no necesita tkinter).
Se ejecuta con:  python pruebas.py
Cada prueba imprime OK o FALLO; al final sale con codigo 1 si algo fallo.
"""

import io
import sys
from contextlib import redirect_stdout

import json
import os
import tempfile

import combate
import consola
import ranking
from estados import crear_estado_mundo, eliminar_clave, filtrar_estado, resumen_estado, salas_bloqueadas
from eventos import (EVENTOS_INICIALES, atender_fan, crear_cola, crear_cola_eventos, crear_fila_fans, devolver_evento,
                     encolar_dialogo, procesar_evento, siguiente_dialogo)
from grafo import Grafo
from historial import (LIMITE_HISTORIAL, consultar_ultima, contar_acciones_de_tipo, deshacer_multiples,
                       deshacer_ultima, registrar_accion, ultimas_acciones)
from inventario import (CAPACIDAD_MAXIMA, agregar_objeto, buscar_objeto, busqueda_binaria, busqueda_lineal,
                        quitar_objeto, tiene_objeto)
from mazmorra import calcular_profundidad, contar_salas, crear_backstage, generar_mazmorra, listar_conexiones
from misiones import (altura, bitacora, buscar_mision, completar_mision, contar_completadas, contar_misiones,
                      crear_arbol_misiones, fama_de_rama, fama_posible, misiones_disponibles, recorrido_por_niveles,
                      recorrido_postorden, recorrido_preorden)
from mundo import OPUESTO, SALAS_CON_CANDADO, crear_mundo, puerta_hacia
from vic import (CARGAR, ESCONDERSE, FOTOS, IGNORAR, PATRULLAR, RASTREAR, SEGUIR, altura_decision,
                 crear_arbol_vic, decidir)

# Para que los acentos y simbolos se impriman bien aunque la salida vaya a un archivo en Windows.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass

resultados = []


def comprobar(descripcion, condicion):
    resultados.append(condicion)
    print(f"  [{'OK' if condicion else 'FALLÓ'}] {descripcion}")


print("== inventario.py (lista ordenada + búsqueda binaria) ==")
inv = []
comprobar("agregar un objeto normal", agregar_objeto(inv, "Gafas de sol")[0] and inv == ["Gafas de sol"])
comprobar("un nombre vacío se rechaza", agregar_objeto(inv, "   ")[0] is False and len(inv) == 1)
comprobar("algo que no es texto se rechaza", agregar_objeto(inv, 42)[0] is False)
lleno = [f"objeto{i}" for i in range(CAPACIDAD_MAXIMA)]
comprobar(f"con {CAPACIDAD_MAXIMA} objetos ya no cabe otro", agregar_objeto(lleno, "extra")[0] is False
          and len(lleno) == CAPACIDAD_MAXIMA)
comprobar("buscar algo que no está devuelve None", buscar_objeto(inv, "Paraguas") is None)
comprobar("tiene_objeto encuentra lo que sí está", tiene_objeto(inv, "Gafas de sol"))
comprobar("quitar algo que no está devuelve False y no cambia nada", quitar_objeto(inv, "Paraguas") is False
          and inv == ["Gafas de sol"])
orden = []
for nombre in ["Peluca Dorada", "Cable de micrófono", "Pase backstage", "Gafas de sol", "Estuche de maquillaje"]:
    agregar_objeto(orden, nombre)
comprobar("agregar mete cada objeto en su lugar alfabético (la lista siempre queda ordenada)",
          orden == sorted(orden, key=str.lower))
comprobar("búsqueda binaria encuentra el primero, el de en medio y el último",
          [busqueda_binaria(orden, n)[0] for n in (orden[0], orden[2], orden[-1])] == [0, 2, 4])
comprobar("búsqueda binaria no distingue mayúsculas", busqueda_binaria(orden, "gafas de sol")[0] == 2)
comprobar("búsqueda binaria en lista vacía: None con 0 comparaciones", busqueda_binaria([], "x") == (None, 0))
comprobar("búsqueda binaria de algo que no está: None", busqueda_binaria(orden, "Corona")[0] is None)
comprobar("búsqueda binaria con algo que no es texto no truena", busqueda_binaria(orden, None)[0] is None)
grande = sorted(f"objeto{i:03d}" for i in range(100))
_, comp_b = busqueda_binaria(grande, "objeto099")
_, comp_l = busqueda_lineal(grande, "objeto099")
comprobar(f"con 100 objetos la binaria usa {comp_b} comparaciones y la lineal {comp_l} (log n contra n)",
          comp_b <= 7 and comp_l == 100)
comprobar("quitar con búsqueda binaria deja la lista ordenada", quitar_objeto(orden, "Gafas de sol")
          and orden == sorted(orden, key=str.lower) and len(orden) == 4)

print("== combate.py (cola de turnos del duelo) ==")
d = combate.crear_duelo(100)
comprobar("el duelo empieza con la cola Luna -> Vic -> Fans", list(d["turnos"]) == ["Luna Rivera", "Vic Flash", "Fans"])
combate.pasar_turno(d)
comprobar("pasar turno: el del frente sale (popleft) y se forma al final (append)",
          list(d["turnos"]) == ["Vic Flash", "Fans", "Luna Rivera"])
d = combate.crear_duelo(100)
comprobar("texto como opción se rechaza con mensaje", combate.leer_opcion("a", 1, 4) [0] is None)
comprobar("0, negativo y fuera de rango se rechazan",
          all(combate.leer_opcion(x, 1, 4)[0] is None for x in ("0", "-", "9", "")))
comprobar("una opción válida se acepta", combate.leer_opcion("3", 1, 4) == (3, None))
comprobar("no se puede jugar un turno de Luna si no es su turno",
          combate.jugar_turno_siguiente(d) is False and combate.turno_actual(d) == "Luna Rivera")
combate.jugar_ronda(d, 1, [])
comprobar("una ronda: Luna canta, Vic dispara, los fans animan y vuelve a tocarle a Luna",
          d["bateria"] == 100 - combate.DANO_CANCION - combate.GASTO_POR_FLASH
          and d["animo"] == combate.ANIMO_MAXIMO - combate.DANO_FLASH + combate.ANIMO_DE_FANS
          and combate.turno_actual(d) == "Luna Rivera")
d = combate.crear_duelo(100)
comprobar("usar un objeto que no tienes no gasta el turno", combate.jugar_ronda(d, 2, [], "Gafas de sol") is False
          and combate.turno_actual(d) == "Luna Rivera")
comprobar("usar un objeto que no sirve en el duelo no gasta el turno",
          combate.jugar_ronda(d, 2, ["Pase backstage"], "Pase backstage") is False)
combate.jugar_ronda(d, 2, ["Gafas de sol"], "Gafas de sol")
comprobar("con las gafas el flash no quita ánimo", d["animo"] == combate.ANIMO_MAXIMO)
inv_duelo = ["Cable de micrófono"]
bateria_antes = d["bateria"]
combate.jugar_ronda(d, 2, inv_duelo, "Cable de micrófono")
comprobar("el cable hace que Vic pierda su turno (no dispara) y se gasta del inventario",
          d["bateria"] == bateria_antes and inv_duelo == [] and "tropezó" in " ".join(d["registro"]))
d = combate.crear_duelo(100)
while d["resultado"] is None:
    combate.jugar_ronda(d, 1, [])
comprobar("cantando siempre se le acaba la batería a Vic: gana Luna", d["resultado"] == "gano")
d = combate.crear_duelo(100)
while d["resultado"] is None:
    combate.jugar_ronda(d, 3, [])
comprobar("si solo posas, Vic termina ganando (el duelo siempre termina)", d["resultado"] == "perdio")

print("== ranking.py (ordenamiento con inserción y mezcla) ==")
partidas = [{"nombre": "A", "fama": 60, "segundos": 300, "gano": False},
            {"nombre": "B", "fama": 145, "segundos": 500, "gano": True},
            {"nombre": "C", "fama": 145, "segundos": 90, "gano": True},
            {"nombre": "D", "fama": 10, "segundos": 40, "gano": False}]
por_insercion, _ = ranking.ordenar_insercion(partidas)
por_mezcla, _ = ranking.ordenar_mezcla(partidas)
comprobar("inserción ordena por fama (mayor primero) y en empate gana el más rápido",
          [p["nombre"] for p in por_insercion] == ["C", "B", "A", "D"])
comprobar("mezcla (merge sort) da el mismo orden que inserción", por_insercion == por_mezcla)
comprobar("ordenar no cambia la lista original", [p["nombre"] for p in partidas] == ["A", "B", "C", "D"])
comprobar("ordenar una lista vacía o de uno no truena",
          ranking.ordenar_insercion([])[0] == [] and len(ranking.ordenar_mezcla(partidas[:1])[0]) == 1)
_, comp_ordenada = ranking.ordenar_insercion(por_insercion)
comprobar(f"inserción con la lista ya ordenada hace pocas comparaciones ({comp_ordenada}, mejor caso O(n))",
          comp_ordenada == len(por_insercion) - 1)
ordenado, lugar, _ = ranking.agregar_partida(partidas, "E", 100, 200, True)
comprobar("agregar una partida dice en qué lugar quedó", lugar == 3 and len(ordenado) == 5)
carpeta = tempfile.mkdtemp()
ruta = os.path.join(carpeta, "ranking.json")
comprobar("si no hay archivo de ranking se empieza vacío sin error", ranking.cargar_ranking(ruta)[0] == [])
comprobar("guardar y volver a cargar da lo mismo",
          ranking.guardar_ranking(ordenado, ruta)[0] and ranking.cargar_ranking(ruta)[0] == ordenado)
with open(ruta, "w", encoding="utf-8") as archivo:
    archivo.write("{esto no es json")
lista, aviso = ranking.cargar_ranking(ruta)
comprobar("un archivo dañado no truena: lista vacía y aviso", lista == [] and "dañado" in aviso)
with open(ruta, "w", encoding="utf-8") as archivo:
    json.dump([{"nombre": "ok", "fama": 5, "segundos": 9, "gano": True}, {"nombre": "mal", "fama": "mucha"}], archivo)
lista, aviso = ranking.cargar_ranking(ruta)
comprobar("partidas con datos incompletos se ignoran", len(lista) == 1 and aviso != "")
comprobar("guardar en una carpeta que no existe no truena: devuelve False",
          ranking.guardar_ranking([], os.path.join(carpeta, "no", "existe.json"))[0] is False)

print("== historial.py (pila para deshacer, del Checkpoint 2) ==")
pila = []
comprobar("deshacer con la pila vacía devuelve None", deshacer_ultima(pila) is None)
comprobar("consultar el tope de una pila vacía devuelve None", consultar_ultima(pila) is None)
registrar_accion(pila, "mover", "a la Plaza", {"desde": "Casa de Mia"})
registrar_accion(pila, "recoger", "Cable", {"objeto": "Cable de micrófono"})
comprobar("el tope es la ÚLTIMA acción (LIFO)", consultar_ultima(pila)["tipo"] == "recoger")
comprobar("deshacer saca primero la más reciente", deshacer_ultima(pila)["tipo"] == "recoger" and len(pila) == 1)
comprobar("deshacer 0 acciones no saca nada", deshacer_multiples(pila, 0) == [] and len(pila) == 1)
comprobar("deshacer -2 acciones no saca nada", deshacer_multiples(pila, -2) == [] and len(pila) == 1)
comprobar("pedir deshacer más de las que hay saca todas", len(deshacer_multiples(pila, 10)) == 1 and pila == [])
for i in range(LIMITE_HISTORIAL + 5):
    registrar_accion(pila, "mover", f"m{i}")
comprobar(f"la pila no pasa de {LIMITE_HISTORIAL} (se borra la del fondo)", len(pila) == LIMITE_HISTORIAL
          and pila[0]["descripcion"] == "m5")
comprobar("contar acciones de un tipo", contar_acciones_de_tipo(pila, "mover") == LIMITE_HISTORIAL)
comprobar("ultimas_acciones da de la más reciente a la más vieja",
          [a["descripcion"] for a in ultimas_acciones(pila, 2)] == [f"m{LIMITE_HISTORIAL + 4}", f"m{LIMITE_HISTORIAL + 3}"])

print("== eventos.py (colas) ==")
eventos = crear_cola_eventos(EVENTOS_INICIALES)
primero = procesar_evento(eventos)
comprobar("los eventos salen en orden de llegada (FIFO)", primero["texto"] == EVENTOS_INICIALES[0]["texto"])
devolver_evento(eventos, primero)
comprobar("al deshacer, el evento vuelve AL FRENTE de la cola", eventos[0]["texto"] == primero["texto"])
vacia = crear_cola_eventos([])
comprobar("procesar con la cola de eventos vacía devuelve None", procesar_evento(vacia) is None)
devolver_evento(vacia, None)
comprobar("devolver None no mete nada a la cola", len(vacia) == 0)
cola = crear_cola()
comprobar("sacar de una cola de diálogos vacía devuelve None", siguiente_dialogo(cola) is None)
encolar_dialogo(cola, "Mia", "primero")
encolar_dialogo(cola, "Sofi", "segundo")
comprobar("el primer diálogo que entra es el primero que sale", siguiente_dialogo(cola)["texto"] == "primero")
fila = crear_fila_fans([("Ana", "#f00"), ("Leo", "#0f0")])
comprobar("se atiende al primero de la fila", atender_fan(fila)["nombre"] == "Ana" and fila[0]["nombre"] == "Leo")
atender_fan(fila)
comprobar("atender con la fila vacía devuelve None", atender_fan(fila) is None)

print("== mazmorra.py (recursión) ==")
raiz = crear_backstage()
comprobar("el backstage tiene 7 salas (1 + 2 + 4)", contar_salas(raiz) == 7)
comprobar("la profundidad es 2", calcular_profundidad(raiz) == 2)
comprobar("tiene 6 conexiones (un árbol de 7 nodos tiene 6 aristas)", len(listar_conexiones(raiz)) == 6)
comprobar("la Peluca quedó en el Camerino de Luna", raiz["hijas"][0]["hijas"][0]["objeto"] == "Peluca Dorada")
try:
    generar_mazmorra({0: __import__("collections").deque(["solo una"])})
    comprobar("si faltan nombres para un nivel se lanza ValueError", False)
except ValueError:
    comprobar("si faltan nombres para un nivel se lanza ValueError", True)

print("== grafo.py (clase Grafo genérica) ==")
red = Grafo()
for a, b in [("A", "B"), ("B", "C"), ("C", "D"), ("A", "D"), ("X", "Y")]:
    red.agregar_arista(a, b)
red.agregar_arista("A", "B")
comprobar("sirve para cualquier grafo, no solo el mapa (6 vértices, 5 aristas)",
          red.cantidad_vertices() == 6 and red.cantidad_aristas() == 5)
comprobar("no repite una arista agregada dos veces", red.vecinos("A").count("B") == 1)
comprobar("vecinos de un vértice que no existe devuelve [] (sin KeyError)", red.vecinos("Z") == [])
comprobar("BFS encuentra la ruta con menos saltos (A-D directo)", red.bfs_ruta("A", "D") == ["A", "D"])
comprobar("BFS entre zonas que no se tocan devuelve None", red.bfs_ruta("A", "X") is None)
comprobar("BFS con un vértice que no existe devuelve None", red.bfs_ruta("A", "Z") is None)
comprobar("BFS con un bloqueo busca otra ruta (A-B-C-D)", red.bfs_ruta("A", "D", ["D"]) == ["A", "D"]
          and red.bfs_ruta("A", "C", ["B"]) == ["A", "D", "C"])
comprobar("ruta alternativa evita un vértice si se puede", red.ruta_alternativa("A", "C", evitar=["B"]) == (["A", "D", "C"], True)
          or red.ruta_alternativa("A", "C", evitar=["D"]) == (["A", "B", "C"], True))
comprobar("si no hay alternativa devuelve la normal", red.ruta_alternativa("X", "Y", evitar=["Y"]) == (["X", "Y"], False))
comprobar("DFS desde un vértice que no existe devuelve []", red.dfs_alcanzables("Z") == [])
comprobar("zonas aisladas: hay 2 (A-B-C-D y X-Y)", len(red.zonas_aisladas()) == 2)
dirigido = Grafo(dirigido=True)
dirigido.agregar_arista("1", "2")
comprobar("en un grafo dirigido la arista va en un solo sentido", dirigido.bfs_ruta("2", "1") is None
          and dirigido.bfs_ruta("1", "2") == ["1", "2"])

print("== mundo.py (el mapa hecho con Grafo) ==")
mapa, puertas, objetos, raiz_backstage = crear_mundo()
comprobar("el mapa tiene 13 salas y 15 aristas", mapa.cantidad_vertices() == 13 and mapa.cantidad_aristas() == 15)
simetrico = all(a in mapa.vecinos(b) for a in mapa.vertices() for b in mapa.vecinos(a))
comprobar("es no dirigido: si A es vecina de B, B es vecina de A", simetrico)
iguales = True
for padre, hija, lado in listar_conexiones(raiz_backstage):
    if puerta_hacia(puertas, hija, padre)["lado"] != OPUESTO[lado]:
        iguales = False
comprobar("en el backstage cada puerta queda en la pared opuesta de la otra sala", iguales)
ruta = mapa.bfs_ruta("Casa de Mia", "Escenario")
comprobar("BFS: Casa -> Escenario en 6 puertas", ruta is not None and len(ruta) - 1 == 6)
cerradas = ["Puerta de Servicio", "Escenario"]
comprobar("BFS no pasa por una sala con candado", mapa.bfs_ruta("Casa de Mia", "Camerino de Luna", cerradas) is None)
comprobar("BFS sí puede LLEGAR a la sala con candado (la estrella guía te lleva a la puerta)",
          mapa.bfs_ruta("Casa de Mia", "Puerta de Servicio", cerradas)[-1] == "Puerta de Servicio")
comprobar("DFS con los candados cerrados solo llega a las 5 salas de afuera",
          len(mapa.dfs_alcanzables("Casa de Mia", cerradas)) == 5)
comprobar("con los candados cerrados el mapa queda en 3 zonas aisladas", len(mapa.zonas_aisladas(cerradas)) == 3)
alterna, es_alterna = mapa.ruta_alternativa("Plaza Estelar", "Centro Comercial", evitar=["Centro Comercial"])
comprobar("si Vic está en la sala destino no se evita (hay que llegar)", alterna == ["Plaza Estelar", "Centro Comercial"]
          and not es_alterna)
alterna, es_alterna = mapa.ruta_alternativa("Casa de Mia", "Puerta de Servicio", evitar=["Plaza Estelar"])
comprobar("si Vic está en la única entrada, no hay alternativa y se usa la normal", not es_alterna)
alterna, es_alterna = mapa.ruta_alternativa("Pasillo de Camerinos", "Escenario", evitar=["Sala de Maquillaje"])
comprobar("ruta alternativa al Escenario por el Sótano si Vic está en Maquillaje",
          es_alterna and "Sala de Maquillaje" not in alterna and alterna[-1] == "Escenario")

print("== misiones.py (árbol y sus recorridos) ==")
arbol = crear_arbol_misiones()
comprobar("hay 9 misiones y la altura es 5", contar_misiones(arbol) == 9 and altura(arbol) == 5)
comprobar("al inicio solo está disponible la raíz", [m.nombre for m in misiones_disponibles(arbol)] == ["Salir de casa"])
ok, mensaje = completar_mision(arbol, "Encontrar la Peluca Dorada")
comprobar("completar una misión bloqueada falla y dice cuál falta", ok is False and "bloqueada" in mensaje)
ok, mensaje = completar_mision(arbol, "Ganar un Grammy")
comprobar("completar una misión que no existe falla", ok is False and "no existe" in mensaje)
ok, _ = completar_mision(arbol, "Salir de casa")
comprobar("completar la raíz funciona", ok)
ok, mensaje = completar_mision(arbol, "Salir de casa")
comprobar("completarla otra vez falla (ya estaba completada)", ok is False and "ya estaba" in mensaje)
comprobar("al completar la raíz se desbloquean sus 2 hijas",
          [m.nombre for m in misiones_disponibles(arbol)] == ["Conseguir el pase del Estadio", "Encontrar las Gafas de sol"])
comprobar("preorden: la raíz va primero y con nivel 0", recorrido_preorden(arbol)[0] == (0, arbol))
comprobar("bitácora (preorden con sangría): 9 líneas, la raíz marcada [X]",
          len(bitacora(arbol)) == 9 and bitacora(arbol)[0] == "[X] Salir de casa"
          and bitacora(arbol)[1].startswith("    [ ]"))
comprobar("postorden: la raíz va al final", recorrido_postorden(arbol)[-1] is arbol)
comprobar("fama por rama (postorden) solo suma lo completado", fama_de_rama(arbol) == 5 and fama_posible(arbol) == 135)
etapas = recorrido_por_niveles(arbol)
comprobar("por niveles: 6 etapas, la 2 tiene el pase y las gafas", len(etapas) == 6
          and [m.nombre for m in etapas[1]] == ["Conseguir el pase del Estadio", "Encontrar las Gafas de sol"])
comprobar("recorridos de un árbol vacío devuelven listas vacías", recorrido_por_niveles(None) == []
          and recorrido_postorden(None) == [] and recorrido_preorden(None) == [])
comprobar("buscar_mision encuentra una hoja profunda", buscar_mision(arbol, "Salir al Escenario") is not None)

print("== vic.py (árbol de decisión) ==")
vic = crear_arbol_vic()
base = {"mia_en_sala": True, "pista": False, "mia_es_luna": False, "gafas": False, "bateria": 100, "guardia": False}
casos = [
    ({"mia_en_sala": False}, PATRULLAR),
    ({"mia_en_sala": False, "pista": True}, RASTREAR),
    ({}, SEGUIR),
    ({"gafas": True}, IGNORAR),
    ({"mia_es_luna": True}, FOTOS),
    ({"mia_es_luna": True, "guardia": True}, ESCONDERSE),
    ({"mia_es_luna": True, "bateria": 10}, CARGAR),
    ({"mia_es_luna": True, "bateria": 20}, FOTOS),
]
for cambios, esperado in casos:
    situacion = dict(base)
    situacion.update(cambios)
    comprobar(f"{cambios or 'Mia en la sala, sin gafas'} -> {esperado}", decidir(vic, situacion) == esperado)
camino = []
decidir(vic, dict(base, mia_es_luna=True), camino)
comprobar("Vic hace como máximo 4 preguntas (altura 4) y aquí hizo 4", altura_decision(vic) == 4 and len(camino) == 4)
comprobar("con una situación vacía (todo False) patrulla", decidir(vic, {}) == PATRULLAR)
comprobar("con el árbol vacío (None) patrulla", decidir(None, base) == PATRULLAR)

print("== estados.py (diccionario del mundo) ==")
estado = crear_estado_mundo(objetos)
comprobar("las claves son tuplas (tipo, nombre)", all(isinstance(clave, tuple) and len(clave) == 2 for clave in estado))
comprobar("consultar con .get() una clave que no existe da None, no KeyError", estado.get(("objeto", "Luna")) is None)
comprobar(".get() con valor por defecto", estado.get(("visitada", "Escenario"), False) is False)
estado[("puerta", "Escenario")] = "abierta"
comprobar("actualizar una clave cambia su valor", estado.get(("puerta", "Escenario")) == "abierta")
antes = len(estado)
estado[("visitada", "Plaza Estelar")] = True
comprobar("insertar una clave nueva agrega una entrada", len(estado) == antes + 1)
comprobar("eliminar una clave que sí existe la borra", eliminar_clave(estado, ("objeto", "Camerino de Luna"))
          and ("objeto", "Camerino de Luna") not in estado)
comprobar("eliminar una clave que no existe devuelve False (sin KeyError)", eliminar_clave(estado, ("objeto", "Luna")) is False)
comprobar("filtrar_estado da solo las puertas", filtrar_estado(estado, "puerta") ==
          {"Puerta de Servicio": "cerrada", "Escenario": "abierta"})
comprobar("filtrar un tipo que no existe da {}", filtrar_estado(estado, "dragones") == {})
resumen = resumen_estado(estado)
comprobar("resumen_estado cuenta puertas, objetos y salas",
          resumen["puertas abiertas"] == 1 and resumen["objetos sin recoger"] == 3 and resumen["salas visitadas"] == 2)
comprobar("salas_bloqueadas solo devuelve las puertas cerradas", salas_bloqueadas(estado, SALAS_CON_CANDADO)
          == ["Puerta de Servicio"])

print("== consola.py (menú: texto, 0, negativos y fuera de rango) ==")


def entradas(*valores):
    lista = list(valores)
    return lambda mensaje: lista.pop(0)


with redirect_stdout(io.StringIO()):
    leido = consola.leer_numero("> ", 1, 5, entradas("hola", "", "-3", "0", "9", "4"))
comprobar("texto, vacío, negativo, 0 y fuera de rango se rechazan hasta que llega uno válido", leido == 4)
comprobar("0 se acepta cuando está en el rango (0 = volver)", consola.leer_numero("> ", 0, 5, entradas("0")) == 0)


def sin_entrada(mensaje):
    raise EOFError


with redirect_stdout(io.StringIO()):
    leido = consola.leer_numero("> ", 1, 3, sin_entrada)
comprobar("si se acaba la entrada (Ctrl+Z) no truena: devuelve None", leido is None)
with redirect_stdout(io.StringIO()):
    elegido = consola.elegir_de_lista("t", ["a", "b"], entradas("0"))
comprobar("elegir de una lista con 0 regresa sin elegir", elegido is None)
salida = io.StringIO()
with redirect_stdout(salida):        # el menu imprime mucho; aqui solo importa que no truene
    termino = consola.ejecutar(entradas("abc", "-1", "99", "3", "1", "12", "0"))
comprobar("el menú completo termina sin error con entradas inválidas y 0",
          termino is None and "no es un número" in salida.getvalue() and "fuera de rango" in salida.getvalue())
ranking.ARCHIVO = os.path.join(carpeta, "ranking_consola.json")
salida = io.StringIO()
with redirect_stdout(salida):
    consola.ejecutar(entradas("13", "1", "3", "13", "2", "gafas de sol", "15", "x", "-2", "1", "1", "1", "1",
                              "14", "1", "-5", "120", "abc", "300", "0"))
texto = salida.getvalue()
comprobar("consola: buscar en el inventario muestra binaria y lineal", "Búsqueda binaria" in texto)
comprobar("consola: el duelo en texto rechaza opciones inválidas y termina", "¡Ganaste el duelo!" in texto)
comprobar("consola: el ranking valida fama y tiempo y guarda la partida", "quedó en el lugar 1" in texto)

total = len(resultados)
bien = sum(1 for r in resultados if r)
print(f"\n{bien}/{total} pruebas OK")
sys.exit(0 if bien == total else 1)
