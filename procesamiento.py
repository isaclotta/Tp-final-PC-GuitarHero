"""
El Conector con la Inteligencia Artificial (Autochart)
¿Qué hace?: Es el puente entre el analizador de audio (autochart) y el motor del 
juego. Toma el archivo de audio .wav y genera la estructura de notas cruda en nivel 
Experto.
¿Cómo funciona?:
paso_1: Invoca a autochart.api.generar() para obtener la predicción musical de la IA.
paso_2 y paso_3: Limpian los datos rítmicos y convierten las predicciones en tuplas 
ordenadas (tiempo, carril, duracion) redondeadas a 3 decimales.
proceso_cancion: Función principal que coordina todo el flujo.
Entradas / Salidas: Recibe la ruta del .wav. Devuelve la tupla (beats, notas_experto).
Interacción: Se ejecuta únicamente cuando archivos.py detecta que la canción no tiene 
un chart .txt previamente guardado.
💡 Clave para la defensa: Aísla la complejidad de la red neuronal transformando tokens 
rítmicos complejos en estructuras de datos simples de Python.
"""
import autochart
from pathlib import Path

def paso_1(ruta_cancion: str, progreso = None):
    """
    ingresas la ruta de la cancion, crea el archivo de su resultado a ser
    pasado por autochart, y devuelve el ultraprocesado de autochart 
    """
    ruta_cancion = Path(ruta_cancion) #lo paso de str a Path para poder ejecutar la proxima linea
    if not ruta_cancion.exists(): #si la cancion no existe
        raise FileNotFoundError("No se encontró la canción")
    if not ruta_cancion.is_file():
        raise ValueError("La ruta no corresponde a un archivo")
    if ruta_cancion.suffix.lower() != ".wav":
        raise ValueError("La canción debe estar en formato WAV")
    if not autochart.disponible(): #si no puedo correr autochart (puede fallar si no estan instaladas las cosas que usa para correr)
        raise RuntimeError("Autochart está fallando")
    try:
        resultado = autochart.generar(str(ruta_cancion), progreso=progreso) #se ejecuta si nada falla, y vuelvo a convertirlo en string para que ande
    except Exception as error:
        raise RuntimeError(f"No se pudo generar el chart: {error}") from error
    return resultado 

def paso_2(notas_red: list) -> list:
    """
    Le meto la lista de notas que genero con paso 1, 
    -> lo pasa a tuplas=(tiempo, carril, duracion) para poder trabajar con eso despues
    """
    notas_ya_separadas = []
    for nota in notas_red:
        momento = round(nota.tiempo, 3) #defino a momento con el tiempo, y lo redondeo a 3 decimales
        botones = nota.trastes #es una tupla con los carriles en los que se toca esa nota
        cuanto_dura = nota.duracion #la duracion de la nota en cuestion
        for boton in botones: #si hay mas de un boton en la nota, voy a convertir la nota a notas separadas para cada boton, quedan notas individuales para cada carril
            notas_ya_separadas.append((momento, boton, cuanto_dura))
    notas_sin_repetir = {} #como quiero eliminar las notas repetidas en un mismo carril y tiempo, y conservar la que más dura, voy a armar un dic con clave (mom, bot) para filtrar
    for momento, boton, cuanto_dura in notas_ya_separadas:
        clave = (momento, boton)
        if clave not in notas_sin_repetir or cuanto_dura > notas_sin_repetir[clave]:
            notas_sin_repetir[clave] = cuanto_dura #va a reescribir con la más grande cuando la encuentre
    lista_unificada = [] #para pasar todo a una unica lista, ordenada por tiempo y carril
    for (momento, boton), cuanto_dura in notas_sin_repetir.items():
        lista_unificada.append((momento, boton, cuanto_dura))
    lista_unificada.sort() #ordena por tiempo, y si = por carril
    notas_procesadas = []
    for ia in range(len(lista_unificada)):
        momento, boton, cuanto_dura = lista_unificada[ia] 
        if cuanto_dura > 0: #se cumple cuando es una nota larga
            for ib in range(ia + 1, len(lista_unificada)):
                b_momento, b_boton, _ = lista_unificada[ib]
                if b_boton == boton: #la proxima nota del mismo carril
                    #Los tiempos ya están redondeados: resto milisegundos enteros
                    #para que un recorte de 0.100 no quede apenas por debajo de 0.1.
                    max_duracion = (round(b_momento * 1000) - round(momento * 1000) - 50) / 1000
                    if cuanto_dura > max_duracion:
                        cuanto_dura = max_duracion #dejo 0.05 segundos antes de la siguiente
                    break #corto el for adentro de este if porque solo me importa la inmediatamente despues
        if cuanto_dura < 0.1:
            cuanto_dura = 0
        else:
            cuanto_dura = round(cuanto_dura, 3) #redondeo las que no converti en nota corta recien
        notas_procesadas.append((momento, boton, cuanto_dura))
    notas_procesadas.sort() #ordeno por tiempo, si = entonces por carril
    return notas_procesadas

def paso_3(beats_red: list) -> list:
    """
    redondea los beats a tres decimales y los ordena
    """
    beats = []
    for beat in beats_red:
        beat = round(float(beat), 3)
        beats.append(beat)
    beats.sort() #ordeno para que vaya del primero al ultimo
    return beats

def proceso_cancion(ruta_cancion: str, progreso=None) -> tuple:
    """
    Función que une el paso 1, 2 y 3, recibe la ruta WAV y devuelve beats y
    notas procesadas para guardar en el archivo
    """
    procesado = paso_1(ruta_cancion, progreso=progreso)
    beats_crudos = procesado.beats 
    beats_cocidos = paso_3(beats_crudos)
    notas_crudas = procesado.notas["experto"] #la lista de lo que me da el paso 1
    notas_cocidas = paso_2(notas_crudas)
    return beats_cocidos, notas_cocidas
