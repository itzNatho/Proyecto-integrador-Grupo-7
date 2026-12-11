// ============================================================
// motor.cpp  -  Motor de ranking para BUSCAMINAS DUELO (v1.0)
// ------------------------------------------------------------
// Lee registros.csv (que escribe Python), carga los datos en un
// arreglo dinámico en el heap, los ordena, busca y escribe el
// resultado en ranking.csv. Al terminar libera TODA la memoria
// dinámica y muestra una traza de memoria.
//
// Compilar:
//   g++ -std=c++17 -O2 -Wall -Wextra -o motor motor.cpp
//
// Uso:
//   motor registros.csv ranking.csv [--algoritmo merge|quick]
//                                   [--consulta-stdin] [--traza]
//
//   --algoritmo       algoritmo de ordenamiento (por defecto merge)
//   --consulta-stdin  lee de la entrada estándar el texto a buscar
//                     (así se conservan los acentos en UTF-8)
//   --traza           muestra cada new[] y delete[] que se ejecuta
//
// Códigos de salida: 0 correcto, 2 argumentos inválidos,
//   3 no se pudo abrir registros.csv, 4 no se pudo escribir
//   ranking.csv, 5 se detectó una fuga de memoria.
//
// Formato de registros.csv (una fila por jugador en cada partida):
//   fecha,nombre,resultado,reinicios,duracion_seg
//   resultado: G = ganó, P = perdió, E = empató
// ============================================================

#include <chrono>
#include <cstddef>
#include <cstring>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>

namespace {

// ------------------------------------------------------------
// TRAZA DE MEMORIA
// ------------------------------------------------------------
// Todas las reservas y liberaciones del programa pasan por estas
// dos funciones. Así se puede comprobar que cada new[] tiene su
// delete[] y cuánta memoria llegó a usarse como máximo.
struct TrazaMemoria {
    std::size_t asignaciones = 0;
    std::size_t liberaciones = 0;
    std::size_t bytesAsignados = 0;
    std::size_t bytesLiberados = 0;
    std::size_t bytesVivos = 0;
    std::size_t picoBytes = 0;
    bool detallada = false;
};
TrazaMemoria g_traza;

template <typename T>
T* reservar(std::size_t cantidad, const char* etiqueta) {
    T* bloque = new T[cantidad]();
    const std::size_t bytes = cantidad * sizeof(T);
    ++g_traza.asignaciones;
    g_traza.bytesAsignados += bytes;
    g_traza.bytesVivos += bytes;
    if (g_traza.bytesVivos > g_traza.picoBytes) g_traza.picoBytes = g_traza.bytesVivos;
    if (g_traza.detallada) {
        std::cout << "[MEM] new[]    " << etiqueta << ": " << cantidad << " x "
                  << sizeof(T) << " B = " << bytes << " B en "
                  << static_cast<const void*>(bloque) << "\n";
    }
    return bloque;
}

template <typename T>
void liberar(T*& bloque, std::size_t cantidad, const char* etiqueta) {
    if (bloque == nullptr) return;
    const std::size_t bytes = cantidad * sizeof(T);
    if (g_traza.detallada) {
        std::cout << "[MEM] delete[] " << etiqueta << ": " << bytes << " B en "
                  << static_cast<const void*>(bloque) << "\n";
    }
    delete[] bloque;
    bloque = nullptr;
    ++g_traza.liberaciones;
    g_traza.bytesLiberados += bytes;
    g_traza.bytesVivos -= bytes;
}

// ------------------------------------------------------------
// ESTRUCTURAS DE DATOS
// ------------------------------------------------------------
// Los textos son arreglos de tamaño fijo para que sizeof() de cada
// estructura sea exacto al analizar el uso de memoria.
const std::size_t LONG_FECHA = 16;
const std::size_t LONG_NOMBRE = 48;

struct Registro {          // una fila de registros.csv
    char fecha[LONG_FECHA];
    char nombre[LONG_NOMBRE];
    char resultado;        // 'G', 'P' o 'E'
    int reinicios;
    int duracion;          // segundos
};

struct Jugador {           // un renglón del ranking
    char nombre[LONG_NOMBRE];
    int partidas;
    int victorias;
    int empates;
    int derrotas;
    int puntos;            // 3 por victoria, 1 por empate
    int reinicios;
    int tiempoTotal;       // segundos
    int puesto;            // posición en el ranking completo
};

// Arreglo dinámico en el heap. Cuando se llena, reserva un bloque del
// doble de tamaño, copia los datos y libera el bloque anterior.
// El destructor libera siempre el bloque, aunque haya un error.
template <typename T>
class ArregloDinamico {
public:
    explicit ArregloDinamico(const char* etiqueta)
        : datos_(nullptr), tam_(0), cap_(0), etiqueta_(etiqueta) {}
    ~ArregloDinamico() { liberarTodo(); }
    ArregloDinamico(const ArregloDinamico&) = delete;
    ArregloDinamico& operator=(const ArregloDinamico&) = delete;

    void agregar(const T& valor) {
        if (tam_ == cap_) crecer();
        datos_[tam_++] = valor;
    }
    T& operator[](std::size_t i) { return datos_[i]; }
    const T& operator[](std::size_t i) const { return datos_[i]; }
    T* datos() { return datos_; }
    const T* datos() const { return datos_; }
    std::size_t tamano() const { return tam_; }
    std::size_t capacidad() const { return cap_; }

    void liberarTodo() {
        liberar(datos_, cap_, etiqueta_);
        tam_ = 0;
        cap_ = 0;
    }

private:
    void crecer() {
        const std::size_t nueva = (cap_ == 0) ? 8 : cap_ * 2;
        T* bloque = reservar<T>(nueva, etiqueta_);
        for (std::size_t i = 0; i < tam_; ++i) bloque[i] = datos_[i];
        liberar(datos_, cap_, etiqueta_);
        datos_ = bloque;
        cap_ = nueva;
    }

    T* datos_;
    std::size_t tam_;
    std::size_t cap_;
    const char* etiqueta_;
};

// ------------------------------------------------------------
// TEXTO
// ------------------------------------------------------------
// Devuelve el siguiente carácter ya pasado a minúscula y avanza el puntero.
// Entiende las letras con tilde del español en UTF-8 (Á -> á, Ñ -> ñ ...),
// así "ANDRÉS" y "Andrés" se consideran el mismo nombre.
// Con sinTildes = true también quita la tilde (é -> e, ñ -> n), y se usa
// en la búsqueda para que "angel" encuentre a "Ángel".
unsigned siguienteCaracter(const char*& p, bool sinTildes = false) {
    static const char* const BASE = "aaaaaaaceeeeiiiidnooooo/ouuuuyty";   // para U+00E0 a U+00FF
    const unsigned char c = static_cast<unsigned char>(*p);
    if (c == 0xC3 && p[1] != '\0') {
        const unsigned char d = static_cast<unsigned char>(p[1]);
        p += 2;
        unsigned segundo = d;
        if (d >= 0x80 && d <= 0x9E && d != 0x97) segundo = d + 0x20u;     // mayúscula -> minúscula
        if (sinTildes && segundo >= 0xA0 && segundo <= 0xBF)
            return static_cast<unsigned char>(BASE[segundo - 0xA0]);
        return (0xC3u << 8) | segundo;
    }
    ++p;
    return (c >= 'A' && c <= 'Z') ? c + 32u : c;
}

// Compara dos textos sin distinguir mayúsculas de minúsculas.
int compararTexto(const char* a, const char* b) {
    while (*a != '\0' && *b != '\0') {
        const unsigned x = siguienteCaracter(a);
        const unsigned y = siguienteCaracter(b);
        if (x != y) return (x < y) ? -1 : 1;
    }
    if (*a == *b) return 0;
    return (*a == '\0') ? -1 : 1;
}

bool empiezaCon(const char* texto, const char* prefijo, bool sinTildes = false) {
    while (*prefijo != '\0') {
        if (*texto == '\0') return false;
        if (siguienteCaracter(texto, sinTildes) != siguienteCaracter(prefijo, sinTildes)) return false;
    }
    return true;
}

// Busca "parte" en cualquier lugar del texto, sin distinguir mayúsculas ni tildes.
bool contieneTexto(const char* texto, const char* parte) {
    while (*texto != '\0') {
        if (empiezaCon(texto, parte, true)) return true;
        siguienteCaracter(texto, true);
    }
    return false;
}

std::string recortar(const std::string& texto) {
    std::size_t ini = 0, fin = texto.size();
    while (ini < fin && (texto[ini] == ' ' || texto[ini] == '\t' || texto[ini] == '\r' || texto[ini] == '\n')) ++ini;
    while (fin > ini && (texto[fin - 1] == ' ' || texto[fin - 1] == '\t' || texto[fin - 1] == '\r' || texto[fin - 1] == '\n')) --fin;
    return texto.substr(ini, fin - ini);
}

// Copia el texto sin pasarse del tamaño y sin cortar un carácter UTF-8 a la mitad.
void copiarTexto(char* destino, std::size_t capacidad, const std::string& origen) {
    std::size_t n = origen.size() < capacidad - 1 ? origen.size() : capacidad - 1;
    while (n > 0 && n < origen.size() && (static_cast<unsigned char>(origen[n]) & 0xC0) == 0x80) --n;
    std::memcpy(destino, origen.data(), n);
    destino[n] = '\0';
}

// Convierte un texto a entero usando istringstream. Falla si sobra texto.
bool aEntero(const std::string& texto, int& valor) {
    std::istringstream flujo(recortar(texto));
    long largo = 0;
    if (!(flujo >> largo)) return false;
    flujo >> std::ws;
    if (!flujo.eof()) return false;
    if (largo < 0 || largo > 2000000000L) return false;
    valor = static_cast<int>(largo);
    return true;
}

// ------------------------------------------------------------
// LECTURA Y ESCRITURA DE CSV
// ------------------------------------------------------------
// Divide una línea CSV respetando los campos entre comillas dobles.
// Devuelve cuántos campos tiene la línea (guarda hasta "maximo").
int dividirCSV(const std::string& linea, std::string campos[], int maximo) {
    int n = 0;
    std::string actual;
    bool entreComillas = false;
    for (std::size_t i = 0; i < linea.size(); ++i) {
        const char c = linea[i];
        if (entreComillas) {
            if (c == '"') {
                if (i + 1 < linea.size() && linea[i + 1] == '"') { actual += '"'; ++i; }
                else entreComillas = false;
            } else {
                actual += c;
            }
        } else if (c == '"') {
            entreComillas = true;
        } else if (c == ',') {
            if (n < maximo) campos[n] = actual;
            ++n;
            actual.clear();
        } else {
            actual += c;
        }
    }
    if (n < maximo) campos[n] = actual;
    return n + 1;
}

// Pone entre comillas los campos que lo necesiten al escribir un CSV.
std::string campoCSV(const char* texto) {
    const std::string t(texto);
    if (t.find_first_of(",\"\r\n") == std::string::npos) return t;
    std::string salida = "\"";
    for (std::size_t i = 0; i < t.size(); ++i) {
        if (t[i] == '"') salida += '"';
        salida += t[i];
    }
    return salida + "\"";
}

// Carga registros.csv en el arreglo dinámico. Descarta el encabezado
// (primera línea con contenido), las líneas vacías y las filas inválidas.
// Devuelve false solo si el archivo no se puede abrir.
bool cargarRegistros(const std::string& ruta, ArregloDinamico<Registro>& registros, int& invalidas) {
    std::ifstream archivo(ruta.c_str());
    if (!archivo.is_open()) return false;

    std::string linea;
    bool primeraLinea = true;
    bool encabezadoPendiente = true;
    while (std::getline(archivo, linea)) {
        if (primeraLinea) {                       // quita la marca BOM de UTF-8 si existe
            primeraLinea = false;
            if (linea.size() >= 3 && static_cast<unsigned char>(linea[0]) == 0xEF &&
                static_cast<unsigned char>(linea[1]) == 0xBB && static_cast<unsigned char>(linea[2]) == 0xBF)
                linea.erase(0, 3);
        }
        if (!linea.empty() && linea[linea.size() - 1] == '\r') linea.erase(linea.size() - 1);
        if (recortar(linea).empty()) continue;    // línea vacía
        if (encabezadoPendiente) { encabezadoPendiente = false; continue; }   // encabezado

        std::string campos[5];
        Registro r = {};
        if (dividirCSV(linea, campos, 5) != 5) { ++invalidas; continue; }
        const std::string nombreLimpio = recortar(campos[1]);
        const std::string resultado = recortar(campos[2]);
        int reinicios = 0, duracion = 0;
        const char marca = resultado.size() == 1 ? static_cast<char>(resultado[0] & ~0x20) : '?';
        if (nombreLimpio.empty() || (marca != 'G' && marca != 'P' && marca != 'E') ||
            !aEntero(campos[3], reinicios) || !aEntero(campos[4], duracion)) {
            ++invalidas;
            continue;
        }
        copiarTexto(r.fecha, LONG_FECHA, recortar(campos[0]));
        copiarTexto(r.nombre, LONG_NOMBRE, nombreLimpio);
        r.resultado = marca;
        r.reinicios = reinicios;
        r.duracion = duracion;
        registros.agregar(r);
    }
    return true;
}

// Escribe ranking.csv con el encabezado y una fila por jugador.
bool escribirRanking(const std::string& ruta, const ArregloDinamico<Jugador>& filas) {
    std::ofstream salida(ruta.c_str(), std::ios::trunc);
    if (!salida.is_open()) return false;
    salida << "puesto,nombre,partidas,victorias,empates,derrotas,puntos,reinicios,tiempo_total\n";
    for (std::size_t i = 0; i < filas.tamano(); ++i) {
        const Jugador& j = filas[i];
        std::ostringstream linea;
        linea << j.puesto << ',' << campoCSV(j.nombre) << ',' << j.partidas << ','
              << j.victorias << ',' << j.empates << ',' << j.derrotas << ','
              << j.puntos << ',' << j.reinicios << ',' << j.tiempoTotal;
        salida << linea.str() << "\n";
    }
    salida.flush();
    return salida.good();
}

// ------------------------------------------------------------
// ALGORITMOS DE ORDENAMIENTO
// ------------------------------------------------------------
// Los dos reciben una función "antes(x, y)" que dice si x debe ir
// estrictamente antes que y. Así sirven para cualquier criterio.

// MERGE SORT: divide el arreglo, ordena cada mitad y las mezcla.
//   Tiempo O(n log n) en todos los casos. Memoria extra O(n) (arreglo
//   auxiliar en el heap). Es estable.
template <typename T, typename Antes>
void mezclar(T* a, T* aux, std::size_t ini, std::size_t medio, std::size_t fin, Antes antes) {
    std::size_t i = ini, j = medio, k = ini;
    while (i < medio && j < fin) {
        if (antes(a[j], a[i])) aux[k++] = a[j++];
        else aux[k++] = a[i++];
    }
    while (i < medio) aux[k++] = a[i++];
    while (j < fin) aux[k++] = a[j++];
    for (k = ini; k < fin; ++k) a[k] = aux[k];
}

template <typename T, typename Antes>
void mergeSortRec(T* a, T* aux, std::size_t ini, std::size_t fin, Antes antes) {
    if (fin - ini < 2) return;
    const std::size_t medio = ini + (fin - ini) / 2;
    mergeSortRec(a, aux, ini, medio, antes);
    mergeSortRec(a, aux, medio, fin, antes);
    mezclar(a, aux, ini, medio, fin, antes);
}

template <typename T, typename Antes>
void mergeSort(T* a, std::size_t n, Antes antes) {
    if (n < 2) return;
    T* aux = reservar<T>(n, "aux_merge");
    mergeSortRec(a, aux, 0, n, antes);
    liberar(aux, n, "aux_merge");
}

// QUICK SORT con pivote de mediana de tres y partición en tres zonas
// (menores, iguales, mayores), para que los datos repetidos no lo
// vuelvan lento. Tiempo promedio O(n log n), peor caso O(n^2).
// Memoria extra O(log n) de pila, porque siempre se llama
// recursivamente primero a la parte más pequeña.
template <typename T, typename Antes>
T medianaDeTres(const T& x, const T& y, const T& z, Antes antes) {
    if (antes(x, y)) {
        if (antes(y, z)) return y;
        return antes(x, z) ? z : x;
    }
    if (antes(x, z)) return x;
    return antes(y, z) ? z : y;
}

template <typename T, typename Antes>
void quickSortRec(T* a, long ini, long fin, Antes antes) {
    while (ini < fin) {
        const T pivote = medianaDeTres(a[ini], a[ini + (fin - ini) / 2], a[fin], antes);
        long menor = ini, i = ini, mayor = fin;
        while (i <= mayor) {
            if (antes(a[i], pivote)) { const T t = a[menor]; a[menor] = a[i]; a[i] = t; ++menor; ++i; }
            else if (antes(pivote, a[i])) { const T t = a[i]; a[i] = a[mayor]; a[mayor] = t; --mayor; }
            else ++i;
        }
        if (menor - ini < fin - mayor) { quickSortRec(a, ini, menor - 1, antes); ini = mayor + 1; }
        else { quickSortRec(a, mayor + 1, fin, antes); fin = menor - 1; }
    }
}

template <typename T, typename Antes>
void quickSort(T* a, std::size_t n, Antes antes) {
    if (n < 2) return;
    quickSortRec(a, 0, static_cast<long>(n) - 1, antes);
}

enum class Algoritmo { Merge, Quick };

template <typename T, typename Antes>
void ordenar(Algoritmo algoritmo, T* a, std::size_t n, Antes antes) {
    if (algoritmo == Algoritmo::Quick) quickSort(a, n, antes);
    else mergeSort(a, n, antes);
}

// Criterios de orden
bool registroAntesPorNombre(const Registro& x, const Registro& y) {
    return compararTexto(x.nombre, y.nombre) < 0;
}
bool jugadorAntesPorRanking(const Jugador& x, const Jugador& y) {
    if (x.puntos != y.puntos) return x.puntos > y.puntos;          // más puntos primero
    if (x.victorias != y.victorias) return x.victorias > y.victorias;
    if (x.reinicios != y.reinicios) return x.reinicios < y.reinicios;  // menos reinicios primero
    return compararTexto(x.nombre, y.nombre) < 0;
}
bool jugadorAntesPorPuesto(const Jugador& x, const Jugador& y) { return x.puesto < y.puesto; }

// ------------------------------------------------------------
// ALGORITMOS DE BÚSQUEDA (sobre el arreglo ordenado por nombre)
// ------------------------------------------------------------
// Búsqueda binaria de un nombre exacto. Tiempo O(log n).
long busquedaBinaria(const Jugador* a, std::size_t n, const char* nombre) {
    long izq = 0, der = static_cast<long>(n) - 1;
    while (izq <= der) {
        const long medio = izq + (der - izq) / 2;
        const int c = compararTexto(a[medio].nombre, nombre);
        if (c == 0) return medio;
        if (c < 0) izq = medio + 1;
        else der = medio - 1;
    }
    return -1;
}

// Primer índice cuyo nombre es mayor o igual que "texto". Tiempo O(log n).
std::size_t limiteInferior(const Jugador* a, std::size_t n, const char* texto) {
    std::size_t izq = 0, der = n;
    while (izq < der) {
        const std::size_t medio = izq + (der - izq) / 2;
        if (compararTexto(a[medio].nombre, texto) < 0) izq = medio + 1;
        else der = medio;
    }
    return izq;
}

// ------------------------------------------------------------
// PROCESO PRINCIPAL
// ------------------------------------------------------------
struct Resumen {
    std::size_t registros = 0;
    int invalidas = 0;
    std::size_t jugadores = 0;
    std::size_t resultados = 0;
};

// Todo el trabajo se hace aquí dentro: cuando la función termina, los
// destructores de los arreglos liberan el heap antes de la traza final.
int ejecutar(const std::string& rutaEntrada, const std::string& rutaSalida,
             Algoritmo algoritmo, const std::string& consulta, Resumen& resumen) {
    ArregloDinamico<Registro> registros("registros");
    if (!cargarRegistros(rutaEntrada, registros, resumen.invalidas)) {
        std::cerr << "ERROR no se pudo abrir " << rutaEntrada << "\n";
        return 3;
    }
    resumen.registros = registros.tamano();

    // 1) Ordenar los registros por nombre para agruparlos
    ordenar(algoritmo, registros.datos(), registros.tamano(), registroAntesPorNombre);

    // 2) Recorrer los grupos y acumular las estadísticas de cada jugador.
    //    Como los registros están ordenados, "porNombre" queda ordenado por nombre.
    ArregloDinamico<Jugador> porNombre("jugadores_por_nombre");
    for (std::size_t i = 0; i < registros.tamano(); ++i) {
        const Registro& r = registros[i];
        const bool nuevo = (porNombre.tamano() == 0) ||
                           compararTexto(porNombre[porNombre.tamano() - 1].nombre, r.nombre) != 0;
        if (nuevo) {
            Jugador j = {};
            copiarTexto(j.nombre, LONG_NOMBRE, r.nombre);
            porNombre.agregar(j);
        }
        Jugador& actual = porNombre[porNombre.tamano() - 1];
        ++actual.partidas;
        if (r.resultado == 'G') { ++actual.victorias; actual.puntos += 3; }
        else if (r.resultado == 'E') { ++actual.empates; actual.puntos += 1; }
        else ++actual.derrotas;
        actual.reinicios += r.reinicios;
        actual.tiempoTotal += r.duracion;
    }
    resumen.jugadores = porNombre.tamano();

    // 3) Copiar y ordenar por el criterio del ranking
    ArregloDinamico<Jugador> ranking("ranking");
    for (std::size_t i = 0; i < porNombre.tamano(); ++i) ranking.agregar(porNombre[i]);
    ordenar(algoritmo, ranking.datos(), ranking.tamano(), jugadorAntesPorRanking);
    for (std::size_t i = 0; i < ranking.tamano(); ++i) {
        ranking[i].puesto = static_cast<int>(i) + 1;
        const long pos = busquedaBinaria(porNombre.datos(), porNombre.tamano(), ranking[i].nombre);
        if (pos >= 0) porNombre[static_cast<std::size_t>(pos)].puesto = ranking[i].puesto;
    }

    // 4) Elegir qué filas se escriben: todo el ranking o solo la búsqueda
    ArregloDinamico<Jugador> resultados("resultados");
    if (consulta.empty()) {
        for (std::size_t i = 0; i < ranking.tamano(); ++i) resultados.agregar(ranking[i]);
    } else {
        // Primero búsqueda binaria por prefijo: se salta al primer nombre que
        // pueda empezar con el texto y se avanza mientras siga coincidiendo.
        const std::size_t inicio = limiteInferior(porNombre.datos(), porNombre.tamano(), consulta.c_str());
        for (std::size_t i = inicio; i < porNombre.tamano() && empiezaCon(porNombre[i].nombre, consulta.c_str()); ++i)
            resultados.agregar(porNombre[i]);
        // Si nadie empieza con el texto, búsqueda lineal de la parte en cualquier lugar del nombre
        if (resultados.tamano() == 0) {
            for (std::size_t i = 0; i < porNombre.tamano(); ++i)
                if (contieneTexto(porNombre[i].nombre, consulta.c_str())) resultados.agregar(porNombre[i]);
        }
        ordenar(algoritmo, resultados.datos(), resultados.tamano(), jugadorAntesPorPuesto);
    }
    resumen.resultados = resultados.tamano();

    if (!escribirRanking(rutaSalida, resultados)) {
        std::cerr << "ERROR no se pudo escribir " << rutaSalida << "\n";
        return 4;
    }
    return 0;
}

}  // namespace

int main(int argc, char** argv) {
    std::string rutaEntrada, rutaSalida;
    Algoritmo algoritmo = Algoritmo::Merge;
    bool consultaPorStdin = false;
    int posicional = 0;

    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        if (arg == "--algoritmo" && i + 1 < argc) {
            const std::string valor = argv[++i];
            if (valor == "merge") algoritmo = Algoritmo::Merge;
            else if (valor == "quick") algoritmo = Algoritmo::Quick;
            else { std::cerr << "ERROR algoritmo desconocido: " << valor << "\n"; return 2; }
        } else if (arg == "--consulta-stdin") {
            consultaPorStdin = true;
        } else if (arg == "--traza") {
            g_traza.detallada = true;
        } else if (posicional == 0) {
            rutaEntrada = arg;
            ++posicional;
        } else if (posicional == 1) {
            rutaSalida = arg;
            ++posicional;
        } else {
            std::cerr << "ERROR argumento inesperado: " << arg << "\n";
            return 2;
        }
    }
    if (posicional < 2) {
        std::cerr << "Uso: motor registros.csv ranking.csv [--algoritmo merge|quick] "
                     "[--consulta-stdin] [--traza]\n";
        return 2;
    }

    std::string consulta;
    if (consultaPorStdin) {
        std::getline(std::cin, consulta);
        consulta = recortar(consulta);
    }

    const auto inicio = std::chrono::steady_clock::now();
    Resumen resumen;
    const int codigo = ejecutar(rutaEntrada, rutaSalida, algoritmo, consulta, resumen);
    const auto fin = std::chrono::steady_clock::now();
    const long long microsegundos =
        std::chrono::duration_cast<std::chrono::microseconds>(fin - inicio).count();

    if (codigo == 0) {
        std::cout << "OK registros=" << resumen.registros << " invalidas=" << resumen.invalidas
                  << " jugadores=" << resumen.jugadores << " resultados=" << resumen.resultados
                  << " algoritmo=" << (algoritmo == Algoritmo::Quick ? "quick" : "merge")
                  << " tiempo_us=" << microsegundos << "\n";
    }
    // En este punto todos los arreglos ya se destruyeron: no debe quedar nada vivo.
    std::cout << "MEM asignaciones=" << g_traza.asignaciones << " liberaciones=" << g_traza.liberaciones
              << " bytes_asignados=" << g_traza.bytesAsignados << " bytes_liberados=" << g_traza.bytesLiberados
              << " bytes_vivos=" << g_traza.bytesVivos << " pico_bytes=" << g_traza.picoBytes << "\n";
    if (g_traza.bytesVivos != 0 || g_traza.asignaciones != g_traza.liberaciones) {
        std::cerr << "ERROR fuga de memoria detectada\n";
        return 5;
    }
    return codigo;
}
