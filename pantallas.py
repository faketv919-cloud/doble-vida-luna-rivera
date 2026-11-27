"""
pantallas.py - Dibujo de la interfaz: la sala en movimiento, la barra de arriba,
el inventario, los dialogos, los paneles (mapa, misiones, estado del mundo, Vic) y las
pantallas de inicio, victoria y derrota.

Solo dibuja: lee los datos del juego pero no los cambia.
"""

import math
import random

import escenas as esc
import graficos as g
from consejos import plural
from estados import filtrar_estado, resumen_estado, salas_bloqueadas, texto_clave
from historial import ultimas_acciones
import combate
import ranking
from inventario import CAPACIDAD_MAXIMA
from misiones import (altura, contar_completadas, contar_misiones, fama_de_rama, fama_posible, misiones_disponibles,
                      recorrido_por_niveles)
from mundo import POSICION_MAPA, SALAS_CON_CANDADO
from vic import CARGAR, ESCONDERSE, FOTOS, IGNORAR, PATRULLAR, RASTREAR, SEGUIR, altura_decision, decidir

from graficos import DORADO, MORADO, MORADO_OSCURO, ROSA, TINTA, CREMA, rect_redondo, estrella
from escenas import ANCHO, ALTO, HUD, PISO_X1, PISO_X2, PISO_Y1, PISO_Y2, BARRA_Y

F = g.FUENTE
D = "din"


def fama_total(juego):
    """Fama de las misiones completadas (postorden del arbol) + la que dieron los eventos."""
    return fama_de_rama(juego.misiones) + juego.estado.get(("mia", "fama"), 0)

ICONOS_VIC = {PATRULLAR: "?", RASTREAR: "»", IGNORAR: "…", SEGUIR: "!", CARGAR: "⚡", ESCONDERSE: "~", FOTOS: "!!"}
COLOR_VIC = {PATRULLAR: "#bfa2db", RASTREAR: "#ffb86b", IGNORAR: "#9ad1a0", SEGUIR: "#ffd23f",
             CARGAR: "#7fd0ff", ESCONDERSE: "#bfa2db", FOTOS: "#ff6b6b"}


# ================================================================== sala en movimiento

def punto_objetivo(juego, objetivo):
    """Donde poner la estrella guia si Mia ya esta en la sala de la mision."""
    escena = juego.escena
    nombre = objetivo.nombre
    if "Peluca" in nombre or "Micrófono" in nombre:
        if escena.get("objeto"):
            return escena["objeto"][0], escena["objeto"][1] - 50
    if "pase" in nombre:
        for npc in escena["npcs"]:
            return npc["x"], npc["y"] - 100
    if "Gafas" in nombre and "cofre" in escena:
        return escena["cofre"][0], escena["cofre"][1] - 75
    if "autógrafos" in nombre and juego.fila:
        return juego.fila[0]["x"], juego.fila[0]["y"] - 120
    if "Transformarse" in nombre:
        return juego.mia["x"], juego.mia["y"] - 105
    return None


def estrella_guia(c, x, y, t, texto=None):
    pulso = (math.sin(t * 0.18) + 1) / 2
    r = 13 + pulso * 4
    estrella(c, x, y, r + 5, D, relleno=g.claro(DORADO, 0.55))
    estrella(c, x, y, r, D, relleno=DORADO, borde=TINTA, giro=t * 0.03)
    if texto:
        c.create_text(x, y + r + 14, text=texto, font=(F, -12, "bold"), fill=TINTA, tags=D)


def dibujar_sala_viva(c, juego):
    t = juego.tiempo
    escena = juego.escena
    sala = juego.sala

    if sala == "Playa Bahía":
        y0 = escena["limite_sur"] + 4
        c.create_rectangle(0, y0, ANCHO, BARRA_Y, fill="#4fb8d8", outline="", tags=D)
        for k in range(3):
            puntos = []
            for x in range(0, ANCHO + 40, 40):
                puntos += [x, y0 + 8 + k * 32 + math.sin(x * 0.03 + t * 0.12 + k) * 5]
            c.create_line(puntos, smooth=True, fill="#bff0ff" if k == 0 else "#7fd6ee", width=4 if k == 0 else 2, tags=D)

    if sala == "Cabina de Sonido":
        for i in range(14):
            alto = 4 + abs(math.sin(t * 0.2 + i * 0.7)) * 12
            c.create_rectangle(296 + i * 30, 200 - alto, 304 + i * 30, 200, fill=g.mezclar("#51cf66", "#ff6b6b", alto / 16),
                               outline="", tags=D)

    # objeto escondido de la sala
    objeto = juego.estado.get(("objeto", sala))
    if objeto is not None and escena.get("objeto"):
        x, y = escena["objeto"]
        g.objeto_en_suelo(c, objeto, x, y, t, D)
    if "cofre" in escena:
        x, y = escena["cofre"]
        g.cofre(c, x, y, juego.estado.get(("cofre", sala)) == "abierto", D)

    # estrella guia (siguiente paso de la ruta BFS)
    objetivo, ruta = juego.ruta_objetivo()
    if objetivo is not None and ruta is not None:
        if len(ruta) > 1:
            puerta = next(p for p in juego.puertas[sala] if p["destino"] == ruta[1])
            x, y = esc.centro_puerta(puerta)
            ajuste = {"norte": (0, 34), "sur": (0, -44), "oeste": (44, -6), "este": (-44, -6)}[puerta["lado"]]
            estrella_guia(c, x + ajuste[0], y + ajuste[1], t)
        else:
            punto = punto_objetivo(juego, objetivo)
            if punto is not None:
                estrella_guia(c, punto[0], punto[1], t)

    # personajes ordenados por altura en pantalla (el de mas abajo se dibuja al final)
    figuras = []
    for npc in escena["npcs"]:
        figuras.append((npc["y"], "npc", npc))
    if sala == "Pasillo de Camerinos":
        for i, fan in enumerate(juego.fila):
            figuras.append((fan["y"], "fan", (i, fan)))
        for fan in juego.fans_saliendo:
            figuras.append((fan["y"], "fan_sale", fan))
    figuras.append((juego.mia["y"], "mia", None))
    vic_aqui = juego.estado.get(("vic", "activo")) and juego.estado.get(("vic", "sala")) == sala
    if vic_aqui:
        figuras.append((juego.vic["y"], "vic", None))
    figuras.sort(key=lambda f: f[0])

    for _, tipo, dato in figuras:
        if tipo == "npc":
            g.personaje(c, dato["x"], dato["y"], g.PERSONAJES[dato["tipo"]], D, direccion=dato["dir"],
                        paso=math.sin(t * 0.05) * 0.3)
        elif tipo == "fan":
            i, fan = dato
            datos = {"piel": "#f6cfae", "pelo": fan["pelo"], "largo": i % 2 == 0, "ropa": fan["color"],
                     "pantalon": "#3d4a6b", "zapato": "#ffffff"}
            salta = abs(math.sin(t * 0.15 + i)) * 4 if i == 0 else 0
            g.personaje(c, fan["x"], fan["y"] - salta, datos, D, direccion="izquierda",
                        paso=t * 0.3 if fan.get("camina") else 0,
                        extra={"letrero": True, "color_letrero": fan["color"]})
            if i == 0:
                g.globo_texto(c, fan["x"], fan["y"] - 124, "1° frente", D, color=DORADO, tam=9)
            elif i == len(juego.fila) - 1:
                g.globo_texto(c, fan["x"], fan["y"] - 124, "final", D, color="#e9ddfb", tam=9)
        elif tipo == "fan_sale":
            datos = {"piel": "#f6cfae", "pelo": dato["pelo"], "largo": True, "ropa": dato["color"],
                     "pantalon": "#3d4a6b", "zapato": "#ffffff"}
            g.personaje(c, dato["x"], dato["y"], datos, D, direccion="abajo", paso=t * 0.4)
            g.corazon(c, dato["x"], dato["y"] - 96, 12, D)
        elif tipo == "mia":
            dibujar_mia(c, juego)
        elif tipo == "vic":
            dibujar_vic(c, juego)

    # Estrellita (la guia) y su globito
    g.estrellita(c, juego.guia["x"], juego.guia["y"], t, D, escala=1.15)
    if juego.burbuja is not None:
        texto = juego.burbuja["texto"]
        mitad = (len(texto) * 10 * 0.62 + 16) / 2
        x = min(max(juego.guia["x"], PISO_X1 + mitad), PISO_X2 - mitad)
        g.globo_texto(c, x, juego.guia["y"] - 24, texto, D, color="#fff6c9", tam=10)

    # aviso de la tecla E sobre lo que esta cerca
    cosa = juego.cosa_cercana()
    if cosa is not None and juego.dialogo is None:
        tipo, dato, accion = cosa
        x, y = juego.mia["x"], juego.mia["y"] - 102
        tecla_flotante(c, x, y, "E", accion)
    elif sala == "Camerino de Luna" and juego.dialogo is None:
        if juego.estado.get(("mia", "forma")) == "Luna" or "Peluca Dorada" in juego.inventario:
            texto = "¡Vic te está viendo!" if vic_aqui else "transformarse"
            tecla_flotante(c, juego.mia["x"], juego.mia["y"] - 102, "T", texto)


def tecla_flotante(c, x, y, tecla, texto):
    ancho = len(texto) * 7 + 44
    rect_redondo(c, x - ancho / 2, y - 14, x + ancho / 2, y + 14, 12, D, fill=CREMA, outline=TINTA, width=2)
    rect_redondo(c, x - ancho / 2 + 4, y - 10, x - ancho / 2 + 24, y + 10, 5, D, fill=ROSA, outline=TINTA, width=1.5)
    c.create_text(x - ancho / 2 + 14, y, text=tecla, font=(F, -13, "bold"), fill="#ffffff", tags=D)
    c.create_text(x - ancho / 2 + 30, y, text=texto, anchor="w", font=(F, -12, "bold"), fill=TINTA, tags=D)


def dibujar_mia(c, juego):
    mia = juego.mia
    if juego.invulnerable > 0 and (juego.tiempo // 3) % 2 == 0:
        return
    es_luna = juego.estado.get(("mia", "forma")) == "Luna"
    datos = g.PERSONAJES["luna" if es_luna else "mia"]
    gafas = "Gafas de sol" in juego.inventario and not es_luna
    g.personaje(c, mia["x"], mia["y"], datos, D, direccion=mia["dir"], paso=mia["paso"],
                extra={"brillo_fase": juego.tiempo})
    if gafas and mia["dir"] != "arriba":
        cy = mia["y"] - 58
        posiciones = [-6, 6] if mia["dir"] == "abajo" else [7 if mia["dir"] == "derecha" else -7]
        for ox in posiciones:
            c.create_oval(mia["x"] + ox - 6, cy - 4, mia["x"] + ox + 6, cy + 5, fill="#2b2140", outline=ROSA, width=2, tags=D)
    for angulo, radio, nacio in juego.chispas:
        edad = juego.tiempo - nacio
        r = radio + edad * 2.5
        g.brillo(c, mia["x"] + math.cos(angulo + edad * 0.1) * r, mia["y"] - 40 + math.sin(angulo + edad * 0.1) * r * 0.8,
                 max(1, 9 - edad * 0.35), D, color="#fff4b8")


def dibujar_vic(c, juego):
    v = juego.vic
    decision = v["decision"]
    g.personaje(c, v["x"], v["y"], g.PERSONAJES["vic"], D, direccion=v["dir"], paso=v["paso"],
                extra={"camara_arriba": decision == FOTOS})
    if juego.flash > 0:
        estrella(c, v["x"], v["y"] - 56, 40 + juego.flash * 6, D, relleno="#ffffff", puntas=8, interior=0.35)
    color = COLOR_VIC.get(decision, "#ffffff")
    texto = decision if v["aturdido"] == 0 else "..."
    g.globo_texto(c, v["x"], v["y"] - 104, texto, D, color=color, tam=9)
    bateria = juego.estado.get(("vic", "bateria"))
    c.create_rectangle(v["x"] - 20, v["y"] + 8, v["x"] + 20, v["y"] + 14, fill="#2b2140", outline=TINTA, tags=D)
    c.create_rectangle(v["x"] - 19, v["y"] + 9, v["x"] - 19 + 38 * bateria / 100, v["y"] + 13,
                       fill="#51cf66" if bateria >= 20 else "#ff6b6b", outline="", tags=D)


# ================================================================== barras

def dibujar_hud(c, juego):
    c.create_rectangle(0, 0, ANCHO, HUD, fill=MORADO_OSCURO, outline="", tags=D)
    c.create_rectangle(0, HUD - 3, ANCHO, HUD, fill=ROSA, outline="", tags=D)
    c.create_text(16, 16, text="SECRETO", anchor="w", font=(F, -11, "bold"), fill="#e9ddfb", tags=D)
    vidas = juego.estado.get(("mia", "secreto"))
    for i in range(3):
        g.corazon(c, 26 + i * 26, 36, 10, D, relleno=ROSA if i < vidas else "#4a3466", borde="#ffc2e2")
    es_luna = juego.estado.get(("mia", "forma")) == "Luna"
    rect_redondo(c, 104, 12, 214, 40, 14, D, fill=DORADO if es_luna else "#9b6bf2", outline="")
    c.create_text(159, 26, text="Luna Rivera" if es_luna else "Mia Duarte", font=(F, -13, "bold"),
                  fill=TINTA if es_luna else "#ffffff", tags=D)
    estrella(c, 238, 26, 9, D)
    c.create_text(252, 26, text=juego.sala, anchor="w", font=(F, -17, "bold"), fill="#ffffff", tags=D)

    objetivo, ruta = juego.ruta_objetivo()
    if objetivo is None:
        c.create_text(ANCHO - 16, 26, text="¡Todo listo!", anchor="e", font=(F, -15, "bold"), fill=DORADO, tags=D)
    else:
        pasos = "aquí" if ruta is not None and len(ruta) == 1 else (plural(len(ruta) - 1, "puerta") + " (BFS)" if ruta else "sin camino")
        if juego.ruta_es_alternativa:
            pasos += " · ruta alternativa: evita a Vic"
        c.create_text(ANCHO - 16, 15, text="★ " + objetivo.nombre, anchor="e", font=(F, -13, "bold"), fill=DORADO, tags=D)
        c.create_text(ANCHO - 16, 35, text=f"{objetivo.sala} · {pasos} · Tab cambia", anchor="e", font=(F, -11),
                      fill="#e9ddfb", tags=D)

    # barra de abajo
    c.create_rectangle(0, BARRA_Y, ANCHO, ALTO, fill=MORADO_OSCURO, outline="", tags=D)
    c.create_rectangle(0, BARRA_Y, ANCHO, BARRA_Y + 3, fill=ROSA, outline="", tags=D)
    c.create_text(16, BARRA_Y + 14, text=f"INVENTARIO A-Z {len(juego.inventario)}/{CAPACIDAD_MAXIMA}", anchor="w",
                  font=(F, -11, "bold"), fill="#e9ddfb", tags=D)
    c.create_text(310, BARRA_Y + 14, text=f"★ FAMA {fama_total(juego)}", anchor="e", font=(F, -11, "bold"),
                  fill=DORADO, tags=D)
    for i in range(CAPACIDAD_MAXIMA):
        x = 16 + i * 50
        rect_redondo(c, x, BARRA_Y + 24, x + 44, BARRA_Y + 60, 8, D, fill="#3d2266", outline="#7b5aa6", width=1.5)
        if i < len(juego.inventario):
            g.objeto(c, juego.inventario[i], x + 22, BARRA_Y + 43, D, escala=0.85)

    # mini mapa (el mismo grafo del mapa grande, en chiquito)
    minimapa(c, juego, 330, BARRA_Y + 8, 630, BARRA_Y + 64)

    # pila del historial (deshacer)
    x0 = 646
    c.create_text(x0, BARRA_Y + 14, text="HISTORIAL (pila) · Z deshace · X deshace 3", anchor="w",
                  font=(F, -11, "bold"), fill="#e9ddfb", tags=D)
    acciones = ultimas_acciones(juego.historial, 3)
    if not acciones:
        c.create_text(x0, BARRA_Y + 37, text="vacío", anchor="w", font=(F, -12), fill="#9b86b8", tags=D)
    for i, accion in enumerate(acciones):
        x = x0 + i * 112
        tope = i == 0
        rect_redondo(c, x, BARRA_Y + 24, x + 106, BARRA_Y + 50, 7, D, fill=DORADO if tope else "#3d2266",
                     outline="#ffc2e2" if tope else "#7b5aa6", width=1.5)
        texto = accion["descripcion"]
        nombre = texto if len(texto) <= 15 else texto[:14] + "."
        c.create_text(x + 53, BARRA_Y + 37, text=nombre, font=(F, -11, "bold"), fill=TINTA if tope else "#e9ddfb", tags=D)
    c.create_text(ANCHO - 12, ALTO - 8, text="E acción · F ayuda · T transformar · Z deshacer · Esc más",
                  anchor="e", font=(F, -9), fill="#9b86b8", tags=D)


def minimapa(c, juego, x1, y1, x2, y2):
    """Mapa pequeno en la barra de abajo: rosa = tu sala, estrella = meta, camarita = Vic."""
    rect_redondo(c, x1, y1, x2, y2, 10, D, fill="#2c1650", outline="#7b5aa6", width=1.5)
    c.create_text(x1 + 10, y1 + 10, text="MAPA (M)", anchor="w", font=(F, -10, "bold"), fill="#bfa2db", tags=D)
    objetivo, ruta = juego.ruta_objetivo()
    ruta = ruta or []
    bloqueadas = salas_bloqueadas(juego.estado, SALAS_CON_CANDADO)

    def punto(sala):
        col, fila = POSICION_MAPA[sala]
        return x1 + 26 + col * 48, y1 + 12 + fila * 16

    for sala in juego.grafo.vertices():
        for vecina in juego.grafo.vecinos(sala):
            if sala < vecina:
                en_ruta = sala in ruta and vecina in ruta and abs(ruta.index(sala) - ruta.index(vecina)) == 1
                ax, ay = punto(sala)
                bx, by = punto(vecina)
                c.create_line(ax, ay, bx, by, fill=DORADO if en_ruta else "#5d4a7a", width=4 if en_ruta else 1.5, tags=D)
    for sala in juego.grafo.vertices():
        x, y = punto(sala)
        if sala in bloqueadas:
            color = "#6b6078"
        elif juego.estado.get(("visitada", sala), False):
            color = "#e9ddfb"
        else:
            color = "#4a3466"
        c.create_oval(x - 5, y - 5, x + 5, y + 5, fill=color, outline="#9b86b8", width=1, tags=D)
        if objetivo is not None and sala == objetivo.sala and sala != juego.sala:
            estrella(c, x, y, 8, D, borde=TINTA)
        if juego.estado.get(("vic", "activo")) and juego.estado.get(("vic", "sala")) == sala:
            c.create_rectangle(x + 3, y - 12, x + 13, y - 5, fill="#2d2d36", outline="#ff6b6b", width=1.5, tags=D)
    x, y = punto(juego.sala)
    r = 7 + math.sin(juego.tiempo * 0.2) * 1.5
    c.create_oval(x - r, y - r, x + r, y + r, fill=ROSA, outline="#ffffff", width=2, tags=D)


def retrato(c, quien, x, y):
    """Personaje pequeno dentro de un cuadro, para el dialogo."""
    rect_redondo(c, x, y, x + 92, y + 92, 14, D, fill="#ffe1ef", outline=TINTA, width=2)
    claves = {"Mia": "mia", "Sofi": "sofi", "Don Beto": "beto", "Rayo": "rayo", "Guardia": "guardia", "Vic Flash": "vic"}
    if quien == "Mia":
        clave = "mia"
    else:
        clave = claves.get(quien)
    if clave is not None:
        datos = g.PERSONAJES[clave]
    elif quien == "Sistema":
        estrella(c, x + 46, y + 46, 30, D, borde=TINTA)
        return
    elif quien == "Estrellita":
        g.estrellita(c, x + 46, y + 50, 0, D, escala=2.3)
        return
    else:
        datos = {"piel": "#f6cfae", "pelo": "#3b2a20", "largo": True, "ropa": ROSA, "pantalon": "#3d4a6b",
                 "zapato": "#ffffff"}
    sombra = g.sombra_actual
    g.sombra_actual = "#f3c6dc"
    g.personaje(c, x + 46, y + 88, datos, D, escala=1.0)
    g.sombra_actual = sombra


def dibujar_dialogo(c, juego):
    d = juego.dialogo
    x1, y1, x2, y2 = 110, 452, 890, 600
    rect_redondo(c, x1 + 4, y1 + 6, x2 + 4, y2 + 6, 18, D, fill="#2a1150", outline="")
    rect_redondo(c, x1, y1, x2, y2, 18, D, fill=CREMA, outline=ROSA, width=4)
    retrato(c, d["quien"], x1 + 18, y1 + 22)
    rect_redondo(c, x1 + 124, y1 - 16, x1 + 124 + len(d["quien"]) * 10 + 30, y1 + 14, 12, D, fill=ROSA, outline=TINTA, width=2)
    c.create_text(x1 + 139, y1 - 1, text=d["quien"], anchor="w", font=(F, -15, "bold"), fill="#ffffff", tags=D)
    letras = int((juego.tiempo - d["inicio"]) * 2.2)
    c.create_text(x1 + 128, y1 + 30, text=d["texto"][:letras], anchor="nw", width=x2 - x1 - 160,
                  font=(F, -17), fill=TINTA, tags=D)
    if juego.dialogos:
        c.create_text(x2 - 20, y1 + 20, text=f"+{len(juego.dialogos)} en la cola", anchor="e", font=(F, -11, "bold"),
                      fill="#a0809c", tags=D)
    if (juego.tiempo // 12) % 2 == 0:
        c.create_text(x2 - 20, y2 - 18, text="Espacio ▼", anchor="e", font=(F, -12, "bold"), fill=ROSA, tags=D)


def dibujar_avisos(c, juego):
    for i, aviso in enumerate(juego.avisos):
        edad = juego.tiempo - aviso["t"]
        y = HUD + 26 + i * 34 - max(0, edad - 95) * 2
        ancho = len(aviso["texto"]) * 7.4 + 36
        rect_redondo(c, ANCHO / 2 - ancho / 2, y - 14, ANCHO / 2 + ancho / 2, y + 14, 14, D, fill=MORADO_OSCURO,
                     outline=aviso["color"], width=2.5)
        c.create_text(ANCHO / 2, y, text=aviso["texto"], font=(F, -13, "bold"), fill=aviso["color"], tags=D)


def dibujar_telon(c, t):
    """Telon de concierto que se cierra y se abre al cambiar de sala."""
    cierre = 1 - abs(1 - t / 9)
    ancho = (ANCHO / 2 + 20) * max(0, min(1, cierre))
    for lado in (0, 1):
        x1 = 0 if lado == 0 else ANCHO - ancho
        x2 = ancho if lado == 0 else ANCHO
        c.create_rectangle(x1, 0, x2, ALTO, fill="#b8124f", outline="", tags=D)
        k = x1
        while k < x2:
            c.create_line(k + 12, 0, k + 12, ALTO, fill="#8c0d3c", width=6, tags=D)
            c.create_line(k + 24, 0, k + 24, ALTO, fill="#d6336c", width=3, tags=D)
            k += 36
        borde = x2 if lado == 0 else x1
        c.create_line(borde, 0, borde, ALTO, fill=DORADO, width=5, tags=D)
    c.create_rectangle(0, 0, ANCHO, 26, fill="#8c0d3c", outline="", tags=D)
    for i in range(26):
        c.create_oval(i * 40 - 6, 16, i * 40 + 34, 40, fill="#b8124f", outline=DORADO, width=2, tags=D)


# ================================================================== paneles (M, Q, H, V, Esc)

def marco_panel(c, titulo, subtitulo):
    rect_redondo(c, 40, HUD + 10, ANCHO - 40, BARRA_Y - 8, 20, D, fill="#1f0d3d", outline=ROSA, width=3)
    c.create_text(70, HUD + 38, text=titulo, anchor="w", font=(g.FUENTE_TITULO, -23), fill=DORADO, tags=D)
    c.create_text(70, HUD + 64, text=subtitulo, anchor="w", font=(F, -13), fill="#e9ddfb", tags=D)
    c.create_text(ANCHO - 70, HUD + 38, text="(misma tecla o Espacio para cerrar)", anchor="e", font=(F, -12),
                  fill="#9b86b8", tags=D)


def dibujar_panel(c, juego):
    paneles = {"mapa": panel_mapa, "misiones": panel_misiones, "estado": panel_estado, "vic": panel_vic, "ayuda": panel_ayuda}
    paneles[juego.overlay](c, juego)


def posicion_nodo(sala):
    col, fila = POSICION_MAPA[sala]
    return 130 + col * 140, 236 + fila * 130


def panel_mapa(c, juego):
    grafo = juego.grafo
    bloqueadas = salas_bloqueadas(juego.estado, SALAS_CON_CANDADO)
    alcanzables = grafo.dfs_alcanzables(juego.sala, bloqueadas)
    objetivo, ruta = juego.ruta_objetivo()
    ruta = ruta or []
    marco_panel(c, "MAPA · GRAFO", f"{grafo.cantidad_vertices()} salas (nodos) y {grafo.cantidad_aristas()} puertas (aristas). "
                                   "Rosa: estás aquí · Dorado: ruta BFS · Gris: DFS no llega")
    hechas = set()
    for sala in grafo.vertices():
        for vecina in grafo.vecinos(sala):
            if (vecina, sala) in hechas:
                continue
            hechas.add((sala, vecina))
            x1, y1 = posicion_nodo(sala)
            x2, y2 = posicion_nodo(vecina)
            en_ruta = sala in ruta and vecina in ruta and abs(ruta.index(sala) - ruta.index(vecina)) == 1
            c.create_line(x1, y1, x2, y2, fill=DORADO if en_ruta else "#5d4a7a", width=7 if en_ruta else 3, tags=D)
    for sala in grafo.vertices():
        x, y = posicion_nodo(sala)
        if sala == juego.sala:
            fondo, letra = ROSA, "#ffffff"
        elif sala in bloqueadas:
            fondo, letra = "#5a5266", "#cfc6dc"
        elif sala in alcanzables:
            fondo, letra = "#e9ddfb", TINTA
        else:
            fondo, letra = "#3a2e4a", "#9b86b8"
        visitada = juego.estado.get(("visitada", sala), False)
        rect_redondo(c, x - 62, y - 22, x + 62, y + 22, 12, D, fill=fondo, outline=DORADO if sala in ruta else TINTA,
                     width=3 if sala in ruta else 1.5)
        c.create_text(x, y, text=sala, width=110, justify="center", font=(F, -11, "bold"), fill=letra, tags=D)
        if sala in bloqueadas:
            g.candado(c, x + 58, y - 20, D, 0.8, color=DORADO)
        if not visitada and sala != "Escenario":
            c.create_text(x - 54, y - 22, text="?", font=(F, -13, "bold"), fill=DORADO, tags=D)
        if sala in ruta and sala != juego.sala:
            paso = ruta.index(sala)
            c.create_oval(x - 74, y - 12, x - 52, y + 10, fill=DORADO, outline=TINTA, width=1.5, tags=D)
            c.create_text(x - 63, y - 1, text=str(paso), font=(F, -12, "bold"), fill=TINTA, tags=D)
        if juego.estado.get(("vic", "activo")) and juego.estado.get(("vic", "sala")) == sala:
            rect_redondo(c, x + 30, y + 12, x + 58, y + 32, 4, D, fill="#2d2d36", outline="#ffffff", width=1.5)
            c.create_oval(x + 38, y + 16, x + 50, y + 28, fill="#7fd0ff", outline="", tags=D)
    texto_bfs = "BFS: no hay misión pendiente."
    if objetivo is not None and ruta:
        texto_bfs = f"BFS hacia «{objetivo.sala}»: " + " → ".join(ruta) + f"  ({len(ruta) - 1} puertas)"
    c.create_text(70, BARRA_Y - 58, text=texto_bfs, anchor="w", width=860, font=(F, -12, "bold"), fill=DORADO, tags=D)
    zonas = grafo.zonas_aisladas(bloqueadas)
    if len(zonas) > 1:
        texto_zonas = f"Con las puertas cerradas el mapa queda partido en {len(zonas)} zonas aisladas (DFS desde cada zona)."
    else:
        texto_zonas = "Todas las salas están conectadas: no hay zonas aisladas."
    if juego.ruta_es_alternativa:
        texto_zonas += " La ruta dorada es ALTERNATIVA: evita la sala de Vic."
    c.create_text(70, BARRA_Y - 84, text=texto_zonas, anchor="w", width=860, font=(F, -12), fill="#ffb86b", tags=D)
    c.create_text(70, BARRA_Y - 32, text=f"DFS desde aquí alcanza {len(alcanzables)} de {grafo.cantidad_vertices()} salas "
                                         f"(las de candado no cuentan). Vecinas de esta sala: {', '.join(grafo.vecinos(juego.sala))}",
                  anchor="w", width=860, font=(F, -12), fill="#e9ddfb", tags=D)


def acomodar_arbol(nodo, hijos_de, nivel, contador, posiciones):
    """Reparte los nodos: cada hoja ocupa una columna y el padre queda en medio de sus hijos."""
    hijos = [h for h in hijos_de(nodo) if h is not None]
    if not hijos:
        posiciones[id(nodo)] = (contador[0], nivel)
        contador[0] += 1
        return contador[0] - 1
    columnas = [acomodar_arbol(h, hijos_de, nivel + 1, contador, posiciones) for h in hijos]
    columna = (columnas[0] + columnas[-1]) / 2
    posiciones[id(nodo)] = (columna, nivel)
    return columna


def panel_misiones(c, juego):
    raiz = juego.misiones
    posiciones = {}
    contador = [0]
    acomodar_arbol(raiz, lambda n: n.hijos, 0, contador, posiciones)
    columnas = contador[0]
    disponibles = misiones_disponibles(raiz)
    objetivo = juego.objetivo_actual()
    marco_panel(c, "MISIONES · ÁRBOL", f"Completadas {contar_completadas(raiz)}/{contar_misiones(raiz)} · altura {altura(raiz)} · "
                                       "una misión se desbloquea cuando su padre está completo")

    def coordenadas(nodo):
        col, nivel = posiciones[id(nodo)]
        return 110 + col * (440 / max(1, columnas - 1)), 160 + nivel * 72

    def dibujar(nodo):
        x, y = coordenadas(nodo)
        for hijo in nodo.hijos:
            hx, hy = coordenadas(hijo)
            c.create_line(x, y + 20, x, (y + hy) / 2, hx, (y + hy) / 2, hx, hy - 20,
                          fill=DORADO if nodo.completada else "#5d4a7a", width=3, tags=D)
            dibujar(hijo)
        if nodo.completada:
            fondo, letra, borde = DORADO, TINTA, "#fff1a8"
        elif nodo in disponibles:
            fondo, letra, borde = ROSA, "#ffffff", "#ffc2e2"
        else:
            fondo, letra, borde = "#3a2e4a", "#9b86b8", "#5d4a7a"
        grueso = 4 if nodo is objetivo else 1.5
        rect_redondo(c, x - 70, y - 22, x + 70, y + 22, 12, D, fill=fondo, outline="#ffffff" if nodo is objetivo else borde,
                     width=grueso)
        marca = "✓ " if nodo.completada else ""
        if not nodo.completada and nodo not in disponibles:
            g.candado(c, x - 60, y - 18, D, 0.6, color="#9b86b8")
        c.create_text(x, y, text=marca + nodo.nombre, width=130, justify="center", font=(F, -11, "bold"), fill=letra, tags=D)

    dibujar(raiz)

    # recorrido por niveles: las misiones por etapa
    x0 = 650
    c.create_text(x0, 148, text="ETAPAS (recorrido por niveles)", anchor="w", font=(F, -13, "bold"), fill=DORADO, tags=D)
    y = 172
    for numero, etapa in enumerate(recorrido_por_niveles(raiz)):
        nombres = ", ".join(("✓ " if m.completada else "") + m.nombre for m in etapa)
        c.create_text(x0, y, text=f"{numero + 1}. {nombres}", anchor="nw", width=290, font=(F, -11), fill="#e9ddfb", tags=D)
        y += 18 if len(nombres) < 40 else 34
    # recorrido postorden: fama de cada rama
    y += 14
    c.create_text(x0, y, text="FAMA POR RAMA (postorden)", anchor="w", font=(F, -13, "bold"), fill=DORADO, tags=D)
    y += 24
    for hijo in raiz.hijos:
        c.create_text(x0, y, text=f"★ {fama_de_rama(hijo)}/{fama_posible(hijo)}  {hijo.nombre}", anchor="w",
                      font=(F, -11, "bold"), fill="#ffffff", tags=D)
        y += 20
    c.create_text(x0, y, text=f"★ {fama_de_rama(raiz)}/{fama_posible(raiz)}  todo el árbol", anchor="w",
                  font=(F, -11, "bold"), fill=DORADO, tags=D)
    leyenda = [(DORADO, "completada"), (ROSA, "disponible"), ("#3a2e4a", "bloqueada")]
    for i, (color, texto) in enumerate(leyenda):
        x = 70 + i * 150
        rect_redondo(c, x, BARRA_Y - 40, x + 22, BARRA_Y - 22, 5, D, fill=color, outline="#ffffff", width=1)
        c.create_text(x + 30, BARRA_Y - 31, text=texto, anchor="w", font=(F, -12, "bold"), fill="#e9ddfb", tags=D)
    c.create_text(ANCHO - 70, BARRA_Y - 31, text="Borde blanco: la misión que sigue la estrella guía (Tab)",
                  anchor="e", font=(F, -12), fill="#e9ddfb", tags=D)


def panel_estado(c, juego):
    """Tecla H: el diccionario del estado del mundo, agrupado con filtrar_estado."""
    estado = juego.estado
    resumen = resumen_estado(estado)
    marco_panel(c, "ESTADO DEL MUNDO · DICCIONARIO",
                f"{len(estado)} claves (tuplas: tipo, nombre) · consulta con .get() en O(1) promedio · "
                "una lista de pares sería O(n)")
    texto = " · ".join(f"{k}: {v}" for k, v in resumen.items())
    rect_redondo(c, 64, HUD + 76, ANCHO - 64, HUD + 116, 10, D, fill="#3d2266", outline="#7b5aa6", width=1.5)
    c.create_text(80, HUD + 96, text="resumen_estado():  " + texto, anchor="w", width=830, font=(F, -11, "bold"),
                  fill="#e9ddfb", tags=D)
    clave = juego.ultima_clave
    valor = estado.get(clave, "(eliminada)")
    rect_redondo(c, 64, HUD + 122, ANCHO - 64, HUD + 146, 10, D, fill="#3d2266", outline=DORADO, width=1.5)
    c.create_text(80, HUD + 134, text=f"Último cambio:  estado[{clave!r}]  =  {valor!r}", anchor="w",
                  font=("Consolas", -12, "bold"), fill=DORADO, tags=D)
    columnas = [["puerta", "cofre", "objeto"], ["mia", "vic", "fans", "sofi"], ["visitada", "duelos"]]
    for numero, tipos in enumerate(columnas):
        x = 70 + numero * 300
        y = HUD + 166
        for tipo in tipos:
            grupo = filtrar_estado(estado, tipo)
            c.create_text(x, y, text=f"filtrar_estado(estado, '{tipo}')", anchor="w", font=("Consolas", -11, "bold"),
                          fill=ROSA, tags=D)
            y += 20
            if not grupo:
                c.create_text(x + 10, y, text="(vacío)", anchor="w", font=(F, -11), fill="#9b86b8", tags=D)
                y += 18
            for nombre, dato in grupo.items():
                resaltar = (tipo, nombre) == clave
                c.create_text(x + 10, y, text=f"{nombre}: {dato}", anchor="w", font=(F, -11, "bold" if resaltar else "normal"),
                              fill=DORADO if resaltar else "#ffffff", tags=D)
                y += 18
            y += 10


def panel_vic(c, juego):
    raiz = juego.arbol_vic
    situacion = juego.situacion_vic() if juego.estado.get(("vic", "activo")) else {}
    recorrido = []
    decision = decidir(raiz, situacion, recorrido) if situacion else None
    camino = [p for p, _ in recorrido]
    respuestas = {p: r for p, r in recorrido}
    posiciones = {}
    contador = [0]
    acomodar_arbol(raiz, lambda n: [] if n.es_hoja() else [n.si, n.no], 0, contador, posiciones)
    columnas = contador[0]
    marco_panel(c, "VIC FLASH · ÁRBOL DE DECISIÓN",
                f"Con la situación de ahora decide: {decision or '-'} · baja un solo camino: O(h), h = {altura_decision(raiz)}")
    if situacion:
        texto = "   ".join(f"{k}={v}" for k, v in situacion.items())
    else:
        texto = "Vic todavía no está activo (aparece cuando Sofi te da el pase)."
    c.create_text(70, HUD + 92, text="Situación: " + texto, anchor="w", font=("Consolas", -12, "bold"), fill="#7fd0ff", tags=D)

    def coordenadas(nodo):
        col, nivel = posiciones[id(nodo)]
        return 110 + col * (780 / max(1, columnas - 1)), HUD + 150 + nivel * 92

    def dibujar(nodo):
        x, y = coordenadas(nodo)
        activo = (nodo.es_hoja() and nodo.decision == decision) or nodo.pregunta in camino
        if not nodo.es_hoja():
            for rama, texto in ((nodo.si, "sí"), (nodo.no, "no")):
                hx, hy = coordenadas(rama)
                tomada = nodo.pregunta in camino and respuestas.get(nodo.pregunta) == texto
                c.create_line(x, y + 22, hx, hy - 22, fill=DORADO if tomada else "#5d4a7a", width=6 if tomada else 2, tags=D)
                c.create_text((x + hx) / 2 + (-12 if texto == "sí" else 12), (y + hy) / 2, text=texto,
                              font=(F, -12, "bold"), fill="#7cf5c8" if texto == "sí" else "#ff8fa3", tags=D)
            for rama in (nodo.si, nodo.no):
                dibujar(rama)
            ancho = 92
            rect_redondo(c, x - ancho, y - 24, x + ancho, y + 24, 22, D, fill=ROSA if activo else "#4a2378",
                         outline=DORADO if activo else "#7b5aa6", width=3 if activo else 1.5)
            c.create_text(x, y, text=nodo.pregunta, width=170, justify="center", font=(F, -11, "bold"), fill="#ffffff", tags=D)
        else:
            rect_redondo(c, x - 62, y - 20, x + 62, y + 20, 8, D, fill=DORADO if activo else "#3a2e4a",
                         outline="#ffffff" if activo else "#7b5aa6", width=3 if activo else 1.5)
            c.create_text(x, y, text=nodo.decision, width=118, justify="center", font=(F, -11, "bold"),
                          fill=TINTA if activo else "#e9ddfb", tags=D)

    dibujar(raiz)


def panel_ayuda(c, juego):
    marco_panel(c, "AYUDA", "Cada estructura de datos es una mecánica del juego")
    controles = [("Flechas / WASD", "caminar"), ("E", "hablar, abrir, recoger, firmar"), ("T", "transformarse (en el Camerino)"),
                 ("Z / X", "deshacer 1 acción / deshacer 3"), ("Tab", "cambiar la misión de la estrella"),
                 ("M", "mapa (grafo, BFS, DFS)"), ("Q", "árbol de misiones"), ("H", "estado del mundo (diccionario)"),
                 ("V", "árbol de decisión de Vic"), ("Espacio", "pasar diálogo"), ("F", "pedir ayuda a Estrellita"), ("1 a 4", "opciones del duelo contra Vic")]
    for i, (tecla, texto) in enumerate(controles):
        y = HUD + 104 + i * 34
        rect_redondo(c, 70, y - 13, 200, y + 13, 10, D, fill=ROSA, outline="")
        c.create_text(135, y, text=tecla, font=(F, -13, "bold"), fill="#ffffff", tags=D)
        c.create_text(214, y, text=texto, anchor="w", font=(F, -13), fill="#ffffff", tags=D)
    mecanicas = [("Lista", "inventario de 6 objetos"), ("Pila", "historial: Z y X deshacen"),
                 ("Cola", "eventos del mapa, diálogos y fans"), ("Recursión", "genera el backstage"),
                 ("Grafo (BFS)", "estrella guía, Vic y ruta alternativa"), ("DFS", "salas alcanzables y zonas aisladas"),
                 ("Árbol", "misiones: preorden, postorden, niveles"), ("Árbol de decisión", "lo que hace Vic Flash"),
                 ("Diccionario", "puertas, cofre, objetos, vidas, Vic")]
    for i, (estructura, texto) in enumerate(mecanicas):
        y = HUD + 104 + i * 34
        c.create_text(600, y, text=estructura, anchor="e", font=(F, -13, "bold"), fill=DORADO, tags=D)
        c.create_text(614, y, text=texto, anchor="w", font=(F, -13), fill="#e9ddfb", tags=D)


# ================================================================== inicio, victoria y derrota

def escenario_base(c, tag):
    """Cielo de noche, estrellas y la silueta del estadio."""
    g.degradado_vertical(c, 0, 0, ANCHO, ALTO, "#12062b", "#7b2a8f", tag, franjas=30)
    azar = random.Random(5)
    for _ in range(70):
        x = azar.randint(0, ANCHO)
        y = azar.randint(0, 380)
        r = azar.choice([1, 1, 2])
        c.create_oval(x - r, y - r, x + r, y + r, fill="#fff4f9", outline="", tags=tag)


def fondo_titulo(c):
    escenario_base(c, "fondo")
    frente = ("fondo", "frente")
    c.create_arc(-200, 420, ANCHO + 200, 1000, start=0, extent=180, style="chord", fill="#22103f", outline="", tags=frente)
    for i in range(16):
        x = 20 + i * 64
        c.create_rectangle(x, 470 + abs(8 - i) * 3, x + 26, ALTO, fill="#2e1656", outline="", tags=frente)
    c.create_rectangle(0, 600, ANCHO, ALTO, fill="#1a0b2e", outline="", tags=frente)
    for x, nombre, escala in ((300, "mia", 2.6), (700, "luna", 2.6)):
        g.sombra_actual = "#12062b"
        g.personaje(c, x, 600, g.PERSONAJES[nombre], frente, escala=escala, extra={"brillo_fase": 8})
    estrella(c, 500, 470, 46, frente, borde="#ffffff")
    c.create_text(500, 470, text="+", font=(F, -29, "bold"), fill=TINTA, tags=frente)
    for dx, dy in ((4, 5), (0, 0)):
        c.create_text(500 + dx, 118 + dy, text="DOBLE VIDA", font=(g.FUENTE_TITULO, -85),
                      fill="#3b0f4f" if dx else "#ffffff", tags=frente)
    for dx, dy, color in ((3, 3, "#7b1050"), (0, 0, DORADO)):
        c.create_text(500 + dx, 200 + dy, text="Luna Rivera", font=(g.FUENTE_LETRA, -53, "bold"), fill=color, tags=frente)
    c.create_text(500, 252, text="De día, Mia Duarte va al colegio. De noche, es la estrella pop más famosa de Bahía Estelar.",
                  font=(F, -15), fill="#ffd9ec", tags=frente)
    c.create_text(300, 630, text="Mia Duarte", font=(F, -16, "bold"), fill="#e9ddfb", tags=frente)
    c.create_text(700, 630, text="Luna Rivera", font=(F, -16, "bold"), fill=DORADO, tags=frente)
    c.create_text(12, ALTO - 10, text="F11: pantalla completa", anchor="w", font=(F, -11, "bold"), fill="#e9ddfb",
                  tags=frente)
    c.create_text(ANCHO - 12, ALTO - 10, text="Checkpoint 3 · Estructura de Datos y Algoritmos · Zuriel Larios",
                  anchor="e", font=(F, -11), fill="#9b86b8", tags=frente)


def luces(c, t, base_y, tag, cantidad=4, alcance=520):
    """Reflectores que se mueven de un lado a otro."""
    colores = ["#5a2a86", "#7a2a7f", "#4d3290", "#80306f"]
    for i in range(cantidad):
        x = ANCHO * (i + 0.5) / cantidad
        angulo = math.sin(t * 0.03 + i * 1.7) * 0.55 - math.pi / 2
        ancho = 0.12
        p1 = (x + math.cos(angulo - ancho) * alcance, base_y + math.sin(angulo - ancho) * alcance)
        p2 = (x + math.cos(angulo + ancho) * alcance, base_y + math.sin(angulo + ancho) * alcance)
        c.create_polygon(x, base_y, p1[0], p1[1], p2[0], p2[1], fill=colores[i % 4], outline="", tags=tag)


def animar_titulo(c, t):
    c.delete(D)
    luces(c, t, 600, D)
    azar = random.Random(t // 6)
    for _ in range(8):
        g.brillo(c, azar.randint(0, ANCHO), azar.randint(0, 400), azar.randint(3, 7), D, color="#fff4b8")
    c.tag_raise("frente")
    if (t // 15) % 2 == 0:
        rect_redondo(c, 360, 300, 640, 344, 22, D, fill=ROSA, outline="#ffffff", width=3)
        c.create_text(500, 322, text="Presiona ENTER para jugar", font=(F, -17, "bold"), fill="#ffffff", tags=D)


def fondo_victoria(c):
    escenario_base(c, "fondo")
    frente = ("fondo", "frente")
    c.create_rectangle(0, 470, ANCHO, ALTO, fill="#2a1150", outline="", tags=frente)
    c.create_polygon(80, 470, 920, 470, 1000, 540, 0, 540, fill="#5a2f9e", outline=TINTA, width=2, tags=frente)
    for i in range(22):
        c.create_oval(i * 48, 462, i * 48 + 10, 472, fill="#fff4b8", outline="", tags=frente)
    for lado in (0, 1):
        x = 0 if lado == 0 else ANCHO - 120
        c.create_rectangle(x, 0, x + 120, 480, fill="#b8124f", outline="", tags=frente)
        for k in range(4):
            c.create_line(x + 15 + k * 30, 0, x + 15 + k * 30, 480, fill="#8c0d3c", width=8, tags=frente)
    c.create_rectangle(0, 0, ANCHO, 40, fill="#8c0d3c", outline="", tags=frente)
    for dx, color in ((3, "#7b1050"), (0, DORADO)):
        c.create_text(500 + dx, 76 + dx, text="¡Luna Rivera brilla en el Estadio Central!", font=(g.FUENTE_LETRA, -35, "bold"),
                      fill=color, tags=frente)


def animar_victoria(c, t, juego):
    c.delete(D)
    luces(c, t, 470, D, cantidad=5, alcance=480)
    c.tag_raise("frente")
    g.sombra_actual = "#3d1f6e"
    salto = abs(math.sin(t * 0.12)) * 10
    g.personaje(c, 500, 455 - salto, g.PERSONAJES["luna"], D, escala=2.2, paso=t * 0.2, extra={"brillo_fase": t})
    g.objeto(c, "Micrófono de Luna", 545, 330 - salto, D, escala=1.4)
    for i in range(3):
        nota_y = 250 - ((t * 2 + i * 40) % 120)
        c.create_text(600 + i * 30, nota_y, text="♪", font=(F, -29, "bold"), fill=["#ffc2e2", DORADO, "#7fd0ff"][i], tags=D)
    for i in range(18):
        x = 30 + i * 55
        brinco = abs(math.sin(t * 0.18 + i)) * 12
        datos = {"piel": ["#f6cfae", "#8d5a3b", "#e9b88f"][i % 3], "pelo": g.PELOS_FANS[i % 6], "largo": i % 2 == 0,
                 "ropa": g.COLORES_FANS[i % 6], "pantalon": "#2b2140", "zapato": "#ffffff"}
        g.personaje(c, x, 640 - brinco + (i % 2) * 22, datos, D, direccion="arriba", escala=0.9)
        if i % 3 == 0:
            c.create_line(x + 12, 610 - brinco, x + 18, 560 - brinco, fill="#fff4b8", width=4, tags=D)
    azar = random.Random(11)
    for _ in range(50):
        x = azar.randint(0, ANCHO)
        velocidad = azar.uniform(1.5, 3.5)
        y = (azar.randint(0, ALTO) + t * velocidad) % (ALTO + 40) - 20
        color = azar.choice([ROSA, DORADO, "#7fd0ff", "#ffffff", "#9b6bf2"])
        c.create_rectangle(x, y, x + 7, y + 4, fill=color, outline="", tags=D)
    texto = (f"Misiones {contar_completadas(juego.misiones)}/{contar_misiones(juego.misiones)} · fama {fama_total(juego)} · "
             f"autógrafos {juego.estado.get(('fans', 'firmados'))} · tiempo {juego.segundos // 60}:{juego.segundos % 60:02d} · "
             f"secreto {juego.estado.get(('mia', 'secreto'))}/3")
    rect_redondo(c, 230, 112, 770, 146, 16, D, fill=MORADO_OSCURO, outline=ROSA, width=2)
    c.create_text(500, 129, text=texto, font=(F, -15, "bold"), fill="#ffffff", tags=D)
    c.create_text(500, 166, text="R para jugar otra vez · Esc para volver al inicio", font=(F, -13), fill="#ffd9ec", tags=D)
    dibujar_ranking(c, juego.ranking_info, 136, 196, 420)


def fondo_derrota(c):
    g.degradado_vertical(c, 0, 0, ANCHO, ALTO, "#1b1b2a", "#3a1d2e", "fondo", franjas=20)
    frente = ("fondo", "frente")
    rect_redondo(c, 250, 90, 750, 600, 6, frente, fill="#f4f1e8", outline=TINTA, width=3)
    c.create_text(500, 136, text="EL CHISME DE BAHÍA", font=(g.FUENTE_TITULO, -35), fill=TINTA, tags=frente)
    c.create_line(270, 162, 730, 162, fill=TINTA, width=3, tags=frente)
    c.create_text(500, 196, text="¡EXCLUSIVA! LUNA RIVERA ES...", font=(g.FUENTE_TITULO, -27), fill="#c0392b", tags=frente)
    c.create_text(500, 232, text="¡¡MIA DUARTE, LA DE SECUNDARIA!!", font=(F, -23, "bold"), fill=TINTA, tags=frente)
    rect_redondo(c, 300, 260, 700, 470, 4, frente, fill="#d8d4c8", outline=TINTA, width=2)
    g.sombra_actual = "#b8b3a5"
    g.personaje(c, 420, 450, g.PERSONAJES["mia"], frente, escala=2.0)
    g.personaje(c, 580, 450, g.PERSONAJES["luna"], frente, escala=2.0, extra={"brillo_fase": 3})
    c.create_text(500, 494, text="Foto: Vic Flash", font=(F, -13, "bold"), fill="#555555", tags=frente)
    c.create_text(500, 530, text="Vic Flash consiguió las fotos. El secreto de Mia salió en todos los periódicos.",
                  width=440, justify="center", font=(F, -15), fill=TINTA, tags=frente)


def animar_derrota(c, t, juego):
    c.delete(D)
    if t % 60 < 4:
        estrella(c, 160, 360, 90, D, relleno="#ffffff", puntas=8, interior=0.35)
    g.sombra_actual = "#14141f"
    g.personaje(c, 150, 560, g.PERSONAJES["vic"], D, escala=2.2, direccion="derecha", extra={"camara_arriba": True})
    c.tag_raise("frente")
    rect_redondo(c, 330, 620, 670, 656, 16, D, fill=ROSA, outline="#ffffff", width=2)
    c.create_text(500, 638, text="R para intentarlo de nuevo · Esc inicio", font=(F, -15, "bold"), fill="#ffffff", tags=D)
    dibujar_ranking(c, juego.ranking_info, 762, 100, 992)


def dibujar_ranking(c, info, x1, y1, x2):
    """Tabla con las mejores partidas (ranking ordenado con insercion)."""
    if not info:
        return
    filas = info["lista"]
    alto = 78 + len(filas) * 26 + (24 if info["posicion"] > len(filas) else 0) + (22 if info["mensaje"] else 0)
    rect_redondo(c, x1, y1, x2, y1 + alto, 14, D, fill=MORADO_OSCURO, outline=DORADO, width=2)
    c.create_text((x1 + x2) / 2, y1 + 20, text="RANKING DE FAMA", font=(F, -16, "bold"), fill=DORADO, tags=D)
    c.create_text((x1 + x2) / 2, y1 + 42, text=(f"ordenado con inserción · {info['comparaciones']} comparaciones" if x2 - x1 > 300
                        else f"inserción: {info['comparaciones']} comparaciones"),
                  font=(F, -11), fill="#e9ddfb", tags=D)
    y = y1 + 66
    for lugar, partida in enumerate(filas, start=1):
        propia = partida["nombre"] == info["nombre"]
        if propia:
            rect_redondo(c, x1 + 8, y - 11, x2 - 8, y + 11, 8, D, fill=ROSA, outline="")
        corona = "★" if partida.get("gano") else "·"
        c.create_text(x1 + 16, y, text=f"{lugar}. {partida['nombre']}", anchor="w", font=(F, -13, "bold"),
                      fill="#ffffff", tags=D)
        c.create_text(x2 - 16, y, text=f"{corona} {partida['fama']}  ·  {ranking.tiempo_texto(partida['segundos'])}",
                      anchor="e", font=(F, -13, "bold"), fill="#ffffff" if propia else DORADO, tags=D)
        y += 26
    if info["posicion"] > len(filas):
        c.create_text((x1 + x2) / 2, y, text=f"Tu partida quedó en el lugar {info['posicion']} de {info['total']}",
                      font=(F, -12, "bold"), fill=ROSA, tags=D)
        y += 24
    if info["mensaje"]:
        c.create_text((x1 + x2) / 2, y, text=info["mensaje"], width=x2 - x1 - 20, font=(F, -10), fill="#bfa2db", tags=D)


# ================================================================== duelo

def barra(c, x, y, ancho, valor, maximo, color, texto):
    rect_redondo(c, x, y, x + ancho, y + 18, 9, D, fill="#2c1650", outline="#7b5aa6", width=1.5)
    lleno = ancho * max(0, min(valor, maximo)) / maximo
    if lleno > 4:
        rect_redondo(c, x + 2, y + 2, x + 2 + max(14, lleno - 4), y + 16, 7, D, fill=color, outline="")
    c.create_text(x + ancho / 2, y + 9, text=texto, font=(F, -11, "bold"), fill="#ffffff", tags=D)


def dibujar_duelo(c, juego):
    """Panel del duelo: personajes, cola de turnos, menu y lo que va pasando."""
    duelo = juego.duelo
    t = juego.tiempo
    x1, y1, x2, y2 = 90, HUD + 16, 910, BARRA_Y - 12
    rect_redondo(c, x1, y1, x2, y2, 22, D, fill="#1f0d3d", outline=ROSA, width=3)
    c.create_text(500, y1 + 30, text="¡DUELO DE FLASHES!", font=(g.FUENTE_TITULO, -28), fill=DORADO, tags=D)

    # cola de turnos
    c.create_text(500, y1 + 62, text="COLA DE TURNOS: el del frente actúa (popleft) y se forma al final (append)",
                  font=(F, -12, "bold"), fill="#e9ddfb", tags=D)
    turnos = list(duelo["turnos"])
    for i, nombre in enumerate(turnos):
        cx = 330 + i * 170
        frente = i == 0
        rect_redondo(c, cx - 70, y1 + 78, cx + 70, y1 + 112, 16, D, fill=DORADO if frente else "#3d2266",
                     outline="#ffffff" if frente else "#7b5aa6", width=2)
        c.create_text(cx, y1 + 95, text=("▶ " if frente else "") + nombre, font=(F, -13, "bold"),
                      fill=TINTA if frente else "#e9ddfb", tags=D)
        if i < len(turnos) - 1:
            c.create_text(cx + 85, y1 + 95, text="→", font=(F, -18, "bold"), fill="#bfa2db", tags=D)

    # personajes y barras
    g.sombra_actual = "#140828"
    salto = abs(math.sin(t * 0.15)) * 4
    g.personaje(c, 230, y1 + 300 - salto, g.PERSONAJES["luna"], D, escala=1.7, direccion="derecha",
                extra={"brillo_fase": t})
    g.personaje(c, 770, y1 + 300, g.PERSONAJES["vic"], D, escala=1.7, direccion="izquierda",
                extra={"camara_arriba": True})
    barra(c, 140, y1 + 318, 180, duelo["animo"], combate.ANIMO_MAXIMO, ROSA,
          f"Ánimo de Luna {duelo['animo']}/{combate.ANIMO_MAXIMO}")
    barra(c, 680, y1 + 318, 180, duelo["bateria"], 100, "#51cf66" if duelo["bateria"] >= 20 else "#ff6b6b",
          f"Batería de Vic {duelo['bateria']}")
    c.create_text(770, y1 + 348, text="(con menos de 20 se va)", font=(F, -10), fill="#bfa2db", tags=D)
    efectos = []
    if duelo["gafas"]:
        efectos.append("gafas puestas")
    if duelo["posando"]:
        efectos.append("posando")
    if duelo["vic_tropieza"]:
        efectos.append("Vic se va a tropezar")
    if efectos:
        c.create_text(230, y1 + 348, text=" · ".join(efectos), font=(F, -11, "bold"), fill="#7fd0ff", tags=D)

    # menu
    mx = 380
    if duelo["eligiendo_objeto"]:
        c.create_text(mx, y1 + 140, text="¿QUÉ OBJETO USAS? (inventario A-Z)", anchor="w", font=(F, -13, "bold"),
                      fill=DORADO, tags=D)
        for i, objeto in enumerate(juego.inventario):
            efecto = "sirve" if objeto in combate.EFECTOS else "no sirve aquí"
            c.create_text(mx, y1 + 166 + i * 22, text=f"{i + 1}. {objeto}  ({efecto})", anchor="w", font=(F, -12),
                          fill="#ffffff" if objeto in combate.EFECTOS else "#9b86b8", tags=D)
        c.create_text(mx, y1 + 166 + len(juego.inventario) * 22, text="0. Volver", anchor="w", font=(F, -12),
                      fill="#bfa2db", tags=D)
    elif duelo["resultado"] is not None or combate.turno_actual(duelo) != "Luna Rivera":
        quien = combate.turno_actual(duelo)
        texto = "Se terminó el duelo..." if duelo["resultado"] else f"Turno de {quien}..."
        c.create_text(500, y1 + 230, text=texto, font=(F, -20, "bold"), fill="#bfa2db", tags=D)
    else:
        c.create_text(mx, y1 + 140, text="TU TURNO: elige con el teclado", anchor="w", font=(F, -13, "bold"),
                      fill=DORADO, tags=D)
        ayudas = {1: "-25 de batería (-40 con micrófono)", 2: "gafas, estuche, cable...", 3: "el próximo flash baja la mitad",
                  4: "escapas a una sala vecina"}
        for i in range(1, 5):
            y = y1 + 170 + (i - 1) * 32
            rect_redondo(c, mx, y - 13, mx + 26, y + 13, 7, D, fill=ROSA, outline="")
            c.create_text(mx + 13, y, text=str(i), font=(F, -14, "bold"), fill="#ffffff", tags=D)
            c.create_text(mx + 36, y - 5, text=combate.OPCIONES[i], anchor="w", font=(F, -13, "bold"), fill="#ffffff", tags=D)
            c.create_text(mx + 36, y + 9, text=ayudas[i], anchor="w", font=(F, -10), fill="#bfa2db", tags=D)

    # lo que va pasando (otra cola: los ultimos 5 mensajes)
    rect_redondo(c, 120, y1 + 372, 880, y2 - 14, 12, D, fill="#2c1650", outline="#7b5aa6", width=1.5)
    for i, texto in enumerate(duelo["registro"]):
        ultimo = i == len(duelo["registro"]) - 1
        c.create_text(138, y1 + 390 + i * 19, text=("➤ " if ultimo else "   ") + texto, anchor="w",
                      font=(F, -12, "bold" if ultimo else "normal"), fill=DORADO if ultimo else "#e9ddfb", tags=D)
