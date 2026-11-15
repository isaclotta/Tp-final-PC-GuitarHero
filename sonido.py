import pygame
def reproducir_cancion(ruta_cancion: str) -> None:
    """carga y reproduce una canción WAV desde el principio."""
    pygame.mixer.music.load(ruta_cancion)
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
