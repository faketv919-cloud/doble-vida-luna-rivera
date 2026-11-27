"""
main.py - Doble Vida: Luna Rivera (Checkpoint 3).

Archivo central: abre la ventana, lee el teclado y une todas las estructuras:
    inventario.py -> LISTA ordenada + BUSQUEDA BINARIA  objetos de Mia (barra de abajo)
    combate.py    -> COLA de turnos  duelo contra Vic Flash
    ranking.py    -> ORDENAMIENTO    ranking de fama al terminar
    historial.py  -> PILA       historial de acciones: Z deshace (viene del CP2)
    eventos.py    -> COLAS      eventos del mapa (CP2), dialogos y fila de fans
    mazmorra.py   -> RECURSION  genera el backstage del estadio (CP2)
    grafo.py      -> GRAFO      clase generica con BFS y DFS
    mundo.py      -> el mapa de Bahia Estelar hecho con la clase Grafo
    misiones.py   -> ARBOL      misiones que se desbloquean, con 3 recorridos
    vic.py        -> ARBOL DE DECISION  lo que hace Vic Flash
    estados.py    -> DICCIONARIO  estado del mundo (puertas, cofre, objetos...)

Ejecutar:  python main.py            (el juego)
           python main.py consola    (menu de texto para probar las estructuras)
"""

import math
import random
import sys

try:
    import tkinter as tk
    from lienzo import Lienzo
except ImportError:          # Python sin tkinter: se usa el menu de consola
    tk = None

import consola
import escenas as esc
import graficos as g
import pantallas
from consejos import aviso_peligro, pasos_mision, plural
from estados import crear_estado_mundo, eliminar_clave, salas_bloqueadas, texto_clave
from eventos import (EVENTOS_INICIALES, atender_fan, crear_cola, crear_cola_eventos, crear_fila_fans,
                     devolver_evento, encolar_dialogo, procesar_evento, siguiente_dialogo)
from historial import deshacer_multiples, deshacer_ultima, registrar_accion
import combate
import ranking
from inventario import agregar_objeto, busqueda_binaria, quitar_objeto, tiene_objeto
from misiones import bitacora, buscar_mision, completar_mision, crear_arbol_misiones, misiones_disponibles
from mundo import SALAS_CON_CANDADO, crear_mundo, puerta_hacia
from vic import CARGAR, ESCONDERSE, FOTOS, IGNORAR, PATRULLAR, RASTREAR, SEGUIR, crear_arbol_vic, decidir

# Para que los acentos y simbolos se impriman bien aunque la salida vaya a un archivo en Windows.
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass

CUADRO_MS = 33           # cada cuanto se actualiza el juego (unos 30 cuadros por segundo)
VELOCIDAD_MIA = 5
FANS = [("Ana", "#ff6b6b"), ("Leo", "#4dabf7"), ("Mari", "#51cf66"), ("Toño", "#fcc419"), ("Vale", "#cc5de8")]
FILA_X, FILA_Y, FILA_ESPACIO = 520, 362, 64
AUTOGRAFOS_NECESARIOS = 3
SALAS_PROHIBIDAS_VIC = ["Casa de Mia", "Escenario"]
SALA_CARGADOR = "Centro Comercial"
SEGUNDOS_PISTA = 20


def registrar(etiqueta, texto):
    """Escribe en la terminal de VS Code lo que hace cada estructura (sirve de evidencia)."""
    print(f"[{etiqueta}] {texto}")


class Juego:
    def __init__(self, ventana):
        self.ventana = ventana
        # self.c dibuja como si la ventana midiera 1000 x 680 y lo ajusta al tamano real
        self.c = Lienzo(ventana, esc.ANCHO, esc.ALTO, "#12062b")
        self.pantalla_completa = False
        self.tamano_inicial()
        self.c.canvas.bind("<Configure>", self.al_cambiar_tamano)
        ventana.bind("<KeyPress>", self.al_presionar)
        ventana.bind("<KeyRelease>", self.al_soltar)
        self.teclas = set()
        self.tiempo = 0
        self.pantalla = None
        self.ir_a_titulo()
        self.ciclo()

    # ------------------------------------------------------------ tamano de la ventana

    def tamano_inicial(self):
        """Hace la ventana tan grande como quepa en la pantalla (dejando la barra de tareas)."""
        ancho_pantalla = self.ventana.winfo_screenwidth()
        alto_pantalla = self.ventana.winfo_screenheight()
        escala = min(1.0, ancho_pantalla * 0.95 / esc.ANCHO, (alto_pantalla - 110) / esc.ALTO)
        ancho = round(esc.ANCHO * escala)
        alto = round(esc.ALTO * escala)
        x = (ancho_pantalla - ancho) // 2
        y = max(0, (alto_pantalla - alto - 80) // 2)
        self.ventana.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.c.canvas.config(width=ancho, height=alto)
        self.c.ajustar(ancho, alto)

    def al_cambiar_tamano(self, evento):
        """Cuando la ventana cambia de tamano (maximizar o F11) se vuelve a calcular la escala."""
        if evento.width < 50 or evento.height < 50:
            return
        if (evento.width, evento.height) == (self.c.ancho_real, self.c.alto_real):
            return
        self.c.ajustar(evento.width, evento.height)
        self.redibujar_pantalla()

    def cambiar_pantalla_completa(self):
        self.pantalla_completa = not self.pantalla_completa
        self.ventana.attributes("-fullscreen", self.pantalla_completa)

    def redibujar_pantalla(self):
        """Vuelve a dibujar el fondo de la pantalla actual con la escala nueva."""
        self.c.delete("all")
        if self.pantalla == "titulo":
            pantallas.fondo_titulo(self.c)
        elif self.pantalla == "juego":
            self.redibujar_fondo()
        elif self.pantalla == "victoria":
            pantallas.fondo_victoria(self.c)
        elif self.pantalla == "derrota":
            pantallas.fondo_derrota(self.c)

    # ------------------------------------------------------------ pantallas

    def ir_a_titulo(self):
        self.pantalla = "titulo"
        self.c.delete("all")
        pantallas.fondo_titulo(self.c)

    def nueva_partida(self):
        """Crea todas las estructuras de datos desde cero."""
        self.grafo, self.puertas, objetos, self.backstage = crear_mundo()
        self.estado = crear_estado_mundo(objetos)
        self.misiones = crear_arbol_misiones()
        self.arbol_vic = crear_arbol_vic()
        self.inventario = []
        self.historial = []
        self.eventos = crear_cola_eventos(EVENTOS_INICIALES)
        self.ruta_es_alternativa = False
        self.dialogos = crear_cola()
        self.dialogo = None
        self.fila = crear_fila_fans(FANS)
        for i, fan in enumerate(self.fila):
            fan["pelo"] = g.PELOS_FANS[i % len(g.PELOS_FANS)]
            fan["x"] = FILA_X + i * FILA_ESPACIO + 300
            fan["y"] = FILA_Y
        self.fans_saliendo = []
        self.mia = {"x": 380, "y": 430, "dir": "abajo", "paso": 0.0}
        self.vic = {"x": 500, "y": 400, "dir": "abajo", "paso": 0.0, "decision": PATRULLAR, "camino": [],
                    "reloj": 0, "aturdido": 0, "destino": None, "anterior": None, "vista": None}
        self.sala = None
        self.overlay = None
        self.transicion = None
        self.avisos = []
        self.chispas = []
        self.invulnerable = 0
        self.flash = 0
        self.duelo = None
        self.ranking_info = None
        self.guia = {"x": 340, "y": 350}
        self.burbuja = None
        self.ultimo_progreso = self.tiempo
        self.peligro_anterior = None
        self.indice_objetivo = 0
        self.inicio = self.tiempo
        self.ultima_clave = ("mia", "forma")
        self.pantalla = "juego"
        self.c.delete("all")
        registrar("GRAFO", f"Mapa con {self.grafo.cantidad_vertices()} salas. Lista de adyacencia de la Plaza: {self.grafo.vecinos('Plaza Estelar')}")
        registrar("RECURSION", f"Backstage generado: objetos escondidos en {list(objetos.keys())}")
        self.entrar_sala("Casa de Mia", None)
        self.decir("Mia", "¡Hoy es el concierto de Luna Rivera en el Estadio Central! Y nadie sabe que Luna... soy yo.")
        self.decir("Mia", "Perdí mi Peluca Dorada en el backstage. Tengo que llegar sin que Vic Flash me descubra.")
        self.decir("Estrellita", "¡Hola, Mia! Soy Estrellita y voy contigo. Si no sabes a dónde ir, presiona F y te digo.")
        self.decir("Estrellita", "Muévete con las flechas o WASD. E sirve para hablar, abrir y recoger. Sigue la estrella dorada.")

    def terminar(self, gano):
        self.pantalla = "victoria" if gano else "derrota"
        self.segundos = (self.tiempo - self.inicio) // 30
        self.duelo = None
        self.guardar_en_ranking(gano)
        self.c.delete("all")
        if gano:
            registrar("FIN", "Luna Rivera salió al escenario. ¡Victoria!")
            pantallas.fondo_victoria(self.c)
        else:
            registrar("FIN", "Vic Flash descubrió el secreto.")
            pantallas.fondo_derrota(self.c)

    def guardar_en_ranking(self, gano):
        """Agrega esta partida al ranking (ordenamiento por insercion) y lo guarda."""
        partidas, aviso = ranking.cargar_ranking()
        nombre = "Partida " + str(len(partidas) + 1)
        fama = pantallas.fama_total(self)
        ordenado, posicion, comparaciones = ranking.agregar_partida(partidas, nombre, fama, self.segundos, gano)
        guardado, mensaje = ranking.guardar_ranking(ordenado)
        self.ranking_info = {"lista": ordenado[:ranking.MOSTRAR], "posicion": posicion, "nombre": nombre,
                             "comparaciones": comparaciones, "total": len(ordenado),
                             "mensaje": aviso if guardado else mensaje}
        registrar("ORDENAMIENTO", f"insercion: '{nombre}' ({fama} de fama) quedo en el lugar {posicion} de "
                                  f"{len(ordenado)} con {comparaciones} comparaciones")

    # ------------------------------------------------------------ teclado

    def al_presionar(self, evento):
        tecla = evento.keysym.lower()
        if tecla == "f11":
            self.cambiar_pantalla_completa()
            return
        self.teclas.add(tecla)
        if self.pantalla == "titulo":
            if tecla in ("return", "space"):
                self.nueva_partida()
            return
        if self.pantalla in ("victoria", "derrota"):
            if tecla in ("r", "return"):
                self.nueva_partida()
            elif tecla == "escape":
                self.ir_a_titulo()
            return
        if self.transicion is not None:
            return
        if self.duelo is not None:
            self.tecla_duelo(tecla)
            return
        if self.dialogo is not None:
            if tecla in ("space", "return", "e"):
                self.avanzar_dialogo()
            return
        paneles = {"m": "mapa", "q": "misiones", "h": "estado", "v": "vic", "escape": "ayuda"}
        if tecla in paneles:
            nuevo = paneles[tecla]
            self.overlay = None if self.overlay == nuevo else nuevo
            if self.overlay == "mapa":
                self.registrar_mapa()
            elif self.overlay == "misiones":
                registrar("ARBOL", "bitacora en preorden:\n" + "\n".join(bitacora(self.misiones)))
            return
        if self.overlay is not None:
            if tecla in ("space", "return"):
                self.overlay = None
            return
        if tecla == "e":
            self.interactuar()
        elif tecla == "t":
            self.transformarse()
        elif tecla == "z":
            self.deshacer(1)
        elif tecla == "x":
            self.deshacer(3)
        elif tecla == "f":
            self.pedir_ayuda()
        elif tecla == "tab":
            self.indice_objetivo += 1
            return "break"      # para que Tab no mueva el foco de la ventana

    def al_soltar(self, evento):
        self.teclas.discard(evento.keysym.lower())

    # ------------------------------------------------------------ ciclo principal

    def ciclo(self):
        self.tiempo += 1
        try:
            if self.pantalla == "juego":
                self.actualizar()
                self.dibujar_juego()
            elif self.pantalla == "titulo":
                pantallas.animar_titulo(self.c, self.tiempo)
            elif self.pantalla == "victoria":
                pantallas.animar_victoria(self.c, self.tiempo, self)
            elif self.pantalla == "derrota":
                pantallas.animar_derrota(self.c, self.tiempo, self)
        except Exception as error:
            # el juego no se cierra: muestra el problema y sigue con el siguiente cuadro
            registrar("ERROR", f"{type(error).__name__}: {error}")
            if self.pantalla == "juego":
                self.avisar("Algo salió mal, pero el juego sigue. Revisa la terminal.", "#ff6b6b")
        finally:
            # aunque algo falle, el juego sigue programando el siguiente cuadro
            self.ventana.after(CUADRO_MS, self.ciclo)

    def actualizar(self):
        if self.flash > 0:
            self.flash -= 1     # el destello blanco dura pocos cuadros aunque haya dialogo
        self.avisos = [a for a in self.avisos if self.tiempo - a["t"] < 110]
        if self.transicion is not None:
            self.transicion["t"] += 1
            if self.transicion["t"] == 9:
                destino, desde = self.transicion["destino"], self.transicion["desde"]
                if destino == "Escenario":
                    self.terminar(True)
                    return
                self.entrar_sala(destino, desde)
            if self.transicion is not None and self.transicion["t"] >= 18:
                self.transicion = None
            return
        if self.duelo is not None:
            self.avanzar_duelo()        # durante el duelo el mundo espera
            return
        if self.dialogo is None and self.dialogos:
            self.avanzar_dialogo()
        if self.dialogo is not None or self.overlay is not None:
            return
        self.mover_mia()
        self.mover_estrellita()
        self.actualizar_vic()
        self.actualizar_fans()
        if self.invulnerable > 0:
            self.invulnerable -= 1
        self.chispas = [ch for ch in self.chispas if self.tiempo - ch[2] < 24]

    # ------------------------------------------------------------ salas y puertas

    def entrar_sala(self, sala, desde):
        """Cambia de sala. 'desde' es la sala de donde viene (o None al iniciar)."""
        self.sala = sala
        self.escena = esc.ESCENAS[sala]
        if desde is not None:
            puerta = puerta_hacia(self.puertas, sala, desde)
            self.mia["x"], self.mia["y"] = esc.punto_entrada(puerta)
        if ("visitada", sala) not in self.estado:
            self.cambiar_estado(("visitada", sala), True)       # insercion de una clave nueva
        self.redibujar_fondo()
        if sala == "Plaza Estelar":
            self.intentar_mision("Salir de casa")
        elif sala == "Puerta de Servicio":
            self.intentar_mision("Entrar al backstage")
        if sala == self.estado.get(("vic", "sala")) and self.estado.get(("vic", "activo")):
            if self.distancia_mia(self.vic["x"], self.vic["y"]) < 160:
                self.vic["aturdido"] = 30
            self.avisar("¡Cuidado! Vic Flash está en esta sala.", "#ff6b6b")

    def redibujar_fondo(self):
        self.c.delete("fondo")
        g.sombra_actual = self.escena["sombra"]
        self.escena["dibujar"](self.c, "fondo")
        cerradas = salas_bloqueadas(self.estado, SALAS_CON_CANDADO)
        esc.dibujar_puertas(self.c, self.sala, self.puertas[self.sala], self.escena["exterior"],
                            self.escena["pared"], cerradas, "fondo")
        self.c.tag_lower("fondo")

    def cruzar_puerta(self, puerta):
        destino = puerta["destino"]
        if self.estado.get(("puerta", destino)) == "cerrada":
            if not self.abrir_candado(destino):
                return
        evento = procesar_evento(self.eventos)
        antes = self.aplicar_evento(evento)
        registrar_accion(self.historial, "mover", "→ " + destino,
                         {"desde": self.sala, "hacia": destino, "evento": evento, "antes": antes})
        registrar("PILA", f"push 'mover a {destino}' -> {len(self.historial)} acciones en el historial")
        self.iniciar_transicion(destino, self.sala)

    def aplicar_evento(self, evento):
        """
        Aplica el evento que salio de la cola. Devuelve {clave: valor anterior}
        para poder restaurar el diccionario si se deshace el movimiento.
        """
        if evento is None:
            return {}
        registrar("COLA", f"popleft evento: {evento['texto']} (quedan {len(self.eventos)})")
        self.avisar(evento["texto"], "#7fd0ff")
        clave = evento["clave"]
        if clave is None:
            return {}
        antes = {clave: self.estado.get(clave)}
        if isinstance(evento["cambio"], bool):
            nuevo = evento["cambio"]
        else:
            nuevo = max(0, self.estado.get(clave, 0) + evento["cambio"])
        self.cambiar_estado(clave, nuevo)
        return antes

    def iniciar_transicion(self, destino, desde):
        self.transicion = {"t": 0, "destino": destino, "desde": desde}
        self.teclas.clear()

    def abrir_candado(self, destino):
        """Revisa si se puede abrir una puerta con candado. Cambia el estado en el diccionario."""
        if destino == "Puerta de Servicio":
            indice, comparaciones = busqueda_binaria(self.inventario, "Pase backstage")
            registrar("BUSQUEDA", f"binaria 'Pase backstage' en {self.inventario}: {comparaciones} comparaciones")
            if indice is not None:
                self.avisar(f"Búsqueda binaria: encontraste el Pase en {comparaciones} comparaciones.", "#7fd0ff")
                self.cambiar_estado(("puerta", "Puerta de Servicio"), "abierta")
                self.avisar("Usaste el Pase backstage: la puerta se abrió.", g.DORADO)
                return True
            self.decir("Guardia", "Alto ahí. Esa puerta es solo para el personal. Sin pase no entras.")
            self.empujar_atras()
            return False
        faltan = []
        if self.estado.get(("mia", "forma")) != "Luna":
            faltan.append("ser Luna Rivera")
        if not tiene_objeto(self.inventario, "Micrófono de Luna"):
            faltan.append("el Micrófono de Luna")
        if self.estado.get(("fans", "firmados")) < AUTOGRAFOS_NECESARIOS:
            faltan.append(f"firmar {AUTOGRAFOS_NECESARIOS} autógrafos")
        if faltan:
            self.decir("Guardia", "Para subir al escenario te falta: " + ", ".join(faltan) + ".")
            self.empujar_atras()
            return False
        self.cambiar_estado(("puerta", "Escenario"), "abierta")
        self.intentar_mision("Salir al Escenario")
        return True

    def empujar_atras(self):
        self.mia["x"] = min(max(self.mia["x"], esc.PISO_X1 + 50), esc.PISO_X2 - 50)
        self.mia["y"] = min(max(self.mia["y"], esc.PISO_Y1 + 40), esc.PISO_Y2 - 40)
        self.teclas.clear()

    def deshacer(self, cantidad):
        """
        Z deshace la ultima accion y X las ultimas 3 (pila del Checkpoint 2).
        Que pasa con el estado del mundo al deshacer:
        - mover: Mia regresa a la sala anterior, el evento vuelve al frente de la
          cola y las claves del diccionario que cambio ese evento se restauran.
        - recoger: el objeto sale del inventario y se vuelve a insertar en el
          diccionario como objeto de su sala.
        - transformarse: la forma de Mia vuelve a la de antes.
        Lo que completa una mision, abre una puerta o firma un autografo no entra
        a la pila: ya paso en el mundo y no se deshace (el arbol no retrocede).
        Lo que hizo Vic por su cuenta tampoco.
        """
        if cantidad == 1:
            accion = deshacer_ultima(self.historial)
            acciones = [] if accion is None else [accion]
        else:
            acciones = deshacer_multiples(self.historial, cantidad)
        if not acciones:
            self.avisar("No hay acciones que deshacer: el historial está vacío.", "#bfa2db")
            registrar("PILA", "pop en pila vacia: no hay nada que deshacer")
            return
        sala, llegando_desde = self.sala, None
        for accion in acciones:
            datos = accion["datos"]
            if accion["tipo"] == "mover":
                devolver_evento(self.eventos, datos["evento"])
                for clave, valor in datos["antes"].items():
                    self.cambiar_estado(clave, valor)
                sala, llegando_desde = datos["desde"], datos["hacia"]
            elif accion["tipo"] == "recoger":
                quitar_objeto(self.inventario, datos["objeto"])
                self.cambiar_estado(("objeto", datos["sala"]), datos["objeto"])
            elif accion["tipo"] == "transformar":
                self.cambiar_estado(("mia", "forma"), datos["antes"])
            registrar("PILA", f"pop -> deshace '{accion['descripcion']}'. Quedan {len(self.historial)}")
        texto = acciones[0]["descripcion"] if len(acciones) == 1 else f"{len(acciones)} acciones"
        self.avisar("Deshiciste: " + texto, "#bfa2db")
        if llegando_desde is not None and sala != self.sala:
            self.iniciar_transicion(sala, llegando_desde)

    # ------------------------------------------------------------ movimiento de Mia

    def mover_mia(self):
        dx = dy = 0
        if self.teclas & {"left", "a"}:
            dx -= VELOCIDAD_MIA
        if self.teclas & {"right", "d"}:
            dx += VELOCIDAD_MIA
        if self.teclas & {"up", "w"}:
            dy -= VELOCIDAD_MIA
        if self.teclas & {"down", "s"}:
            dy += VELOCIDAD_MIA
        if dx == 0 and dy == 0:
            self.mia["paso"] = 0
            return
        if dx != 0 and dy != 0:
            dx *= 0.75
            dy *= 0.75
        if abs(dx) > abs(dy):
            self.mia["dir"] = "derecha" if dx > 0 else "izquierda"
        else:
            self.mia["dir"] = "abajo" if dy > 0 else "arriba"
        self.mia["paso"] += 0.45

        x, y = self.mia["x"], self.mia["y"]
        if not self.choca(x + dx, y):
            x += dx
        if not self.choca(x, y + dy):
            y += dy

        puerta = self.puerta_tocada(x, y)
        if puerta is not None:
            self.mia["x"], self.mia["y"] = x, y
            self.cruzar_puerta(puerta)
            return
        limite_sur = self.escena.get("limite_sur", esc.PISO_Y2) - 6
        self.mia["x"] = min(max(x, esc.PISO_X1 + 14), esc.PISO_X2 - 14)
        self.mia["y"] = min(max(y, esc.PISO_Y1 + 10), limite_sur)

    def obstaculos(self):
        """Rectangulos solidos de la sala: muebles, personajes, fans y el cofre."""
        lista = list(self.escena["solidos"])
        for npc in self.escena["npcs"]:
            lista.append((npc["x"] - 14, npc["y"] - 10, npc["x"] + 14, npc["y"] + 4))
        if self.sala == "Pasillo de Camerinos":
            for fan in self.fila:
                lista.append((fan["x"] - 14, fan["y"] - 10, fan["x"] + 14, fan["y"] + 4))
        if "cofre" in self.escena:
            cx, cy = self.escena["cofre"]
            lista.append((cx - 28, cy - 20, cx + 28, cy + 2))
        return lista

    def choca(self, x, y):
        pie = (x - 12, y - 8, x + 12, y + 3)
        for x1, y1, x2, y2 in self.obstaculos():
            if pie[0] < x2 and pie[2] > x1 and pie[1] < y2 and pie[3] > y1:
                return True
        return False

    def puerta_tocada(self, x, y):
        """Si Mia se sale del piso justo donde hay una puerta, devuelve esa puerta."""
        for puerta in self.puertas[self.sala]:
            px, py = esc.centro_puerta(puerta)
            lado = puerta["lado"]
            if lado == "norte" and y < esc.PISO_Y1 + 10 and abs(x - px) < 34:
                return puerta
            if lado == "sur" and y > esc.PISO_Y2 - 6 and abs(x - px) < 34:
                return puerta
            if lado == "oeste" and x < esc.PISO_X1 + 14 and abs(y - py - 10) < 40:
                return puerta
            if lado == "este" and x > esc.PISO_X2 - 14 and abs(y - py - 10) < 40:
                return puerta
        return None

    def distancia_mia(self, x, y):
        return math.hypot(self.mia["x"] - x, self.mia["y"] - y)

    # ------------------------------------------------------------ interactuar (tecla E)

    def cosa_cercana(self):
        """Lo mas cercano con lo que Mia puede interactuar, o None."""
        if "cofre" in self.escena and self.estado.get(("cofre", self.sala)) == "cerrado":
            cx, cy = self.escena["cofre"]
            if self.distancia_mia(cx, cy) < 75:
                return ("cofre", None, "abrir")
        objeto = self.estado.get(("objeto", self.sala))
        pos = self.escena.get("objeto")
        if objeto is not None and pos is not None and self.distancia_mia(pos[0], pos[1] + 14) < 70:
            return ("objeto", objeto, "recoger")
        if self.sala == "Pasillo de Camerinos" and self.fila:
            primero = self.fila[0]
            if self.distancia_mia(primero["x"], primero["y"]) < 80:
                return ("fan", primero, "firmar")
        for npc in self.escena["npcs"]:
            if self.distancia_mia(npc["x"], npc["y"]) < 80:
                return ("npc", npc, "hablar")
        return None

    def interactuar(self):
        cosa = self.cosa_cercana()
        if cosa is None:
            return
        tipo, dato, _ = cosa
        if tipo == "cofre":
            self.cambiar_estado(("cofre", self.sala), "abierto")
            self.recoger("Gafas de sol")
            self.intentar_mision("Encontrar las Gafas de sol")
        elif tipo == "objeto":
            if self.recoger(dato):
                eliminar_clave(self.estado, ("objeto", self.sala))      # el objeto ya no esta en la sala
                self.ultima_clave = ("objeto", self.sala)
                registrar("DICCIONARIO", f"eliminar {texto_clave(('objeto', self.sala))}")
                if dato not in ("Peluca Dorada", "Micrófono de Luna"):
                    registrar_accion(self.historial, "recoger", "Recoger " + dato.split()[0],
                                     {"objeto": dato, "sala": self.sala})
                if dato == "Peluca Dorada":
                    self.intentar_mision("Encontrar la Peluca Dorada")
                    self.decir("Mia", "¡Mi Peluca Dorada! Ahora puedo transformarme aquí mismo con la T.")
                elif dato == "Micrófono de Luna":
                    self.intentar_mision("Recuperar el Micrófono de Luna")
        elif tipo == "fan":
            self.firmar_autografo()
        elif tipo == "npc":
            self.hablar_con(dato)

    def recoger(self, objeto):
        agregado, mensaje = agregar_objeto(self.inventario, objeto)
        registrar("LISTA", f"agregar '{objeto}' -> {agregado}. Inventario: {self.inventario}")
        self.avisar(mensaje, g.DORADO if agregado else "#ff6b6b")
        return agregado

    def hablar_con(self, npc):
        tipo = npc["tipo"]
        nombre = g.PERSONAJES[tipo]["nombre"]
        if tipo == "sofi":
            if not self.estado.get(("sofi", "hablo")):
                self.decir("Sofi", "¡Mia! Te estaba buscando. Mi tía trabaja en el Estadio y me consiguió esto.")
                self.decir("Sofi", "Es un Pase backstage. Con él abres la Puerta de Servicio, a la derecha de la Entrada.")
                self.decir("Sofi", "Ah, y vi a Vic Flash rondando el Estadio con su cámara. Si te ve transformarte, se acabó.")
                self.cambiar_estado(("sofi", "hablo"), True)
                self.recoger("Pase backstage")
                self.intentar_mision("Conseguir el pase del Estadio")
                self.cambiar_estado(("vic", "activo"), True)
                registrar("ARBOL DECISION", "Vic Flash empieza a moverse por el mapa")
            else:
                objetivo = self.objetivo_actual()
                pista = objetivo.pista if objetivo else "¡Ve por todo, amiga!"
                self.decir("Sofi", "Te ayudo: " + pista)
            return
        for linea in npc["dice"]:
            self.decir(nombre, linea)

    def firmar_autografo(self):
        if self.estado.get(("mia", "forma")) != "Luna":
            fan = self.fila[0]
            self.decir(fan["nombre"], "¿Eres Luna Rivera? Mmm... no, Luna es rubia. Estoy esperando a la de verdad.")
            return
        fan = atender_fan(self.fila)
        firmados = self.estado.get(("fans", "firmados")) + 1
        self.cambiar_estado(("fans", "firmados"), firmados)
        fan["sale"] = self.tiempo
        self.fans_saliendo.append(fan)
        registrar("COLA", f"popleft -> atendido '{fan['nombre']}'. Siguen en la fila: {[f['nombre'] for f in self.fila]}")
        self.avisar(f"Autógrafo para {fan['nombre']} ({firmados}/{AUTOGRAFOS_NECESARIOS}). Avanza la fila.", g.ROSA)
        if firmados == AUTOGRAFOS_NECESARIOS:
            self.intentar_mision("Firmar 3 autógrafos")

    def transformarse(self):
        forma = self.estado.get(("mia", "forma"))
        if self.sala != "Camerino de Luna":
            self.avisar("Solo puedes transformarte en el Camerino de Luna.", "#bfa2db")
            return
        if forma == "Mia" and not tiene_objeto(self.inventario, "Peluca Dorada"):
            self.avisar("Te falta la Peluca Dorada para transformarte.", "#bfa2db")
            return
        nueva = "Luna" if forma == "Mia" else "Mia"
        self.cambiar_estado(("mia", "forma"), nueva)
        for i in range(14):
            self.chispas.append((random.uniform(0, math.tau), random.uniform(20, 60), self.tiempo))
        mision = buscar_mision(self.misiones, "Transformarse en Luna Rivera")
        if mision.completada:
            registrar_accion(self.historial, "transformar", "Ser " + nueva, {"antes": forma})
        if nueva == "Luna":
            self.intentar_mision("Transformarse en Luna Rivera")
            self.avisar("✦ ¡Ahora eres Luna Rivera! ✦", g.DORADO)
        else:
            self.avisar("Vuelves a ser Mia.", "#bfa2db")
        if self.estado.get(("vic", "activo")) and self.estado.get(("vic", "sala")) == self.sala:
            self.decir("Vic Flash", "¡¿QUÉ?! ¡Lo sabía! ¡Mia Duarte ES Luna Rivera! *click*")
            self.perder_secreto("transformacion")

    # ------------------------------------------------------------ misiones, estados y mensajes

    def intentar_mision(self, nombre):
        mision = buscar_mision(self.misiones, nombre)
        if mision is None or mision.completada:
            return
        logrado, mensaje = completar_mision(self.misiones, nombre)
        registrar("ARBOL", f"completar '{nombre}' -> {logrado}. {mensaje}")
        if logrado:
            self.ultimo_progreso = self.tiempo
            self.avisar("★ Misión cumplida: " + nombre, g.DORADO)
            nuevas = [hijo.nombre for hijo in mision.hijos]
            if nuevas:
                self.decir("Sistema", "Se desbloqueó: " + ", ".join(nuevas) + ". (Tecla Q para ver el árbol)")
            self.indice_objetivo = 0
        else:
            self.avisar(mensaje, "#ff6b6b")

    def objetivo_actual(self):
        disponibles = misiones_disponibles(self.misiones)
        if not disponibles:
            return None
        return disponibles[self.indice_objetivo % len(disponibles)]

    def cambiar_estado(self, clave, valor):
        """Actualiza una clave del diccionario del mundo, o la inserta si no existia."""
        nueva = clave not in self.estado
        self.estado[clave] = valor
        self.ultima_clave = clave
        registrar("DICCIONARIO", f"{'insertar' if nueva else 'actualizar'} {texto_clave(clave)} = {valor!r}")
        if clave[0] == "puerta":
            self.redibujar_fondo()

    def decir(self, quien, texto):
        encolar_dialogo(self.dialogos, quien, texto)

    def avanzar_dialogo(self):
        self.dialogo = siguiente_dialogo(self.dialogos)
        if self.dialogo is not None:
            self.dialogo["inicio"] = self.tiempo

    def avisar(self, texto, color):
        self.avisos.append({"texto": texto, "color": color, "t": self.tiempo})
        self.avisos = self.avisos[-3:]

    def perder_secreto(self, motivo):
        """Quita un corazon de SECRETO y explica por que, para que no se repita."""
        explicaciones = {
            "foto": "Perdiste 1 corazón de SECRETO: Vic ganó el duelo y le tomó una foto a Luna. Consejo: en el "
                    "duelo usa tus objetos (gafas, estuche, cable) o huye con el 4. Junto a un guardia Vic se esconde.",
            "transformacion": "Perdiste 1 corazón de SECRETO: Vic te vio transformarte. Consejo: antes de "
                              "presionar T mira el panel de la derecha y espera a que Vic salga del Camerino.",
        }
        vidas = self.estado.get(("mia", "secreto")) - 1
        if vidas > 0:
            self.decir("Estrellita", explicaciones[motivo] + f" Te quedan {plural(vidas, 'corazón')}."
                       .replace("corazóns", "corazones"))
        self.cambiar_estado(("mia", "secreto"), vidas)
        self.invulnerable = 70
        self.flash = 6
        if vidas <= 0:
            self.terminar(False)

    def registrar_mapa(self):
        bloqueadas = salas_bloqueadas(self.estado, SALAS_CON_CANDADO)
        orden = self.grafo.dfs_alcanzables(self.sala, bloqueadas)
        registrar("DFS", f"desde '{self.sala}' alcanza {len(orden)} salas: {orden}")
        objetivo = self.objetivo_actual()
        if objetivo is not None:
            ruta = self.grafo.bfs_ruta(self.sala, objetivo.sala, bloqueadas)
            registrar("BFS", f"ruta mas corta a '{objetivo.sala}': {ruta}")

    def ruta_objetivo(self):
        """Ruta BFS desde la sala actual hasta la sala de la mision elegida."""
        objetivo = self.objetivo_actual()
        if objetivo is None:
            return None, None
        bloqueadas = salas_bloqueadas(self.estado, SALAS_CON_CANDADO)
        evitar = []
        if self.estado.get(("vic", "activo")):
            evitar = [self.estado.get(("vic", "sala"))]
        # si Vic esta en el camino, se busca una ruta alternativa que no pase por su sala
        ruta, self.ruta_es_alternativa = self.grafo.ruta_alternativa(self.sala, objetivo.sala, bloqueadas, evitar)
        return objetivo, ruta

    # ------------------------------------------------------------ Estrellita (pistas)

    def pedir_ayuda(self):
        """Tecla F: Estrellita explica la mision actual paso por paso y avisa de Vic."""
        titulo, pasos = pasos_mision(self)
        mensaje = f"Tu misión: {titulo}."
        for i, paso in enumerate(pasos):
            parte = f"{i + 1}) {paso}"
            if len(mensaje) + len(parte) > 200:     # si ya es largo, sigue en otro dialogo
                self.decir("Estrellita", mensaje)
                mensaje = parte
            else:
                mensaje += " " + parte
        self.decir("Estrellita", mensaje)
        texto, _ = aviso_peligro(self)
        self.decir("Estrellita", texto)
        self.ultimo_progreso = self.tiempo

    def estrellita_dice(self, texto):
        """Globito corto arriba de Estrellita (no detiene el juego)."""
        self.burbuja = {"texto": texto, "t": self.tiempo}

    def mover_estrellita(self):
        """Estrellita sigue a Mia flotando un poco atras, y avisa si hay peligro."""
        lado = -1 if self.mia["dir"] != "izquierda" else 1
        meta_x = self.mia["x"] + lado * 38
        meta_y = self.mia["y"] - 86 + math.sin(self.tiempo * 0.12) * 6
        meta_x = min(max(meta_x, esc.PISO_X1 + 30), esc.PISO_X2 - 30)     # que no se salga de la sala
        meta_y = max(meta_y, esc.HUD + 40)
        self.guia["x"] += (meta_x - self.guia["x"]) * 0.12
        self.guia["y"] += (meta_y - self.guia["y"]) * 0.12
        if self.burbuja is not None and self.tiempo - self.burbuja["t"] > 120:
            self.burbuja = None
        if self.tiempo % 15 == 0:
            _, color = aviso_peligro(self)
            if color == "#ff6b6b" and self.peligro_anterior != color:
                self.estrellita_dice("¡Cuidado! ¡Vic te quiere fotografiar! ¡Huye!")
            self.peligro_anterior = color
        if self.tiempo - self.ultimo_progreso > 35 * 30 and self.burbuja is None:
            self.estrellita_dice("¿Perdida? Presiona F y te digo qué hacer.")
            self.ultimo_progreso = self.tiempo

    # ------------------------------------------------------------ fans

    def actualizar_fans(self):
        for i, fan in enumerate(self.fila):
            meta = FILA_X + i * FILA_ESPACIO
            fan["camina"] = fan["x"] > meta
            if fan["camina"]:
                fan["x"] = max(meta, fan["x"] - 2.5)
        for fan in self.fans_saliendo:
            fan["y"] += 3
        self.fans_saliendo = [f for f in self.fans_saliendo if f["y"] < esc.PISO_Y2 + 40]

    # ------------------------------------------------------------ Vic Flash

    def situacion_vic(self):
        """El diccionario con lo que Vic sabe ahora (entrada del arbol de decision)."""
        sala_vic = self.estado.get(("vic", "sala"))
        bloqueadas = salas_bloqueadas(self.estado, SALAS_CON_CANDADO)
        lejos = self.grafo.distancia(sala_vic, self.sala, bloqueadas)
        guardia = False
        if sala_vic in esc.ESCENAS:
            for npc in esc.ESCENAS[sala_vic]["npcs"]:
                if npc["tipo"] == "guardia":
                    guardia = True
        # Vic tiene pista si reconocio a Mia hace poco (20 s) o si le llego un chisme
        # (evento de la cola), y Mia esta a 2 salas o menos
        vista = self.vic["vista"]
        reciente = vista is not None and self.tiempo - vista < SEGUNDOS_PISTA * 30
        chisme = self.estado.get(("vic", "chisme"), False)
        return {
            "mia_en_sala": sala_vic == self.sala,
            "pista": (reciente or chisme) and lejos is not None and lejos <= 2,
            "mia_es_luna": self.estado.get(("mia", "forma")) == "Luna",
            "gafas": tiene_objeto(self.inventario, "Gafas de sol"),
            "bateria": self.estado.get(("vic", "bateria")),
            "guardia": guardia,
        }

    def pensar_vic(self):
        camino = []
        decision = decidir(self.arbol_vic, self.situacion_vic(), camino)
        if decision != self.vic["decision"]:
            registrar("ARBOL DECISION", " -> ".join(f"{p} {r}" for p, r in camino) + f" => {decision}")
        self.vic["decision"] = decision
        self.vic["camino"] = camino
        if decision in (SEGUIR, FOTOS):
            self.vic["vista"] = self.tiempo      # la reconocio: ahora tiene pista
        if self.estado.get(("vic", "sala")) == self.sala and self.estado.get(("vic", "chisme")):
            self.cambiar_estado(("vic", "chisme"), False)    # ya la encontro: el chisme se usa una vez
        return decision

    def actualizar_vic(self):
        if not self.estado.get(("vic", "activo")):
            return
        v = self.vic
        sala_vic = self.estado.get(("vic", "sala"))
        bateria = self.estado.get(("vic", "bateria"))
        if sala_vic == SALA_CARGADOR and bateria < 100:
            self.estado[("vic", "bateria")] = min(100, bateria + 1)

        if sala_vic != self.sala:
            v["reloj"] += 1
            espera = 70 if v["decision"] in (SEGUIR, FOTOS, RASTREAR) else 130
            if v["reloj"] < espera:
                return
            v["reloj"] = 0
            decision = self.pensar_vic()
            if bateria < 20 and sala_vic != SALA_CARGADOR:
                self.mover_vic_hacia(SALA_CARGADOR)
            elif decision == RASTREAR:
                self.mover_vic_hacia(self.sala)
            elif decision == PATRULLAR:
                opciones = [s for s in self.grafo.vecinos(sala_vic) if s not in self.salas_vedadas_vic()]
                if opciones:
                    self.mover_vic_a(random.choice(opciones))
            return

        # Vic esta en la misma sala que Mia
        if v["aturdido"] > 0:
            v["aturdido"] -= 1
            return
        if self.tiempo % 10 == 0:
            self.pensar_vic()
        decision = v["decision"]
        lejos = self.distancia_mia(v["x"], v["y"])
        if decision == FOTOS:
            self.caminar_vic(self.mia["x"], self.mia["y"], 3.4)
            if lejos < 44 and self.invulnerable == 0:
                self.iniciar_duelo()
        elif decision == SEGUIR:
            if lejos > 150:
                self.caminar_vic(self.mia["x"], self.mia["y"], 2.6)
            else:
                v["paso"] = 0
        elif decision == ESCONDERSE:
            self.caminar_vic(esc.PISO_X2 - 60, esc.PISO_Y2 - 30, 2.0)
        elif decision == CARGAR:
            ruta = self.grafo.bfs_ruta(sala_vic, SALA_CARGADOR, self.salas_vedadas_vic())
            if ruta and len(ruta) > 1:
                puerta = puerta_hacia(self.puertas, sala_vic, ruta[1])
                px, py = esc.centro_puerta(puerta)
                if self.caminar_vic(px, py, 2.6) < 20:
                    self.mover_vic_a(ruta[1])
        elif decision == IGNORAR:
            if v["destino"] is None or self.caminar_vic(v["destino"][0], v["destino"][1], 1.4) < 10:
                v["destino"] = (random.randint(esc.PISO_X1 + 60, esc.PISO_X2 - 60),
                                random.randint(esc.PISO_Y1 + 60, esc.PISO_Y2 - 40))

    def salas_vedadas_vic(self):
        return salas_bloqueadas(self.estado, SALAS_CON_CANDADO) + SALAS_PROHIBIDAS_VIC

    def mover_vic_hacia(self, destino):
        """Usa BFS para dar UN paso por la ruta mas corta hacia 'destino'."""
        sala_vic = self.estado.get(("vic", "sala"))
        ruta = self.grafo.bfs_ruta(sala_vic, destino, self.salas_vedadas_vic())
        if ruta is not None and len(ruta) > 1 and ruta[1] not in self.salas_vedadas_vic():
            registrar("BFS", f"Vic en '{sala_vic}' va a '{destino}' por {ruta}")
            self.mover_vic_a(ruta[1])

    def mover_vic_a(self, nueva):
        anterior = self.estado.get(("vic", "sala"))
        self.cambiar_estado(("vic", "sala"), nueva)
        self.vic["anterior"] = anterior
        self.vic["destino"] = None
        if nueva == self.sala:
            puerta = puerta_hacia(self.puertas, nueva, anterior)
            if puerta is not None:
                self.vic["x"], self.vic["y"] = esc.punto_entrada(puerta)
            else:
                self.vic["x"], self.vic["y"] = 500, 400
            self.vic["aturdido"] = 22
            self.pensar_vic()
            self.avisar("¡Vic Flash entró a la sala!", "#ff6b6b")
            self.estrellita_dice("¡Oye! ¡Vic Flash entró!")
        else:
            self.vic["x"], self.vic["y"] = 500, 400

    def caminar_vic(self, tx, ty, velocidad):
        """Mueve a Vic hacia (tx, ty). Devuelve la distancia que le falta."""
        v = self.vic
        dx, dy = tx - v["x"], ty - v["y"]
        lejos = math.hypot(dx, dy)
        if lejos < 1:
            v["paso"] = 0
            return lejos
        paso = min(velocidad, lejos)
        nx = v["x"] + dx / lejos * paso
        ny = v["y"] + dy / lejos * paso
        pie = (nx - 10, ny - 6, nx + 10, ny + 3)
        libre = True
        for x1, y1, x2, y2 in self.escena["solidos"]:
            if pie[0] < x2 and pie[2] > x1 and pie[1] < y2 and pie[3] > y1:
                libre = False
        if libre:
            v["x"], v["y"] = nx, ny
        else:
            v["x"] += 0 if abs(dx) < 2 else dx / lejos * paso
        v["x"] = min(max(v["x"], esc.PISO_X1 + 10), esc.PISO_X2 - 10)
        v["y"] = min(max(v["y"], esc.PISO_Y1 + 10), esc.PISO_Y2 - 6)
        if abs(dx) > abs(dy):
            v["dir"] = "derecha" if dx > 0 else "izquierda"
        else:
            v["dir"] = "abajo" if dy > 0 else "arriba"
        v["paso"] += 0.4
        return lejos

    # ------------------------------------------------------------ duelo (cola de turnos)

    def iniciar_duelo(self):
        """Vic alcanzo a Luna: empieza un duelo por turnos."""
        self.duelo = combate.crear_duelo(self.estado.get(("vic", "bateria"), 100))
        self.teclas.clear()
        combate.anotar(self.duelo, "¡Vic Flash te alcanzó! Elige qué hacer (1 a 4).")
        registrar("COLA", f"duelo: orden de turnos {list(self.duelo['turnos'])}")

    def tecla_duelo(self, tecla):
        """Lee la tecla del menu del duelo. Cualquier tecla invalida da un mensaje y el duelo sigue."""
        tecla = tecla.replace("kp_", "")
        if tecla == "minus":
            tecla = "-"
        if tecla in ("shift_l", "shift_r", "caps_lock", "control_l", "control_r"):
            return
        duelo = self.duelo
        if combate.turno_actual(duelo) != "Luna Rivera" or duelo["resultado"] is not None:
            return                      # todavia no es el turno de Luna
        if duelo["eligiendo_objeto"]:
            opcion, error = combate.leer_opcion(tecla, 0, len(self.inventario))
            if error:
                combate.anotar(duelo, error + " (0 = volver)")
                return
            duelo["eligiendo_objeto"] = False
            if opcion == 0:
                combate.anotar(duelo, "Regresas al menú del duelo.")
                return
            objeto = self.inventario[opcion - 1]
            combate.jugar_turno_luna(duelo, 2, self.inventario, objeto)
        else:
            opcion, error = combate.leer_opcion(tecla, 1, 4)
            if error:
                combate.anotar(duelo, error)
                return
            if opcion == 2:
                if not self.inventario:
                    combate.anotar(duelo, "Tu inventario está vacío: no hay nada que usar.")
                    return
                duelo["eligiendo_objeto"] = True
                combate.anotar(duelo, "¿Qué objeto? Escribe su número (0 = volver).")
                return
            if opcion == 4:
                self.huir_del_duelo()
                return
            combate.jugar_turno_luna(duelo, opcion, self.inventario)
        registrar("COLA", f"turnos: {list(duelo['turnos'])} | animo {duelo['animo']} | bateria Vic {duelo['bateria']}")
        duelo["espera"] = 0

    def avanzar_duelo(self):
        """Cada medio segundo juega el turno del que sigue en la cola (Vic o los fans)."""
        duelo = self.duelo
        duelo["espera"] = duelo.get("espera", 0) + 1
        if duelo["espera"] < 16:
            return
        duelo["espera"] = 0
        if duelo["resultado"] is not None:
            self.terminar_duelo()
            return
        if combate.jugar_turno_siguiente(duelo):
            registrar("COLA", f"turnos: {list(duelo['turnos'])} | animo {duelo['animo']} | bateria Vic {duelo['bateria']}")

    def huir_del_duelo(self):
        """Opcion 4: Luna escapa a una sala vecina abierta (vecinos del grafo)."""
        bloqueadas = salas_bloqueadas(self.estado, SALAS_CON_CANDADO) + ["Escenario"]
        salidas = [s for s in self.grafo.vecinos(self.sala) if s not in bloqueadas]
        if not salidas:
            combate.anotar(self.duelo, "No hay ninguna puerta abierta para huir.")
            return
        destino = salidas[0]
        registrar("GRAFO", f"huir: vecinos abiertos de '{self.sala}' = {salidas} -> '{destino}'")
        self.duelo = None
        self.vic["aturdido"] = 40
        self.avisar(f"Huiste a {destino}. Vic se quedó buscando su lente.", "#bfa2db")
        registrar_accion(self.historial, "mover", "→ " + destino,
                         {"desde": self.sala, "hacia": destino, "evento": None, "antes": {}})
        self.iniciar_transicion(destino, self.sala)

    def terminar_duelo(self):
        duelo = self.duelo
        self.duelo = None
        self.cambiar_estado(("vic", "bateria"), duelo["bateria"])
        if duelo["resultado"] == "gano":
            ganados = self.estado.get(("duelos", "ganados"), 0) + 1
            self.cambiar_estado(("duelos", "ganados"), ganados)
            self.cambiar_estado(("mia", "fama"), self.estado.get(("mia", "fama"), 0) + 10)
            self.vic["aturdido"] = 30
            self.pensar_vic()               # con la bateria baja su arbol decide ir a cargar
            self.avisar("¡Ganaste el duelo! Vic se va a cargar su cámara. (+10 de fama)", g.DORADO)
            registrar("COLA", "duelo terminado: gano Luna")
        else:
            self.vic["aturdido"] = 60
            self.avisar("¡FLASH! Vic Flash consiguió su foto. (-1 secreto)", "#ff6b6b")
            registrar("COLA", "duelo terminado: gano Vic")
            self.perder_secreto("foto")

    # ------------------------------------------------------------ dibujo

    def dibujar_juego(self):
        c = self.c
        c.delete("din")
        pantallas.dibujar_sala_viva(c, self)
        pantallas.dibujar_hud(c, self)
        if self.dialogo is not None:
            pantallas.dibujar_dialogo(c, self)
        pantallas.dibujar_avisos(c, self)
        if self.overlay is not None:
            pantallas.dibujar_panel(c, self)
        if self.transicion is not None:
            pantallas.dibujar_telon(c, self.transicion["t"])
        if self.duelo is not None:
            pantallas.dibujar_duelo(c, self)
        if self.flash > 4:
            c.create_rectangle(0, 0, esc.ANCHO, esc.ALTO, fill="#ffffff", outline="", tags="din")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "consola":
        consola.ejecutar()
        return
    if tk is None:
        print("Este Python no tiene tkinter, asi que no se puede abrir la ventana del juego.")
        print("Se abre el menu de consola. (En Windows se arregla reinstalando Python con 'tcl/tk'.)\n")
        consola.ejecutar()
        return
    ventana = tk.Tk()
    ventana.title("Doble Vida: Luna Rivera")
    ventana.configure(bg="#12062b")
    Juego(ventana)
    ventana.focus_force()
    ventana.mainloop()


if __name__ == "__main__":
    main()
