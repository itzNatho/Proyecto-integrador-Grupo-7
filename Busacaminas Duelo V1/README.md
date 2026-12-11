# Buscaminas Duelo

Juego de lógica para dos jugadores locales, hecho como Proyecto Integrador de primer nivel de **Ingeniería en Inteligencia Artificial** (UIDE, periodo septiembre 2026 – enero 2027).

Los dos jugadores juegan a la vez en la misma computadora, cada uno con su propio tablero, personaje y reloj. Gana quien complete primero los dos niveles.

**Autores:** André Maldonado, Belén Doicela y Donato Rodríguez.

## Componentes

| Módulo | Lenguaje | Qué hace |
|---|---|---|
| `Buscaminas_VS21.py` | Python 3 + Tkinter | Lógica del tablero (matrices), cascada, poderes, temporizadores, interfaz, audio y registro de resultados |
| `puente_cpp.py` | Python 3 | Prepara `registros.csv`, ejecuta el motor de C++ y lee `ranking.csv` |
| `motor_cpp/motor.cpp` | C++ | Lee los registros, ordena, busca jugadores y genera el ranking |

```
historial.csv ──▶ puente_cpp.py ──▶ registros.csv ──▶ motor C++ ──▶ ranking.csv ──▶ juego
```

## Reglas del juego

### Niveles

| Nivel | Tablero | Minas | Cascada | Poderes |
|---|---|---|---|---|
| 1 | 3 × 3 | 1 | No | No |
| 2 | 8 × 8 | 10 | Sí | Sí |

- Cada jugador avanza de nivel de forma independiente.
- En el nivel 2, abrir una casilla sin minas vecinas abre en cascada las casillas conectadas.
- Al pisar una mina explota una bomba, se suma un reinicio y, tras 2 segundos, el jugador recibe un tablero nuevo del mismo nivel. El rival sigue jugando.

### Poderes (nivel 2)

| Poder | Cómo se activa | Efecto |
|---|---|---|
| Congelamiento | Abrir una cascada | El rival queda congelado 3 segundos |
| Casilla verde | Descubrirla directamente | +15 segundos para quien la abre |
| Casilla roja | Descubrirla directamente | −30 segundos para el rival |

Las casillas verde y roja están ocultas y ninguna cascada las abre. Al activar un poder suena el ataque del personaje.

### Tiempo y victoria

- Cada jugador tiene su propio reloj de 5 minutos, que empieza con la primera jugada.
- Gana de inmediato quien complete primero los dos niveles.
- Si a un jugador se le acaba el tiempo, queda fuera y el otro sigue jugando.
- Si a los dos se les acaba el tiempo, gana quien haya avanzado más (nivel y casillas descubiertas); si están iguales, es empate.

## Controles

| Acción | Jugador 1 | Jugador 2 |
|---|---|---|
| Mover el cursor | W A S D | Flechas |
| Descubrir casilla / elegir personaje | Espacio | Enter |

También se puede descubrir una casilla con clic. El cursor salta las casillas ya descubiertas.

## Flujo de una partida

1. En el menú: **Jugar**, **Instrucciones**, **Ranking** o **Salir**.
2. Cada jugador escribe su nombre.
3. Cada jugador elige un personaje: Bowser, Kamek, Planta Piraña o Yoshi.
4. Cuando los dos están listos, empieza una cuenta de 3 segundos.
5. Al terminar se muestra el ganador y el motivo, con las opciones **Repetir** y **Menú**.

## Estructura de archivos

```
buscaminas-duelo/
├── Buscaminas_VS21.py       # juego (punto de entrada)
├── puente_cpp.py            # comunicación con C++
├── motor_cpp/
│   └── motor.cpp            # ranking
├── imagenes/
│   ├── personajes/          # imagen de cada personaje
│   └── sprites/             # fondo de cada personaje
├── musica/
│   ├── menu.wav             # menú y selección
│   ├── vs.wav               # partida
│   └── vs30.wav             # último minuto
├── sonidos/
│   ├── TAbowser.wav
│   ├── TAkamek.wav
│   ├── TAnavalpiranha.wav
│   ├── TAyoshi.wav
│   ├── bomba.wav
│   └── mover.wav
├── LICENSE
└── README.md
```

El juego crea al usarse `historial.csv`, `ajustes.json` (volumen) y, si faltan, `bomba.wav` y `mover.wav`.

## Cómo ejecutarlo

**Requisitos**

- Python 3.8 o superior con Tkinter.
- Un compilador de C++ (`g++`) para el ranking.
- Recomendado: `pygame-ce` (música y efectos a la vez, con volumen separado) y `Pillow` (redimensionar imágenes y usar GIF o JPG).

```bash
pip install pygame-ce pillow
```

Sin `pygame-ce`, el audio solo funciona en Windows.

**Pasos** (desde la carpeta del juego, porque `historial.csv` se guarda en la carpeta actual):

```bash
# 1. Compilar el motor de ranking
g++ -std=c++17 motor_cpp/motor.cpp -o motor_cpp/motor

# 2. Jugar
python Buscaminas_VS21.py
```

## Formato del historial

`historial.csv`, una fila por partida:

```
fecha,nombre_j1,reinicios_j1,nombre_j2,reinicios_j2,ganador,tiempo
10/12/2026,Andres,2,Juan,1,Juan,03:32
```

La pantalla **Ranking** muestra puesto, jugador, partidas, ganadas, empates, perdidas, puntos, reinicios y tiempo. Permite buscar un jugador y elegir el algoritmo de ordenamiento (`merge` o `quick`).

## Licencia

El **código y la documentación del equipo** se distribuyen bajo la licencia MIT (ver [LICENSE](LICENSE)).

La licencia **no cubre** los personajes, nombres ni imágenes de la saga Super Mario, que pertenecen a Nintendo, ni la música, los sonidos u otros recursos de terceros. Tampoco concede permiso para reutilizarlos. Este es un proyecto académico sin fines de lucro y sin afiliación con Nintendo.

## Créditos y declaración de autoría

### Autoría del proyecto

El diseño del juego y sus reglas son del equipo. El Buscaminas (Minesweeper) es un juego clásico; este proyecto no copia código de ninguna implementación existente.

### Librerías y herramientas

| Recurso | Uso | Licencia |
|---|---|---|
| Python 3 (biblioteca estándar) y Tkinter | Juego e interfaz | PSF License |
| pygame-ce (opcional) | Audio y volumen | LGPL |
| Pillow (opcional) | Manejo de imágenes | MIT-CMU |
| Biblioteca estándar de C++ y g++ | Ranking | GCC: GPL con excepción de biblioteca de ejecución |

### Uso de inteligencia artificial

Se usó **Claude** (asistente de IA de Anthropic) como apoyo para:

- Revisar el documento de diseño de la Fase 2.
- Generar y modificar buena parte del código del juego en Python y del código base del ranking.
- Generar música y efectos sintetizados (versiones iniciales de la música, sonidos de bomba y movimiento).
- Mejorar la resolución de los sprites.
- Redactar este README.

El equipo es responsable del contenido final y de entenderlo.

### Recursos visuales y de audio

- Personajes, sprites y bloque «?»: imágenes de la saga Super Mario aportadas por el equipo; derechos de Nintendo.
- Sonidos de ataque (`TA*.wav`) y `vs30.wav`: aportados por el equipo.
