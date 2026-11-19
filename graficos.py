"""
graficos.py - Todo lo que se dibuja: personajes, muebles, objetos y adornos.

Aqui no hay logica del juego, solo dibujo con figuras de tkinter (ovalos,
poligonos suaves y lineas). Asi el juego no necesita imagenes ni librerias.
Cada funcion recibe el lienzo (c) y una etiqueta (tag) para poder borrar
despues solo lo que se mueve.
"""

import math

FUENTE = "Segoe UI"
FUENTE_TITULO = "Segoe UI Black"
FUENTE_LETRA = "Segoe Script"

ROSA = "#ff4fa3"
ROSA_CLARO = "#ffc2e2"
MORADO = "#7b3fe4"
MORADO_OSCURO = "#2a1150"
DORADO = "#ffd23f"
CREMA = "#fff6e8"
TINTA = "#3b2546"

sombra_actual = "#9a8a80"   # color de las sombras en la sala actual


# ------------------------------------------------------------------ colores

def a_rgb(color):
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def mezclar(color1, color2, t):
    """Mezcla dos colores: t = 0 da color1, t = 1 da color2."""
    r1, g1, b1 = a_rgb(color1)
    r2, g2, b2 = a_rgb(color2)
    r = round(r1 + (r2 - r1) * t)
    g = round(g1 + (g2 - g1) * t)
    b = round(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


def oscuro(color, t=0.25):
    return mezclar(color, "#000000", t)


def claro(color, t=0.3):
    return mezclar(color, "#ffffff", t)


# ------------------------------------------------------------------ figuras base

def rect_redondo(c, x1, y1, x2, y2, r, tag, **opciones):
    """Rectangulo con esquinas redondas (poligono suave)."""
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    puntos = [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1,
              x2, y1 + r, x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2,
              x2 - r, y2, x2 - r, y2, x1 + r, y2, x1 + r, y2, x1, y2,
              x1, y2 - r, x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1]
    return c.create_polygon(puntos, smooth=True, tags=tag, **opciones)


def estrella(c, x, y, r, tag, relleno=DORADO, borde="", puntas=5, interior=0.45, giro=0):
    """Estrella de 'puntas' picos centrada en (x, y)."""
    puntos = []
    for i in range(puntas * 2):
        radio = r if i % 2 == 0 else r * interior
        angulo = -math.pi / 2 + giro + i * math.pi / puntas
        puntos += [x + radio * math.cos(angulo), y + radio * math.sin(angulo)]
    return c.create_polygon(puntos, fill=relleno, outline=borde, tags=tag)


def brillo(c, x, y, r, tag, color="#ffffff"):
    """Destello de 4 puntas (para cosas brillantes)."""
    estrella(c, x, y, r, tag, relleno=color, puntas=4, interior=0.25)


def corazon(c, x, y, r, tag, relleno=ROSA, borde=""):
    puntos = [x, y + r * 0.9, x - r, y - r * 0.1, x - r * 0.9, y - r * 0.8, x - r * 0.4, y - r,
              x, y - r * 0.55, x + r * 0.4, y - r, x + r * 0.9, y - r * 0.8, x + r, y - r * 0.1]
    return c.create_polygon(puntos, smooth=True, fill=relleno, outline=borde, tags=tag)


def texto_sombra(c, x, y, texto, fuente, color, tag, sombra="#000000", desplazar=2, **opciones):
    c.create_text(x + desplazar, y + desplazar, text=texto, font=fuente, fill=sombra, tags=tag, **opciones)
    return c.create_text(x, y, text=texto, font=fuente, fill=color, tags=tag, **opciones)


def degradado_vertical(c, x1, y1, x2, y2, color_arriba, color_abajo, tag, franjas=24):
    """Simula un degradado con franjas horizontales."""
    alto = (y2 - y1) / franjas
    for i in range(franjas):
        color = mezclar(color_arriba, color_abajo, i / (franjas - 1))
        c.create_rectangle(x1, y1 + i * alto, x2, y1 + (i + 1) * alto + 1, fill=color, outline="", tags=tag)


def sombra_suelo(c, x, y, ancho, alto, tag, color=None):
    color = color or sombra_actual
    c.create_oval(x - ancho, y - alto, x + ancho, y + alto, fill=color, outline="", tags=tag)


# ------------------------------------------------------------------ personajes

PERSONAJES = {
    "mia": {"piel": "#f6cfae", "pelo": "#6b4226", "largo": True, "ropa": "#9b6bf2",
            "pantalon": "#40619e", "zapato": "#ffffff", "nombre": "Mia"},
    "luna": {"piel": "#f6cfae", "pelo": "#f9d65c", "largo": True, "ropa": "#ff4fa3",
             "falda": "#ff8fc8", "zapato": "#ffd23f", "brilla": True, "nombre": "Luna Rivera"},
    "vic": {"piel": "#e9b88f", "pelo": "#3d3d3d", "largo": False, "ropa": "#9a8566",
            "pantalon": "#45434f", "zapato": "#2b2b2b", "sombrero": "#4a3b2a", "camara": True,
            "nombre": "Vic Flash"},
    "sofi": {"piel": "#8d5a3b", "pelo": "#2a1a14", "largo": True, "ropa": "#2ec4b6",
             "pantalon": "#f7f3e9", "zapato": "#ff6b6b", "diadema": "#ffd23f", "nombre": "Sofi"},
    "guardia": {"piel": "#c98e63", "pelo": "#1f1f1f", "largo": False, "ropa": "#23233a",
                "pantalon": "#23233a", "zapato": "#111111", "lentes": True, "nombre": "Guardia"},
    "beto": {"piel": "#f0c09a", "pelo": "#7a7a7a", "largo": False, "ropa": "#ffffff",
             "pantalon": "#5a7fb8", "zapato": "#6b4226", "gorro": True, "nombre": "Don Beto"},
    "rayo": {"piel": "#d9a37a", "pelo": "#ffe08a", "largo": False, "ropa": "#ff9f1c",
             "pantalon": "#1d7fa8", "zapato": "#f4e3c1", "nombre": "Rayo"},
}

COLORES_FANS = ["#ff6b6b", "#4dabf7", "#51cf66", "#fcc419", "#cc5de8", "#20c997"]
PELOS_FANS = ["#3b2a20", "#e8c170", "#1c1c1c", "#a0522d", "#6b4226", "#f4a261"]


def personaje(c, x, y, datos, tag, direccion="abajo", paso=0.0, escala=1.0, extra=None):
    """
    Dibuja un personaje con los pies en (x, y).
    direccion: abajo, arriba, izquierda o derecha.  paso: fase de la caminata.
    extra: {"camara_arriba": True, "letrero": True, "brillo_fase": n}
    """
    extra = extra or {}
    u = escala
    piel = datos["piel"]
    borde = TINTA
    vaiven = math.sin(paso) * 4 * u
    lado = 0
    if direccion == "izquierda":
        lado = -1
    elif direccion == "derecha":
        lado = 1

    sombra_suelo(c, x, y, 17 * u, 5 * u, tag)

    cabeza_y = y - 60 * u
    # pelo largo de atras (se dibuja antes que el cuerpo)
    if datos.get("largo"):
        largo_hasta = y - 30 * u if datos.get("brilla") else y - 36 * u
        puntos = [x - 17 * u, cabeza_y, x - 19 * u, largo_hasta, x - 6 * u, largo_hasta + 4 * u,
                  x + 6 * u, largo_hasta + 4 * u, x + 19 * u, largo_hasta, x + 17 * u, cabeza_y]
        c.create_polygon(puntos, smooth=True, fill=oscuro(datos["pelo"], 0.08), outline=borde, width=1.5, tags=tag)

    # piernas
    piernas = datos.get("pantalon", piel)
    izq = max(0, vaiven) if lado == 0 else 0
    der = max(0, -vaiven) if lado == 0 else 0
    dx_izq = -vaiven * 0.6 * abs(lado)
    dx_der = vaiven * 0.6 * abs(lado)
    rect_redondo(c, x - 8 * u + dx_izq, y - 22 * u, x - 1 * u + dx_izq, y - 3 * u - izq, 3 * u, tag,
                 fill=piernas, outline=borde, width=1.5)
    rect_redondo(c, x + 1 * u + dx_der, y - 22 * u, x + 8 * u + dx_der, y - 3 * u - der, 3 * u, tag,
                 fill=piernas, outline=borde, width=1.5)
    zapato = datos.get("zapato", "#333333")
    c.create_oval(x - 10 * u + dx_izq, y - 7 * u - izq, x - 0 * u + dx_izq, y - izq, fill=zapato, outline=borde, width=1.5, tags=tag)
    c.create_oval(x + 0 * u + dx_der, y - 7 * u - der, x + 10 * u + dx_der, y - der, fill=zapato, outline=borde, width=1.5, tags=tag)

    # cuerpo
    ropa = datos["ropa"]
    if datos.get("falda"):
        falda = [x - 10 * u, y - 42 * u, x + 10 * u, y - 42 * u, x + 19 * u, y - 16 * u, x - 19 * u, y - 16 * u]
        c.create_polygon(falda, fill=datos["falda"], outline=borde, width=1.5, tags=tag)
        rect_redondo(c, x - 11 * u, y - 46 * u, x + 11 * u, y - 26 * u, 6 * u, tag, fill=ropa, outline=borde, width=1.5)
    elif datos.get("camara"):
        # gabardina larga
        abrigo = [x - 13 * u, y - 44 * u, x + 13 * u, y - 44 * u, x + 16 * u, y - 13 * u, x - 16 * u, y - 13 * u]
        c.create_polygon(abrigo, fill=ropa, outline=borde, width=1.5, tags=tag)
        c.create_line(x, y - 44 * u, x, y - 14 * u, fill=oscuro(ropa, 0.3), width=1.5, tags=tag)
    else:
        rect_redondo(c, x - 12 * u, y - 45 * u, x + 12 * u, y - 18 * u, 7 * u, tag, fill=ropa, outline=borde, width=1.5)
        if datos is PERSONAJES["mia"]:
            # bolsillo de la sudadera y cordones
            rect_redondo(c, x - 7 * u, y - 29 * u, x + 7 * u, y - 21 * u, 3 * u, tag, fill=oscuro(ropa, 0.12), outline="")
            c.create_line(x - 3 * u, y - 44 * u, x - 3 * u, y - 37 * u, fill="#ffffff", width=1.5, tags=tag)
            c.create_line(x + 3 * u, y - 44 * u, x + 3 * u, y - 37 * u, fill="#ffffff", width=1.5, tags=tag)
        if datos.get("lentes") and lado == 0:
            c.create_line(x, y - 45 * u, x, y - 20 * u, fill="#ffffff", width=1, tags=tag)
            c.create_polygon(x - 2 * u, y - 44 * u, x + 2 * u, y - 44 * u, x, y - 34 * u, fill=ROSA, outline="", tags=tag)

    # brazos
    brazo_d = -vaiven if lado == 0 else 0
    for signo in (-1, 1):
        bx = x + signo * 14 * u
        by = y - 32 * u + (brazo_d * signo * 0.6)
        color_brazo = ropa if not datos.get("falda") else piel
        rect_redondo(c, bx - 4 * u, by - 12 * u, bx + 4 * u, by + 6 * u, 4 * u, tag, fill=color_brazo, outline=borde, width=1.5)
        c.create_oval(bx - 3.5 * u, by + 3 * u, bx + 3.5 * u, by + 9 * u, fill=piel, outline=borde, width=1.5, tags=tag)

    # cabeza
    c.create_oval(x - 16 * u, cabeza_y - 16 * u, x + 16 * u, cabeza_y + 15 * u, fill=piel, outline=borde, width=1.5, tags=tag)

    # cara
    if direccion != "arriba" and not (datos.get("camara") and extra.get("camara_arriba")):
        ojo_y = cabeza_y + 2 * u
        posiciones = [-6, 6] if lado == 0 else [lado * 7]
        for ox in posiciones:
            ex = x + ox * u
            if datos.get("lentes"):
                continue
            c.create_oval(ex - 2.6 * u, ojo_y - 3.6 * u, ex + 2.6 * u, ojo_y + 3.6 * u, fill="#2b1b2f", outline="", tags=tag)
            c.create_oval(ex - 1.2 * u, ojo_y - 2.6 * u, ex + 0.6 * u, ojo_y - 0.8 * u, fill="#ffffff", outline="", tags=tag)
        if datos.get("lentes"):
            c.create_rectangle(x - 12 * u, ojo_y - 4 * u, x + 12 * u, ojo_y + 3 * u, fill="#111111", outline="", tags=tag)
        if lado == 0:
            for ox in (-10, 10):
                c.create_oval(x + ox * u - 3 * u, ojo_y + 4 * u, x + ox * u + 3 * u, ojo_y + 7 * u, fill="#ff9fb8", outline="", tags=tag)
            c.create_arc(x - 4 * u, ojo_y + 3 * u, x + 4 * u, ojo_y + 9 * u, start=200, extent=140,
                         style="arc", outline="#8a3a4a", width=1.5, tags=tag)

    # pelo de arriba / fleco
    pelo = datos["pelo"]
    if direccion == "arriba":
        c.create_oval(x - 16.5 * u, cabeza_y - 17 * u, x + 16.5 * u, cabeza_y + 14 * u, fill=pelo, outline=borde, width=1.5, tags=tag)
    else:
        c.create_arc(x - 17 * u, cabeza_y - 18 * u, x + 17 * u, cabeza_y + 12 * u, start=0, extent=180,
                     style="chord", fill=pelo, outline=borde, width=1.5, tags=tag)
        if datos.get("largo"):
            # mechones a los lados de la cara
            for signo in (-1, 1):
                if lado == -signo:
                    continue
                c.create_polygon(x + signo * 16 * u, cabeza_y - 4 * u, x + signo * 17.5 * u, cabeza_y + 12 * u,
                                 x + signo * 11 * u, cabeza_y + 2 * u, smooth=True, fill=pelo, outline="", tags=tag)
        # mechon del fleco
        fx = x + lado * 5 * u
        c.create_polygon(fx - 9 * u, cabeza_y - 4 * u, fx - 2 * u, cabeza_y - 9 * u, fx + 6 * u, cabeza_y - 2 * u,
                         fx + 4 * u, cabeza_y - 10 * u, smooth=True, fill=oscuro(pelo, 0.12), outline="", tags=tag)

    # accesorios
    if datos.get("sombrero"):
        c.create_oval(x - 22 * u, cabeza_y - 13 * u, x + 22 * u, cabeza_y - 5 * u, fill=datos["sombrero"], outline=borde, width=1.5, tags=tag)
        rect_redondo(c, x - 13 * u, cabeza_y - 26 * u, x + 13 * u, cabeza_y - 9 * u, 5 * u, tag,
                     fill=datos["sombrero"], outline=borde, width=1.5)
        c.create_rectangle(x - 13 * u, cabeza_y - 14 * u, x + 13 * u, cabeza_y - 11 * u, fill="#c0392b", outline="", tags=tag)
    if datos.get("gorro"):
        c.create_oval(x - 14 * u, cabeza_y - 34 * u, x + 14 * u, cabeza_y - 14 * u, fill="#ffffff", outline=borde, width=1.5, tags=tag)
        c.create_rectangle(x - 12 * u, cabeza_y - 20 * u, x + 12 * u, cabeza_y - 11 * u, fill="#ffffff", outline=borde, width=1.5, tags=tag)
    if datos.get("diadema") and direccion != "arriba":
        c.create_arc(x - 16 * u, cabeza_y - 17 * u, x + 16 * u, cabeza_y + 10 * u, start=30, extent=120,
                     style="arc", outline=datos["diadema"], width=3 * u, tags=tag)
    if datos.get("lentes") and direccion != "arriba":
        c.create_line(x + 15 * u, cabeza_y, x + 18 * u, cabeza_y + 10 * u, fill="#111111", width=1.5, tags=tag)
    if datos.get("brilla"):
        estrella(c, x + (10 if lado >= 0 else -10) * u, cabeza_y - 10 * u, 6 * u, tag, relleno=DORADO, borde=TINTA)
        fase = extra.get("brillo_fase", 0)
        for i in range(3):
            angulo = fase * 0.07 + i * 2.1
            radio = 30 * u
            tam = (2.5 + 2 * abs(math.sin(fase * 0.15 + i))) * u
            brillo(c, x + math.cos(angulo) * radio, y - 38 * u + math.sin(angulo) * radio * 0.8, tam, tag, color="#fff4b8")
        # lentejuelas
        for i in range(4):
            c.create_oval(x - 9 * u + i * 6 * u, y - 37 * u, x - 7 * u + i * 6 * u, y - 35 * u, fill="#ffffff", outline="", tags=tag)

    # camara de Vic (al final para que quede enfrente de la cara cuando toma fotos)
    if datos.get("camara") and direccion != "arriba":
        arriba = extra.get("camara_arriba")
        cy = cabeza_y + 4 * u if arriba else y - 34 * u
        cx = x + lado * 10 * u
        rect_redondo(c, cx - 11 * u, cy - 7 * u, cx + 11 * u, cy + 7 * u, 3 * u, tag, fill="#2d2d36", outline=borde, width=1.5)
        c.create_oval(cx - 5 * u, cy - 5 * u, cx + 5 * u, cy + 5 * u, fill="#7fd0ff", outline="#111111", width=2, tags=tag)
        c.create_rectangle(cx + 4 * u, cy - 10 * u, cx + 9 * u, cy - 7 * u, fill="#dddddd", outline="", tags=tag)

    if extra.get("letrero"):
        lx, ly = x + 14 * u, y - 96 * u
        c.create_line(lx, ly + 14 * u, lx, y - 36 * u, fill="#8b5a2b", width=2, tags=tag)
        rect_redondo(c, lx - 20 * u, ly - 10 * u, lx + 20 * u, ly + 14 * u, 4 * u, tag, fill="#ffffff", outline=borde, width=1.5)
        corazon(c, lx, ly + 2 * u, 7 * u, tag, relleno=extra.get("color_letrero", ROSA))


def globo_texto(c, x, y, texto, tag, color=CREMA, borde=TINTA, color_texto=TINTA, tam=10):
    """Globito de dialogo pequeno arriba de un personaje."""
    ancho = max(40, len(texto) * tam * 0.62 + 16)
    rect_redondo(c, x - ancho / 2, y - 26, x + ancho / 2, y, 8, tag, fill=color, outline=borde, width=1.5)
    c.create_polygon(x - 6, y - 1, x + 6, y - 1, x, y + 8, fill=color, outline="", tags=tag)
    c.create_line(x - 6, y, x, y + 8, x + 6, y, fill=borde, width=1.5, tags=tag)
    c.create_text(x, y - 13, text=texto, font=(FUENTE, -round(tam * 4 / 3), "bold"), fill=color_texto, tags=tag)


# ------------------------------------------------------------------ objetos

def objeto(c, nombre, x, y, tag, escala=1.0):
    """Dibuja el icono de un objeto centrado en (x, y)."""
    u = escala
    if nombre == "Peluca Dorada":
        c.create_oval(x - 16 * u, y - 15 * u, x + 16 * u, y + 9 * u, fill="#f9d65c", outline=TINTA, width=1.5, tags=tag)
        for i in range(5):
            bx = x - 16 * u + i * 8 * u
            c.create_oval(bx - 4 * u, y + 2 * u, bx + 5 * u, y + 15 * u, fill="#f4c430", outline=TINTA, width=1, tags=tag)
        c.create_arc(x - 11 * u, y - 10 * u, x + 11 * u, y + 6 * u, start=20, extent=140, style="arc", outline="#fff1a8", width=2, tags=tag)
        estrella(c, x + 9 * u, y - 10 * u, 5 * u, tag, relleno=ROSA, borde=TINTA)
    elif nombre == "Gafas de sol":
        for signo in (-1, 1):
            c.create_oval(x + signo * 10 * u - 8 * u, y - 7 * u, x + signo * 10 * u + 8 * u, y + 7 * u,
                          fill="#2b2140", outline=ROSA, width=2.5 * u, tags=tag)
            c.create_line(x + signo * 10 * u - 3 * u, y - 3 * u, x + signo * 10 * u + 1 * u, y - 5 * u, fill="#9d7bff", width=2, tags=tag)
        c.create_line(x - 3 * u, y - 2 * u, x + 3 * u, y - 2 * u, fill=ROSA, width=2.5 * u, tags=tag)
    elif nombre == "Pase backstage":
        c.create_line(x - 8 * u, y - 18 * u, x, y - 10 * u, x + 8 * u, y - 18 * u, fill=MORADO, width=2.5, tags=tag)
        rect_redondo(c, x - 12 * u, y - 11 * u, x + 12 * u, y + 15 * u, 3 * u, tag, fill="#ffffff", outline=TINTA, width=1.5)
        c.create_rectangle(x - 12 * u, y - 4 * u, x + 12 * u, y + 5 * u, fill=ROSA, outline="", tags=tag)
        c.create_text(x, y + 0.5 * u, text="VIP", font=(FUENTE, -max(8, round(9 * u)), "bold"), fill="#ffffff", tags=tag)
        estrella(c, x, y + 10 * u, 3 * u, tag)
    elif nombre == "Estuche de maquillaje":
        rect_redondo(c, x - 15 * u, y - 9 * u, x + 15 * u, y + 11 * u, 5 * u, tag, fill="#ff8fc8", outline=TINTA, width=1.5)
        c.create_line(x - 15 * u, y - 1 * u, x + 15 * u, y - 1 * u, fill=oscuro("#ff8fc8", 0.25), width=1.5, tags=tag)
        c.create_oval(x - 3 * u, y - 4 * u, x + 3 * u, y + 2 * u, fill=DORADO, outline=TINTA, width=1, tags=tag)
        corazon(c, x + 8 * u, y + 6 * u, 3 * u, tag, relleno="#ffffff")
    elif nombre == "Cable de micrófono":
        for i in range(3):
            r = (6 + i * 4) * u
            c.create_oval(x - r, y - r * 0.75, x + r, y + r * 0.75, outline="#2d2d36", width=2.5, tags=tag)
        c.create_line(x + 14 * u, y, x + 18 * u, y + 8 * u, fill="#2d2d36", width=2.5, tags=tag)
        c.create_rectangle(x + 16 * u, y + 7 * u, x + 21 * u, y + 13 * u, fill="#c0c0c8", outline=TINTA, tags=tag)
    elif nombre == "Micrófono de Luna":
        c.create_polygon(x - 4 * u, y - 2 * u, x + 4 * u, y - 2 * u, x + 2.5 * u, y + 17 * u, x - 2.5 * u, y + 17 * u,
                         fill=ROSA, outline=TINTA, width=1.5, tags=tag)
        c.create_oval(x - 8 * u, y - 17 * u, x + 8 * u, y - 1 * u, fill="#d8d8e8", outline=TINTA, width=1.5, tags=tag)
        for i in range(3):
            c.create_line(x - 6 * u, y - 13 * u + i * 4 * u, x + 6 * u, y - 13 * u + i * 4 * u, fill="#9a9ab0", width=1, tags=tag)
        brillo(c, x - 3 * u, y - 13 * u, 3 * u, tag)
    else:
        estrella(c, x, y, 12 * u, tag)


def objeto_en_suelo(c, nombre, x, y, tiempo, tag):
    """Objeto flotando con un aura que pulsa, para que se note que se puede recoger."""
    pulso = (math.sin(tiempo * 0.12) + 1) / 2
    flota = math.sin(tiempo * 0.1) * 4
    sombra_suelo(c, x, y + 14, 14 - pulso * 3, 4, tag)
    r = 24 + pulso * 5
    c.create_oval(x - r, y - r - 12 + flota, x + r, y + r - 12 + flota, outline=mezclar(DORADO, "#ffffff", pulso), width=2, tags=tag)
    objeto(c, nombre, x, y - 12 + flota, tag)
    brillo(c, x + 18, y - 30 + flota, 3 + pulso * 3, tag, color="#fff4b8")


def cofre(c, x, y, abierto, tag):
    sombra_suelo(c, x, y + 2, 30, 7, tag)
    madera = "#c06c84"
    rect_redondo(c, x - 28, y - 30, x + 28, y, 4, tag, fill=madera, outline=TINTA, width=2)
    c.create_rectangle(x - 28, y - 18, x + 28, y - 14, fill=DORADO, outline="", tags=tag)
    if abierto:
        c.create_polygon(x - 28, y - 30, x + 28, y - 30, x + 24, y - 50, x - 24, y - 50,
                         fill=oscuro(madera, 0.2), outline=TINTA, width=2, tags=tag)
        c.create_rectangle(x - 24, y - 30, x + 24, y - 25, fill="#4a1d3a", outline="", tags=tag)
    else:
        c.create_arc(x - 28, y - 46, x + 28, y - 14, start=0, extent=180, style="chord",
                     fill=claro(madera, 0.1), outline=TINTA, width=2, tags=tag)
        c.create_rectangle(x - 5, y - 26, x + 5, y - 16, fill=DORADO, outline=TINTA, width=1.5, tags=tag)


def candado(c, x, y, tag, escala=1.0, color="#bfa2db"):
    u = escala
    c.create_arc(x - 6 * u, y - 14 * u, x + 6 * u, y - 2 * u, start=0, extent=180, style="arc", outline=color, width=3 * u, tags=tag)
    rect_redondo(c, x - 9 * u, y - 6 * u, x + 9 * u, y + 8 * u, 3 * u, tag, fill=color, outline="")
    c.create_oval(x - 2 * u, y - 1 * u, x + 2 * u, y + 3 * u, fill=MORADO_OSCURO, outline="", tags=tag)


def estrellita(c, x, y, tiempo, tag, escala=1.0):
    """Estrellita, la estrella con carita que acompana a Mia y le da pistas."""
    u = escala
    pulso = (math.sin(tiempo * 0.2) + 1) / 2
    r = (16 + pulso * 3) * u
    c.create_oval(x - r, y - r, x + r, y + r, fill="#fff6c9", outline="", tags=tag)
    # brillitos que giran alrededor
    for i in range(3):
        angulo = tiempo * 0.09 + i * 2.1
        brillo(c, x + math.cos(angulo) * 20 * u, y + math.sin(angulo) * 14 * u, (2 + pulso * 2) * u, tag, color="#ffe066")
    estrella(c, x, y, 13 * u, tag, relleno=DORADO, borde=TINTA, interior=0.52, giro=math.sin(tiempo * 0.1) * 0.15)
    c.create_oval(x - 4 * u, y - 3 * u, x - 1.5 * u, y + 1 * u, fill=TINTA, outline="", tags=tag)
    c.create_oval(x + 1.5 * u, y - 3 * u, x + 4 * u, y + 1 * u, fill=TINTA, outline="", tags=tag)
    c.create_oval(x - 7 * u, y + 1 * u, x - 4 * u, y + 3 * u, fill="#ff9fb8", outline="", tags=tag)
    c.create_oval(x + 4 * u, y + 1 * u, x + 7 * u, y + 3 * u, fill="#ff9fb8", outline="", tags=tag)
    c.create_arc(x - 2.5 * u, y, x + 2.5 * u, y + 4 * u, start=200, extent=140, style="arc", outline=TINTA, width=1, tags=tag)
