"""
vic.py - ARBOL DE DECISION de Vic Flash, el paparazzi.

Cada nodo interno es una pregunta de si o no y cada hoja es una decision.
La "situacion" es un diccionario con lo que Vic sabe en ese momento, por ejemplo:
    {"mia_en_sala": True, "pista": False, "mia_es_luna": True,
     "gafas": False, "bateria": 15, "guardia": False}

                       Mia esta en mi sala?
                  si /                      \\ no
         Mia es Luna Rivera?            Tengo una pista? (a 2 salas o menos)
          si /        \\ no               si /        \\ no
   Bateria < 20?    Trae gafas?     Rastrear (BFS)   Patrullar
   si /     \\ no    si /    \\ no
Cargar   Hay guardia?  Ignorarla  Seguirla
camara   si /   \\ no
   Esconderse  Tomarle fotos
"""

PATRULLAR = "Patrullar"
RASTREAR = "Rastrear con BFS"
IGNORAR = "Ignorarla"
SEGUIR = "Seguirla en secreto"
CARGAR = "Ir a cargar la cámara"
ESCONDERSE = "Esconderse"
FOTOS = "Tomarle fotos"


class NodoDecision:
    """Pregunta (si tiene clave) u hoja (si tiene decision)."""

    def __init__(self, pregunta=None, clave=None, limite=None, decision=None):
        self.pregunta = pregunta
        self.clave = clave          # que dato de la situacion revisa
        self.limite = limite        # si no es None, la pregunta es "valor < limite"
        self.decision = decision
        self.si = None
        self.no = None

    def es_hoja(self):
        return self.decision is not None


def pregunta(texto, clave, si, no, limite=None):
    """Atajo para crear una pregunta con sus dos ramas."""
    nodo = NodoDecision(pregunta=texto, clave=clave, limite=limite)
    nodo.si = si
    nodo.no = no
    return nodo


def hoja(decision):
    return NodoDecision(decision=decision)


def crear_arbol_vic():
    """Arma el arbol de decision de Vic y devuelve la raiz."""
    fotos_o_esconderse = pregunta("¿Hay un guardia en la sala?", "guardia",
                                  hoja(ESCONDERSE), hoja(FOTOS))
    bateria = pregunta("¿La batería está baja (< 20)?", "bateria",
                       hoja(CARGAR), fotos_o_esconderse, limite=20)
    gafas = pregunta("¿Mia trae las Gafas de sol?", "gafas", hoja(IGNORAR), hoja(SEGUIR))
    es_luna = pregunta("¿Mia es Luna Rivera?", "mia_es_luna", bateria, gafas)
    pista = pregunta("¿Tengo una pista? (a 2 salas o menos)", "pista",
                     hoja(RASTREAR), hoja(PATRULLAR))
    return pregunta("¿Mia está en mi sala?", "mia_en_sala", es_luna, pista)


def responder(nodo, situacion):
    """Responde la pregunta del nodo con los datos de la situacion."""
    valor = situacion.get(nodo.clave, False)
    if nodo.limite is None:
        return valor is True
    return valor < nodo.limite


def decidir(nodo, situacion, camino=None):
    """
    Baja por el arbol (recursivo) hasta llegar a una hoja y devuelve la decision.
    Si se pasa una lista en 'camino', guarda las preguntas y respuestas. O(h).
    """
    if nodo is None:
        return PATRULLAR
    if nodo.es_hoja():
        return nodo.decision
    respuesta = responder(nodo, situacion)
    if camino is not None:
        camino.append((nodo.pregunta, "sí" if respuesta else "no"))
    if respuesta:
        return decidir(nodo.si, situacion, camino)
    return decidir(nodo.no, situacion, camino)


def altura_decision(nodo):
    """Cuantas preguntas hace Vic como maximo."""
    if nodo is None or nodo.es_hoja():
        return 0
    return 1 + max(altura_decision(nodo.si), altura_decision(nodo.no))
