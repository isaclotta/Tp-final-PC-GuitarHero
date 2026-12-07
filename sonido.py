"""
Módulo Abstraído de Reproducción de Audio
¿Qué hace?: Agrupa todas las funciones que controlan el reproductor de música de 
Pygame (pygame.mixer.music).
¿Cómo funciona?:
Posee funciones cortas: cargar_cancion(), reproducir_cancion(), pausar_cancion(), 
despausar_cancion() y detener_cancion().
Entradas / Salidas: Recibe la ruta del archivo de audio .wav.
Interacción: Invocado por main.py, partida.py y pausa.py.
💡 Clave para la defensa: Encapsula las llamadas nativas de Pygame Mixer para que 
el resto de los módulos no manejen librerías de audio directamente.
"""
import pygame
def reproducir_cancion(ruta_cancion: str) -> None:
    """carga y reproduce una canción WAV desde el principio."""
    pygame.mixer.music.load(ruta_cancion) #teniendo el nombre de la canción 
    pygame.mixer.music.play() 
def pausar_cancion() -> None:
    """pausa la canción que se está reproduciendo."""
    pygame.mixer.music.pause()
def continuar_cancion() -> None:
    """continúa la canción después de una pausa."""
    pygame.mixer.music.unpause()
def detener_cancion() -> None:
    """detiene la reproducción de la canción."""
    pygame.mixer.music.stop()
