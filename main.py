# este archivo tiene el main loop, y el control del estado actual de la pantala
"""
administra la maquina de estados (menu juego, pausa, resultados) 
y el bucle recursivo del juego

arquitectura: main, jugabilidad, interfaz, puntuacion

detalles del algoritmo -> dificultades
importancia ritmica: clasifica las notas de 0 a 4 segun su importancia
encuentra a los beats de forma rapida con busqueda binaria
pasa a milisegundos enteros int para evitar los errores del float

cache -> archivos
analiza la cancion con autochart (procesamiento.py) y guarda
el txt en la carpeta, las veces siguientes lee el txt
"""

import os
import pygame
import wave
from pathlib import Path
from textwrap import wrap
from archivos import cargar_o_generar
from dificultades import generar_dificultades
from colores import cargar_fondo
from menu import Menu
from seleccion_dificultad import select_dificultad
from generacion import Generacion
from partida import Partida
from pausa import Pausa
from resultados import Resultados
from interfaz import Interfaz
from jugabilidad import Juego
from puntuacion import GestorPuntajes
from sonido import reproducir_cancion
from sonido import pausar_cancion
from sonido import continuar_cancion
from sonido import detener_cancion

"""
hace el chequeo previo de si existe el archivo de la canción en charts o no,
así no se traba la pantalla esperando a que se ejecute cargar_o_generar() en archivos.py
"""
def preparar_nivel(ventana, generacion, ruta_cancion, dificultad):
    # parametros que recibe: 
    # ventana: la pantalla / objeto donde se renderiza el juego
    # generación: es una instancia de la clase Generacion (definida en generacion.py) lo uso para poder pintar la pantalla de carga
    # ruta_cancion: la ubicacion del archivo .wav
    # dificultad: la eleccion del menú para empezarlo 
    """Carga o genera el experto y obtiene las notas de la dificultad elegida."""
    ruta_chart = Path("charts") / f"{Path(ruta_cancion).stem}.txt" # construye la ruta esperada del chart 
    if not ruta_chart.exists():
        generacion.dibujar(ventana) # usa la ventana para armar la pantalla que necesitamos
        pygame.display.flip()  # el aviso tiene que verse antes de llamar a la red, si el archivo no existe en charts, pone la pantalla de carga
    beats, notas_experto = cargar_o_generar(ruta_cancion) # corro la funcion de generar el nivel (si no existe ya) de archivos (la que hice yo!), devuelve las notas en nivel experto
    if dificultad.lower() == "experto": # pasa a minuscula y solamente si la dificultad seleccionada es experto, deja las notas asi como estan para ahorrar tiempo
        return notas_experto
    niveles = generar_dificultades(beats, notas_experto) # llama a la funcion de dificultades.py y reotrna un dict con las dificultades como clave ("facil": [...] ), calcula las diferentes versiones simplificadas a partir de lo que dio cargar_o_generar(ruta) 
    return niveles[dificultad.lower()] # busca la clave de ese dict y retorna esa lista que corresponde

def main() -> None:
    """Inicializa el juego y conecta sus pantallas."""

    """QUIERO TOMAR UN JAGGER!!!!! C'est le melieur chançon de le monde"""

    pygame.init() # prendo python
    ventana = pygame.display.set_mode((1200, 650)) # armo la pantalla
    pygame.display.set_caption("Guitar Hero") # pone el titulo

    reloj = pygame.time.Clock() # controla los segundos
    fondo = cargar_fondo() # carga la foto de fondo
    menu = Menu(fondo) # busca los archivos WAV disponibles
    menu.buscar_canciones() 

    interfaz = Interfaz() # recibe datos y pinta en la ventana, los carriles, botones, notas, barra de energia, textos, etc
    generacion = Generacion(fondo) # cartel visual de generando nivel
    pausa = Pausa(fondo) # cartel visual de pausa
    gestor_puntajes = GestorPuntajes() # administra los records de puntaje, guarda una nueva fila en el cvs con esa info

    # declaro las variables de estado del juego, los objetos de pantalla que dependen de 
    seleccion = None
    partida = None
    juego = None
    resultados = None

    pantalla = "menu"
    cancion = ""
    dificultad = ""
    records = {}
    musica_iniciada = False
    duracion = 0.0
    tiempo_restante = "00:00"

    fuente_error = pygame.font.Font(None, 24)
    mensaje_error = ""
    corriendo = True

    while corriendo:
        dt = reloj.tick(60) / 1000 # limita el rendimiento del programa a un maximo de 60 cuadros por segundo y calcula un delta tiempo (dt), de segundos transcurridos entre frames, va a hacer que las animaciones y cuenta regresiva se muevan a la misma velocidad siempre (y en cualquier compu)
        # EVENTOS
        for evento in pygame.event.get(): # evalua en que pantalla esta el usuario y devuelve el evento correspondiente, aisla los controles entre sí (evita que tocar teclas en el menú active las notas de la partida o viceversa)
            if evento.type == pygame.QUIT:
                corriendo = False # el primer caso es el que rompe para que sea más eficiente
            elif pantalla == "menu": 
                menu.manejar_evento(evento) # manejar evento es una funcion (interna de cada pantalla por el como lo codeamos aca) que recibe las teclas presionadas y ejecuta las acciones en base a eso
            elif pantalla == "dificultad":
                seleccion.manejar_evento(evento)
            elif pantalla == "partida":
                partida.manejar_evento(evento)
                juego.manejar_evento(evento)
            elif pantalla == "pausa":
                pausa.manejar_evento(evento)
            elif pantalla == "resultados":
                resultados.manejar_evento(evento)

        # MENU
        if pantalla == "menu":
            if menu.cancion_elegida is not None: # se va a ejecutar recién cuando el jugador apiete enter sobre una cancion
                cancion = menu.cancion_elegida # reescribo esa variable en otro parametro más comodo de usar después
                mensaje_error = "" # (no hay mensaje de error)
                records = gestor_puntajes.obtener_records_cancion(cancion) # busca los records de esa cancion
                seleccion = select_dificultad(fondo, cancion, records) # los pone a esos records en la pantalla de definir la dificultad
                pantalla = "dificultad" # cambia de pantalla una vez que se utilizó el menú

        # SELECCION DE DIFICULTAD
        elif pantalla == "dificultad":
            if seleccion.volver: # si se aprieta esc se vuelve al menú
                menu.cancion_elegida = None
                pantalla = "menu"
            elif seleccion.dificultad_elegida is not None:
                dificultad = seleccion.dificultad_elegida # una vez que se elije la dificultad
                try: # va a calcular la duracion del audio WAV (con sus frames y etc)
                    with wave.open(cancion, "rb") as audio:
                        duracion = audio.getnframes() / audio.getframerate()
                    notas_nivel = preparar_nivel(ventana, generacion, cancion, dificultad)
                except Exception as error: # si el try falla, tira error, y se vuelve al menu
                    mensaje_error = f"No se pudo preparar el nivel: {error}"
                    menu.cancion_elegida = None
                    pantalla = "menu"
                    reloj.tick(60)  # descarto el tiempo que llevó la generación fallida
                    continue
                
                # si todo salio bien:
                reloj.tick(60)  # la generación no debe consumir la cuenta regresiva
                partida = Partida(fondo, interfaz) # armo los parametros que va a necesitar la pantalla partida
                juego = Juego(cancion, dificultad, notas_nivel, duracion)
                musica_iniciada = False
                pantalla = "partida" # paso a pantalla partida

        # PARTIDA
        elif pantalla == "partida":
            if partida.pedir_pausa: # si se presiona esc se pausa todo (todos los parametros individualmente tambien), está antes que el no pausa por eficiencia
                if musica_iniciada:
                    pausar_cancion()
                juego.pausar()
                pausa = Pausa(fondo)
                partida.pedir_pausa = False
                pantalla = "pausa"
            else: 
                partida.actualizar(dt) # actualiza el temposizador de la cuenta regresiva
                info_motor = juego.actualizar(pygame.mixer.music.get_busy()) # idem motor de juego

                # INICIAR MUSICA DESPUES DE 3 SEGUNDOS
                if info_motor["iniciar_musica"] and not musica_iniciada:
                    reproducir_cancion(cancion)
                    musica_iniciada = True
                    partida.lista_para_empezar = False

                # ACTUALIZAR TIEMPO RESTANTE CON EL RELOJ SINCRONIZADO DEL MOTOR
                tiempo_actual = max(0.0, juego.tiempo_cancion)
                restante = max(0, int(duracion - tiempo_actual)) # cuanto le queda de cancion al usuario para jugar
                minutos = restante // 60
                segundos = restante % 60
                tiempo_restante = f"{minutos:02d}:{segundos:02d}" # lo pasa a minutos y lo pone como string (para que despues pueda mostrarse en pantalla)

                # SI LA PARTIDA TERMINÓ (GANADA O ENERGÍA EN 0) PASAR A RESULTADOS
                if juego.estado == Juego.ESTADO_TERMINADO:
                    detener_cancion() # porque ya no necesito la cancion si no hay partida en curso
                    musica_iniciada = False
                    res = juego.resultados_finales # me da los resultados
                    resultados = Resultados(
                        fondo,
                        res["puntaje"],
                        res["precision"],
                        res["estrellas"],
                        res["perfectos"],
                        res["bien"],
                        res["falladas"],
                        res["falsas"],
                        res["largas_completadas"],
                        res["largas_totales"],
                        res["combo_maximo"],
                        res["nuevo_record"],
                        res["perdio"],
                    ) # arma los resultados
                    pantalla = "resultados" # me mudo de pantalla para mostrar los resultados 

                # ENVIAR DATOS A LA INTERFAZ: posicion de las notas visibles, energia, puntaje, combo, y teclas presionadas para que puedan dibujarse en pantalla
                if pantalla == "partida" and juego.estado == Juego.ESTADO_JUGANDO:  
                    notas_visibles = juego.obtener_notas_visibles(interfaz)
                    partida.recibir_datos(
                        notas_visibles,
                        juego.puntuacion.puntaje_entero(),
                        juego.puntuacion.combo,
                        juego.puntuacion.obtener_multiplicador(),
                        juego.teclas_presionadas,
                        juego.puntuacion.energia,
                        os.path.basename(cancion),
                        dificultad,
                        juego.record_anterior,
                        tiempo_restante,
                    )

        # PAUSA
        elif pantalla == "pausa":
            if pausa.accion == "CONTINUAR": # si se elige continuar, va a despausar y volver a jugar
                if musica_iniciada:
                    continuar_cancion()
                juego.reanudar()
                pausa.accion = None
                pantalla = "partida"
            elif pausa.accion == "VOLVER AL MENU": # frena la cancion por completo y vuelve al menu
                detener_cancion()
                musica_iniciada = False
                menu = Menu(fondo)
                menu.buscar_canciones()
                pantalla = "menu"

        # RESULTADOS: muestra los resultados, si apretas enter o esc te devuelve al menú
        elif pantalla == "resultados":
            if resultados.volver:
                menu = Menu(fondo)
                menu.buscar_canciones()
                pantalla = "menu"

        # DIBUJAR PANTALLAS: 
        if pantalla == "menu": # es la segunda vez que aparece menu porque ahora dibuja la ventana, no ejecuta el menu en sí, se supone ponerlo aca evita parpadeos
            menu.dibujar(ventana)
            if mensaje_error:
                pygame.draw.rect(ventana, (18, 12, 45), (20, 570, 1160, 75))
                for i, linea in enumerate(wrap(mensaje_error, width=100)[:3]):
                    texto_error = fuente_error.render(linea, True, (255, 180, 180))
                    ventana.blit(texto_error, (30, 575 + i * 22))
        elif pantalla == "dificultad": # dibujo las potras pantallas
            seleccion.dibujar(ventana)
        elif pantalla == "generacion":
            generacion.dibujar(ventana)
        elif pantalla == "partida":
            partida.dibujar(ventana)
        elif pantalla == "pausa":
            pausa.dibujar(ventana)
        elif pantalla == "resultados":
            resultados.dibujar(ventana)

        pygame.display.flip()

    detener_cancion() # cierra todo
    pygame.quit()


if __name__ == "__main__":
    main()
