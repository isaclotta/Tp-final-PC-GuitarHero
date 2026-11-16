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


def preparar_nivel(ventana, generacion, ruta_cancion, dificultad):
    """Carga o genera el experto y obtiene las notas de la dificultad elegida."""
    ruta_chart = Path("charts") / f"{Path(ruta_cancion).stem}.txt"
    if not ruta_chart.exists():
        generacion.dibujar(ventana)
        pygame.display.flip()  # el aviso tiene que verse antes de llamar a la red
    beats, notas_experto = cargar_o_generar(ruta_cancion)
    if dificultad.lower() == "experto":
        return notas_experto
    niveles = generar_dificultades(beats, notas_experto)
    return niveles[dificultad.lower()]


def main() -> None:
    """Inicializa el juego y conecta sus pantallas."""

    pygame.init()
    ventana = pygame.display.set_mode((1200, 650))
    pygame.display.set_caption("Guitar Hero")

    reloj = pygame.time.Clock()
    fondo = cargar_fondo()
    menu = Menu(fondo)
    menu.buscar_canciones()

    interfaz = Interfaz()
    generacion = Generacion(fondo)
    pausa = Pausa(fondo)
    gestor_puntajes = GestorPuntajes()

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
        dt = reloj.tick(60) / 1000
        # EVENTOS
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                corriendo = False
            elif pantalla == "menu":
                menu.manejar_evento(evento)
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
            if menu.cancion_elegida is not None:
                cancion = menu.cancion_elegida
                mensaje_error = ""
                records = gestor_puntajes.obtener_records_cancion(cancion)
                seleccion = select_dificultad(fondo, cancion, records)
                pantalla = "dificultad"

        # SELECCION DE DIFICULTAD
        elif pantalla == "dificultad":
            if seleccion.volver:
                menu.cancion_elegida = None
                pantalla = "menu"
            elif seleccion.dificultad_elegida is not None:
                dificultad = seleccion.dificultad_elegida
                try:
                    with wave.open(cancion, "rb") as audio:
                        duracion = audio.getnframes() / audio.getframerate()
                    notas_nivel = preparar_nivel(ventana, generacion, cancion, dificultad)
                except Exception as error:
                    mensaje_error = f"No se pudo preparar el nivel: {error}"
                    menu.cancion_elegida = None
                    pantalla = "menu"
                    reloj.tick(60)  # descarto el tiempo que llevó la generación fallida
                    continue

                reloj.tick(60)  # la generación no debe consumir la cuenta regresiva
                partida = Partida(fondo, interfaz)
                juego = Juego(cancion, dificultad, notas_nivel, duracion)
                musica_iniciada = False
                pantalla = "partida"

        # PARTIDA
        elif pantalla == "partida":
            if partida.pedir_pausa:
                if musica_iniciada:
                    pausar_cancion()
                juego.pausar()
                pausa = Pausa(fondo)
                partida.pedir_pausa = False
                pantalla = "pausa"
            else:
                partida.actualizar(dt)
                info_motor = juego.actualizar(pygame.mixer.music.get_busy())

                # INICIAR MUSICA DESPUES DE 3 SEGUNDOS
                if info_motor["iniciar_musica"] and not musica_iniciada:
                    reproducir_cancion(cancion)
                    musica_iniciada = True
                    partida.lista_para_empezar = False

                # ACTUALIZAR TIEMPO RESTANTE CON EL RELOJ SINCRONIZADO DEL MOTOR
                tiempo_actual = max(0.0, juego.tiempo_cancion)
                restante = max(0, int(duracion - tiempo_actual))
                minutos = restante // 60
                segundos = restante % 60
                tiempo_restante = f"{minutos:02d}:{segundos:02d}"

                # SI LA PARTIDA TERMINÓ (GANADA O ENERGÍA EN 0) PASAR A RESULTADOS
                if juego.estado == Juego.ESTADO_TERMINADO:
                    detener_cancion()
                    musica_iniciada = False
                    res = juego.resultados_finales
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
                    )
                    pantalla = "resultados"

                # ENVIAR DATOS A LA INTERFAZ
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
            if pausa.accion == "CONTINUAR":
                if musica_iniciada:
                    continuar_cancion()
                juego.reanudar()
                pausa.accion = None
                pantalla = "partida"
            elif pausa.accion == "VOLVER AL MENU":
                detener_cancion()
                musica_iniciada = False
                menu = Menu(fondo)
                menu.buscar_canciones()
                pantalla = "menu"

        # RESULTADOS
        elif pantalla == "resultados":
            if resultados.volver:
                menu = Menu(fondo)
                menu.buscar_canciones()
                pantalla = "menu"

        # DIBUJAR PANTALLAS
        if pantalla == "menu":
            menu.dibujar(ventana)
            if mensaje_error:
                pygame.draw.rect(ventana, (18, 12, 45), (20, 570, 1160, 75))
                for i, linea in enumerate(wrap(mensaje_error, width=100)[:3]):
                    texto_error = fuente_error.render(linea, True, (255, 180, 180))
                    ventana.blit(texto_error, (30, 575 + i * 22))
        elif pantalla == "dificultad":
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

    detener_cancion()
    pygame.quit()


if __name__ == "__main__":
    main()
