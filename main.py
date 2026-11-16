import pygame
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
import wave 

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
    corriendo = True 
    while corriendo:
        dt = reloj.tick(60) / 1000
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
        if pantalla == "menu":
            if menu.cancion_elegida is not None:
                cancion = menu.cancion_elegida
                seleccion = select_dificultad(fondo, cancion, records)
                pantalla = "dificultad"
        elif pantalla == "dificultad":
            if seleccion.volver:
                menu.cancion_elegida = None
                pantalla = "menu"
            elif seleccion.dificultad_elegida is not None:
                dificultad = seleccion.dificultad_elegida
                partida = Partida(fondo, interfaz)
                musica_iniciada = False
                pantalla = "partida"
        
        elif pantalla == "partida":
            if partida.pedir_pausa:
                if musica_iniciada:
                    pausar_cancion()
                pausa = Pausa(fondo)
                partida.pedir_pausa = False
                pantalla = "pausa"
            else:
                partida.actualizar(dt)

            if partida.lista_para_empezar and not musica_iniciada:
                reproducir_cancion(cancion)
                musica_iniciada = True
                partida.lista_para_empezar = False
                with wave.open(cancion, "rb") as audio:
                    duracion = audio.getnframes() / audio.getframerate()
                tiempo_transcurrido = 0.0

            elif musica_iniciada:
                tiempo_transcurrido += dt
                restante = max(0, int(duracion - tiempo_transcurrido))
                minutos = restante // 60
                segundos = restante % 60
                tiempo_restante = f"{minutos:02d}:{segundos:02d}"
                teclas = pygame.key.get_pressed()
                botones = [teclas[pygame.K_a], teclas[pygame.K_s], teclas[pygame.K_d], teclas[pygame.K_f], teclas[pygame.K_g]]
                notas_visibles = []
                puntaje = 0
                combo = 0
                multiplicador = 1
                energia = 50
                record = records.get(dificultad, 0)
                partida.recibir_datos(notas_visibles, puntaje, combo, multiplicador, botones, energia, cancion, dificultad, record, tiempo_restante)
                if not pygame.mixer.music.get_busy():
                    detener_cancion()
                    musica_iniciada = False
                    pantalla = "fin"

 # aca los resultados es depende la persona que se tenia que ocupar de eso, tipo del puntaje y todo eso 
                pantalla = "resultados"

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
        elif pantalla == "resultados":
            if resultados.volver:
                menu = Menu(fondo)
                menu.buscar_canciones()
                pantalla = "menu"
        if pantalla == "menu":
            menu.dibujar(ventana)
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







