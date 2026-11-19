"""
lienzo.py - Hace que el juego quepa en cualquier pantalla.

Todo el juego se dibuja como si la ventana midiera 1000 x 680. Esta clase se
pone entre el juego y el Canvas de tkinter: antes de dibujar cada figura
multiplica sus coordenadas, el grosor de las lineas y el tamano de la letra
por una 'escala', y la mueve para que quede centrada.
Asi en una laptop chica la ventana se hace mas pequena, y con F11 llena toda
la pantalla, sin cambiar nada del resto del codigo.
"""

import tkinter as tk


class Lienzo:
    def __init__(self, ventana, ancho, alto, fondo):
        self.ancho_base = ancho
        self.alto_base = alto
        self.escala = 1.0
        self.dx = 0
        self.dy = 0
        self.ancho_real = ancho
        self.alto_real = alto
        self.canvas = tk.Canvas(ventana, width=ancho, height=alto, bg=fondo, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

    def ajustar(self, ancho_disponible, alto_disponible):
        """Calcula la escala para que el dibujo quepa en el espacio disponible, centrado."""
        self.ancho_real = ancho_disponible
        self.alto_real = alto_disponible
        self.escala = min(ancho_disponible / self.ancho_base, alto_disponible / self.alto_base)
        self.dx = (ancho_disponible - self.ancho_base * self.escala) / 2
        self.dy = (alto_disponible - self.alto_base * self.escala) / 2

    # ---------------------------------------------------------- conversiones

    def _puntos(self, coordenadas):
        if len(coordenadas) == 1 and isinstance(coordenadas[0], (list, tuple)):
            coordenadas = coordenadas[0]
        resultado = []
        for i, valor in enumerate(coordenadas):
            if i % 2 == 0:
                resultado.append(valor * self.escala + self.dx)
            else:
                resultado.append(valor * self.escala + self.dy)
        return resultado

    def _opciones(self, opciones, es_texto=False):
        if "width" in opciones and opciones["width"]:
            if es_texto:
                opciones["width"] = opciones["width"] * self.escala   # ancho para partir el texto
            else:
                opciones["width"] = max(1, opciones["width"] * self.escala)
        if "font" in opciones:
            familia, tam = opciones["font"][0], opciones["font"][1]
            resto = tuple(opciones["font"][2:])
            pixeles = max(7, round(abs(tam) * self.escala))
            opciones["font"] = (familia, -pixeles) + resto
        return opciones

    # ---------------------------------------------------------- figuras

    def create_rectangle(self, *coordenadas, **opciones):
        return self.canvas.create_rectangle(self._puntos(coordenadas), **self._opciones(opciones))

    def create_oval(self, *coordenadas, **opciones):
        return self.canvas.create_oval(self._puntos(coordenadas), **self._opciones(opciones))

    def create_polygon(self, *coordenadas, **opciones):
        return self.canvas.create_polygon(self._puntos(coordenadas), **self._opciones(opciones))

    def create_line(self, *coordenadas, **opciones):
        return self.canvas.create_line(self._puntos(coordenadas), **self._opciones(opciones))

    def create_arc(self, *coordenadas, **opciones):
        return self.canvas.create_arc(self._puntos(coordenadas), **self._opciones(opciones))

    def create_text(self, *coordenadas, **opciones):
        return self.canvas.create_text(self._puntos(coordenadas), **self._opciones(opciones, es_texto=True))

    def delete(self, etiqueta):
        self.canvas.delete(etiqueta)

    def tag_raise(self, etiqueta):
        self.canvas.tag_raise(etiqueta)

    def tag_lower(self, etiqueta):
        self.canvas.tag_lower(etiqueta)
