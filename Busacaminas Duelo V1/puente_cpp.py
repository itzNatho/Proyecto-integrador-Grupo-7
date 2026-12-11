# ============================================================
# puente_cpp.py  -  Comunicación Python <-> CSV <-> C++ (v1.0)
# ------------------------------------------------------------
# Flujo de ida (Python -> C++):
#   1. generar_registros() guarda y CIERRA registros.csv a partir
#      de historial.csv (una fila por jugador en cada partida).
#   2. ejecutar_motor() llama al ejecutable de C++ con subprocess.run().
# Flujo de vuelta (C++ -> Python):
#   3. leer_ranking() lee el ranking.csv que escribió C++.
#
# obtener_ranking() hace los tres pasos y devuelve un diccionario
# listo para mostrar en la interfaz. Este módulo no usa tkinter,
# así que se puede probar solo, desde la terminal:
#   python puente_cpp.py            (muestra el ranking)
#   python puente_cpp.py ana        (busca jugadores que coincidan con "ana")
# ============================================================

import csv
import os
import shutil
import subprocess
import sys

CARPETA = os.path.dirname(os.path.abspath(__file__))
CARPETA_MOTOR = os.path.join(CARPETA, "motor_cpp")
CODIGO_MOTOR = os.path.join(CARPETA_MOTOR, "motor.cpp")
EJECUTABLE = os.path.join(CARPETA_MOTOR, "motor.exe" if os.name == "nt" else "motor")
RUTA_HISTORIAL = os.path.join(CARPETA, "historial.csv")
RUTA_REGISTROS = os.path.join(CARPETA, "registros.csv")
RUTA_RANKING = os.path.join(CARPETA, "ranking.csv")

ENCABEZADO_REGISTROS = ["fecha", "nombre", "resultado", "reinicios", "duracion_seg"]
ENCABEZADO_RANKING = ["puesto", "nombre", "partidas", "victorias", "empates",
                      "derrotas", "puntos", "reinicios", "tiempo_total"]
TIEMPO_MAXIMO = 20      # segundos que se espera al motor antes de cancelarlo


class ErrorMotor(Exception):
    """Algo falló al usar el motor de C++ o sus archivos."""


# ------------------------------------------------------------
# PREPARAR EL EJECUTABLE
# ------------------------------------------------------------
def compilar_motor():
    """Compila motor.cpp con g++ o clang++ si alguno está instalado."""
    compilador = shutil.which("g++") or shutil.which("clang++")
    if compilador is None:
        raise ErrorMotor(
            "No se encontró el ejecutable del motor y no hay compilador de C++ instalado.\n\n"
            "Compílalo a mano con:\n"
            "  g++ -std=c++17 -O2 -o motor_cpp/motor motor_cpp/motor.cpp\n"
            "(en Windows, el resultado debe llamarse motor.exe)")
    comando = [compilador, "-std=c++17", "-O2", "-o", EJECUTABLE, CODIGO_MOTOR]
    resultado = subprocess.run(comando, capture_output=True, timeout=120, cwd=CARPETA,
                               creationflags=_sin_ventana())
    if resultado.returncode != 0:
        detalle = resultado.stderr.decode("utf-8", errors="replace")[-800:]
        raise ErrorMotor("No se pudo compilar motor.cpp:\n" + detalle)


def asegurar_motor():
    """Se asegura de que exista el ejecutable (y que no sea más viejo que el código)."""
    if not os.path.exists(CODIGO_MOTOR) and not os.path.exists(EJECUTABLE):
        raise ErrorMotor("Falta la carpeta motor_cpp con motor.cpp junto al juego:\n" + CARPETA_MOTOR)
    desactualizado = (os.path.exists(EJECUTABLE) and os.path.exists(CODIGO_MOTOR) and
                      os.path.getmtime(CODIGO_MOTOR) > os.path.getmtime(EJECUTABLE))
    if not os.path.exists(EJECUTABLE) or desactualizado:
        compilar_motor()


def _sin_ventana():
    # En Windows evita que aparezca una consola negra al llamar al motor.
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


# ------------------------------------------------------------
# IDA: PYTHON -> registros.csv
# ------------------------------------------------------------
def duracion_a_segundos(texto):
    """Convierte 'MM:SS' en segundos. Si el texto es inválido devuelve 0."""
    try:
        minutos, segundos = texto.strip().split(":")
        return max(0, int(minutos) * 60 + int(segundos))
    except (ValueError, AttributeError):
        return 0


def generar_registros(ruta_historial=RUTA_HISTORIAL, ruta_salida=RUTA_REGISTROS):
    """Convierte historial.csv en registros.csv (dos filas por partida).

    El archivo se escribe dentro de un bloque 'with', así que queda cerrado
    antes de llamar a C++. Si el historial no existe o está vacío, se
    escribe solo el encabezado. Devuelve cuántas filas se escribieron.
    """
    filas = []
    if os.path.exists(ruta_historial) and os.path.getsize(ruta_historial) > 0:
        with open(ruta_historial, newline="", encoding="utf-8-sig") as archivo:
            lector = csv.reader(archivo)
            next(lector, None)                      # descarta el encabezado
            for fila in lector:
                if len(fila) < 7:                   # fila incompleta: se ignora
                    continue
                fecha, nombre1, reinicios1, nombre2, reinicios2, ganador, tiempo = [c.strip() for c in fila[:7]]
                if not nombre1 or not nombre2:
                    continue
                if ganador.lower() == "empate":
                    resultado1 = resultado2 = "E"
                elif ganador == nombre1:
                    resultado1, resultado2 = "G", "P"
                elif ganador == nombre2:
                    resultado1, resultado2 = "P", "G"
                else:
                    continue                        # ganador que no coincide con nadie
                segundos = duracion_a_segundos(tiempo)
                filas.append([fecha, nombre1, resultado1, _entero(reinicios1), segundos])
                filas.append([fecha, nombre2, resultado2, _entero(reinicios2), segundos])

    with open(ruta_salida, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(ENCABEZADO_REGISTROS)
        escritor.writerows(filas)
    return len(filas)


def _entero(texto):
    try:
        return max(0, int(texto))
    except ValueError:
        return 0


# ------------------------------------------------------------
# C++: subprocess.run()
# ------------------------------------------------------------
def ejecutar_motor(consulta="", algoritmo="merge", traza=False):
    """Llama al ejecutable de C++ y espera a que termine.

    La consulta viaja por la entrada estándar (en UTF-8) para no perder
    las tildes. Devuelve un diccionario con lo que imprimió el motor.
    """
    asegurar_motor()
    if os.path.exists(RUTA_RANKING):
        os.remove(RUTA_RANKING)                      # así nunca se lee un ranking viejo

    comando = [EJECUTABLE, RUTA_REGISTROS, RUTA_RANKING, "--algoritmo", algoritmo]
    entrada = None
    if consulta:
        comando.append("--consulta-stdin")
        entrada = (consulta.strip() + "\n").encode("utf-8")
    if traza:
        comando.append("--traza")

    try:
        resultado = subprocess.run(comando, input=entrada, capture_output=True,
                                   timeout=TIEMPO_MAXIMO, cwd=CARPETA,
                                   creationflags=_sin_ventana())
    except subprocess.TimeoutExpired:
        raise ErrorMotor("El motor de C++ tardó más de %d segundos y se canceló." % TIEMPO_MAXIMO)
    except OSError as error:
        raise ErrorMotor("No se pudo ejecutar el motor de C++: %s" % error)

    salida = resultado.stdout.decode("utf-8", errors="replace")
    errores = resultado.stderr.decode("utf-8", errors="replace").strip()
    if resultado.returncode != 0:
        raise ErrorMotor("El motor de C++ terminó con el código %d.\n%s" %
                         (resultado.returncode, errores or "Sin más detalles."))
    if not os.path.exists(RUTA_RANKING):
        raise ErrorMotor("El motor terminó bien, pero no creó ranking.csv.")
    return {"salida": salida, "datos": _leer_resumen(salida)}


def _leer_resumen(salida):
    """Convierte las líneas 'OK ...' y 'MEM ...' del motor en un diccionario."""
    datos = {}
    for linea in salida.splitlines():
        if linea.startswith(("OK ", "MEM ")):
            for pareja in linea.split()[1:]:
                if "=" in pareja:
                    clave, valor = pareja.split("=", 1)
                    datos[clave] = int(valor) if valor.lstrip("-").isdigit() else valor
    return datos


# ------------------------------------------------------------
# VUELTA: ranking.csv -> Python
# ------------------------------------------------------------
def leer_ranking(ruta=RUTA_RANKING):
    """Lee ranking.csv. Un archivo vacío o con solo encabezado da cero filas."""
    if not os.path.exists(ruta):
        raise ErrorMotor("No existe el archivo " + os.path.basename(ruta))
    columnas = list(ENCABEZADO_RANKING)
    filas = []
    if os.path.getsize(ruta) > 0:
        with open(ruta, newline="", encoding="utf-8-sig") as archivo:
            lector = csv.reader(archivo)
            encabezado = next(lector, None)
            if encabezado:
                columnas = encabezado
            for fila in lector:
                if len(fila) == len(columnas):       # ignora filas dañadas o vacías
                    filas.append(fila)
    return columnas, filas


# ------------------------------------------------------------
# TODO EL FLUJO
# ------------------------------------------------------------
def obtener_ranking(ruta_historial=RUTA_HISTORIAL, consulta="", algoritmo="merge", traza=False):
    """Python -> registros.csv -> C++ -> ranking.csv -> Python.

    Devuelve un diccionario con:
      columnas, filas   -> lo que se muestra en la tabla
      estado            -> "ok", "sin_registros" o "sin_coincidencias"
      mensaje           -> texto para mostrar al usuario
      datos, salida     -> lo que informó el motor (tiempo, memoria, ...)
    Lanza ErrorMotor si algo falla.
    """
    consulta = (consulta or "").strip()
    total = generar_registros(ruta_historial)
    ejecucion = ejecutar_motor(consulta, algoritmo, traza)
    columnas, filas = leer_ranking()

    if total == 0:
        estado, mensaje = "sin_registros", "Todavía no hay partidas guardadas."
    elif not filas and consulta:
        estado, mensaje = "sin_coincidencias", 'Sin coincidencias para "%s".' % consulta
    elif not filas:
        estado, mensaje = "sin_registros", "El historial no tiene partidas válidas."
    else:
        estado = "ok"
        mensaje = "%d jugador(es)" % len(filas) + (' que coinciden con "%s"' % consulta if consulta else "")
    return {"columnas": columnas, "filas": filas, "estado": estado, "mensaje": mensaje,
            "datos": ejecucion["datos"], "salida": ejecucion["salida"]}


if __name__ == "__main__":
    texto = " ".join(sys.argv[1:])
    try:
        resultado = obtener_ranking(consulta=texto)
    except ErrorMotor as error:
        print("ERROR:", error)
        sys.exit(1)
    print(resultado["mensaje"])
    print(" | ".join(resultado["columnas"]))
    for fila in resultado["filas"]:
        print(" | ".join(fila))
    print("Motor:", resultado["datos"])
