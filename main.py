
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
from sonido import reproducir_cancion
from sonido import pausar_cancion
from sonido import continuar_cancion
from sonido import detener_cancion


def preparar_nivel(ventana, generacion, ruta_cancion, dificultad):
    """Carga o genera el experto y obtiene las notas de la dificultad elegida."""
    ruta_chart = Path("charts") / f"{Path(ruta_cancion).stem}.txt"
    if not ruta_chart.exists():
        generacion.dibujar(ventana)
        pygame.display.flip() #el aviso tiene que verse antes de llamar a la red
    beats, notas_experto = cargar_o_generar(ruta_cancion)
    if dificultad.lower() == "experto":
        return notas_experto
    niveles = generar_dificultades(beats, notas_experto)
    return niveles[dificultad.lower()]


def calcular_notas_visibles(notas_nivel, tiempo_cancion, interfaz):
    """Adapta las tuplas del nivel a (carril, y), el formato de la interfaz."""
    visibles = []
    for tiempo, carril, _ in notas_nivel:
        progreso = 1 - (tiempo - tiempo_cancion) / 1.5
        y = interfaz.y_arriba + progreso * (interfaz.y_golpe - interfaz.y_arriba)
        if interfaz.y_arriba <= y <= interfaz.y_abajo:
            visibles.append((carril, y))
    return visibles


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
    seleccion = None
    partida = None
    resultados = None

    pantalla = "menu"
    cancion = ""
    dificultad = ""
    records = {}
    musica_iniciada = False
    duracion = 0.0
    tiempo_transcurrido = 0.0
    tiempo_restante = "00:00"

    notas_nivel = []
    notas_visibles = []
    puntaje = 0
    combo = 0
    multiplicador = 0
    energia = 50
    record = 0
    fuente = pygame.font.Font(None, 36)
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
            elif pantalla == "pausa":
                pausa.manejar_evento(evento)
            elif pantalla == "resultados":
                resultados.manejar_evento(evento)
            elif pantalla == "fin":
                if evento.type == pygame.KEYDOWN:
                    if evento.key == pygame.K_RETURN:
                        menu = Menu(fondo)
                        menu.buscar_canciones()
                        pantalla = "menu"
        # MENU
        if pantalla == "menu":
            if menu.cancion_elegida is not None:
                cancion = menu.cancion_elegida
                mensaje_error = ""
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
                    reloj.tick(60) #descarto el tiempo que llevó la generación fallida
                    continue
                reloj.tick(60) #la generación no debe consumir la cuenta regresiva
                partida = Partida(fondo, interfaz)
                musica_iniciada = False
                tiempo_transcurrido = 0.0
                notas_visibles = []
                puntaje = 0
                combo = 0
                multiplicador = 1
                energia = 50
                record = records.get(dificultad, 0)
                pantalla = "partida"
        # PARTIDA
        elif pantalla == "partida":
            if partida.pedir_pausa:
                if musica_iniciada:
                    pausar_cancion()
                pausa = Pausa(fondo)
                partida.pedir_pausa = False
                pantalla = "pausa"
            else:
                partida.actualizar(dt)
                # INICIAR MUSICA DESPUES DE 3 SEGUNDOS
                if partida.lista_para_empezar and not musica_iniciada:
                    reproducir_cancion(cancion)
                    musica_iniciada = True
                    partida.lista_para_empezar = False
                    tiempo_transcurrido = 0.0
                # ACTUALIZAR TIEMPO RESTANTE
                elif musica_iniciada:
                    tiempo_transcurrido += dt
                    restante = max( 0, int(duracion - tiempo_transcurrido))
                    minutos = restante // 60
                    segundos = restante % 60
                    tiempo_restante = f"{minutos:02d}:{segundos:02d}"
                    if not pygame.mixer.music.get_busy():
                        detener_cancion()
                        musica_iniciada = False
                        pantalla = "fin"
                # ENVIAR DATOS A LA INTERFAZ
                if pantalla == "partida" and partida.cuenta_regresiva == 0:
                    notas_visibles = calcular_notas_visibles(notas_nivel, tiempo_transcurrido, interfaz)
                    teclas = pygame.key.get_pressed()
                    botones = [teclas[pygame.K_a],
                               teclas[pygame.K_s],
                               teclas[pygame.K_d],
                               teclas[pygame.K_f],
                               teclas[pygame.K_g]]
                    partida.recibir_datos(notas_visibles,
                                          puntaje,
                                          combo,
                                          multiplicador,
                                          botones,
                                          energia,
                                          cancion,
                                          dificultad,
                                          record,
                                          tiempo_restante )
        # PAUSA
        elif pantalla == "pausa":
            if pausa.accion == "CONTINUAR":
                if musica_iniciada:
                    continuar_cancion()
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
        elif pantalla == "fin":
            ventana.blit(fondo, (0, 0))
            texto = fuente.render( "FIN DE LA CANCION", True,(255, 255, 255))

            ventana.blit(texto, texto.get_rect(center=(600, 290)))
            ayuda = fuente.render( "ENTER: volver al menu",True, (255, 255, 255))
            ventana.blit(ayuda,ayuda.get_rect(center=(600, 350)))
        pygame.display.flip()
    detener_cancion()
    pygame.quit()

if __name__ == "__main__":
    main()
