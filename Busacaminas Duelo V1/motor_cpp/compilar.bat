@echo off
rem Compila el motor de C++ (necesita g++, por ejemplo de MinGW-w64).
g++ -std=c++17 -O2 -Wall -Wextra -o motor.exe motor.cpp
if errorlevel 1 (
    echo.
    echo ERROR: no se pudo compilar. Revisa que g++ este instalado y en el PATH.
) else (
    echo.
    echo Listo: se creo motor.exe en esta carpeta.
)
pause
