"""
escenas.py - Como se ve cada sala del mapa.

Cada sala tiene una funcion que la dibuja (piso, paredes, muebles) y unos datos:
    "solidos": rectangulos donde Mia no puede caminar (x1, y1, x2, y2)
    "npcs": personajes que se quedan en su lugar
    "objeto": donde aparece el objeto escondido de la sala
    "exterior": True si es al aire libre
La parte que se mueve (personajes, objetos flotando, olas) la dibuja main.py.
"""

import math
import random

import graficos as g
from graficos import rect_redondo, estrella, oscuro, claro, mezclar, TINTA, ROSA, DORADO, MORADO

ANCHO = 1000
ALTO = 680
HUD = 52
PISO_X1 = 34
PISO_X2 = 966
PISO_Y1 = 150
PISO_Y2 = 590
BARRA_Y = 612
ANCHO_PUERTA = 92


# ------------------------------------------------------------------ geometria de puertas

def centro_puerta(puerta):
    """Punto central de una puerta en la pantalla."""
    if puerta["lado"] in ("norte", "sur"):
        x = PISO_X1 + puerta["pos"] * (PISO_X2 - PISO_X1)
        y = PISO_Y1 if puerta["lado"] == "norte" else PISO_Y2
    else:
        y = PISO_Y1 + puerta["pos"] * (PISO_Y2 - PISO_Y1)
        x = PISO_X1 if puerta["lado"] == "oeste" else PISO_X2
    return x, y


def punto_entrada(puerta):
    """Donde aparece Mia al entrar por esa puerta (un poco hacia adentro)."""
    x, y = centro_puerta(puerta)
    if puerta["lado"] == "norte":
        return x, y + 40
    if puerta["lado"] == "sur":
        return x, y - 30
    if puerta["lado"] == "oeste":
        return x + 40, y + 20
    return x - 40, y + 20


# ------------------------------------------------------------------ piezas reutilizables

def caja3d(c, x1, y1, x2, y2, alto, arriba, frente, tag, borde=TINTA, radio=4):
    """Mueble en vista 3/4: (x1, y1, x2, y2) es lo que ocupa en el piso."""
    g.sombra_suelo(c, (x1 + x2) / 2, y2 + 2, (x2 - x1) / 2 + 4, 7, tag)
    rect_redondo(c, x1, y2 - alto - (y2 - y1), x2, y2, radio, tag, fill=frente, outline=borde, width=2)
    rect_redondo(c, x1, y1 - alto, x2, y2 - alto, radio, tag, fill=arriba, outline=borde, width=2)


def piso_madera(c, color, tag, x1=PISO_X1, y1=PISO_Y1, x2=PISO_X2, y2=PISO_Y2, tabla=34):
    c.create_rectangle(x1, y1, x2, y2, fill=color, outline="", tags=tag)
    linea = oscuro(color, 0.12)
    fila = 0
    y = y1
    while y < y2:
        c.create_line(x1, y, x2, y, fill=linea, tags=tag)
        corte = x1 + (fila * 97) % 180
        while corte < x2:
            c.create_line(corte, y, corte, min(y + tabla, y2), fill=linea, tags=tag)
            corte += 180
        y += tabla
        fila += 1


def piso_mosaico(c, color1, color2, tag, lado=58, x1=PISO_X1, y1=PISO_Y1, x2=PISO_X2, y2=PISO_Y2):
    c.create_rectangle(x1, y1, x2, y2, fill=color1, outline="", tags=tag)
    fila = 0
    y = y1
    while y < y2:
        x = x1 + (lado if fila % 2 else 0)
        while x < x2:
            c.create_rectangle(x, y, min(x + lado, x2), min(y + lado, y2), fill=color2, outline="", tags=tag)
            x += lado * 2
        y += lado
        fila += 1


def piso_concreto(c, color, tag, x1=PISO_X1, y1=PISO_Y1, x2=PISO_X2, y2=PISO_Y2, semilla=1):
    c.create_rectangle(x1, y1, x2, y2, fill=color, outline="", tags=tag)
    azar = random.Random(semilla)
    for x in range(x1, x2, 120):
        c.create_line(x, y1, x, y2, fill=oscuro(color, 0.07), tags=tag)
    for y in range(y1, y2, 110):
        c.create_line(x1, y, x2, y, fill=oscuro(color, 0.07), tags=tag)
    for _ in range(18):
        x = azar.randint(x1 + 20, x2 - 40)
        y = azar.randint(y1 + 20, y2 - 20)
        c.create_line(x, y, x + 14, y + 4, x + 22, y - 2, fill=oscuro(color, 0.12), tags=tag)


def puntitos(c, color, cantidad, tag, semilla, x1=PISO_X1, y1=PISO_Y1, x2=PISO_X2, y2=PISO_Y2, tam=3):
    azar = random.Random(semilla)
    for _ in range(cantidad):
        x = azar.randint(x1, x2)
        y = azar.randint(y1, y2)
        c.create_oval(x, y, x + tam, y + tam * 0.7, fill=color, outline="", tags=tag)


def pared_interior(c, color, tag, adorno=None):
    """Pared de arriba (alta, vista 3/4), paredes de los lados y la de abajo."""
    c.create_rectangle(0, HUD, ANCHO, PISO_Y1, fill=color, outline="", tags=tag)
    if adorno == "estrellas":
        for fila in range(3):
            for col in range(17):
                x = 40 + col * 58 + (29 if fila % 2 else 0)
                estrella(c, x, HUD + 22 + fila * 30, 5, tag, relleno=claro(color, 0.35))
    elif adorno == "rayas":
        for x in range(0, ANCHO, 40):
            c.create_rectangle(x, HUD, x + 20, PISO_Y1, fill=claro(color, 0.08), outline="", tags=tag)
    elif adorno == "ladrillo":
        for fila in range(5):
            y = HUD + 6 + fila * 19
            for col in range(-1, 18):
                x = col * 60 + (30 if fila % 2 else 0)
                c.create_rectangle(x + 2, y, x + 57, y + 16, fill=claro(color, 0.06), outline=oscuro(color, 0.15), tags=tag)
    c.create_rectangle(0, HUD, ANCHO, HUD + 8, fill=oscuro(color, 0.25), outline="", tags=tag)
    c.create_rectangle(0, PISO_Y1 - 10, ANCHO, PISO_Y1, fill=oscuro(color, 0.3), outline="", tags=tag)
    c.create_rectangle(0, PISO_Y1 - 12, ANCHO, PISO_Y1 - 10, fill=claro(color, 0.3), outline="", tags=tag)
    lado = oscuro(color, 0.38)
    c.create_rectangle(0, PISO_Y1, PISO_X1, BARRA_Y, fill=lado, outline="", tags=tag)
    c.create_rectangle(PISO_X2, PISO_Y1, ANCHO, BARRA_Y, fill=lado, outline="", tags=tag)
    c.create_rectangle(0, PISO_Y2, ANCHO, BARRA_Y, fill=oscuro(color, 0.45), outline="", tags=tag)
    c.create_line(PISO_X1, PISO_Y1, PISO_X1, PISO_Y2, fill=oscuro(color, 0.55), width=2, tags=tag)
    c.create_line(PISO_X2, PISO_Y1, PISO_X2, PISO_Y2, fill=oscuro(color, 0.55), width=2, tags=tag)


def letrero(c, x, y, texto, tag, fondo=TINTA, color="#ffffff", tam=9, ancla="center"):
    ancho = len(texto) * tam * 0.66 + 18
    if ancla == "w":
        x = x + ancho / 2
    elif ancla == "e":
        x = x - ancho / 2
    rect_redondo(c, x - ancho / 2, y - 11, x + ancho / 2, y + 11, 8, tag, fill=fondo, outline=claro(fondo, 0.3), width=1.5)
    c.create_text(x, y, text=texto, font=(g.FUENTE, -round(tam * 4 / 3), "bold"), fill=color, tags=tag)


def ventana(c, x1, y1, x2, y2, tag, noche=True):
    cielo = "#2b1d5c" if noche else "#9fd8ff"
    rect_redondo(c, x1 - 6, y1 - 6, x2 + 6, y2 + 6, 6, tag, fill="#ffffff", outline=TINTA, width=2)
    g.degradado_vertical(c, x1, y1, x2, y2, cielo, mezclar(cielo, ROSA, 0.6), tag, franjas=8)
    if noche:
        c.create_oval(x2 - 34, y1 + 8, x2 - 14, y1 + 28, fill="#fff4c2", outline="", tags=tag)
        for i in range(5):
            g.brillo(c, x1 + 14 + i * 22, y1 + 12 + (i % 2) * 18, 3, tag)
    c.create_line((x1 + x2) / 2, y1, (x1 + x2) / 2, y2, fill="#ffffff", width=4, tags=tag)
    c.create_line(x1, (y1 + y2) / 2, x2, (y1 + y2) / 2, fill="#ffffff", width=4, tags=tag)


def poster_luna(c, x1, y1, x2, y2, tag):
    rect_redondo(c, x1, y1, x2, y2, 4, tag, fill="#2a1150", outline=TINTA, width=2)
    g.degradado_vertical(c, x1 + 4, y1 + 4, x2 - 4, y2 - 4, "#7b3fe4", "#ff4fa3", tag, franjas=8)
    cx = (x1 + x2) / 2
    g.personaje(c, cx, y2 - 14, g.PERSONAJES["luna"], tag, escala=0.62, extra={"brillo_fase": 3})
    c.create_text(cx, y1 + 13, text="LUNA", font=(g.FUENTE_TITULO, -13), fill=DORADO, tags=tag)


def planta(c, x, y, tag, maceta="#e07a5f"):
    g.sombra_suelo(c, x, y, 22, 6, tag)
    c.create_polygon(x - 16, y - 30, x + 16, y - 30, x + 12, y, x - 12, y, fill=maceta, outline=TINTA, width=2, tags=tag)
    for i, (dx, dy) in enumerate([(-14, -52), (0, -64), (14, -52), (-6, -44), (8, -42)]):
        c.create_oval(x + dx - 13, y + dy - 10, x + dx + 13, y + dy + 12, fill=["#4caf72", "#5cc184", "#3f9e63"][i % 3],
                      outline=TINTA, width=1.5, tags=tag)


def arbol(c, x, y, tag, copa="#56b870", flores=False):
    g.sombra_suelo(c, x, y, 34, 9, tag)
    rect_redondo(c, x - 9, y - 50, x + 9, y, 4, tag, fill="#9c6b45", outline=TINTA, width=2)
    for dx, dy, r in [(-26, -70, 30), (24, -72, 30), (0, -98, 34), (0, -66, 30)]:
        c.create_oval(x + dx - r, y + dy - r, x + dx + r, y + dy + r, fill=copa, outline=TINTA, width=2, tags=tag)
    c.create_oval(x - 18, y - 118, x + 4, y - 100, fill=claro(copa, 0.25), outline="", tags=tag)
    if flores:
        azar = random.Random(x * 7 + y)
        for _ in range(7):
            fx = x + azar.randint(-40, 40)
            fy = y + azar.randint(-118, -50)
            c.create_oval(fx - 4, fy - 4, fx + 4, fy + 4, fill="#ffb3d1", outline="", tags=tag)


def palmera(c, x, y, tag):
    g.sombra_suelo(c, x + 20, y, 40, 9, tag)
    c.create_line(x, y, x + 8, y - 60, x + 24, y - 120, smooth=True, fill="#a8774f", width=12, capstyle="round", tags=tag)
    for i in range(6):
        c.create_line(x + 24, y - 118, x + 18 + (i - 3) * 6, y - 122 - (i % 2) * 4, fill="#a8774f", width=1, tags=tag)
    for ang in [200, 240, 290, 330, 20]:
        rad = math.radians(ang)
        ex = x + 24 + math.cos(rad) * 62
        ey = y - 118 + math.sin(rad) * 34 + 16
        c.create_polygon(x + 24, y - 122, (x + 24 + ex) / 2, min(y - 140, ey - 20), ex, ey, (x + 24 + ex) / 2, ey - 8,
                         smooth=True, fill="#3fae6b", outline=TINTA, width=1.5, tags=tag)
    for dx in (-6, 6):
        c.create_oval(x + 24 + dx - 6, y - 118, x + 24 + dx + 6, y - 106, fill="#7a4a2a", outline=TINTA, tags=tag)


def banca(c, x, y, tag, color="#c0845a"):
    g.sombra_suelo(c, x, y + 2, 52, 8, tag)
    for dx in (-38, 38):
        c.create_rectangle(x + dx - 4, y - 16, x + dx + 4, y, fill="#4a4a5a", outline=TINTA, tags=tag)
    rect_redondo(c, x - 50, y - 26, x + 50, y - 14, 4, tag, fill=color, outline=TINTA, width=2)
    rect_redondo(c, x - 50, y - 46, x + 50, y - 32, 4, tag, fill=claro(color, 0.1), outline=TINTA, width=2)


def farol(c, x, y, tag):
    g.sombra_suelo(c, x, y, 14, 5, tag)
    c.create_rectangle(x - 3, y - 100, x + 3, y, fill="#3d3550", outline="", tags=tag)
    c.create_oval(x - 16, y - 126, x + 16, y - 94, fill="#fff4c2", outline=TINTA, width=2, tags=tag)
    c.create_oval(x - 8, y - 118, x + 2, y - 108, fill="#ffffff", outline="", tags=tag)


def foco_colgante(c, x, tag, largo=40, color="#fff1a8"):
    c.create_line(x, HUD + 8, x, HUD + largo, fill="#2b2b2b", width=2, tags=tag)
    c.create_oval(x - 9, HUD + largo - 4, x + 9, HUD + largo + 14, fill=color, outline=TINTA, width=1.5, tags=tag)


def cajas(c, x, y, tag, color="#c8a26b"):
    caja3d(c, x, y, x + 60, y + 34, 34, claro(color, 0.15), color, tag)
    c.create_line(x + 30, y - 34, x + 30, y + 34 - 34, fill=oscuro(color, 0.3), width=2, tags=tag)


def espejo_focos(c, x, y, ancho, alto, tag):
    rect_redondo(c, x, y, x + ancho, y + alto, 8, tag, fill="#ffe7a8", outline=TINTA, width=2)
    rect_redondo(c, x + 10, y + 10, x + ancho - 10, y + alto - 10, 6, tag, fill="#cfe9ff", outline=TINTA, width=1.5)
    c.create_line(x + 22, y + alto - 18, x + ancho - 30, y + 20, fill="#ffffff", width=3, tags=tag)
    pasos = int(ancho // 24)
    for i in range(pasos + 1):
        bx = x + 4 + i * (ancho - 8) / pasos
        c.create_oval(bx - 4, y - 4, bx + 4, y + 4, fill="#fff9d6", outline=TINTA, tags=tag)


# ------------------------------------------------------------------ puertas

def dibujar_puertas(c, sala, puertas, exterior, color_pared, cerradas, tag):
    """Dibuja cada puerta de la sala con un letrero hacia donde lleva."""
    for puerta in puertas:
        x, y = centro_puerta(puerta)
        destino = puerta["destino"]
        cerrada = destino in cerradas
        mitad = ANCHO_PUERTA / 2
        hueco = "#24142e"
        puerta_color = "#8d6e9f" if destino != "Escenario" else "#b8336a"
        if puerta["lado"] == "norte":
            if exterior:
                if color_pared is not None:
                    c.create_rectangle(x - mitad, HUD + 40, x + mitad, PISO_Y1 + 2, fill=color_pared, outline="", tags=tag)
            else:
                rect_redondo(c, x - mitad - 6, HUD + 24, x + mitad + 6, PISO_Y1 + 2, 6, tag, fill=oscuro(color_pared, 0.45), outline="")
                c.create_rectangle(x - mitad, HUD + 30, x + mitad, PISO_Y1, fill=hueco, outline="", tags=tag)
                if cerrada:
                    c.create_rectangle(x - mitad, HUD + 30, x + mitad, PISO_Y1, fill=puerta_color, outline=TINTA, width=2, tags=tag)
                    c.create_line(x, HUD + 30, x, PISO_Y1, fill=TINTA, width=2, tags=tag)
                    g.candado(c, x, HUD + 70, tag, 1.3, color=DORADO)
            letrero(c, x, HUD + 16, "▲ " + destino, tag)
        elif puerta["lado"] == "sur":
            if not exterior:
                c.create_rectangle(x - mitad, PISO_Y2 - 2, x + mitad, BARRA_Y, fill=hueco, outline="", tags=tag)
            letrero(c, x, PISO_Y2 - 16, "▼ " + destino, tag)
        else:
            izquierda = puerta["lado"] == "oeste"
            x1, x2 = (0, PISO_X1 + 2) if izquierda else (PISO_X2 - 2, ANCHO)
            if not exterior:
                c.create_rectangle(x1, y - mitad, x2, y + mitad, fill=hueco, outline="", tags=tag)
            if cerrada:
                c.create_rectangle(x1, y - mitad, x2, y + mitad, fill=puerta_color, outline=TINTA, width=2, tags=tag)
                g.candado(c, (x1 + x2) / 2, y, tag, 1.0, color=DORADO)
            if izquierda:
                letrero(c, PISO_X1 + 8, y - mitad - 14, "◀ " + destino, tag, ancla="w")
            else:
                letrero(c, PISO_X2 - 8, y - mitad - 14, destino + " ▶", tag, ancla="e")
        if not exterior and puerta["lado"] in ("norte",):
            c.create_rectangle(x - 40, PISO_Y1, x + 40, PISO_Y1 + 14, fill="#b5838d", outline="", tags=tag)


# ------------------------------------------------------------------ salas

def casa(c, tag):
    pared = "#d9c2f0"
    pared_interior(c, pared, tag, "estrellas")
    piso_madera(c, "#e9bd8f", tag)
    ventana(c, 110, HUD + 22, 250, HUD + 82, tag)
    poster_luna(c, 300, HUD + 14, 372, PISO_Y1 - 16, tag)
    # repisa con trofeos
    c.create_rectangle(420, HUD + 60, 540, HUD + 66, fill="#a0704f", outline=TINTA, tags=tag)
    estrella(c, 446, HUD + 48, 10, tag, borde=TINTA)
    c.create_oval(480, HUD + 38, 500, HUD + 60, fill="#ff8fc8", outline=TINTA, width=1.5, tags=tag)
    c.create_rectangle(512, HUD + 40, 528, HUD + 60, fill="#7fd0ff", outline=TINTA, width=1.5, tags=tag)
    # alfombra
    c.create_oval(330, 330, 650, 470, fill="#ffb3d1", outline=TINTA, width=2, tags=tag)
    c.create_oval(370, 352, 610, 448, fill="#ffd1e6", outline="", tags=tag)
    estrella(c, 490, 400, 26, tag, relleno="#ff8fc8")
    # cama (primero la cabecera, que queda atras)
    caja3d(c, 50, 160, 250, 176, 70, "#b07a52", "#9c6b45", tag)
    caja3d(c, 60, 210, 240, 330, 26, "#ffffff", "#c9a0dc", tag)
    rect_redondo(c, 60, 222, 240, 304, 10, tag, fill="#9b6bf2", outline=TINTA, width=2)
    for i in range(4):
        estrella(c, 90 + i * 40, 262 + (i % 2) * 14, 6, tag, relleno=DORADO)
    rect_redondo(c, 84, 150, 216, 190, 14, tag, fill="#ffffff", outline=TINTA, width=2)
    # escritorio y laptop
    caja3d(c, 640, 170, 800, 220, 40, "#f2d0a4", "#c99a6b", tag)
    rect_redondo(c, 676, 116, 742, 150, 3, tag, fill="#3a3f58", outline=TINTA, width=2)
    c.create_rectangle(682, 120, 736, 144, fill="#7fd0ff", outline="", tags=tag)
    g.corazon(c, 709, 132, 7, tag)
    c.create_polygon(668, 150, 750, 150, 758, 158, 660, 158, fill="#c9cfe0", outline=TINTA, tags=tag)
    # vestidor
    caja3d(c, 830, 168, 940, 200, 110, "#d8b4e2", "#b98bd0", tag)
    c.create_line(885, 90, 885, 190, fill=TINTA, width=2, tags=tag)
    c.create_oval(870, 136, 878, 144, fill=DORADO, outline=TINTA, tags=tag)
    c.create_oval(892, 136, 900, 144, fill=DORADO, outline=TINTA, tags=tag)
    estrella(c, 885, 110, 10, tag, relleno=DORADO, borde=TINTA)
    planta(c, 90, 560, tag)
    # guitarra recargada en la cama
    c.create_oval(262, 300, 306, 344, fill="#ff6b6b", outline=TINTA, width=2, tags=tag)
    c.create_oval(268, 280, 300, 312, fill="#ff6b6b", outline=TINTA, width=2, tags=tag)
    c.create_oval(278, 306, 290, 318, fill="#3b2546", outline="", tags=tag)
    c.create_line(284, 284, 300, 220, fill="#8b5a2b", width=6, tags=tag)


def plaza(c, tag):
    g.degradado_vertical(c, 0, HUD, ANCHO, PISO_Y1, "#ff9ec4", "#ffd6a5", tag, franjas=10)
    colores = ["#ffadad", "#bdb2ff", "#a0c4ff", "#ffd6a5", "#caffbf", "#ffc6ff"]
    x = -10
    i = 0
    while x < ANCHO:
        ancho = 90 + (i * 37) % 60
        alto = 50 + (i * 23) % 40
        rect_redondo(c, x, PISO_Y1 - alto, x + ancho, PISO_Y1 + 4, 6, tag, fill=colores[i % 6], outline=TINTA, width=2)
        for v in range(int(ancho // 34)):
            c.create_rectangle(x + 12 + v * 30, PISO_Y1 - alto + 12, x + 30 + v * 30, PISO_Y1 - alto + 30,
                               fill="#fff8e1", outline=TINTA, tags=tag)
        x += ancho + 6
        i += 1
    c.create_rectangle(0, PISO_Y1, ANCHO, BARRA_Y, fill="#8fd18b", outline="", tags=tag)
    puntitos(c, "#74b96f", 160, tag, 3, y2=BARRA_Y, tam=5)
    camino = "#efe2c8"
    c.create_rectangle(0, 340, ANCHO, 450, fill=camino, outline="", tags=tag)
    c.create_rectangle(445, PISO_Y1, 555, BARRA_Y, fill=camino, outline="", tags=tag)
    for xx in range(0, ANCHO, 46):
        c.create_line(xx, 340, xx, 450, fill=oscuro(camino, 0.08), tags=tag)
    c.create_oval(330, 285, 670, 505, fill=camino, outline="", tags=tag)
    # fuente
    g.sombra_suelo(c, 500, 410, 100, 22, tag)
    c.create_oval(400, 330, 600, 430, fill="#b8c4d6", outline=TINTA, width=2, tags=tag)
    c.create_oval(414, 340, 586, 418, fill="#7fd0ff", outline=TINTA, width=1.5, tags=tag)
    c.create_rectangle(488, 300, 512, 376, fill="#b8c4d6", outline=TINTA, width=2, tags=tag)
    c.create_oval(462, 290, 538, 316, fill="#cdd7e6", outline=TINTA, width=2, tags=tag)
    estrella(c, 500, 274, 18, tag, borde=TINTA)
    # setos con huecos en las salidas
    for x1, x2 in [(0, 400), (600, ANCHO)]:
        rect_redondo(c, x1, PISO_Y1 - 4, x2, PISO_Y1 + 22, 12, tag, fill="#4caf72", outline=TINTA, width=2)
        rect_redondo(c, x1, BARRA_Y - 22, x2, BARRA_Y + 4, 12, tag, fill="#4caf72", outline=TINTA, width=2)
    arbol(c, 150, 280, tag, flores=True)
    arbol(c, 912, 280, tag, copa="#6cc58a")
    arbol(c, 140, 560, tag, copa="#6cc58a")
    arbol(c, 860, 570, tag, flores=True)
    banca(c, 280, 300, tag)
    banca(c, 720, 520, tag, color="#7fb3d5")
    farol(c, 380, 300, tag)
    farol(c, 620, 300, tag)
    # puesto de helados
    caja3d(c, 690, 230, 810, 270, 40, "#ffffff", "#ff8fc8", tag)
    c.create_line(700, 190, 700, 110, fill=TINTA, width=3, tags=tag)
    c.create_line(800, 190, 800, 110, fill=TINTA, width=3, tags=tag)
    for i in range(6):
        c.create_rectangle(690 + i * 20, 98, 710 + i * 20, 118, fill="#ff4fa3" if i % 2 else "#ffffff", outline=TINTA, tags=tag)
    letrero(c, 750, 172, "HELADOS", tag, fondo=ROSA, tam=8)


def centro_comercial(c, tag):
    pared = "#fbe3f0"
    pared_interior(c, pared, tag)
    piso_mosaico(c, "#fff7fb", "#ffe1ef", tag)
    tiendas = [(60, "MODA", "#ff8fc8"), (330, "MÚSICA", "#9b6bf2"), (600, "CAFÉ", "#f4a261")]
    for x, nombre, color in tiendas:
        rect_redondo(c, x, HUD + 14, x + 230, PISO_Y1 - 10, 6, tag, fill=color, outline=TINTA, width=2)
        c.create_rectangle(x + 12, HUD + 38, x + 218, PISO_Y1 - 12, fill="#dff3ff", outline=TINTA, width=1.5, tags=tag)
        c.create_line(x + 30, PISO_Y1 - 20, x + 80, HUD + 46, fill="#ffffff", width=3, tags=tag)
        c.create_text(x + 115, HUD + 26, text=nombre, font=(g.FUENTE_TITULO, -15), fill="#ffffff", tags=tag)
        if nombre == "MODA":
            for i in range(3):
                c.create_polygon(x + 60 + i * 50, HUD + 56, x + 76 + i * 50, HUD + 56, x + 84 + i * 50, PISO_Y1 - 16,
                                 x + 52 + i * 50, PISO_Y1 - 16, fill=["#ff4fa3", "#ffd23f", "#9b6bf2"][i], outline=TINTA, tags=tag)
        elif nombre == "MÚSICA":
            for i in range(4):
                c.create_oval(x + 30 + i * 46, HUD + 50, x + 66 + i * 46, HUD + 86, fill="#2b2140", outline=TINTA, tags=tag)
                c.create_oval(x + 44 + i * 46, HUD + 64, x + 52 + i * 46, HUD + 72, fill=ROSA, outline="", tags=tag)
        else:
            for i in range(4):
                c.create_rectangle(x + 34 + i * 44, HUD + 64, x + 56 + i * 44, HUD + 88, fill="#ffffff", outline=TINTA, tags=tag)
                c.create_arc(x + 50 + i * 44, HUD + 68, x + 62 + i * 44, HUD + 80, start=270, extent=180, style="arc",
                             outline=TINTA, width=2, tags=tag)
    # cargador de celulares (Vic carga aqui su camara)
    caja3d(c, 860, 190, 930, 220, 70, "#e0e0f0", "#7b3fe4", tag)
    c.create_rectangle(872, 128, 918, 152, fill="#7fd0ff", outline=TINTA, tags=tag)
    c.create_text(895, 140, text="⚡", font=(g.FUENTE, -16, "bold"), fill=DORADO, tags=tag)
    letrero(c, 895, 94, "CARGA AQUÍ", tag, fondo=MORADO, tam=7)
    planta(c, 70, 260, tag)
    planta(c, 930, 560, tag, maceta="#9b6bf2")
    banca(c, 700, 520, tag, color="#ff8fc8")
    # fuente decorativa redonda
    c.create_oval(410, 420, 590, 500, fill="#d8d8e8", outline=TINTA, width=2, tags=tag)
    c.create_oval(424, 430, 576, 490, fill="#9fe0ff", outline="", tags=tag)
    estrella(c, 500, 440, 16, tag, borde=TINTA)


def playa(c, tag):
    g.degradado_vertical(c, 0, HUD, ANCHO, HUD + 60, "#ffb3c7", "#ffe0b5", tag, franjas=8)
    c.create_oval(760, HUD + 20, 840, HUD + 100, fill="#ffd166", outline="", tags=tag)
    c.create_rectangle(0, HUD + 56, ANCHO, PISO_Y1, fill="#5ec8e5", outline="", tags=tag)
    for y in range(HUD + 64, PISO_Y1, 14):
        c.create_line(0, y, ANCHO, y, fill="#83d8ee", tags=tag)
    c.create_rectangle(0, PISO_Y1, ANCHO, BARRA_Y, fill="#f6dfb1", outline="", tags=tag)
    puntitos(c, "#e8cb92", 220, tag, 8, y2=480, tam=4)
    # muelle de madera por donde se llega
    for x in (310, 772):
        c.create_rectangle(x - 46, HUD + 50, x + 46, PISO_Y1 + 30, fill="#c99a6b", outline=TINTA, width=2, tags=tag)
        for y in range(HUD + 56, PISO_Y1 + 30, 14):
            c.create_line(x - 46, y, x + 46, y, fill="#a8774f", tags=tag)
    palmera(c, 110, 300, tag)
    palmera(c, 900, 330, tag)
    # sombrilla y toalla
    c.create_rectangle(470, 360, 600, 420, fill="#ffffff", outline=TINTA, width=2, tags=tag)
    for i in range(4):
        c.create_rectangle(470, 360 + i * 15, 600, 367 + i * 15, fill="#ff8fc8", outline="", tags=tag)
    c.create_line(540, 380, 560, 250, fill="#ffffff", width=4, tags=tag)
    c.create_arc(480, 220, 640, 300, start=0, extent=180, style="chord", fill="#ff4fa3", outline=TINTA, width=2, tags=tag)
    for i in range(1, 4):
        c.create_line(560, 222, 480 + i * 40, 260, fill=TINTA, tags=tag)
    # castillo de arena
    c.create_rectangle(220, 440, 270, 470, fill="#e8c88a", outline=TINTA, width=1.5, tags=tag)
    c.create_rectangle(232, 420, 258, 440, fill="#e8c88a", outline=TINTA, width=1.5, tags=tag)
    c.create_polygon(245, 400, 252, 410, 245, 410, fill=ROSA, outline="", tags=tag)
    c.create_line(245, 400, 245, 420, fill=TINTA, tags=tag)


def entrada_estadio(c, tag):
    g.degradado_vertical(c, 0, HUD, ANCHO, PISO_Y1, "#2a1150", "#7b3fe4", tag, franjas=10)
    # fachada del estadio
    c.create_arc(-120, HUD + 10, ANCHO + 120, PISO_Y1 + 200, start=0, extent=180, style="chord",
                 fill="#3d1f6e", outline=TINTA, width=2, tags=tag)
    for i in range(14):
        x = 40 + i * 70
        c.create_rectangle(x, HUD + 70, x + 30, PISO_Y1 - 6, fill="#5a2f9e", outline="", tags=tag)
    rect_redondo(c, 300, HUD + 18, 700, HUD + 62, 10, tag, fill="#1a0b2e", outline=DORADO, width=3)
    c.create_text(500, HUD + 40, text="ESTADIO CENTRAL", font=(g.FUENTE_TITULO, -24), fill=DORADO, tags=tag)
    for i in range(17):
        c.create_oval(306 + i * 23.5, HUD + 14, 312 + i * 23.5, HUD + 20, fill="#fff4b8", outline="", tags=tag)
        c.create_oval(306 + i * 23.5, HUD + 60, 312 + i * 23.5, HUD + 66, fill="#fff4b8", outline="", tags=tag)
    piso_mosaico(c, "#e4d6ee", "#d8c6e6", tag, lado=60, y2=BARRA_Y)
    # carteles de Luna
    poster_luna(c, 80, 200, 150, 290, tag)
    poster_luna(c, 850, 470, 920, 560, tag)
    # taquilla
    caja3d(c, 190, 220, 330, 260, 60, "#ffd6e8", "#ff4fa3", tag)
    c.create_rectangle(212, 168, 308, 196, fill="#dff3ff", outline=TINTA, width=1.5, tags=tag)
    letrero(c, 260, 150, "TAQUILLA", tag, fondo=MORADO, tam=8)
    # vallas
    for x in (420, 560):
        c.create_rectangle(x, 494, x + 110, 500, fill="#c0c0d0", outline=TINTA, tags=tag)
        for k in range(6):
            c.create_line(x + 5 + k * 20, 470, x + 5 + k * 20, 520, fill="#9090a8", width=3, tags=tag)
        c.create_rectangle(x, 466, x + 110, 472, fill="#c0c0d0", outline=TINTA, tags=tag)
    # pared del lado del personal
    c.create_rectangle(PISO_X2, PISO_Y1, ANCHO, BARRA_Y, fill="#4a3f6b", outline="", tags=tag)
    letrero(c, 880, 450, "SOLO PERSONAL", tag, fondo="#c0392b", tam=8)


def puerta_servicio(c, tag):
    pared = "#8e9ab5"
    pared_interior(c, pared, tag, "rayas")
    piso_concreto(c, "#b9bfcc", tag, semilla=4)
    c.create_line(0, HUD + 30, 380, HUD + 30, fill="#5d6a85", width=8, tags=tag)
    c.create_line(620, HUD + 50, ANCHO, HUD + 50, fill="#5d6a85", width=8, tags=tag)
    letrero(c, 220, HUD + 66, "BACKSTAGE ★", tag, fondo=ROSA, tam=10)
    cajas(c, 80, 200, tag)
    cajas(c, 80, 250, tag)
    cajas(c, 150, 230, tag, color="#d9b37a")
    cajas(c, 820, 420, tag)
    cajas(c, 870, 460, tag, color="#d9b37a")
    # carrito
    caja3d(c, 640, 270, 760, 310, 30, "#d0d6e2", "#7b88a6", tag)
    for x in (650, 750):
        c.create_oval(x - 8, 304, x + 8, 320, fill="#333333", outline="", tags=tag)
    caja3d(c, 660, 250, 720, 270, 26, "#ffcf99", "#d9b37a", tag)
    # escalera hacia el sotano
    for i in range(5):
        c.create_rectangle(454 - i * 3, 520 + i * 14, 546 + i * 3, 534 + i * 14, fill=oscuro("#b9bfcc", 0.08 + i * 0.08),
                           outline=TINTA, tags=tag)


def pasillo(c, tag):
    pared = "#4a2378"
    pared_interior(c, pared, tag, "estrellas")
    piso_madera(c, "#6b4a3a", tag, tabla=30)
    c.create_rectangle(PISO_X1, 300, PISO_X2, 420, fill="#c1121f", outline="", tags=tag)
    c.create_rectangle(PISO_X1, 300, PISO_X2, 306, fill=DORADO, outline="", tags=tag)
    c.create_rectangle(PISO_X1, 414, PISO_X2, 420, fill=DORADO, outline="", tags=tag)
    # puertas de otros camerinos (adorno)
    for x in (200, 420, 640, 820):
        rect_redondo(c, x - 34, HUD + 22, x + 34, PISO_Y1 - 10, 4, tag, fill="#7a4fb0", outline=TINTA, width=2)
        estrella(c, x, HUD + 52, 14, tag, relleno=DORADO, borde=TINTA)
        c.create_oval(x + 20, HUD + 70, x + 26, HUD + 76, fill=DORADO, outline="", tags=tag)
    letrero(c, 420, PISO_Y1 + 22, "Fila de fans ★ autógrafos", tag, fondo=ROSA, tam=9)
    planta(c, 70, 560, tag, maceta="#c1121f")
    planta(c, 930, 560, tag, maceta="#c1121f")


def camerino(c, tag):
    pared = "#ffc2e2"
    pared_interior(c, pared, tag, "estrellas")
    piso_madera(c, "#f3d9c4", tag)
    espejo_focos(c, 420, HUD + 16, 200, 74, tag)
    caja3d(c, 400, 160, 640, 200, 34, "#ffffff", "#ff8fc8", tag)
    for i, color in enumerate(["#ff4fa3", "#ffd23f", "#9b6bf2", "#7fd0ff"]):
        c.create_rectangle(430 + i * 26, 112, 446 + i * 26, 126, fill=color, outline=TINTA, tags=tag)
    # perchero con vestidos
    c.create_line(90, 120, 260, 120, fill="#c0c0d0", width=5, tags=tag)
    c.create_line(100, 120, 100, 250, fill="#c0c0d0", width=4, tags=tag)
    c.create_line(250, 120, 250, 250, fill="#c0c0d0", width=4, tags=tag)
    for i, color in enumerate(["#ff4fa3", "#ffd23f", "#7b3fe4", "#2ec4b6"]):
        x = 125 + i * 36
        c.create_polygon(x - 10, 124, x + 10, 124, x + 17, 206, x - 17, 206, fill=color, outline=TINTA, width=1.5, tags=tag)
        for k in range(3):
            c.create_oval(x - 6 + k * 5, 150 + k * 12, x - 3 + k * 5, 153 + k * 12, fill="#ffffff", outline="", tags=tag)
    # sofa
    caja3d(c, 700, 470, 900, 540, 26, "#ff8fc8", "#d9488b", tag)
    rect_redondo(c, 700, 410, 900, 470, 14, tag, fill="#ff6fb5", outline=TINTA, width=2)
    for x in (740, 860):
        g.corazon(c, x, 440, 12, tag, relleno="#ffffff")
    # alfombra en forma de estrella
    estrella(c, 480, 420, 110, tag, relleno="#fff1a8", borde=TINTA, interior=0.5)
    # pedestal de la peluca
    caja3d(c, 160, 360, 240, 390, 40, "#ffffff", "#e0c3f0", tag)
    letrero(c, 820, 130, "★ LUNA RIVERA ★", tag, fondo=DORADO, color=TINTA, tam=10)


def maquillaje(c, tag):
    pared = "#ffe3c8"
    pared_interior(c, pared, tag, "rayas")
    piso_mosaico(c, "#fffaf2", "#ffe9f3", tag, lado=50)
    for x in (110, 400, 690):
        espejo_focos(c, x, HUD + 16, 180, 70, tag)
        caja3d(c, x - 10, 160, x + 190, 196, 30, "#ffffff", "#ffb4a2", tag)
        rect_redondo(c, x + 66, 246, x + 116, 280, 10, tag, fill="#9b6bf2", outline=TINTA, width=2)
        rect_redondo(c, x + 60, 214, x + 122, 250, 10, tag, fill="#b892ff", outline=TINTA, width=2)
        c.create_line(x + 91, 280, x + 91, 300, fill="#555566", width=4, tags=tag)
        c.create_oval(x + 70, 296, x + 112, 306, fill="#555566", outline="", tags=tag)
    planta(c, 80, 560, tag, maceta="#ffb4a2")


def sotano(c, tag):
    pared = "#5a4a5e"
    pared_interior(c, pared, tag, "ladrillo")
    piso_concreto(c, "#7d7286", tag, semilla=9)
    for x in (200, 480, 760):
        foco_colgante(c, x, tag, largo=56)
    # escalera hacia arriba
    for i in range(5):
        c.create_rectangle(454 + i * 3, PISO_Y1 + 46 - i * 14, 546 - i * 3, PISO_Y1 + 60 - i * 14,
                           fill=claro("#7d7286", 0.1 + i * 0.06), outline=TINTA, tags=tag)
    cajas(c, 90, 220, tag, color="#a88b6b")
    cajas(c, 120, 270, tag, color="#b89a76")
    cajas(c, 800, 210, tag, color="#a88b6b")
    # utileria: estrella gigante y un tambor
    estrella(c, 260, 520, 46, tag, relleno="#c9a227", borde=TINTA)
    c.create_oval(700, 470, 800, 500, fill="#d64545", outline=TINTA, width=2, tags=tag)
    c.create_rectangle(700, 485, 800, 540, fill="#d64545", outline="", tags=tag)
    c.create_oval(700, 525, 800, 555, fill="#b83434", outline=TINTA, width=2, tags=tag)
    c.create_oval(700, 470, 800, 500, fill="#f1e7d0", outline=TINTA, width=2, tags=tag)
    c.create_line(700, 485, 700, 540, fill=TINTA, width=2, tags=tag)
    c.create_line(800, 485, 800, 540, fill=TINTA, width=2, tags=tag)


def almacen(c, tag):
    pared = "#6f7c91"
    pared_interior(c, pared, tag, "rayas")
    piso_concreto(c, "#9aa3b2", tag, semilla=12)
    for x in (80, 330, 580):
        caja3d(c, x, 170, x + 200, 200, 96, "#c8ced8", "#8a94a6", tag)
        for k in range(2):
            y = 112 + k * 40
            c.create_line(x, y, x + 200, y, fill=TINTA, width=2, tags=tag)
            for j in range(4):
                color = ["#d9b37a", "#7fd0ff", "#ff8fc8", "#c8a26b"][(j + k) % 4]
                c.create_rectangle(x + 10 + j * 46, y - 26, x + 46 + j * 46, y - 2, fill=color, outline=TINTA, tags=tag)
    for x, y in [(160, 470), (300, 520), (760, 300)]:
        c.create_oval(x - 34, y - 34, x + 34, y + 10, fill="#2d2d36", outline=TINTA, width=2, tags=tag)
        c.create_oval(x - 14, y - 22, x + 14, y - 2, fill="#9aa3b2", outline=TINTA, width=2, tags=tag)


def cabina(c, tag):
    pared = "#1f2a44"
    pared_interior(c, pared, tag, "rayas")
    piso_mosaico(c, "#2b3657", "#26304e", tag, lado=50)
    # ventana hacia el escenario
    rect_redondo(c, 300, HUD + 14, 700, PISO_Y1 - 16, 6, tag, fill="#0d0d1a", outline="#7fd0ff", width=3)
    for i in range(6):
        x = 330 + i * 64
        c.create_polygon(x, HUD + 18, x + 20, HUD + 18, x + 50, PISO_Y1 - 20, x - 30, PISO_Y1 - 20,
                         fill=["#3a1d63", "#4a1f50"][i % 2], outline="", tags=tag)
    c.create_text(500, HUD + 48, text="ESCENARIO", font=(g.FUENTE_TITULO, -19), fill="#ff8fc8", tags=tag)
    # consola de sonido
    caja3d(c, 280, 250, 720, 300, 40, "#3a3f58", "#2a2e42", tag)
    for i in range(14):
        x = 300 + i * 30
        c.create_line(x, 216, x, 248, fill="#111111", width=3, tags=tag)
        c.create_rectangle(x - 6, 222 + (i * 7) % 20, x + 6, 230 + (i * 7) % 20, fill="#d8d8e8", outline="", tags=tag)
        c.create_oval(x - 3, 204, x + 3, 210, fill=["#51cf66", "#fcc419", "#ff6b6b"][i % 3], outline="", tags=tag)
    for x in (80, 860):
        caja3d(c, x, 180, x + 70, 210, 110, "#2b2b36", "#1a1a22", tag)
        c.create_oval(x + 12, 112, x + 58, 158, fill="#3a3a4a", outline=TINTA, width=2, tags=tag)
        c.create_oval(x + 26, 126, x + 44, 144, fill="#111111", outline="", tags=tag)
        c.create_oval(x + 22, 80, x + 48, 104, fill="#3a3a4a", outline=TINTA, width=2, tags=tag)


ESCENAS = {
    "Casa de Mia": {
        "dibujar": casa, "pared": "#d9c2f0", "sombra": "#c4996e", "exterior": False,
        "solidos": [(50, PISO_Y1, 250, 330), (640, PISO_Y1, 800, 220), (830, PISO_Y1, 940, 200), (70, 520, 112, 560),
                    (262, 280, 306, 344)],
        "npcs": [],
    },
    "Plaza Estelar": {
        "dibujar": plaza, "pared": "#efe2c8", "sombra": "#6fae6b", "exterior": True,
        "solidos": [(400, 330, 600, 430), (135, 258, 165, 284), (897, 258, 927, 284), (125, 538, 155, 564),
                    (845, 548, 875, 574), (230, 272, 330, 302), (670, 494, 770, 522), (690, 190, 810, 270),
                    (0, PISO_Y1, 400, PISO_Y1 + 20), (600, PISO_Y1, ANCHO, PISO_Y1 + 20),
                    (0, BARRA_Y - 20, 400, BARRA_Y), (600, BARRA_Y - 20, ANCHO, BARRA_Y)],
        "npcs": [{"tipo": "beto", "x": 750, "y": 300, "dir": "abajo",
                  "dice": ["¡Helados de estrella! Dicen que Luna Rivera canta hoy en el Estadio.",
                           "Ese paparazzi, Vic Flash, anda preguntando por ella. ¡Qué latoso!"]}],
    },
    "Centro Comercial": {
        "dibujar": centro_comercial, "pared": "#fbe3f0", "sombra": "#e8c6d6", "exterior": False,
        "solidos": [(860, PISO_Y1, 930, 220), (48, 230, 92, 262), (650, 494, 750, 522), (410, 420, 590, 500),
                    (908, 530, 952, 562)],
        "npcs": [{"tipo": "sofi", "x": 500, "y": 300, "dir": "abajo", "dice": []}],
    },
    "Playa Bahía": {
        "dibujar": playa, "pared": None, "sombra": "#d9bf8c", "exterior": True, "limite_sur": 488,
        "solidos": [(96, 280, 126, 304), (886, 310, 916, 334), (530, 360, 570, 400), (220, 420, 270, 470)],
        "cofre": (760, 290),
        "npcs": [{"tipo": "rayo", "x": 330, "y": 330, "dir": "abajo",
                  "dice": ["¡Qué onda! Hay un cofre por allá. Nadie sabe qué tiene.",
                           "Unas gafas de sol cambian todo. Ni tu mamá te reconoce."]}],
    },
    "Entrada del Estadio": {
        "dibujar": entrada_estadio, "pared": "#d8c6e6", "sombra": "#bfaed0", "exterior": True,
        "solidos": [(190, PISO_Y1, 330, 260), (420, 470, 530, 520), (560, 470, 670, 520), (80, PISO_Y1, 150, 300),
                    (850, 460, 920, 570)],
        "npcs": [{"tipo": "guardia", "x": 880, "y": 290, "dir": "izquierda",
                  "dice": ["Esa puerta es solo para el personal. Sin pase no entras."]}],
    },
    "Puerta de Servicio": {
        "dibujar": puerta_servicio, "pared": "#8e9ab5", "sombra": "#9aa0ad", "exterior": False,
        "solidos": [(80, PISO_Y1, 210, 284), (820, 380, 930, 494), (640, 240, 760, 310)],
        "npcs": [],
    },
    "Pasillo de Camerinos": {
        "dibujar": pasillo, "pared": "#4a2378", "sombra": "#4f3428", "exterior": False,
        "solidos": [(48, 530, 92, 562), (908, 530, 952, 562)],
        "npcs": [{"tipo": "guardia", "x": 150, "y": 260, "dir": "derecha",
                  "dice": ["Los fans hacen fila desde temprano. Atiéndelos en orden, primero el que llegó primero."]}],
        "fila": (640, 360),
    },
    "Camerino de Luna": {
        "dibujar": camerino, "pared": "#ffc2e2", "sombra": "#d9b29a", "exterior": False,
        "solidos": [(400, PISO_Y1, 640, 200), (90, PISO_Y1, 260, 210), (700, 410, 900, 540), (160, 340, 240, 390)],
        "objeto": (200, 330),
        "npcs": [],
    },
    "Sala de Maquillaje": {
        "dibujar": maquillaje, "pared": "#ffe3c8", "sombra": "#e8d2c0", "exterior": False,
        "solidos": [(100, PISO_Y1, 300, 196), (390, PISO_Y1, 590, 196), (680, PISO_Y1, 880, 196), (50, 530, 110, 562)],
        "objeto": (500, 420),
        "npcs": [],
    },
    "Sótano de Utilería": {
        "dibujar": sotano, "pared": "#5a4a5e", "sombra": "#5f566a", "exterior": False,
        "solidos": [(90, PISO_Y1, 180, 304), (800, PISO_Y1, 860, 244), (214, 474, 306, 566), (700, 470, 800, 555)],
        "objeto": None,
        "npcs": [],
    },
    "Almacén de Cables": {
        "dibujar": almacen, "pared": "#6f7c91", "sombra": "#7c8596", "exterior": False,
        "solidos": [(80, PISO_Y1, 280, 200), (330, PISO_Y1, 530, 200), (580, PISO_Y1, 780, 200),
                    (126, 436, 194, 480), (266, 486, 334, 530), (726, 266, 794, 310)],
        "objeto": (480, 400),
        "npcs": [],
    },
    "Cabina de Sonido": {
        "dibujar": cabina, "pared": "#1f2a44", "sombra": "#1b2238", "exterior": False,
        "solidos": [(280, 210, 720, 300), (80, PISO_Y1, 150, 210), (860, PISO_Y1, 930, 210)],
        "objeto": (500, 420),
        "npcs": [],
    },
}
