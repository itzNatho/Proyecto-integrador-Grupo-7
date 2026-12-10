# ============================================================
# BUSCAMINAS DUELO
# ------------------------------------------------------------
# Juego para dos personas. Cada jugador tiene su propio tablero.
# El jugador 1 usa W, A, S, D y ESPACIO.
# El jugador 2 usa las flechas del teclado y ENTER.
#
# Hay dos niveles:
#   Nivel 1: tablero de 3 x 3 con 1 mina.
#   Nivel 2: tablero de 8 x 8 con 10 minas.
#
# Cada jugador avanza de nivel de manera independiente.
#
# Recursos de la pantalla de juego (carpeta imagenes):
#   fondo_juego.png  -> mosaico de fondo
#   sprites/         -> un sprite grande por personaje (bowser.png, ...)
#   fuentes/         -> fuente pixel .ttf (opcional, ver FUENTE DEL JUEGO)
#
# Ranking calculado por C++ (versión 1.0):
#   puente_cpp.py    -> Python guarda registros.csv, llama a C++ con
#                       subprocess.run() y lee el ranking.csv resultante
#   motor_cpp/       -> motor.cpp (ordena, busca y libera su memoria)
#   Menú RANKING     -> muestra el resultado y permite buscar jugadores
# ============================================================

import math
import random
import tkinter as tk
from tkinter import messagebox, ttk
import tkinter.font as tkfont
import unicodedata
import csv
import os
from datetime import datetime

# Comunicación con el motor de C++ (archivo puente_cpp.py junto al juego).
try:
    import puente_cpp
except ImportError:
    puente_cpp = None

# Pillow es opcional: permite redimensionar imágenes y usar JPG.
# Se instala con:  pip install pillow
try:
    from PIL import Image, ImageTk, ImageDraw, ImageOps
    HAY_PIL = True
except ImportError:
    HAY_PIL = False

# ------------------------------------------------------------
# CONFIGURACIÓN GENERAL
# ------------------------------------------------------------
# TIEMPO_INICIAL guarda los segundos que dura una partida.
# NIVELES contiene el tamaño del tablero y la cantidad de minas
# que tendrá cada nivel. Se usa un diccionario para cambiar de
# nivel sin tener que escribir dos funciones distintas.
# -----------------------------------------
# CONFIGURACION DEL JUEGO
# -----------------------------------------
TIEMPO_INICIAL = 300
NIVELES = {
    1: {"tamano": 3, "minas": 1},
    2: {"tamano": 8, "minas": 10}
}

ventana = tk.Tk()
ventana.title("Buscaminas Duelo")
ventana.geometry("1050x800")
ventana.resizable(False, False)

# ------------------------------------------------------------
# COLORES E IMÁGENES
# ------------------------------------------------------------
# Las imágenes se colocan en la carpeta "imagenes", junto a este
# archivo. Si una imagen no existe, el juego funciona igual con
# el aspecto sencillo de antes. Para cambiar una imagen basta con
# cambiar el nombre del archivo (o el tamaño) en el diccionario.
COLOR_FONDO = "#eaf1f8"      # fondo de la pantalla de juego
COLOR_CASILLA = "#d9e2ec"    # color de las casillas sin descubrir
COLOR_MENU = "#1f2a44"       # fondo del menú si no hay imagen
TAM_CASILLA = 40             # tamaño de cada casilla en píxeles
TAM_BOTON = (288, 54)        # tamaño de los botones del menú

CARPETA_IMAGENES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "imagenes")

# ------------------------------------------------------------
# FUENTE DEL JUEGO
# ------------------------------------------------------------
# Todo el juego usa una fuente pixel para que combine con los sprites.
# Descarga "Press Start 2P" (gratis en Google Fonts) y guarda el archivo
# .ttf en la carpeta imagenes/fuentes. En Windows se carga sola, sin
# instalarla. Si no está, se usa una fuente del sistema (Consolas o
# Courier New) y el juego funciona igual.
# ESCALA_FUENTE ajusta el tamaño, porque cada fuente pixel es más ancha
# o más angosta que las demás.
CARPETA_FUENTES = os.path.join(CARPETA_IMAGENES, "fuentes")
ESCALA_FUENTE = {"Press Start 2P": 0.6, "Silkscreen": 0.85, "Pixelify Sans": 1.0}

def registrar_fuentes():
    if os.name != "nt" or not os.path.isdir(CARPETA_FUENTES):
        return
    try:
        import ctypes
        for archivo in os.listdir(CARPETA_FUENTES):
            if archivo.lower().endswith((".ttf", ".otf")):
                # 0x10 = la fuente solo existe mientras el juego está abierto.
                ctypes.windll.gdi32.AddFontResourceExW(
                    os.path.join(CARPETA_FUENTES, archivo), 0x10, 0)
    except Exception as error:
        print("No se pudo cargar la fuente ->", error)

def elegir_fuente():
    disponibles = set(tkfont.families(ventana))
    for nombre in list(ESCALA_FUENTE) + ["Consolas", "Courier New", "Courier"]:
        if nombre in disponibles:
            return nombre
    return "Courier"

registrar_fuentes()
FUENTE = elegir_fuente()

# Devuelve la fuente lista para cualquier widget. Por ejemplo,
# fuente(12) da ("Press Start 2P", 7) o, sin ella, ("Consolas", 12, "bold").
def fuente(tam, negrita=True):
    if FUENTE in ESCALA_FUENTE:
        return (FUENTE, max(7, round(tam * ESCALA_FUENTE[FUENTE])))
    return (FUENTE, tam, "bold") if negrita else (FUENTE, tam)
IMAGENES = {
    # clave: (nombre del archivo, tamaño en píxeles)
    "fondo_menu": ("fondo_menu.png", (1050, 800)),
    "fondo_seleccion": ("fondo_seleccion.png", (1050, 800)),
    "logo":       ("logo.png", (560, 190)),
    "casilla":    ("casilla.png", (TAM_CASILLA, TAM_CASILLA)),
    "abierta":    ("abierta.png", (TAM_CASILLA, TAM_CASILLA)),
    "mina":       ("mina.png", (TAM_CASILLA, TAM_CASILLA)),
    "avatar1":    ("jugador1.png", (32, 32)),
    "avatar2":    ("jugador2.png", (32, 32)),
    # Botones del menú: la imagen ya incluye el texto. "_hover" es la
    # versión que se ve cuando el mouse pasa por encima.
    "boton_jugar":               ("boton_jugar.png", TAM_BOTON),
    "boton_jugar_hover":         ("boton_jugar_hover.png", TAM_BOTON),
    "boton_instrucciones":       ("boton_instrucciones.png", TAM_BOTON),
    "boton_instrucciones_hover": ("boton_instrucciones_hover.png", TAM_BOTON),
    "boton_historial":           ("boton_historial.png", TAM_BOTON),
    "boton_historial_hover":     ("boton_historial_hover.png", TAM_BOTON),
    "boton_ranking":             ("boton_ranking.png", TAM_BOTON),
    "boton_ranking_hover":       ("boton_ranking_hover.png", TAM_BOTON),
    "boton_salir":               ("boton_salir.png", TAM_BOTON),
    "boton_salir_hover":         ("boton_salir_hover.png", TAM_BOTON),
    # Botones de las pantallas de nombres y selección (con estado apagado)
    "boton_volver":          ("boton_volver.png", None),
    "boton_volver_hover":    ("boton_volver_hover.png", None),
    "boton_comenzar":        ("boton_comenzar.png", None),
    "boton_comenzar_hover":  ("boton_comenzar_hover.png", None),
    "boton_comenzar_off":    ("boton_comenzar_off.png", None),
    "boton_continuar":       ("boton_continuar.png", None),
    "boton_continuar_hover": ("boton_continuar_hover.png", None),
    # Rótulos (letreros) en imagen; si faltan, se usa texto normal
    "rot_titulo_seleccion": ("rot_titulo_seleccion.png", None),
    "rot_titulo_nombres":   ("rot_titulo_nombres.png", None),
    "rot_jugador1": ("rot_jugador1.png", None),
    "rot_jugador2": ("rot_jugador2.png", None),
    "rot_elige":    ("rot_elige.png", None),
    "rot_listo":    ("rot_listo.png", None),
    "rot_listo1":   ("rot_listo1.png", None),
    "rot_listo2":   ("rot_listo2.png", None),
    "rot_ayuda1":   ("rot_ayuda1.png", None),
    "rot_ayuda2":   ("rot_ayuda2.png", None),
    "rot_ocupado":  ("rot_ocupado.png", None),
}
imgs = {}
id_temporizador = None
pantalla_actual = "menu"   # "menu", "seleccion" o "juego"

# El juego busca cada imagen con cualquiera de estas extensiones,
# así que "fondo_menu" puede ser .png, .jpg, .webp o .gif.
EXTENSIONES = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif")
MAX_CUADROS = 60       # máximo de cuadros que se cargan de un GIF
fondo_cuadros = []     # cuadros del fondo del menú (si es un GIF)
fondo_retardo = 100    # milisegundos entre cuadros

def buscar_imagen(archivo):
    base = os.path.splitext(archivo)[0]
    for extension in EXTENSIONES:
        ruta = os.path.join(CARPETA_IMAGENES, base + extension)
        if os.path.exists(ruta):
            return ruta
    return None

# Carga los cuadros de un GIF animado (solo con Pillow).
def cargar_gif_fondo(imagen, tam):
    global fondo_retardo
    remuestreo = getattr(Image, "Resampling", Image).LANCZOS
    total = getattr(imagen, "n_frames", 1)
    paso = max(1, total // MAX_CUADROS)
    for n in range(0, total, paso):
        imagen.seek(n)
        fondo_cuadros.append(
            ImageTk.PhotoImage(imagen.convert("RGBA").resize(tam, remuestreo)))
    fondo_retardo = max(30, imagen.info.get("duration", 100) * paso)

def cargar_imagenes():
    for clave, (archivo, tam) in IMAGENES.items():
        imgs[clave] = None
        ruta = buscar_imagen(archivo)
        if ruta is None:
            continue
        try:
            if HAY_PIL:
                imagen = Image.open(ruta)
                if clave == "fondo_menu" and ruta.lower().endswith(".gif"):
                    cargar_gif_fondo(imagen, tam)
                    imgs[clave] = fondo_cuadros[0]
                    continue
                remuestreo = getattr(Image, "Resampling", Image).LANCZOS
                imagen = imagen.convert("RGBA")
                if tam:
                    imagen = imagen.resize(tam, remuestreo)
                imgs[clave] = ImageTk.PhotoImage(imagen)
            else:
                # Sin Pillow solo se pueden usar PNG/GIF con el tamaño original.
                imgs[clave] = tk.PhotoImage(file=ruta)
        except Exception as error:
            print("No se pudo cargar la imagen", ruta, "->", error)
            imgs[clave] = None
    # Si hay imagen de casilla tapada pero no de abierta, se usa una transparente.
    if imgs["casilla"] and not imgs["abierta"]:
        imgs["abierta"] = tk.PhotoImage(width=TAM_CASILLA, height=TAM_CASILLA)

cargar_imagenes()

# option_add aplica estos colores a todos los widgets que se creen después.
ventana.configure(bg=COLOR_FONDO)
ventana.option_add("*Frame.Background", COLOR_FONDO)
ventana.option_add("*Label.Background", COLOR_FONDO)
ventana.option_add("*LabelFrame.Background", COLOR_FONDO)
ventana.option_add("*Button.Background", COLOR_CASILLA)

# Cada "pantalla" es un Canvas o un marco; el menú y el juego se van alternando.
# La pantalla de juego es un Canvas: así el mosaico queda detrás de todo
# y los textos se dibujan encima, sin recuadros grises.
def preparar_fondo_juego():
    ruta = buscar_imagen("fondo_juego.png")
    if ruta is None or not HAY_PIL:
        return None
    try:
        remuestreo = getattr(Image, "Resampling", Image).NEAREST
        imagen = Image.open(ruta).convert("RGBA")
        # Se agranda hasta cubrir toda la ventana y se recorta lo que sobra.
        factor = max(1050 / imagen.width, 800 / imagen.height)
        imagen = imagen.resize((round(imagen.width * factor),
                                round(imagen.height * factor)), remuestreo)
        izquierda = (imagen.width - 1050) // 2
        arriba = (imagen.height - 800) // 2
        return ImageTk.PhotoImage(
            imagen.crop((izquierda, arriba, izquierda + 1050, arriba + 800)))
    except Exception as error:
        print("No se pudo cargar el fondo del juego ->", error)
        return None

imgs["fondo_juego"] = preparar_fondo_juego()
pantalla_juego = tk.Canvas(ventana, width=1050, height=800,
                           highlightthickness=0, bg=COLOR_FONDO)
if imgs["fondo_juego"]:
    pantalla_juego.create_image(0, 0, image=imgs["fondo_juego"], anchor="nw")

tiempo_restante = TIEMPO_INICIAL
tiempo_iniciado = False
juego_terminado = False
partida_iniciada = False
resultado_guardado = False

nombre_j1 = ""
nombre_j2 = ""

reinicios_j1 = 0
reinicios_j2 = 0
descubiertas_j1 = 0
descubiertas_j2 = 0

# ------------------------------------------------------------
# VARIABLES DE LOS TABLEROS Y DE LOS CURSORES
# ------------------------------------------------------------
# nivel_j1 y nivel_j2 indican el nivel actual de cada jugador.
# tableros guarda la información de cada tablero:
# minas, números, casillas descubiertas y nivel.
# botones guarda los botones de Tkinter de cada jugador.
# posiciones guarda la fila y columna donde está el cursor.
# La posición inicial de ambos jugadores es (0, 0).
# Cada jugador tiene su propio nivel y su propio tablero.
nivel_j1 = 1
nivel_j2 = 1
tableros = {1: None, 2: None}
botones = {1: [], 2: []}
posiciones = {1: [0, 0], 2: [0, 0]}

# Animaciones: cada jugador tiene las suyas, así uno puede estar
# "reviviendo" mientras el otro sigue jugando.
SEGUNDOS_ESPERA = 2           # espera al pisar una mina o subir de nivel
RETARDO_CASCADA = 45          # milisegundos entre cada onda de la cascada
bloqueado = {1: False, 2: False}     # True: ese jugador no puede jugar todavía
id_animacion = {1: None, 2: None}    # id del after() pendiente
al_cortar = {1: None, 2: None}       # deja el tablero listo si la animación se corta

# ------------------------------------------------------------
# CREACIÓN DE LA INTERFAZ GRÁFICA
# ------------------------------------------------------------
# Arriba va una placa con el título, el tiempo y los mensajes. Debajo,
# cada jugador tiene su panel (otro Canvas) con el sprite grande de su
# personaje de fondo, como en el VS de Tetris Attack. El tablero se
# coloca sobre ese panel, pegado abajo, para que el personaje asome
# por encima.
COLOR_SOMBRA = "#0b0b16"      # sombra de los textos
COLOR_PLACA = "#16213a"       # azul oscuro de las placas
COLOR_BORDE_PANEL = {1: "#60a5fa", 2: "#4ade80"}
PANEL_W, PANEL_H = 470, 650   # tamaño de cada panel de jugador
PANEL_Y = 135                 # altura a la que empiezan los paneles
PANEL_X = {1: 30, 2: 550}     # posición horizontal de cada panel
ALTO_CABECERA = 84            # franja oscura donde van los textos del panel
VOLTEAR_J1 = True             # True: el sprite del jugador 1 mira hacia el centro

# Imita a un Label, pero dibujado sobre un Canvas con una sombra detrás.
# Así el texto se ve encima de la imagen de fondo sin recuadros.
# Se usa igual que un Label: etiqueta.config(text="...").
class EtiquetaLienzo:
    def __init__(self, lienzo, x, y, texto, tam, color, ancla="center"):
        self.lienzo = lienzo
        self.sombra = lienzo.create_text(x + 2, y + 2, text=texto, fill=COLOR_SOMBRA,
                                         font=fuente(tam), anchor=ancla)
        self.texto = lienzo.create_text(x, y, text=texto, fill=color,
                                        font=fuente(tam), anchor=ancla)

    def config(self, **opciones):
        if "text" in opciones:
            self.lienzo.itemconfig(self.sombra, text=opciones["text"])
            self.lienzo.itemconfig(self.texto, text=opciones["text"])
        if "fg" in opciones:
            self.lienzo.itemconfig(self.texto, fill=opciones["fg"])

# Placa superior
pantalla_juego.create_rectangle(215, 10, 835, 125, fill=COLOR_PLACA,
                                outline="#fde047", width=3)
titulo = EtiquetaLienzo(pantalla_juego, 525, 38, "BUSCAMINAS DUELO", 22, "white")
etiqueta_tiempo = EtiquetaLienzo(pantalla_juego, 525, 72, "Tiempo: 05:00", 17, "#fde047")
etiqueta_mensaje = EtiquetaLienzo(pantalla_juego, 525, 103,
                                  "Ingresa los nombres y comienza la partida", 10, "#cbd5e1")

# Estas entradas guardan los nombres (se llenan solas desde la pantalla de
# nombres). El marco no se muestra, por eso no tiene pack ni grid.
marco_nombres = tk.Frame(pantalla_juego)
tk.Label(marco_nombres, text="Nombre del jugador 1:").grid(row=0, column=0, padx=5)
entrada_j1 = tk.Entry(marco_nombres, width=15, font=fuente(11, False))
entrada_j1.grid(row=0, column=1, padx=5)

tk.Label(marco_nombres, text="Nombre del jugador 2:").grid(row=0, column=2, padx=5)
entrada_j2 = tk.Entry(marco_nombres, width=15, font=fuente(11, False))
entrada_j2.grid(row=0, column=3, padx=5)

# Paneles de los jugadores. Cada uno guarda su Canvas, su fondo, el avatar
# pequeño junto al nombre, sus textos y el marco donde van los botones.
paneles = {}
fondos_color = {}
fondos_items = {}
fondos_panel = {}    # se guardan para que Tkinter no borre las imágenes
avatares = {}
nombres_panel = {}
etiquetas = {1: {}, 2: {}}
marcos_tablero = {}
ventanas_tablero = {}   # posición de cada tablero dentro de su panel

for jugador in (1, 2):
    color = COLOR_BORDE_PANEL[jugador]
    lienzo = tk.Canvas(pantalla_juego, width=PANEL_W, height=PANEL_H,
                       highlightthickness=0, bg=COLOR_PLACA)
    pantalla_juego.create_window(PANEL_X[jugador], PANEL_Y, window=lienzo, anchor="nw")
    paneles[jugador] = lienzo
    fondos_color[jugador] = lienzo.create_rectangle(0, 0, PANEL_W, PANEL_H,
                                                   fill=COLOR_PLACA, outline="")
    fondos_items[jugador] = lienzo.create_image(0, 0, anchor="nw")
    lienzo.create_rectangle(2, 2, PANEL_W - 2, PANEL_H - 2, outline=color, width=4)
    avatares[jugador] = lienzo.create_image(34, 28)
    nombres_panel[jugador] = EtiquetaLienzo(lienzo, 58, 28, "Jugador " + str(jugador),
                                            13, color, "w")
    etiquetas[jugador]["nivel"] = EtiquetaLienzo(lienzo, 18, 64, "Nivel: 1",
                                                 10, "white", "w")
    etiquetas[jugador]["reinicios"] = EtiquetaLienzo(lienzo, PANEL_W // 2, 64,
                                                     "Reinicios: 0", 10, "white")
    etiquetas[jugador]["puntos"] = EtiquetaLienzo(lienzo, PANEL_W - 18, 64,
                                                  "Casillas: 0", 10, "white", "e")
    tablero = tk.Frame(lienzo, padx=6, pady=6, highlightthickness=3,
                       highlightbackground=color)
    ventanas_tablero[jugador] = lienzo.create_window(
        PANEL_W // 2, PANEL_H - 14, window=tablero, anchor="s")
    marcos_tablero[jugador] = tablero

etiqueta_nombre_j1, etiqueta_nombre_j2 = nombres_panel[1], nombres_panel[2]
etiqueta_nivel_j1, etiqueta_nivel_j2 = etiquetas[1]["nivel"], etiquetas[2]["nivel"]
etiqueta_reinicios_j1, etiqueta_reinicios_j2 = etiquetas[1]["reinicios"], etiquetas[2]["reinicios"]
etiqueta_puntos_j1, etiqueta_puntos_j2 = etiquetas[1]["puntos"], etiquetas[2]["puntos"]

# -----------------------------------------
# CREAR MATRIZ DE UN NIVEL
# -----------------------------------------
# ------------------------------------------------------------
# FUNCIÓN: crear_tablero
# ------------------------------------------------------------
# Recibe el nivel que se quiere crear.
# 1. Consulta el tamaño y la cantidad de minas del nivel.
# 2. Crea tres matrices:
#       minas:       indica dónde están las minas (1 o 0).
#       numeros:     cantidad de minas alrededor de cada casilla.
#       visibilidad: indica si la casilla ya fue descubierta.
# 3. Coloca las minas en posiciones aleatorias sin repetir.
# 4. Recorre las casillas y cuenta las minas vecinas.
# Devuelve toda la información del tablero en un diccionario.
def crear_tablero(nivel):
    tamano = NIVELES[nivel]["tamano"]
    num_minas = NIVELES[nivel]["minas"]

    minas = [[0 for _ in range(tamano)] for _ in range(tamano)]
    numeros = [[0 for _ in range(tamano)] for _ in range(tamano)]
    visibilidad = [[0 for _ in range(tamano)] for _ in range(tamano)]

    # random.sample elige posiciones diferentes para las minas.
    # Por ejemplo, en un tablero 3x3 hay 9 posiciones posibles.
    posiciones_minas = random.sample(range(tamano * tamano), num_minas)
    for posicion in posiciones_minas:
        fila = posicion // tamano
        columna = posicion % tamano
        minas[fila][columna] = 1

    # Para cada casilla se revisan las ocho posiciones vecinas.
    # Los límites impiden consultar filas o columnas inexistentes.
    for i in range(tamano):
        for j in range(tamano):
            contador = 0
            for f in range(i - 1, i + 2):
                for c in range(j - 1, j + 2):
                    if 0 <= f < tamano and 0 <= c < tamano:
                        if (f != i or c != j) and minas[f][c] == 1:
                            contador += 1
            numeros[i][j] = contador

    return {"minas": minas, "numeros": numeros,
            "visibilidad": visibilidad, "nivel": nivel,
            "descubiertas": 0}

# -----------------------------------------
# DIBUJAR / ACTUALIZAR EL TABLERO
# -----------------------------------------
# ------------------------------------------------------------
# FUNCIÓN: dibujar_tablero
# ------------------------------------------------------------
# Dibuja en pantalla el tablero del jugador indicado.
# Primero elimina los botones anteriores (por ejemplo, al cambiar
# de nivel o al pisar una mina). Luego crea una cuadrícula nueva
# con el tamaño que corresponde al nivel actual.
# También devuelve el cursor a la primera casilla.
def dibujar_tablero(jugador):
    marco = marcos_tablero[jugador]
    for widget in marco.winfo_children():
        widget.destroy()

    botones[jugador] = []
    datos = tableros[jugador]
    tamano = NIVELES[datos["nivel"]]["tamano"]

    for i in range(tamano):
        for j in range(tamano):
            boton = tk.Button(
                marco, font=fuente(15), bd=3,
                highlightthickness=3, highlightbackground=COLOR_FONDO,
                command=lambda f=i, c=j, jug=jugador: seleccionar(jug, f, c)
            )
            if imgs["casilla"]:
                boton.config(image=imgs["casilla"], text="", compound="center",
                             width=TAM_CASILLA, height=TAM_CASILLA)
            else:
                boton.config(text="?", width=3, height=1)
            boton.grid(row=i, column=j, padx=1, pady=1)
            botones[jugador].append(boton)

    posiciones[jugador] = [0, 0]
    actualizar_cursor(jugador)

# ------------------------------------------------------------
# FUNCIÓN: actualizar_cursor
# ------------------------------------------------------------
# Quita el resaltado anterior y pinta de amarillo la casilla
# donde está ubicado el cursor del jugador.
# Las casillas que ya fueron descubiertas no se resaltan.
def actualizar_cursor(jugador):
    if not botones[jugador]:
        return

    datos = tableros[jugador]
    tamano = NIVELES[datos["nivel"]]["tamano"]
    fila, columna = posiciones[jugador]

    # Devuelve los botones no seleccionados a su apariencia normal.
    for i in range(tamano):
        for j in range(tamano):
            boton = botones[jugador][i * tamano + j]
            boton.config(highlightbackground=COLOR_FONDO)
            if datos["visibilidad"][i][j] == 0:
                boton.config(bg=COLOR_CASILLA, relief="raised")

    # Resalta la casilla donde está el cursor.
    boton_actual = botones[jugador][fila * tamano + columna]
    if datos["visibilidad"][fila][columna] == 0:
        boton_actual.config(bg="khaki", relief="solid", highlightbackground="orange")

# -----------------------------------------
# MOVIMIENTO Y SELECCION CON TECLADO
# -----------------------------------------
# ------------------------------------------------------------
# MOVIMIENTO DEL CURSOR
# ------------------------------------------------------------
# jugador: indica qué tablero debe moverse (1 o 2).
# df: cambio de fila. -1 sube y +1 baja.
# dc: cambio de columna. -1 va a la izquierda y +1 a la derecha.
# max() y min() evitan que el cursor salga de los límites.
def mover(jugador, df, dc):
    if not partida_iniciada or juego_terminado or bloqueado[jugador]:
        return
    datos = tableros[jugador]
    tamano = NIVELES[datos["nivel"]]["tamano"]
    fila, columna = posiciones[jugador]

    nueva_fila = max(0, min(tamano - 1, fila + df))
    nueva_columna = max(0, min(tamano - 1, columna + dc))
    posiciones[jugador] = [nueva_fila, nueva_columna]
    actualizar_cursor(jugador)

# ------------------------------------------------------------
# CONTROLES DEL JUGADOR 1
# ------------------------------------------------------------
# W = subir, S = bajar, A = izquierda, D = derecha.
# ESPACIO = descubrir la casilla donde está el cursor.
# event.keysym contiene el nombre de la tecla presionada.
def tecla_j1(event):
    tecla = event.keysym.lower()
    if pantalla_actual == "seleccion":
        teclas_seleccion(1, tecla)
        return
    if tecla == "w":
        mover(1, -1, 0)
    elif tecla == "s":
        mover(1, 1, 0)
    elif tecla == "a":
        mover(1, 0, -1)
    elif tecla == "d":
        mover(1, 0, 1)
    elif tecla == "space":
        seleccionar(1, posiciones[1][0], posiciones[1][1])

# ------------------------------------------------------------
# CONTROLES DEL JUGADOR 2
# ------------------------------------------------------------
# Flecha arriba/abajo/izquierda/derecha = mover el cursor.
# ENTER = descubrir la casilla seleccionada.
def tecla_j2(event):
    tecla = event.keysym
    if pantalla_actual == "seleccion":
        teclas_seleccion(2, tecla)
        return
    if tecla == "Up":
        mover(2, -1, 0)
    elif tecla == "Down":
        mover(2, 1, 0)
    elif tecla == "Left":
        mover(2, 0, -1)
    elif tecla == "Right":
        mover(2, 0, 1)
    elif tecla == "Return":
        seleccionar(2, posiciones[2][0], posiciones[2][1])

# -----------------------------------------
# INICIAR PARTIDA
# -----------------------------------------
# ------------------------------------------------------------
# FUNCIÓN: iniciar_partida
# ------------------------------------------------------------
# Comprueba que los nombres estén completos y sean diferentes.
# Reinicia los contadores y el tiempo, crea un tablero de nivel 1
# para cada jugador y bloquea las entradas de nombres.
# La partida queda habilitada después de realizar estos pasos.
def iniciar_partida():
    global nombre_j1, nombre_j2, partida_iniciada
    global tableros, nivel_j1, nivel_j2
    global reinicios_j1, reinicios_j2, descubiertas_j1, descubiertas_j2
    global tiempo_restante, tiempo_iniciado, juego_terminado, resultado_guardado

    if partida_iniciada:
        return

    nombre_j1 = entrada_j1.get().strip()
    nombre_j2 = entrada_j2.get().strip()

    if nombre_j1 == "" or nombre_j2 == "":
        messagebox.showwarning("Nombres", "Debes ingresar los nombres de los dos jugadores.")
        return
    if nombre_j1.lower() == nombre_j2.lower():
        messagebox.showwarning("Nombres", "Los jugadores deben tener nombres diferentes.")
        return

    # Reinicia todos los datos para una nueva partida.
    tiempo_restante = TIEMPO_INICIAL
    tiempo_iniciado = False
    juego_terminado = False
    resultado_guardado = False
    nivel_j1 = 1
    nivel_j2 = 1
    reinicios_j1 = reinicios_j2 = 0
    descubiertas_j1 = descubiertas_j2 = 0

    etiqueta_nombre_j1.config(text=nombre_j1)
    etiqueta_nombre_j2.config(text=nombre_j2)
    etiquetas[1]["reinicios"].config(text="Reinicios: 0")
    etiquetas[2]["reinicios"].config(text="Reinicios: 0")
    etiquetas[1]["puntos"].config(text="Casillas: 0")
    etiquetas[2]["puntos"].config(text="Casillas: 0")
    etiqueta_tiempo.config(text="Tiempo: 05:00")

    tableros[1] = crear_tablero(1)
    tableros[2] = crear_tablero(1)
    dibujar_tablero(1)
    dibujar_tablero(2)

    entrada_j1.config(state="disabled")
    entrada_j2.config(state="disabled")
    boton_iniciar.config(state="disabled")
    partida_iniciada = True

    etiqueta_mensaje.config(
        text="Nivel 1 (3x3). J1: WASD + ESPACIO | J2: FLECHAS + ENTER"
    )
    ventana.focus_set()

# -----------------------------------------
# TEMPORIZADOR
# -----------------------------------------
# ------------------------------------------------------------
# TEMPORIZADOR
# ------------------------------------------------------------
# iniciar_temporizador evita que se creen varios temporizadores:
# solamente arranca una vez, cuando ocurre la primera jugada.
def iniciar_temporizador():
    global tiempo_iniciado
    if not tiempo_iniciado:
        tiempo_iniciado = True
        actualizar_tiempo()

# ------------------------------------------------------------
# FUNCIÓN: actualizar_tiempo
# ------------------------------------------------------------
# Muestra los minutos y segundos restantes.
# ventana.after(1000, ...) vuelve a llamar a esta función
# después de 1000 milisegundos (1 segundo).
# Si el tiempo llega a cero, termina la partida.
def actualizar_tiempo():
    global tiempo_restante, id_temporizador
    if juego_terminado:
        return
    if tiempo_restante <= 0:
        etiqueta_tiempo.config(text="Tiempo: 00:00")
        finalizar_juego()
        return

    minutos = tiempo_restante // 60
    segundos = tiempo_restante % 60
    etiqueta_tiempo.config(text="Tiempo: {:02d}:{:02d}".format(minutos, segundos))
    tiempo_restante -= 1
    id_temporizador = ventana.after(1000, actualizar_tiempo)

# -----------------------------------------
# SELECCIONAR CASILLA
# -----------------------------------------
# ------------------------------------------------------------
# FUNCIÓN PRINCIPAL: seleccionar
# ------------------------------------------------------------
# Se ejecuta cuando un jugador presiona ESPACIO, ENTER o hace
# clic en una casilla.
# - Si ya estaba descubierta, no hace nada.
# - Si contiene una mina, aumenta los reinicios y genera otro
#   tablero del mismo nivel para ese jugador.
# - Si no contiene una mina, muestra el número de minas vecinas
#   y aumenta las casillas descubiertas.
# - Si descubre todas las casillas seguras, pasa de nivel
#   o gana si ya terminó el nivel 2.
def seleccionar(jugador, fila, columna):
    global reinicios_j1, reinicios_j2, descubiertas_j1, descubiertas_j2

    if juego_terminado or not partida_iniciada or bloqueado[jugador]:
        return

    iniciar_temporizador()
    datos = tableros[jugador]

    if datos["visibilidad"][fila][columna] == 1:
        etiqueta_mensaje.config(text="Esa casilla ya fue descubierta.")
        return

    if datos["minas"][fila][columna] == 1:
        if jugador == 1:
            reinicios_j1 += 1
            etiqueta_reinicios_j1.config(text="Reinicios: " + str(reinicios_j1))
            nombre = nombre_j1
        else:
            reinicios_j2 += 1
            etiqueta_reinicios_j2.config(text="Reinicios: " + str(reinicios_j2))
            nombre = nombre_j2

        # Se muestra la mina un instante y luego explota la bomba.
        # No hay ventanas emergentes: el otro jugador sigue jugando.
        tam_nivel = NIVELES[datos["nivel"]]["tamano"]
        boton_mina = botones[jugador][fila * tam_nivel + columna]
        if imgs["mina"]:
            boton_mina.config(image=imgs["mina"], text="")
        else:
            boton_mina.config(text="*", bg="red")
        etiqueta_mensaje.config(text=nombre + " pisó una mina.")

        # El tablero nuevo del mismo nivel se crea ya (así el puntaje es
        # correcto), pero se dibuja cuando termina la espera.
        tableros[jugador] = crear_tablero(datos["nivel"])
        actualizar_puntaje(jugador)
        bloqueado[jugador] = True
        al_cortar[jugador] = lambda: dibujar_tablero(jugador)
        programar(jugador, 400, animar_explosion, jugador, 0)
        return

    # Casilla segura: se calculan todas las que se abren y se pintan en cascada.
    ondas = calcular_cascada(datos, fila, columna)
    actualizar_puntaje(jugador)
    bloqueado[jugador] = True
    al_cortar[jugador] = lambda: pintar_ondas(jugador, ondas)
    animar_cascada(jugador, ondas)

# ------------------------------------------------------------
# CASCADA (como en el Buscaminas clásico)
# ------------------------------------------------------------
# Si la casilla elegida no tiene minas alrededor (número 0), se abren
# sus ocho vecinas; si alguna también es 0, se repite desde ella.
# Devuelve una lista de "ondas": cada onda son las casillas que se
# abren al mismo tiempo. Marca las casillas como descubiertas.
def calcular_cascada(datos, fila, columna):
    tamano = NIVELES[datos["nivel"]]["tamano"]
    datos["visibilidad"][fila][columna] = 1
    onda = [(fila, columna)]
    ondas = []
    while onda:
        ondas.append(onda)
        datos["descubiertas"] += len(onda)
        siguiente = []
        for i, j in onda:
            if datos["numeros"][i][j] != 0:
                continue   # un número frena la cascada
            for f in range(max(0, i - 1), min(tamano, i + 2)):
                for c in range(max(0, j - 1), min(tamano, j + 2)):
                    if datos["visibilidad"][f][c] == 0:
                        datos["visibilidad"][f][c] = 1
                        siguiente.append((f, c))
        onda = siguiente
    return ondas

# Muestra una casilla descubierta. El 0 se deja en blanco.
def pintar_casilla(jugador, fila, columna):
    datos = tableros[jugador]
    tamano = NIVELES[datos["nivel"]]["tamano"]
    numero = datos["numeros"][fila][columna]
    boton = botones[jugador][fila * tamano + columna]
    boton.config(text=str(numero) if numero else "", state="disabled",
                 disabledforeground="black", bg="lightgray", relief="sunken",
                 highlightbackground=COLOR_FONDO)
    if imgs["abierta"]:
        boton.config(image=imgs["abierta"], compound="center", relief="raised")

def pintar_ondas(jugador, ondas):
    for onda in ondas:
        for fila, columna in onda:
            pintar_casilla(jugador, fila, columna)

# Pinta una onda y programa la siguiente. Al terminar revisa si el
# jugador completó el nivel.
def animar_cascada(jugador, ondas, n=0):
    pintar_ondas(jugador, [ondas[n]])
    if n + 1 < len(ondas):
        programar(jugador, RETARDO_CASCADA, animar_cascada, jugador, ondas, n + 1)
        return
    bloqueado[jugador] = False
    al_cortar[jugador] = None
    id_animacion[jugador] = None
    actualizar_cursor(jugador)

    datos = tableros[jugador]
    tamano = NIVELES[datos["nivel"]]["tamano"]
    if datos["descubiertas"] == tamano * tamano - NIVELES[datos["nivel"]]["minas"]:
        completar_nivel(jugador)

# ------------------------------------------------------------
# ANIMACIONES DE EXPLOSIÓN Y ESPERA
# ------------------------------------------------------------
# Todo se dibuja sobre el panel del jugador con la etiqueta "efecto",
# y se avanza con after(), que no detiene el resto del juego.
CENTRO_EFECTO = (PANEL_W // 2, 340)
CUADROS_EXPLOSION = 12

def programar(jugador, ms, funcion, *datos):
    id_animacion[jugador] = ventana.after(ms, funcion, *datos)

# El tablero se saca fuera del panel para que no tape la animación.
def ocultar_tablero(jugador):
    paneles[jugador].coords(ventanas_tablero[jugador], PANEL_W // 2, -2000)

def mostrar_tablero(jugador):
    paneles[jugador].coords(ventanas_tablero[jugador], PANEL_W // 2, PANEL_H - 14)

def estrella(lienzo, radio, color, giro):
    x, y = CENTRO_EFECTO
    puntos = []
    for k in range(24):
        r = radio if k % 2 == 0 else radio * 0.55
        angulo = k * math.pi / 12 + giro
        puntos += [x + r * math.cos(angulo), y + r * math.sin(angulo)]
    lienzo.create_polygon(puntos, fill=color, outline="", tags="efecto")

def animar_explosion(jugador, cuadro):
    lienzo = paneles[jugador]
    lienzo.delete("efecto")
    x, y = CENTRO_EFECTO
    if cuadro == 0:
        ocultar_tablero(jugador)
    if cuadro >= CUADROS_EXPLOSION:
        cuenta_regresiva(jugador, "¡BOOM!", "REVIVIENDO EN", SEGUNDOS_ESPERA)
        return
    if cuadro < 3:
        # La bomba con la mecha encendida, parpadeando.
        lienzo.create_oval(x - 55, y - 55, x + 55, y + 55, fill="#111827",
                           outline="#f8fafc", width=4, tags="efecto")
        lienzo.create_line(x + 30, y - 45, x + 55, y - 80, fill="#d97706",
                           width=7, tags="efecto")
        chispa = "#fde047" if cuadro % 2 == 0 else "#ef4444"
        lienzo.create_oval(x + 44, y - 94, x + 68, y - 70, fill=chispa,
                           outline="", tags="efecto")
    else:
        radio = 40 + (cuadro - 3) * 22
        estrella(lienzo, radio, "#dc2626", cuadro * 0.15)
        estrella(lienzo, radio * 0.72, "#f97316", -cuadro * 0.2)
        estrella(lienzo, radio * 0.42, "#fde047", cuadro * 0.3)
        # Pedazos que salen volando.
        for k in range(10):
            angulo = k * math.pi / 5 + 0.3
            px = x + radio * 1.15 * math.cos(angulo)
            py = y + radio * 1.15 * math.sin(angulo)
            lienzo.create_rectangle(px - 6, py - 6, px + 6, py + 6,
                                    fill="#fef3c7", outline="", tags="efecto")
    programar(jugador, 75, animar_explosion, jugador, cuadro + 1)

# Cartel con cuenta regresiva. Al llegar a 0 aparece el tablero nuevo.
def cuenta_regresiva(jugador, titulo_cartel, texto, segundos):
    lienzo = paneles[jugador]
    lienzo.delete("efecto")
    if segundos <= 0:
        mostrar_tablero(jugador)
        dibujar_tablero(jugador)
        bloqueado[jugador] = False
        al_cortar[jugador] = None
        id_animacion[jugador] = None
        return
    x, y = CENTRO_EFECTO
    lienzo.create_rectangle(x - 200, y - 130, x + 200, y + 130, fill=COLOR_PLACA,
                            outline=COLOR_BORDE_PANEL[jugador], width=4, tags="efecto")
    for dy, contenido, tam, color in ((-85, titulo_cartel, 20, "#fde047"),
                                      (-20, texto, 18, "white"),
                                      (60, str(segundos), 60, "#f97316")):
        lienzo.create_text(x, y + dy, text=contenido, fill=color,
                           font=fuente(tam), tags="efecto")
    programar(jugador, 1000, cuenta_regresiva, jugador, titulo_cartel, texto, segundos - 1)

# Detiene la animación de un jugador (fin de partida o volver al menú).
def cortar_animacion(jugador, completar=True):
    if id_animacion[jugador] is not None:
        ventana.after_cancel(id_animacion[jugador])
        id_animacion[jugador] = None
    paneles[jugador].delete("efecto")
    mostrar_tablero(jugador)
    if completar and al_cortar[jugador] is not None:
        al_cortar[jugador]()
    al_cortar[jugador] = None
    bloqueado[jugador] = False

# ------------------------------------------------------------
# FUNCIÓN: actualizar_puntaje
# ------------------------------------------------------------
# Actualiza el contador de casillas descubiertas del jugador.
# También sincroniza las variables descubiertas_j1/j2, que se
# utilizan para decidir quién va ganando cuando acaba el tiempo.
def actualizar_puntaje(jugador):
    global descubiertas_j1, descubiertas_j2
    total = tableros[jugador]["descubiertas"]
    if jugador == 1:
        descubiertas_j1 = total
        etiqueta_puntos_j1.config(text="Casillas: " + str(total))
    else:
        descubiertas_j2 = total
        etiqueta_puntos_j2.config(text="Casillas: " + str(total))

# -----------------------------------------
# PASAR AL SIGUIENTE NIVEL
# -----------------------------------------
# ------------------------------------------------------------
# FUNCIÓN: completar_nivel
# ------------------------------------------------------------
# Si el jugador termina el nivel 1, crea para él un tablero 8x8
# y actualiza la etiqueta del nivel.
# Si termina el nivel 2, declara a ese jugador ganador.
# El otro jugador puede continuar en el nivel en el que esté.
def completar_nivel(jugador):
    global nivel_j1, nivel_j2

    if tableros[jugador]["nivel"] == 1:
        if jugador == 1:
            nivel_j1 = 2
            nombre = nombre_j1
        else:
            nivel_j2 = 2
            nombre = nombre_j2

        tableros[jugador] = crear_tablero(2)
        etiquetas[jugador]["nivel"].config(text="Nivel: 2")
        actualizar_puntaje(jugador)
        etiqueta_mensaje.config(text=nombre + " completó el nivel 1.")
        # Aviso dentro del panel, solo para este jugador.
        bloqueado[jugador] = True
        al_cortar[jugador] = lambda: dibujar_tablero(jugador)
        ocultar_tablero(jugador)
        cuenta_regresiva(jugador, "¡NIVEL 1 LISTO!", "NIVEL 2 EN", SEGUNDOS_ESPERA)
    else:
        terminar_por_victoria(jugador)

# -----------------------------------------
# HISTORIAL CSV Y FINALIZACION
# -----------------------------------------
# ------------------------------------------------------------
# GUARDAR RESULTADOS EN historial.csv
# ------------------------------------------------------------
# Guarda fecha, nombres, reinicios, ganador y duración.
# El archivo se abre en modo "a" (agregar), así que no borra
# los resultados de partidas anteriores.
# resultado_guardado evita registrar dos veces la misma partida.
def guardar_resultado(ganador):
    global resultado_guardado
    if resultado_guardado:
        return

    fecha = datetime.now().strftime("%d/%m/%Y")
    tiempo_usado = TIEMPO_INICIAL - tiempo_restante
    tiempo = "{:02d}:{:02d}".format(tiempo_usado // 60, tiempo_usado % 60)
    archivo_existe = os.path.exists("historial.csv")
    tiene_contenido = archivo_existe and os.path.getsize("historial.csv") > 0

    with open("historial.csv", "a", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        if not tiene_contenido:
            escritor.writerow(["fecha", "nombre_j1", "reinicios_j1",
                               "nombre_j2", "reinicios_j2", "ganador", "tiempo"])
        escritor.writerow([fecha, nombre_j1, reinicios_j1, nombre_j2,
                           reinicios_j2, ganador, tiempo])
    resultado_guardado = True

# ------------------------------------------------------------
# FINALIZAR POR VICTORIA
# ------------------------------------------------------------
# Marca la partida como terminada, muestra el ganador,
# guarda el resultado y desactiva todos los botones.
def terminar_por_victoria(jugador):
    global juego_terminado
    juego_terminado = True
    for numero in (1, 2):
        cortar_animacion(numero)
    ganador = nombre_j1 if jugador == 1 else nombre_j2
    etiqueta_mensaje.config(text="¡" + ganador + " ha ganado!")
    guardar_resultado(ganador)
    desactivar_botones()
    messagebox.showinfo("Fin del juego",
                        "¡Felicidades " + ganador + "! Completaste los dos niveles.")

# ------------------------------------------------------------
# FINALIZAR POR TIEMPO
# ------------------------------------------------------------
# Compara el avance de los dos jugadores.
# Haber llegado al nivel 2 cuenta como más avance que seguir
# en el nivel 1. Si están en el mismo nivel, compara las
# casillas descubiertas en el nivel actual.
def finalizar_juego():
    global juego_terminado
    juego_terminado = True
    for numero in (1, 2):
        cortar_animacion(numero)

    # Se compara el avance total: primero cuenta el nivel y luego las casillas.
    # Multiplicar por 64 hace que cualquier avance del nivel 2
    # sea mayor que cualquier avance posible del nivel 1.
    # Después se suman las casillas descubiertas del nivel actual.
    avance_j1 = (nivel_j1 - 1) * 64 + descubiertas_j1
    avance_j2 = (nivel_j2 - 1) * 64 + descubiertas_j2

    if avance_j1 > avance_j2:
        ganador = nombre_j1
    elif avance_j2 > avance_j1:
        ganador = nombre_j2
    else:
        ganador = "Empate"

    guardar_resultado(ganador)
    desactivar_botones()
    etiqueta_mensaje.config(text="Tiempo terminado. Resultado: " + ganador)
    messagebox.showinfo(
        "Tiempo terminado",
        "Resultado: " + ganador + "\n\n" +
        nombre_j1 + ": nivel " + str(nivel_j1) +
        ", " + str(descubiertas_j1) + " casillas en el nivel actual\n" +
        nombre_j2 + ": nivel " + str(nivel_j2) +
        ", " + str(descubiertas_j2) + " casillas en el nivel actual"
    )

# ------------------------------------------------------------
# FUNCIÓN: desactivar_botones
# ------------------------------------------------------------
# Bloquea todos los botones cuando la partida termina para
# impedir que los jugadores sigan descubriendo casillas.
def desactivar_botones():
    for jugador in (1, 2):
        for boton in botones[jugador]:
            boton.config(state="disabled")

# ------------------------------------------------------------
# ASIGNAR LAS TECLAS Y EJECUTAR EL PROGRAMA
# ------------------------------------------------------------
# bind_all permite escuchar las teclas desde cualquier parte
# de la ventana, incluso si el foco está sobre un botón.
# El primer enlace recibe las teclas WASD y ESPACIO.
# Los enlaces específicos reciben las flechas y ENTER del
# jugador 2. Finalmente, mainloop mantiene abierta la ventana.
# -----------------------------------------
# CONTROLES Y ARRANQUE
# -----------------------------------------
# ------------------------------------------------------------
# MENÚ PRINCIPAL Y CAMBIO DE PANTALLAS
# ------------------------------------------------------------
def detener_temporizador():
    global id_temporizador
    if id_temporizador is not None:
        ventana.after_cancel(id_temporizador)
        id_temporizador = None

# Deja la pantalla de juego como al inicio para poder jugar otra vez.
def preparar_pantalla_juego():
    global partida_iniciada, juego_terminado, tiempo_iniciado
    detener_temporizador()
    partida_iniciada = False
    juego_terminado = False
    tiempo_iniciado = False
    for jugador in (1, 2):
        cortar_animacion(jugador, completar=False)
        for widget in marcos_tablero[jugador].winfo_children():
            widget.destroy()
        botones[jugador] = []
        tableros[jugador] = None
        etiquetas[jugador]["nivel"].config(text="Nivel: 1")
        etiquetas[jugador]["reinicios"].config(text="Reinicios: 0")
        etiquetas[jugador]["puntos"].config(text="Casillas: 0")
    etiqueta_nombre_j1.config(text="Jugador 1")
    etiqueta_nombre_j2.config(text="Jugador 2")
    entrada_j1.config(state="normal")
    entrada_j2.config(state="normal")
    boton_iniciar.config(state="normal")
    etiqueta_tiempo.config(text="Tiempo: 05:00")
    etiqueta_mensaje.config(text="Ingresa los nombres y comienza la partida")

def mostrar_menu():
    global pantalla_actual
    pantalla_juego.pack_forget()
    pantalla_seleccion.pack_forget()
    pantalla_nombres.pack_forget()
    pantalla_menu.pack(fill="both", expand=True)
    pantalla_actual = "menu"
    ventana.focus_set()

def mostrar_juego():
    global pantalla_actual
    pantalla_menu.pack_forget()
    pantalla_seleccion.pack_forget()
    pantalla_nombres.pack_forget()
    preparar_pantalla_juego()
    aplicar_personajes()
    # Los nombres ya se pidieron antes: se copian a las entradas del tablero,
    # se ocultan y la partida comienza sola.
    for jugador, entrada in ((1, entrada_j1), (2, entrada_j2)):
        entrada.delete(0, "end")
        entrada.insert(0, nombres_jugadores[jugador])
    marco_nombres.pack_forget()
    boton_iniciar.pack_forget()
    pantalla_juego.pack(fill="both", expand=True)
    pantalla_actual = "juego"
    iniciar_partida()

def volver_al_menu():
    if partida_iniciada and not juego_terminado:
        if not messagebox.askyesno("Menú", "La partida en curso se perderá. ¿Volver al menú?"):
            return
    preparar_pantalla_juego()
    mostrar_menu()

def mostrar_instrucciones():
    messagebox.showinfo(
        "Instrucciones",
        "Cada jugador tiene su propio tablero.\n\n"
        "Jugador 1: W A S D para moverse y ESPACIO para descubrir.\n"
        "Jugador 2: FLECHAS para moverse y ENTER para descubrir.\n\n"
        "Nivel 1: tablero de 3x3 con 1 mina.\n"
        "Nivel 2: tablero de 8x8 con 10 minas.\n\n"
        "Si pisas una mina, tu nivel se reinicia.\n"
        "Gana quien complete los dos niveles primero o quien lleve\n"
        "más avance cuando se acaben los 5 minutos."
    )

# Muestra en una tabla las partidas guardadas en historial.csv.
def mostrar_historial():
    filas = []
    if os.path.exists("historial.csv"):
        with open("historial.csv", newline="", encoding="utf-8") as archivo:
            filas = list(csv.reader(archivo))
    if len(filas) < 2:
        messagebox.showinfo("Historial", "Todavía no hay partidas guardadas.")
        return
    ventana_historial = tk.Toplevel(ventana)
    ventana_historial.title("Historial de partidas")
    columnas = filas[0]
    tabla = ttk.Treeview(ventana_historial, columns=columnas,
                         show="headings", height=12)
    for columna in columnas:
        tabla.heading(columna, text=columna)
        tabla.column(columna, width=110, anchor="center")
    for fila in reversed(filas[1:]):
        tabla.insert("", "end", values=fila)
    tabla.pack(padx=10, pady=10)

# ------------------------------------------------------------
# RANKING CALCULADO POR EL MOTOR DE C++
# ------------------------------------------------------------
# Flujo completo, cada vez que se abre o se busca:
#   1. Python guarda registros.csv (a partir de historial.csv) y lo cierra.
#   2. Python ejecuta motor_cpp/motor con subprocess.run().
#   3. C++ lee registros.csv, ordena, busca y escribe ranking.csv.
#   4. Python lee ranking.csv y lo muestra en esta tabla.
# El código de los pasos 1, 2 y 4 está en puente_cpp.py.
TITULOS_RANKING = {"puesto": "Puesto", "nombre": "Jugador", "partidas": "Partidas",
                   "victorias": "Ganadas", "empates": "Empates", "derrotas": "Perdidas",
                   "puntos": "Puntos", "reinicios": "Reinicios", "tiempo_total": "Tiempo"}
ventana_ranking = None

def formatear_tiempo(segundos):
    try:
        total = int(segundos)
    except ValueError:
        return segundos
    return "{:d}:{:02d}".format(total // 60, total % 60)

def mostrar_ranking():
    global ventana_ranking
    if puente_cpp is None:
        messagebox.showerror("Ranking", "No se encontró el archivo puente_cpp.py junto al juego.")
        return
    if ventana_ranking is not None and ventana_ranking.winfo_exists():
        ventana_ranking.lift()
        ventana_ranking.focus_force()
        return

    ventana_ranking = tk.Toplevel(ventana)
    ventana_ranking.title("Ranking de jugadores")
    ventana_ranking.geometry("900x540")
    ventana_ranking.configure(bg=COLOR_FONDO)

    # Barra superior: búsqueda y algoritmo de ordenamiento
    barra = tk.Frame(ventana_ranking, bg=COLOR_FONDO)
    barra.pack(fill="x", padx=10, pady=(10, 4))
    tk.Label(barra, text="Buscar:", font=fuente(11), bg=COLOR_FONDO).pack(side="left")
    texto_busqueda = tk.StringVar()
    campo = tk.Entry(barra, textvariable=texto_busqueda, width=18, font=fuente(12, False))
    campo.pack(side="left", padx=6)
    tk.Label(barra, text="Orden:", font=fuente(11), bg=COLOR_FONDO).pack(side="left", padx=(14, 0))
    algoritmo = tk.StringVar(value="merge")
    ttk.Combobox(barra, textvariable=algoritmo, values=("merge", "quick"),
                 width=7, state="readonly").pack(side="left", padx=6)

    estilo = ttk.Style()
    estilo.configure("Treeview", font=fuente(11, False), rowheight=26)
    estilo.configure("Treeview.Heading", font=fuente(11))
    columnas = puente_cpp.ENCABEZADO_RANKING
    tabla_rank = ttk.Treeview(ventana_ranking, columns=columnas, show="headings", height=14)
    for columna in columnas:
        tabla_rank.heading(columna, text=TITULOS_RANKING.get(columna, columna))
        tabla_rank.column(columna, width=190 if columna == "nombre" else 80, anchor="center")
    tabla_rank.tag_configure("oro", background="#fde68a")
    tabla_rank.tag_configure("plata", background="#e5e7eb")
    tabla_rank.tag_configure("bronce", background="#fed7aa")
    tabla_rank.pack(fill="both", expand=True, padx=10, pady=6)

    mensaje = tk.Label(ventana_ranking, text="", font=fuente(12), bg=COLOR_FONDO)
    mensaje.pack(fill="x", padx=10)
    detalle = tk.Label(ventana_ranking, text="", font=fuente(9, False), bg=COLOR_FONDO, fg="#475569")
    detalle.pack(fill="x", padx=10, pady=(0, 10))

    # Ejecuta todo el flujo con el texto indicado y rellena la tabla.
    def cargar(consulta=""):
        tabla_rank.delete(*tabla_rank.get_children())
        try:
            resultado = puente_cpp.obtener_ranking(os.path.abspath("historial.csv"),
                                                   consulta, algoritmo.get())
        except (puente_cpp.ErrorMotor, OSError) as error:
            mensaje.config(text="No se pudo calcular el ranking.", fg="#b91c1c")
            detalle.config(text="")
            messagebox.showerror("Motor de C++", str(error), parent=ventana_ranking)
            return
        cols = resultado["columnas"]
        for fila in resultado["filas"]:
            valores = list(fila)
            if "tiempo_total" in cols:
                posicion = cols.index("tiempo_total")
                valores[posicion] = formatear_tiempo(valores[posicion])
            etiqueta = {"1": "oro", "2": "plata", "3": "bronce"}.get(fila[0], "")
            tabla_rank.insert("", "end", values=valores, tags=(etiqueta,))
        mensaje.config(text=resultado["mensaje"],
                       fg="#0f172a" if resultado["estado"] == "ok" else "#b45309")
        datos = resultado["datos"]
        detalle.config(text="C++ | {} registros leídos ({} inválidos) | orden {} | {:.2f} ms | "
                            "memoria pico {:.1f} KB | bytes sin liberar: {}".format(
                                datos.get("registros", 0), datos.get("invalidas", 0),
                                datos.get("algoritmo", "?"), datos.get("tiempo_us", 0) / 1000,
                                datos.get("pico_bytes", 0) / 1024, datos.get("bytes_vivos", 0)))

    def ver_todo():
        texto_busqueda.set("")
        cargar("")

    tk.Button(barra, text="BUSCAR", font=fuente(11), bg="lightgreen",
              command=lambda: cargar(texto_busqueda.get())).pack(side="left", padx=4)
    tk.Button(barra, text="VER TODO", font=fuente(11), bg="lightblue",
              command=ver_todo).pack(side="left", padx=4)
    campo.bind("<Return>", lambda e: cargar(texto_busqueda.get()))
    campo.focus_set()
    cargar("")

# ------------------------------------------------------------
# SELECCIÓN DE PERSONAJES
# ------------------------------------------------------------
# Las imágenes de los personajes van en la carpeta imagenes/personajes
# (un archivo por personaje; el nombre del archivo es el nombre que se
# muestra). Se usan hasta 8. Si la carpeta está vacía, se muestran
# casillas de colores. Cada jugador mueve su cursor con sus teclas y
# confirma con ESPACIO (J1) o ENTER (J2).
MAX_PERSONAJES = 4          # el tablero del fondo está hecho para 4 personajes
MAX_CUADROS_PERSONAJE = 24     # máximo de cuadros que se cargan de un GIF
SLOT = 120                     # tamaño de cada casilla
SEP = 20                       # separación horizontal entre casillas
SEP_V = 44                     # separación vertical (caben los nombres)
COLORES_JUGADOR = {1: "#60a5fa", 2: "#4ade80"}
COLORES_RELLENO = ["#ef4444", "#f97316", "#eab308", "#22c55e",
                   "#14b8a6", "#3b82f6", "#8b5cf6", "#ec4899"]
personajes = []                # lista de diccionarios con nombre e imágenes
columnas_sel = 4
sel_pos = {1: 0, 2: 1}         # casilla donde está el cursor de cada jugador
sel_listo = {1: False, 2: False}
sel_elegido = {1: None, 2: None}
sel_mensaje = ""
nombres_jugadores = {1: "Jugador 1", 2: "Jugador 2"}   # se piden en la pantalla de nombres
ids_casillas = {}              # elementos del Canvas que se animan
ids_panel = {}
tick_anim = 0                  # contador del temporizador de animación

def hex_color(rgb):
    return "#%02x%02x%02x" % tuple(int(v) for v in rgb)

def rgb_de_hex(texto):
    return tuple(int(texto[i:i + 2], 16) for i in (1, 3, 5))

def oscurecer(rgb, factor):
    return tuple(int(v * factor) for v in rgb)

def aclarar(rgb):
    return tuple(min(255, int(v * 0.5 + 127)) for v in rgb)

# Busca el color más frecuente del personaje (sin contar negro, blanco ni
# grises) para usarlo como borde de su casilla. Cada personaje tiene el suyo.
def color_dominante(imagen):
    cuenta = {}
    muestra = imagen.resize((32, 32)).convert("RGBA").load()
    for posicion in range(32 * 32):
        r, g, b, a = muestra[posicion % 32, posicion // 32]
        if a < 128 or max(r, g, b) < 70 or min(r, g, b) > 215:
            continue
        if max(r, g, b) - min(r, g, b) < 30:
            continue
        datos = cuenta.setdefault((r // 48, g // 48, b // 48), [0, 0, 0, 0])
        datos[0] += 1
        datos[1] += r
        datos[2] += g
        datos[3] += b
    if not cuenta:
        return (150, 160, 190)
    n, sr, sg, sb = max(cuenta.values())
    return (sr // n, sg // n, sb // n)

def cargar_personajes():
    global columnas_sel
    carpeta = os.path.join(CARPETA_IMAGENES, "personajes")
    archivos = []
    if os.path.isdir(carpeta):
        archivos = sorted(f for f in os.listdir(carpeta)
                          if f.lower().endswith(EXTENSIONES))
    remuestreo = getattr(Image, "Resampling", Image).LANCZOS if HAY_PIL else None
    for archivo in archivos[:MAX_PERSONAJES]:
        ruta = os.path.join(carpeta, archivo)
        nombre = os.path.splitext(archivo)[0].replace("_", " ").upper()
        try:
            cuadros_g, cuadros_p, retardo = [], [], 100
            borde = (136, 150, 184)
            if HAY_PIL:
                # Funciona con imágenes fijas (1 cuadro) y con GIF animados.
                original = Image.open(ruta)
                total = getattr(original, "n_frames", 1)
                paso = max(1, total // MAX_CUADROS_PERSONAJE)
                for n in range(0, total, paso):
                    original.seek(n)
                    cuadro = original.convert("RGBA")
                    if n == 0:
                        borde = color_dominante(cuadro)
                    cuadros_g.append(ImageTk.PhotoImage(cuadro.resize((96, 96), remuestreo)))
                    cuadros_p.append(ImageTk.PhotoImage(cuadro.resize((32, 32), remuestreo)))
                retardo = max(30, original.info.get("duration", 100) * paso)
                grande, pequena = cuadros_g[0], cuadros_p[0]
            else:
                grande = tk.PhotoImage(file=ruta)
                pequena = grande
        except Exception as error:
            print("No se pudo cargar el personaje", ruta, "->", error)
            continue
        personajes.append({"nombre": nombre, "grande": grande, "pequena": pequena,
                           "color": hex_color(oscurecer(borde, 0.35)),
                           "borde": hex_color(borde), "luz": hex_color(aclarar(borde)),
                           "cuadros_grande": cuadros_g,
                           "cuadros_pequena": cuadros_p, "retardo": retardo})
    # Si faltan imágenes, se completan con casillas de colores.
    minimo = 2 if personajes else MAX_PERSONAJES
    while len(personajes) < minimo:
        n = len(personajes)
        personajes.append({"nombre": "PERSONAJE " + str(n + 1), "grande": None,
                           "pequena": None,
                           "color": hex_color(oscurecer(rgb_de_hex(COLORES_RELLENO[n % 8]), 0.45)),
                           "borde": COLORES_RELLENO[n % 8],
                           "luz": hex_color(aclarar(rgb_de_hex(COLORES_RELLENO[n % 8]))),
                           "cuadros_grande": [], "cuadros_pequena": [], "retardo": 100})
    columnas_sel = min(4, len(personajes))

cargar_personajes()

# Devuelve el cuadro del GIF que toca mostrar en este momento.
# tamano es "grande" (casilla y panel) o "pequena" (avatar del tablero).
def cuadro_actual(personaje, tamano):
    cuadros = personaje["cuadros_" + tamano]
    if len(cuadros) < 2:
        return personaje[tamano]
    return cuadros[(tick_anim * 100 // personaje["retardo"]) % len(cuadros)]

# Se ejecuta cada 100 ms y cambia el cuadro de los personajes animados.
def animar_personajes():
    global tick_anim
    tick_anim += 1
    if pantalla_actual == "seleccion":
        bajo_cursor = (sel_pos[1], sel_pos[2])
        for i, elemento in ids_casillas.items():
            if len(personajes[i]["cuadros_grande"]) > 1:
                # Solo se mueve si algún jugador tiene el cursor encima;
                # si no, se queda quieto en su primer cuadro.
                imagen = (cuadro_actual(personajes[i], "grande")
                          if i in bajo_cursor else personajes[i]["grande"])
                pantalla_seleccion.itemconfig(elemento, image=imagen)
        for jugador, elemento in ids_panel.items():
            personaje = personajes[sel_pos[jugador]]
            if elemento is not None and len(personaje["cuadros_grande"]) > 1:
                pantalla_seleccion.itemconfig(
                    elemento, image=cuadro_actual(personaje, "grande"))
    elif pantalla_actual == "juego":
        for jugador in (1, 2):
            indice = sel_elegido[jugador]
            if indice is not None and len(personajes[indice]["cuadros_pequena"]) > 1:
                paneles[jugador].itemconfig(
                    avatares[jugador], image=cuadro_actual(personajes[indice], "pequena"))
    ventana.after(100, animar_personajes)

# Dibuja un rótulo: usa la imagen "rot_<clave>" si existe y, si no, el texto.
def rotulo(lienzo, x, y, clave, texto, color, tamano, **opciones):
    imagen = imgs.get("rot_" + clave)
    if imagen:
        return lienzo.create_image(x, y, image=imagen, **opciones)
    return lienzo.create_text(x, y, text=texto, fill=color,
                              font=fuente(tamano), **opciones)

# Botón hecho con imágenes: boton_<clave>, boton_<clave>_hover y boton_<clave>_off
# (apagado). "activo" es una función que dice si el botón se puede pulsar.
# Si no existe la imagen, se crea un botón normal de Tkinter.
def boton_imagen(lienzo, x, y, clave, texto, color, comando, activo=None):
    datos = {"lienzo": lienzo, "clave": clave, "item": None, "tk": None,
             "activo": activo or (lambda: True)}
    if imgs.get("boton_" + clave):
        elemento = lienzo.create_image(x, y, image=imgs["boton_" + clave])
        datos["item"] = elemento
        lienzo.tag_bind(elemento, "<Button-1>",
                        lambda e: comando() if datos["activo"]() else None)
        lienzo.tag_bind(elemento, "<Enter>", lambda e: refrescar_boton(datos, True))
        lienzo.tag_bind(elemento, "<Leave>", lambda e: refrescar_boton(datos, False))
    else:
        boton = tk.Button(lienzo, text=texto, width=14, font=fuente(13),
                          bg=color, command=comando)
        lienzo.create_window(x, y, window=boton)
        datos["tk"] = boton
    refrescar_boton(datos)
    return datos

# Muestra la imagen que corresponde al estado del botón.
def refrescar_boton(datos, encima=False):
    clave = datos["clave"]
    habilitado = datos["activo"]()
    if datos["tk"] is not None:
        datos["tk"].config(state="normal" if habilitado else "disabled")
        return
    if not habilitado and imgs.get("boton_" + clave + "_off"):
        imagen = imgs["boton_" + clave + "_off"]
    elif habilitado and encima and imgs.get("boton_" + clave + "_hover"):
        imagen = imgs["boton_" + clave + "_hover"]
    else:
        imagen = imgs["boton_" + clave]
    datos["lienzo"].itemconfig(datos["item"], image=imagen)
    datos["lienzo"].config(cursor="hand2" if (encima and habilitado) else "")

# Devuelve la esquina superior izquierda de la casilla número i.
# La cuadrícula queda centrada dentro del tablero del fondo.
def pos_casilla(i):
    filas = (len(personajes) + columnas_sel - 1) // columnas_sel
    ancho = columnas_sel * SLOT + (columnas_sel - 1) * SEP
    alto = filas * SLOT + (filas - 1) * SEP_V
    fila, columna = divmod(i, columnas_sel)
    return ((1050 - ancho) // 2 + columna * (SLOT + SEP),
            300 - alto // 2 + fila * (SLOT + SEP_V))

PY = 455   # parte superior de los paneles de jugador

# Redibuja cursores, nombres, paneles de los jugadores y mensajes.
# El nombre del J1 va arriba de su casilla y el del J2 abajo, centrados.
def dibujar_seleccion():
    lienzo = pantalla_seleccion
    lienzo.delete("dinamico")
    for jugador, x0 in ((1, 110), (2, 580)):
        color = COLORES_JUGADOR[jugador]
        indice = sel_pos[jugador]
        personaje = personajes[indice]
        # Panel del jugador
        lienzo.create_rectangle(x0, PY, x0 + 360, PY + 195, fill="#16213a",
                                outline=color, width=4, tags="dinamico")
        rotulo(lienzo, x0 + 180, PY + 28, "jugador" + str(jugador),
               "JUGADOR " + str(jugador), color, 16, tags="dinamico")
        ids_panel[jugador] = None
        if personaje["grande"]:
            ids_panel[jugador] = lienzo.create_image(
                x0 + 80, PY + 115, image=cuadro_actual(personaje, "grande"), tags="dinamico")
        else:
            lienzo.create_rectangle(x0 + 32, PY + 67, x0 + 128, PY + 163,
                                    fill=personaje["color"], outline=personaje["borde"],
                                    width=3, tags="dinamico")
        lienzo.create_text(x0 + 245, PY + 85, text=nombres_jugadores[jugador], fill="white",
                           font=fuente(15), tags="dinamico")
        if sel_listo[jugador]:
            rotulo(lienzo, x0 + 245, PY + 125, "listo", "¡LISTO!", "#fde047", 12, tags="dinamico")
        else:
            rotulo(lienzo, x0 + 245, PY + 125, "elige", "Elige tu personaje", "#cbd5e1", 12,
                   tags="dinamico")
        rotulo(lienzo, x0 + 180, PY + 176, "ayuda" + str(jugador),
               "W A S D + ESPACIO" if jugador == 1 else "FLECHAS + ENTER",
               "#94a3b8", 10, tags="dinamico")
        # Cursor sobre la casilla (J1 por fuera, J2 por dentro)
        x, y = pos_casilla(indice)
        margen = -9 if jugador == 1 else 10
        lienzo.create_rectangle(x + margen, y + margen, x + SLOT - margen,
                                y + SLOT - margen, outline=color, width=4, tags="dinamico")
        # Nombre del jugador: J1 arriba, J2 abajo, centrados en la casilla
        ty = y - 18 if jugador == 1 else y + SLOT + 18
        lienzo.create_text(x + SLOT // 2, ty, text=nombres_jugadores[jugador],
                           fill=color, font=fuente(12), tags="dinamico")
        if sel_listo[jugador]:
            rotulo(lienzo, x + SLOT // 2, y + SLOT - 14, "listo" + str(jugador),
                   "LISTO", color, 11, tags="dinamico")
    if sel_mensaje:
        rotulo(lienzo, 525, 437, "ocupado", sel_mensaje, "#fde047", 13, tags="dinamico")
    refrescar_boton(boton_comenzar)

def mover_seleccion(jugador, df, dc):
    global sel_mensaje
    sel_mensaje = ""
    filas = (len(personajes) + columnas_sel - 1) // columnas_sel
    fila, columna = divmod(sel_pos[jugador], columnas_sel)
    fila = max(0, min(filas - 1, fila + df))
    columna = max(0, min(columnas_sel - 1, columna + dc))
    nuevo = fila * columnas_sel + columna
    if nuevo < len(personajes):
        sel_pos[jugador] = nuevo
    dibujar_seleccion()

# Confirma el personaje; si el jugador ya estaba listo, cancela su elección.
def confirmar_personaje(jugador):
    global sel_mensaje
    otro = 2 if jugador == 1 else 1
    sel_mensaje = ""
    if sel_listo[jugador]:
        sel_listo[jugador] = False
        sel_elegido[jugador] = None
    elif sel_listo[otro] and sel_elegido[otro] == sel_pos[jugador]:
        sel_mensaje = "Ese personaje ya fue elegido por el otro jugador."
    else:
        sel_listo[jugador] = True
        sel_elegido[jugador] = sel_pos[jugador]
    dibujar_seleccion()

TECLAS_SEL = {
    1: {"w": (-1, 0), "s": (1, 0), "a": (0, -1), "d": (0, 1), "space": "ok"},
    2: {"Up": (-1, 0), "Down": (1, 0), "Left": (0, -1), "Right": (0, 1), "Return": "ok"},
}

def teclas_seleccion(jugador, tecla):
    accion = TECLAS_SEL[jugador].get(tecla)
    if accion is None:
        return
    if accion == "ok":
        confirmar_personaje(jugador)
    elif not sel_listo[jugador]:
        mover_seleccion(jugador, accion[0], accion[1])

def mostrar_seleccion():
    global pantalla_actual, sel_mensaje
    pantalla_menu.pack_forget()
    pantalla_nombres.pack_forget()
    pantalla_seleccion.pack(fill="both", expand=True)
    pantalla_actual = "seleccion"
    sel_pos[1], sel_pos[2] = 0, min(1, len(personajes) - 1)
    sel_listo[1] = sel_listo[2] = False
    sel_elegido[1] = sel_elegido[2] = None
    sel_mensaje = ""
    dibujar_seleccion()
    ventana.focus_set()

def comenzar_desde_seleccion():
    if sel_listo[1] and sel_listo[2]:
        mostrar_juego()

# Quita las tildes para comparar nombres (Piraña -> pirana).
def quitar_acentos(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto)
                   if unicodedata.category(c) != "Mn")

# Busca el sprite grande de un personaje en imagenes/sprites.
# 1. Si el nombre de un archivo coincide con el del personaje
#    (bowser.png para BOWSER), usa ese.
# 2. Si ninguno coincide, usa el archivo que ocupa el mismo lugar
#    (el 1.er personaje con el 1.er sprite, en orden alfabético).
def buscar_sprite(personaje, indice):
    carpeta = os.path.join(CARPETA_IMAGENES, "sprites")
    if not os.path.isdir(carpeta):
        return None
    archivos = sorted(f for f in os.listdir(carpeta) if f.lower().endswith(EXTENSIONES))
    nombre = quitar_acentos(personaje["nombre"]).lower()
    for archivo in archivos:
        base = quitar_acentos(os.path.splitext(archivo)[0]).lower().replace("_", " ")
        if base in nombre or nombre in base:
            return os.path.join(carpeta, archivo)
    if indice is not None and indice < len(archivos):
        return os.path.join(carpeta, archivos[indice])
    return None

# Arma el fondo del panel de un jugador: un degradado con los colores de su
# personaje, el sprite agrandado para que llene todo el alto del panel (como
# en el VS de Tetris Attack) y una franja oscura semitransparente arriba,
# donde van el nombre y los contadores.
def crear_fondo_panel(personaje, indice, jugador):
    if not HAY_PIL or personaje is None:
        return None
    remuestreo = getattr(Image, "Resampling", Image).LANCZOS
    color_alto = oscurecer(rgb_de_hex(personaje["borde"]), 0.75)
    color_bajo = oscurecer(rgb_de_hex(personaje["borde"]), 0.30)
    fondo = Image.new("RGBA", (PANEL_W, PANEL_H))
    pincel = ImageDraw.Draw(fondo)
    for y in range(PANEL_H):
        t = y / (PANEL_H - 1)
        relleno = tuple(int(color_alto[k] + (color_bajo[k] - color_alto[k]) * t)
                        for k in range(3)) + (255,)
        pincel.line([(0, y), (PANEL_W, y)], fill=relleno)
    ruta = buscar_sprite(personaje, indice)
    if ruta:
        try:
            sprite = Image.open(ruta).convert("RGBA")
            if jugador == 1 and VOLTEAR_J1:
                sprite = ImageOps.mirror(sprite)
            # Se agranda lo necesario para que quepa completo en el panel.
            factor = min(PANEL_H / sprite.height, PANEL_W / sprite.width)
            nuevo = (round(sprite.width * factor), round(sprite.height * factor))
            sprite = sprite.resize(nuevo, remuestreo)
            fondo.alpha_composite(sprite, ((PANEL_W - nuevo[0]) // 2, PANEL_H - nuevo[1]))
        except Exception as error:
            print("No se pudo cargar el sprite", ruta, "->", error)
    franja = Image.new("RGBA", (PANEL_W, ALTO_CABECERA), (11, 18, 38, 185))
    zona = Image.alpha_composite(fondo.crop((0, 0, PANEL_W, ALTO_CABECERA)), franja)
    fondo.paste(zona, (0, 0))
    ImageDraw.Draw(fondo).line([(0, ALTO_CABECERA), (PANEL_W, ALTO_CABECERA)],
                               fill=personaje["borde"], width=3)
    return ImageTk.PhotoImage(fondo)

# Muestra el personaje elegido en el panel de cada jugador: el avatar pequeño
# junto al nombre y el sprite grande de fondo.
def aplicar_personajes():
    for jugador in (1, 2):
        indice = sel_elegido[jugador]
        personaje = personajes[indice] if indice is not None else None
        lienzo = paneles[jugador]
        avatar = personaje["pequena"] if personaje else None
        lienzo.itemconfig(avatares[jugador], image=avatar if avatar else "")
        fondos_panel[jugador] = crear_fondo_panel(personaje, indice, jugador)
        if fondos_panel[jugador] is not None:
            lienzo.itemconfig(fondos_items[jugador], image=fondos_panel[jugador])
        else:
            lienzo.itemconfig(fondos_items[jugador], image="")
        if personaje:
            lienzo.itemconfig(fondos_color[jugador], fill=personaje["color"])

# Pantalla de selección: un Canvas con el fondo, las casillas y los botones.
pantalla_seleccion = tk.Canvas(ventana, width=1050, height=800,
                               highlightthickness=0, bg=COLOR_MENU)
if imgs["fondo_seleccion"]:
    pantalla_seleccion.create_image(0, 0, image=imgs["fondo_seleccion"], anchor="nw")
rotulo(pantalla_seleccion, 525, 82, "titulo_seleccion", "ELIGE TU PERSONAJE", "white", 34)
for numero_personaje, personaje in enumerate(personajes):
    x, y = pos_casilla(numero_personaje)
    pantalla_seleccion.create_rectangle(x - 3, y - 3, x + SLOT + 3, y + SLOT + 3,
                                        fill="#0b0b16", outline="")       # sombra
    pantalla_seleccion.create_rectangle(x + 3, y + 3, x + SLOT - 3, y + SLOT - 3,
                                        fill=personaje["color"],
                                        outline=personaje["borde"], width=6)
    pantalla_seleccion.create_rectangle(x + 9, y + 9, x + SLOT - 9, y + SLOT - 9,
                                        outline=personaje["luz"], width=1)  # luz interior
    if personaje["grande"]:
        ids_casillas[numero_personaje] = pantalla_seleccion.create_image(
            x + SLOT // 2, y + SLOT // 2, image=personaje["grande"])
    else:
        pantalla_seleccion.create_text(x + SLOT // 2, y + SLOT // 2, text="?",
                                       fill="white", font=fuente(36))

boton_volver_sel = boton_imagen(pantalla_seleccion, 360, 715, "volver", "VOLVER",
                                "lightcoral", lambda: mostrar_nombres())
boton_comenzar = boton_imagen(pantalla_seleccion, 690, 715, "comenzar", "COMENZAR",
                              "lightgreen", comenzar_desde_seleccion,
                              lambda: sel_listo[1] and sel_listo[2])

animar_personajes()


# ------------------------------------------------------------
# PANTALLA DE NOMBRES
# ------------------------------------------------------------
# Primero se piden los nombres de los jugadores y después se
# eligen los personajes. Se valida lo mismo que antes: que no
# estén vacíos y que los dos nombres sean diferentes.
def mostrar_nombres():
    global pantalla_actual
    pantalla_menu.pack_forget()
    pantalla_seleccion.pack_forget()
    pantalla_nombres.pack(fill="both", expand=True)
    pantalla_actual = "nombres"
    entrada_nombre1.focus_set()

def continuar_nombres():
    nombre1 = entrada_nombre1.get().strip()
    nombre2 = entrada_nombre2.get().strip()
    if nombre1 == "" or nombre2 == "":
        messagebox.showwarning("Nombres", "Debes ingresar los nombres de los dos jugadores.")
        return
    if nombre1.lower() == nombre2.lower():
        messagebox.showwarning("Nombres", "Los jugadores deben tener nombres diferentes.")
        return
    nombres_jugadores[1] = nombre1
    nombres_jugadores[2] = nombre2
    mostrar_seleccion()

pantalla_nombres = tk.Canvas(ventana, width=1050, height=800,
                             highlightthickness=0, bg=COLOR_MENU)
if imgs["fondo_seleccion"]:
    pantalla_nombres.create_image(0, 0, image=imgs["fondo_seleccion"], anchor="nw")
rotulo(pantalla_nombres, 525, 82, "titulo_nombres", "¿QUIÉNES JUEGAN?", "white", 34)

# Los nombres pueden tener máximo 14 letras para que quepan en los paneles.
limite_nombre = (ventana.register(lambda texto: len(texto) <= 14), "%P")
rotulo(pantalla_nombres, 525, 218, "jugador1", "JUGADOR 1", COLORES_JUGADOR[1], 18)
entrada_nombre1 = tk.Entry(pantalla_nombres, width=16, font=fuente(20, False),
                           justify="center", validate="key",
                           validatecommand=limite_nombre)
pantalla_nombres.create_window(525, 258, window=entrada_nombre1)
rotulo(pantalla_nombres, 525, 322, "jugador2", "JUGADOR 2", COLORES_JUGADOR[2], 18)
entrada_nombre2 = tk.Entry(pantalla_nombres, width=16, font=fuente(20, False),
                           justify="center", validate="key",
                           validatecommand=limite_nombre)
pantalla_nombres.create_window(525, 362, window=entrada_nombre2)

# ENTER pasa del primer nombre al segundo. En el segundo continúa, pero
# con un pequeño retraso para que ese mismo ENTER no cuente en la selección.
entrada_nombre1.bind("<Return>", lambda e: entrada_nombre2.focus_set())
entrada_nombre2.bind("<Return>", lambda e: ventana.after(150, continuar_nombres))

boton_volver_nom = boton_imagen(pantalla_nombres, 360, 715, "volver", "VOLVER",
                                "lightcoral", mostrar_menu)
boton_continuar_nom = boton_imagen(pantalla_nombres, 690, 715, "continuar", "CONTINUAR",
                                   "lightgreen", continuar_nombres)

# El menú es un Canvas: así el texto y los botones se dibujan
# encima de la imagen de fondo sin recuadros grises.
pantalla_menu = tk.Canvas(ventana, width=1050, height=800,
                          highlightthickness=0, bg=COLOR_MENU)
# Si el fondo es un GIF, esta función cambia de cuadro cada cierto tiempo.
def animar_fondo(n=0):
    if pantalla_menu.winfo_ismapped():
        pantalla_menu.itemconfig(fondo_id, image=fondo_cuadros[n])
    ventana.after(fondo_retardo, animar_fondo, (n + 1) % len(fondo_cuadros))

if imgs["fondo_menu"]:
    fondo_id = pantalla_menu.create_image(0, 0, image=imgs["fondo_menu"], anchor="nw")
    if len(fondo_cuadros) > 1:
        animar_fondo()
if imgs["logo"]:
    pantalla_menu.create_image(525, 170, image=imgs["logo"])
else:
    pantalla_menu.create_text(525, 170, text="BUSCAMINAS\nDUELO", fill="white",
                              font=fuente(44), justify="center")

# Cada opción: (texto, función, nombre usado en las imágenes del botón).
opciones_menu = [("JUGAR", mostrar_nombres, "jugar"),
                 ("INSTRUCCIONES", mostrar_instrucciones, "instrucciones"),
                 ("HISTORIAL", mostrar_historial, "historial"),
                 ("RANKING", mostrar_ranking, "ranking"),
                 ("SALIR", ventana.destroy, "salir")]

# Cambia la imagen del botón cuando el mouse entra o sale.
def boton_encima(elemento, nombre, encima):
    normal = imgs["boton_" + nombre]
    resaltado = imgs["boton_" + nombre + "_hover"] or normal
    pantalla_menu.itemconfig(elemento, image=resaltado if encima else normal)
    pantalla_menu.config(cursor="hand2" if encima else "")

for numero_opcion, (texto, comando, nombre) in enumerate(opciones_menu):
    y_boton = 355 + numero_opcion * 72
    if imgs["boton_" + nombre]:
        # Con imagen: se dibuja directamente sobre el Canvas.
        elemento = pantalla_menu.create_image(525, y_boton, image=imgs["boton_" + nombre])
        pantalla_menu.tag_bind(elemento, "<Button-1>", lambda e, c=comando: c())
        pantalla_menu.tag_bind(elemento, "<Enter>",
                               lambda e, el=elemento, n=nombre: boton_encima(el, n, True))
        pantalla_menu.tag_bind(elemento, "<Leave>",
                               lambda e, el=elemento, n=nombre: boton_encima(el, n, False))
    else:
        # Sin imagen: botón normal. Aquí se cambian colores y letra.
        boton_menu = tk.Button(pantalla_menu, text=texto, width=20,
                               font=fuente(16), bg="#3b82f6", fg="white",
                               activebackground="#2563eb", activeforeground="white",
                               command=comando)
        pantalla_menu.create_window(525, y_boton, window=boton_menu)

marco_botones = tk.Frame(pantalla_juego)
pantalla_juego.create_window(15, 67, window=marco_botones, anchor="w")

boton_iniciar = tk.Button(
    marco_botones, text="INICIAR PARTIDA", font=fuente(12),
    bg="lightgreen", command=iniciar_partida
)
boton_iniciar.pack(side="left", padx=8)

tk.Button(
    marco_botones, text="MENÚ PRINCIPAL", font=fuente(12),
    bg="lightcoral", command=volver_al_menu
).pack(side="left", padx=8)

# bind_all permite detectar las teclas aunque el cursor esté sobre un botón.
ventana.bind_all("<KeyPress>", lambda event: tecla_j1(event))
ventana.bind_all("<KeyPress-Up>", lambda event: tecla_j2(event))
ventana.bind_all("<KeyPress-Down>", lambda event: tecla_j2(event))
ventana.bind_all("<KeyPress-Left>", lambda event: tecla_j2(event))
ventana.bind_all("<KeyPress-Right>", lambda event: tecla_j2(event))
ventana.bind_all("<KeyPress-Return>", lambda event: tecla_j2(event))

mostrar_menu()
ventana.mainloop()
