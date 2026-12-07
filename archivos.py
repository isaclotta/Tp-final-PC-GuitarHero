"""
Sirve como sistema de caché de niveles: una canción solo se procesa con inteligencia 
artificial la primera vez; a partir de la segunda jugada, el juego la lee 
instantáneamente desde el archivo .txt en charts/

argas tiempo carril duracion).
paso_5(ruta_txt)
Qué hace: Lee un archivo .txt y ejecuta validaciones defensivas para garantizar que no 
tenga errores: verifica que no haya líneas vacías, que los encabezados vayan antes que 
as notas, que las canciones sean .wav válidos y que las notas tengan tiempos positivos 
y carriles del 0 al 4 ordenados cronológicamente. Si algo está mal, lanza un ValueError.
cargar_o_generar(ruta_cancion) (Función orquestadora principal)
Qué hace: Es el punto de entrada que usa el juego para administrar los niveles.
Cómo funciona:
Revisa si ya existe el archivo .txt guardado en la carpeta charts/.
Si existe: Lo lee directamente con paso_5 y genera las dificultades.
Si no existe: Invoca el análisis del audio (procesamiento.py), calcula los datos del 
nivel Experto, genera los niveles Fácil, Medio y Difícil con dificultades.py, los 
guarda en disco invocando a paso_4 y devuelve los datos listos para jugar.
"""

import os
import math
from decimal import Decimal
from pathlib import Path
from procesamiento import proceso_cancion

def paso_4(ruta_cancion: str, beats_cocidos: list, notas_cocidas: list) -> str:
    """
    recibe la ruta de la canción WAV, los beats y las notas ya procesadas
    de los pasos anteriores. Crea la carpeta charts/ si no existe
    y guarda el archivo .txt con el formato
    que nos piden en la consigna, devuelve la ruta del archivo .txt que creó
    """
    os.makedirs("charts", exist_ok=True) #crea la carpeta charts si no existe
    ruta_cancion = Path(ruta_cancion)
    ruta_txt = Path("charts") / f"{ruta_cancion.stem}.txt" #armo la ruta final dentro de charts
    with open(ruta_txt, "w", encoding="utf-8") as archivo:
        archivo.write(f"# cancion: {ruta_cancion.name}\n") #escribo el encabezado
        archivo.write(f"# beats: {' '.join(f'{b:.3f}' for b in beats_cocidos)}\n")
        for momento, boton, cuanto_dura in notas_cocidas:
            if cuanto_dura == 0: #si es corta me importa solo el tiempo y cerril, no duracion
                archivo.write(f"{momento:.3f} {boton}\n")
            else: #si la nota es larga, voy a poner tambien la duracieon                
                archivo.write(f"{momento:.3f} {boton} {cuanto_dura:.3f}\n")
    return str(ruta_txt)

def paso_5(ruta_txt: str) -> tuple:
    """
    abre un archivo de nivel .txt, verifico las validaciones que tenemos que hacer
    """
    ruta_txt = Path(ruta_txt)
    if not ruta_txt.is_file():
        raise FileNotFoundError(f"no se encontro el archivo {ruta_txt}")
    encabezados = {} 
    notas_leidas = []
    lineas_notas = []
    notas_exactas = [] #valores decimales del archivo, sin errores de suma de float
    with open(ruta_txt, "r", encoding="utf-8") as archivo:
        for num_linea, linea in enumerate(archivo, start=1):
            linea = linea.strip()
            if not linea:
                raise ValueError(f"Linea {num_linea}: No pueden haber líneas vacias")
            if linea.startswith("#"): #es un encabezado
                if notas_leidas:
                    raise ValueError(f"Línea {num_linea}: Los encabezados deben ir antes de las notas")
                if ":" not in linea:
                    raise ValueError(f"Línea {num_linea}: Formato de encabezado inválido (falta ':')")
                clave, valor = [parte.strip() for parte in linea[1:].split(":", 1)]
                if not clave:
                    raise ValueError(f"Línea {num_linea}: El encabezado debe tener una clave")
                if clave == "cancion":
                    if (not valor or "/" in valor or "\\" in valor
                            or Path(valor).suffix.lower() != ".wav"
                            or not Path(valor).stem):
                        raise ValueError(f"Línea {num_linea}: cancion debe ser el nombre de un archivo WAV, sin carpetas")
                if clave in encabezados:
                    raise ValueError(f"Línea {num_linea}: Encabezado duplicado")
                encabezados[clave] = (valor, num_linea)
            else: #es una nota
                partes = linea.split()
                if len(partes) not in (2, 3):
                    raise ValueError(f"Linea {num_linea}: Cada nota debe tener 2 o 3 valores")
                try:
                    momento = float(partes[0])
                    boton = int(partes[1])
                    cuanto_dura = float(partes[2]) if len(partes) == 3 else 0
                except ValueError:
                    raise ValueError(f"Línea {num_linea}: Los valores deben ser numéricos")
                if not math.isfinite(momento) or not math.isfinite(cuanto_dura):
                    raise ValueError(f"Línea {num_linea}: Los valores deben ser finitos")
                if not (0 <= boton <= 4) or momento < 0 or cuanto_dura < 0:
                    raise ValueError(f"Línea {num_linea}: Carril (0-4), tiempo o duración fuera de rango")
                notas_leidas.append((momento, boton, cuanto_dura))
                lineas_notas.append(num_linea)
                notas_exactas.append((Decimal(partes[0]), Decimal(partes[2]) if len(partes) == 3 else Decimal(0)))
    if "cancion" not in encabezados or "beats" not in encabezados:
        raise ValueError("Faltan los encabezados obligatorios")
    texto_beats, linea_b = encabezados["beats"]
    try:
        beats_leidos = [float(b) for b in texto_beats.split()]
    except ValueError:
        raise ValueError(f"Línea {linea_b}: Los beats tienen que ser números")
    if not all(math.isfinite(b) for b in beats_leidos):
        raise ValueError(f"Línea {linea_b}: Los beats deben ser números finitos")
    if any(b < 0 for b in beats_leidos):
        raise ValueError(f"Línea {linea_b}: Los beats no pueden ser negativos")
    if any(actual <= anterior for anterior, actual in zip(beats_leidos, beats_leidos[1:])):
        raise ValueError(f"Línea {linea_b}: Los beats deben ser estrictamente crecientes, sin repetidos")
    if len(beats_leidos) < 2:
        raise ValueError(f"Línea {linea_b}: El archivo tiene que tener al menos 2 beats")
    if not notas_leidas:
        raise ValueError("El archivo tiene que tener al menos 1 nota")
    claves_notas = {}
    for i, (momento, boton, _) in enumerate(notas_leidas):
        clave = (momento, boton)
        if clave in claves_notas:
            raise ValueError(f"Línea {lineas_notas[i]}: Nota duplicada en el mismo tiempo y carril que la línea {claves_notas[clave]}")
        claves_notas[clave] = lineas_notas[i]
        if i > 0 and clave < notas_leidas[i - 1][:2]:
            raise ValueError(f"Línea {lineas_notas[i]}: Las notas deben estar ordenadas por tiempo y, a igual tiempo, por carril")
    notas_por_carril = {}
    for i, (momento, boton, cuanto_dura) in enumerate(notas_leidas):
        momento_exacto, duracion_exacta = notas_exactas[i]
        notas_por_carril.setdefault(boton, []).append((momento_exacto, duracion_exacta, lineas_notas[i]))
    for boton, notas_carril in notas_por_carril.items():
        for i in range(len(notas_carril) - 1):
            momento, duracion, linea_actual = notas_carril[i]
            siguiente_momento, _, linea_siguiente = notas_carril[i + 1]
            if momento + duracion > siguiente_momento:
                raise ValueError(f"Línea {linea_siguiente}: Nota superpuesta en el carril {boton} con la nota larga de la línea {linea_actual}")
    return encabezados["cancion"][0], beats_leidos, notas_leidas

def cargar_o_generar(ruta_cancion: str, progreso=None) -> tuple:
    """
    Si ya existe el nivel en charts, lo lee con paso_5, y si no existe, lo genera con proceso_cancion
    y lo guarda con paso4
    """
    ruta_txt = Path("charts") / f"{Path(ruta_cancion).stem}.txt"
    if ruta_txt.exists():
        _, beats, notas = paso_5(str(ruta_txt))
        return beats, notas
        
    beats_cocidos, notas_cocidas = proceso_cancion(ruta_cancion, progreso=progreso)
    ruta_txt = paso_4(ruta_cancion, beats_cocidos, notas_cocidas)
    _, beats, notas = paso_5(ruta_txt) #uso los datos tal como quedaron guardados y validados
    return beats, notas
