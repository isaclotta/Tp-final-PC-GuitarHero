import pygame
from colores import BLANCO, VIOLETA, PANEL, GRIS

class Generacion:
    """dibuja el aviso mientras se genera un nivel."""
    def __init__(self, fondo) -> None:
        """guarda la foto de fondo y crea las fuentes del aviso."""
        self.fondo = fondo
        self.fuente = pygame.font.Font(None, 55)
        self.fuente_chica = pygame.font.Font(None, 30)
  
    def dibujar(self, ventana) -> None:
        """muestra el mensaje antes de que el programa genere el nivel."""
        ventana.blit(self.fondo, (0, 0))
        pygame.draw.rect(ventana, PANEL, (260, 190, 680, 260))
        pygame.draw.rect(ventana, VIOLETA, (260, 190, 680, 260), 3)
        texto = self.fuente.render("Generando el nivel...", True, BLANCO)
        ventana.blit(texto, texto.get_rect(center=(600, 290)))
        aviso = self.fuente_chica.render("Preparando la canción", True, GRIS)
        ventana.blit(aviso, aviso.get_rect(center=(600, 355)))
