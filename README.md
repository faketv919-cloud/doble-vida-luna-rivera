# Doble Vida: Luna Rivera · Entrega final

**Estructura de Datos y Algoritmos Computacionales** · Equipo 6: Zuriel Fernanda Larios Maza (trabajo individual)

Mia Duarte es una estudiante que en secreto es la estrella pop Luna Rivera. Tiene que llegar al escenario del Estadio Central, encontrar su Peluca Dorada, transformarse y cantar sin que el paparazzi Vic Flash la descubra. Es un juego de vista desde arriba (estilo Zelda) hecho solo con la biblioteca estándar de Python.

## Cómo ejecutar

```bash
python main.py            # el juego (abre una ventana)
python main.py consola    # menú de texto para probar cada estructura y sus casos límite
python pruebas.py         # 129 pruebas automáticas
```

No hay que instalar nada: tkinter viene con Python. Si una computadora no tiene tkinter, `main.py` lo avisa y abre el menú de consola en vez de cerrarse con error.

### Controles

| Tecla | Acción |
|---|---|
| Flechas o WASD | caminar |
| E | hablar, abrir el cofre, recoger, firmar autógrafos |
| T | transformarse (en el Camerino de Luna, con la peluca) |
| Z / X | deshacer la última acción / deshacer las últimas 3 |
| F | pedirle ayuda a Estrellita |
| Tab | cambiar la misión que sigue la estrella guía |
| M / Q / H / V | mapa (grafo), misiones (árbol), estado del mundo (diccionario), árbol de Vic |
| 1 a 4 (en un duelo) | cantar, usar un objeto, posar, huir |
| Esc | ayuda · F11 pantalla completa |

## Funcionalidades del juego

- 13 salas para caminar, con puertas, muebles y personajes (Sofi, Don Beto, Rayo, guardias, fans).
- 9 misiones que se desbloquean en orden; la estrella dorada marca por qué puerta salir.
- Estrellita (tecla F) explica la misión paso por paso y avisa cuando Vic está cerca.
- Vic Flash se mueve solo por el mapa, decide qué hacer con un árbol de decisión y persigue a Mia con BFS.
- Puertas con candado: la Puerta de Servicio (necesita el Pase) y el Escenario (ser Luna, tener el micrófono y 3 autógrafos).
- **Duelo de flashes contra Vic** (combate por turnos con una cola): cantar, usar un objeto del inventario, posar o huir a una sala vecina del grafo.
- **Ranking de fama** guardado en `ranking.json`, ordenado con inserción; se ve al ganar o perder.
- Inventario ordenado de la A a la Z con búsqueda binaria, cofre en la playa, transformación Mia ↔ Luna, fila de fans para firmar autógrafos.
- Corazones de "secreto": si Vic le gana un duelo a Luna o la ve transformarse, se pierde uno. Con 0 se pierde la partida.
- Fama: cada misión da fama y algunos eventos también.
- Deshacer (Z y X), eventos al cruzar puertas, mini mapa, pantallas de inicio, victoria y derrota.
- Paneles para ver las estructuras mientras se juega: mapa con BFS/DFS, árbol de misiones con sus recorridos, diccionario del mundo y árbol de Vic.
- Menú de consola (`python main.py consola`) con validación de todas las entradas.

## Estructuras: qué resuelven, por qué y cuánto cuestan

### Grafo (`grafo.py`, usado en `mundo.py`)

**Qué resuelve:** el mapa del mundo. Cada sala es un vértice y cada puerta una arista.

**Por qué un grafo:** las salas se conectan de muchas formas y hay ciclos (Plaza → Centro Comercial → Entrada → Plaza), así que no es una lista ni un árbol.

**Clase genérica:** `Grafo` no sabe nada del juego. Recibe vértices y aristas, puede ser dirigido o no dirigido, y en `pruebas.py` se usa también con otros grafos (A-B-C-D, X-Y). `mundo.py` solo crea una instancia con las salas del mapa.

**Lista de adyacencia:** un diccionario `{sala: [vecinas]}`. Ocupa O(V + A); una matriz gastaría V × V casillas casi vacías.

| Operación | Para qué la usa el juego | Complejidad |
|---|---|---|
| `bfs_ruta` | La estrella guía, el mini mapa y "¿Qué hago?" muestran la ruta con menos puertas. Vic persigue a Mia un paso a la vez. | O(V + A) |
| `distancia` (BFS) | Si Mia está a 2 salas o menos, Vic tiene "pista" en su árbol de decisión. | O(V + A) |
| `ruta_alternativa` (BFS) | Si Vic está en el camino, la estrella busca otra ruta que no pase por su sala. | O(V + A) |
| `dfs_alcanzables` (recursivo) | El mapa (M) marca a qué salas se puede llegar con las puertas abiertas. | O(V + A) |
| `zonas_aisladas` (DFS) | Con los candados cerrados el mapa queda en 3 zonas; al abrir puertas se unen. | O(V + A) |
| `agregar_arista`, `vecinos` | Construir el mapa y moverse. | O(1) |

BFS da la ruta más corta porque revisa por niveles con una cola: primero todo lo que está a 1 puerta, luego a 2... DFS usa la pila de llamadas (recursión) y se va al fondo de una rama antes de regresar.

![Grafo del mapa](mapa_grafo.png)

### Árbol de misiones (`misiones.py`)

**Qué resuelve:** el orden de las misiones. Cada misión depende de una anterior (su padre).

**Efecto en la partida:**
- Completar "Conseguir el pase" activa a Vic.
- Completar "Transformarse" desbloquea los autógrafos y el escenario.
- Completar "Salir al Escenario" gana la partida.

**Por qué un árbol:** cada misión tiene exactamente un padre, así que el árbol modela "esto se desbloquea después de aquello" sin ciclos.

| Recorrido | Uso real en el juego | Complejidad |
|---|---|---|
| Preorden | `bitacora()`: la lista de misiones con sangría (tecla Q, terminal y menú de consola). Cada misión sale debajo de la que la desbloquea. | O(n) |
| Postorden | `fama_de_rama()`: suma la fama de las misiones completadas. Primero los hijos y al final el nodo. Sale en la barra (★ FAMA) y al ganar. | O(n) |
| Por niveles (con cola) | `recorrido_por_niveles()`: muestra el juego por etapas en la tecla Q. | O(n) |
| `misiones_disponibles` | La estrella guía y Estrellita saben qué misión sigue. | O(n) |
| `completar_mision` | Valida que exista, que no esté hecha y que su padre sí lo esté. | O(n) por la búsqueda |

![Árbol de misiones](arbol_misiones.png)

El árbol de decisión de Vic (`vic.py`) es otro árbol: 6 preguntas y 7 decisiones. `decidir` baja un solo camino, así que es O(h) con h = 4.

![Árbol de decisión de Vic](arbol_vic.png)

### Diccionario del estado del mundo (`estados.py`)

**Qué resuelve:** todo lo que cambia mientras se juega y que el juego consulta en cada cuadro: puertas, cofre, objetos en su sala, salas visitadas, forma de Mia, corazones, fama, autógrafos, sala/batería/chisme de Vic.

**Clave:** una tupla `(tipo, nombre)`, por ejemplo `("puerta", "Escenario")`. Es única y no cambia; una lista no sirve como clave. Con el tipo en la clave, `("objeto", "Cabina de Sonido")` y `("visitada", "Cabina de Sonido")` no chocan.

**Por qué diccionario:** `estado.get(clave)` va directo al valor por el hash de la clave, O(1) en promedio. En una lista de pares habría que buscar uno por uno, O(n). El juego consulta el estado unas 30 veces por segundo.

| Operación | Dónde | Complejidad |
|---|---|---|
| Consulta `.get(clave, defecto)` | En todo el juego. Nunca `estado[clave]` sin saber si existe: daría KeyError. | O(1) promedio |
| Actualización `estado[clave] = valor` | Abrir una puerta, perder un corazón, la batería de Vic. | O(1) promedio |
| Inserción | `("visitada", sala)` se agrega la primera vez que entras a una sala. | O(1) promedio |
| Eliminación `eliminar_clave` | Al recoger un objeto, su clave `("objeto", sala)` se borra. Si no existe, devuelve False. | O(1) promedio |
| `filtrar_estado(estado, tipo)` (propia) | Panel H, agrupa por tipo. | O(n) |
| `resumen_estado(estado)` (propia) | Panel H y menú de consola: puertas abiertas, objetos sin recoger, salas visitadas... | O(n) |
| `salas_bloqueadas(estado, salas)` (propia) | Le dice a BFS y DFS qué vértices no se pueden cruzar. | O(k) |

### Lo que viene del Checkpoint 2 (sigue funcionando)

| Estructura | En el juego | Complejidad |
|---|---|---|
| Pila (`historial.py`) | Cada acción se apila. Z deshace la última y X las últimas 3 (`deshacer_multiples`). | push/pop O(1) |
| Cola de eventos (`eventos.py`) | Cada vez que cruzas una puerta se procesa el siguiente evento (`popleft`). Algunos cambian el diccionario: fama, batería de Vic, un chisme que le da pista a Vic. | O(1) |
| Colas de diálogos y de fans | Los diálogos salen en orden y Luna atiende siempre al primer fan de la fila. | O(1) |
| Recursión (`mazmorra.py`) | Genera el backstage (7 salas en 3 niveles) y esconde los objetos en el último nivel. Esas salas se agregan al grafo y 2 aristas extra al Escenario le dan ciclos. | O(n) |

### Lo nuevo de la entrega final

| Estructura / algoritmo | En el juego | Complejidad |
|---|---|---|
| Cola de turnos (`combate.py`) | En el duelo la cola es `Luna → Vic → Fans`. El del frente actúa (`popleft`) y se forma al final (`append`). Se dibuja en pantalla. | O(1) por turno |
| Lista ordenada (`inventario.py`) | `agregar_objeto` mete cada objeto en su lugar alfabético, así la lista siempre está ordenada. | insertar O(n) |
| Búsqueda binaria (`inventario.py`) | Revisar si traes el Pase (Puerta de Servicio), el Micrófono (cantar más fuerte) o un objeto en el duelo. Parte la lista a la mitad cada vez. | O(log n) |
| Búsqueda lineal (`inventario.py`) | Solo para comparar en el menú de consola (opción 13). | O(n) |
| Ordenamiento por inserción (`ranking.py`) | Ordena el ranking: más fama primero y, si empatan, el más rápido. Sirve porque el ranking ya viene casi ordenado y solo se agrega una partida. | O(n²) peor, O(n) casi ordenado |
| Merge sort (`ranking.py`) | Recursivo. Se usa en la consola para comprobar que da el mismo orden y comparar cuántas comparaciones hace. | O(n log n) |
| Archivo JSON (`ranking.py`) | Si no existe, está dañado o tiene partidas incompletas, el juego avisa y sigue. | O(n) |

## Cómo trabajan juntas

![Integración](integracion.png)

1. **Lista → diccionario → grafo:** si tienes el Pase en el inventario, `("puerta", "Puerta de Servicio")` cambia a `"abierta"`. Desde ese momento BFS y DFS pueden pasar por ahí y el mapa pasa de 3 zonas aisladas a 1.
2. **Árbol → grafo:** la misión disponible dice a qué sala ir. BFS calcula la ruta y la estrella dorada marca la siguiente puerta.
3. **Árbol → diccionario:** completar misiones activa a Vic (`("vic", "activo")`) y la del escenario abre su puerta.
4. **Diccionario + grafo → árbol de decisión:** Vic decide con la forma de Mia, si trae gafas, su batería, si hay guardia (diccionario) y la distancia a Mia (BFS).
5. **Árbol de decisión → diccionario:** si Vic le toma una foto a Luna, `("mia", "secreto")` baja.
6. **Cola → diccionario → Vic:** el evento del chisme pone `("vic", "chisme") = True` y Vic empieza a rastrear con BFS.
7. **Vic → grafo:** la sala de Vic se pasa a `ruta_alternativa` para buscar un camino que lo evite.
8. **Árbol de decisión → cola de turnos:** cuando el árbol de Vic decide "Tomarle fotos", empieza el duelo.
9. **Cola de turnos → lista ordenada:** usar un objeto o cantar con el micrófono lo busca con búsqueda binaria; el estuche y el cable se gastan.
10. **Cola de turnos → grafo + pila:** huir lleva a Mia a una sala vecina abierta (lista de adyacencia) y ese movimiento entra a la pila, así que se puede deshacer.
11. **Duelo → diccionario → árbol:** ganar sube `("mia", "fama")` y deja a Vic con poca batería, así que su árbol decide "ir a cargar"; perder baja `("mia", "secreto")`.
12. **Árbol (postorden) → ordenamiento:** al terminar, la fama total se guarda en el ranking y se ordena con inserción.

### Qué pasa con el estado del mundo al deshacer

Decidimos que deshacer solo revierte lo que es "de Mia" y todavía no tuvo consecuencias en el mundo:

| Acción deshecha | Qué se restaura |
|---|---|
| Moverse | Mia regresa a la sala anterior. El evento de ese movimiento vuelve al frente de la cola (`appendleft`) y las claves del diccionario que ese evento cambió vuelven a su valor anterior (por ejemplo la batería de Vic o la fama). |
| Recoger un objeto opcional | Sale del inventario y su clave `("objeto", sala)` se vuelve a insertar en el diccionario. |
| Transformarse (después de la primera vez) | La forma de Mia vuelve a la anterior. |

**No se deshace (no entra a la pila):** completar una misión, abrir una puerta con candado, firmar un autógrafo y lo que Vic hizo por su cuenta. El árbol de misiones no retrocede: algo que ya se desbloqueó en el mundo no se "des-desbloquea".

## Casos límite

El programa no se cierra con error:
- **Juego:** el ciclo principal atrapa cualquier error, lo muestra en la terminal y en pantalla, y sigue.
- **Menú de consola:** cada número se valida.
  - Texto, vacío, negativos y fuera de rango muestran un mensaje y vuelven a preguntar.
  - 0 significa volver o salir.
  - Si se acaba la entrada (Ctrl+Z), sale sin error.

Casos manejados:
- consultas a salas, misiones o claves que no existen;
- rutas imposibles (BFS devuelve None y se explica qué puerta está cerrada);
- misiones bloqueadas o repetidas;
- deshacer con la pila vacía;
- inventario lleno;
- eliminar una clave que no existe;
- en el duelo: letras, 0, `-` o números fuera de rango muestran un mensaje y no gastan el turno; usar un objeto que no tienes o que no sirve tampoco;
- huir cuando no hay ninguna sala vecina abierta;
- `ranking.json` que no existe, dañado o con partidas incompletas, y una carpeta donde no se puede guardar.

Todo está probado en `pruebas.py`.

## Evidencia

- `evidencia_pruebas.txt`: salida de `python pruebas.py` (129/129).
- `evidencia_consola.txt`: sesión del menú de consola con entradas inválidas (`hola`, `-1`, `15`, vacío), una ruta imposible, una misión bloqueada y otra repetida, una clave inexistente, deshacer, búsqueda binaria contra lineal, un duelo completo por texto y el ranking.
- Mientras se juega, la terminal muestra cada operación: `[PILA] push ...`, `[COLA] popleft evento ...`, `[BFS] ...`, `[DFS] ...`, `[DICCIONARIO] actualizar ...`, `[ARBOL] ...`, `[COLA] turnos ...`, `[BUSQUEDA] binaria ...`, `[ORDENAMIENTO] insercion ...`.

### Capturas de una partida completa

| | |
|---|---|
| ![Inicio](01_inicio.png) | ![Árbol de misiones](02_misiones.png) |
| ![Vic sigue a Mia](03_vic.png) | ![Diccionario del mundo](04_diccionario.png) |
| ![Vic encuentra a Luna](05_foto_vic.png) | ![Victoria](06_victoria.png) |
| ![Duelo: entrada inválida](07_duelo.png) | ![Duelo: cola de turnos](08_turnos.png) |
| ![Ranking al ganar](09_ranking.png) | ![Ranking al perder](10_derrota.png) |

## Archivos

Todo está en la carpeta principal del repositorio:

| Archivos | Qué son |
|---|---|
| `main.py` | ventana, teclado y ciclo del juego (une todo) |
| `consola.py` | menú de texto con validación de entradas |
| `grafo.py` | clase Grafo genérica: BFS, DFS, zonas aisladas, ruta alternativa |
| `mundo.py` | el mapa de Bahía Estelar (una instancia de Grafo) |
| `misiones.py` | árbol de misiones y sus recorridos |
| `vic.py` | árbol de decisión de Vic Flash |
| `estados.py` | diccionario del estado del mundo y sus funciones |
| `historial.py` | pila de acciones (deshacer) |
| `eventos.py` | colas: eventos, diálogos y fans |
| `mazmorra.py` | backstage generado con recursión |
| `inventario.py` | inventario ordenado, búsqueda binaria y lineal |
| `combate.py` | duelo contra Vic con una cola de turnos |
| `ranking.py` | ranking con inserción y merge sort, guardado en JSON |
| `consejos.py` | pistas de Estrellita |
| `graficos.py`, `escenas.py`, `pantallas.py`, `lienzo.py` | dibujo |
| `pruebas.py` | 129 pruebas automáticas |
| `mapa_grafo`, `arbol_misiones`, `arbol_vic`, `integracion` (`.dot` y `.png`) | diagramas del grafo, los árboles y la integración |
| `evidencia_pruebas.txt`, `evidencia_consola.txt`, `01_inicio.png` a `10_derrota.png` | evidencia de ejecución |

## Aportes

Equipo de una sola integrante: Zuriel Fernanda Larios Maza. El historial de commits del repositorio muestra cómo se fue integrando cada parte.
