import pygame

BLANCO = (255, 255, 255)
AMARILLO = (250, 220, 50)
VIOLETA = (150, 130, 230) #los colores, pongo los pixeles rgb
PANEL = (18, 12, 45)
GRIS = (210, 210, 230)

#aca solo tengo los colores que voy a usar para las pantallas, lo separo en otro archivo porque voy a tener multiples archivos para las pantallas y es mas facil que todo este en uno

#basicamente me sirve para la estetica de las pantallas
def cargar_fondo() -> pygame.Surface:
    """carga la foto de fondo y la adapta al tamaño de la pantalla que vamos a utilizar."""
    fondo = pygame.image.load("imagenes/fondo.jpg").convert()
    fondo = pygame.transform.scale(fondo, (1200, 650))
    return fondo 
