"""
Configuración Global de Colores y Fondos
¿Qué hace?: Almacena las constantes de la paleta cromática del juego (RGB) y 
la carga de imágenes globales.
¿Cómo funciona?:
Declara tuplas RGB como VERDE, ROJO, AMARILLO, AZUL, NARANJA, BLANCO, PANEL, 
VIOLETA, etc.
Define cargar_fondo(), que lee y escala imagenes/fondo.jpg al tamaño estándar 
de la pantalla (1200x650).
Entradas / Salidas: Devuelve constantes y la superficie de la imagen de fondo.
Interacción: Es importado por todos los módulos visuales del proyecto.
💡 Clave para la defensa: Garantiza la consistencia estética del diseño en 
todas las pantallas sin duplicar códigos RGB.
"""
import pygame

BLANCO = (255, 255, 255)
AMARILLO = (250, 220, 50)
VIOLETA = (150, 130, 230) #los colores, pongo los pixeles rgb
PANEL = (18, 12, 45)
GRIS = (210, 210, 230)

#aca solo tengo los colores que voy a usar para las pantallas, lo separo en otro archivo porque voy a tener multiples archivos para las pantallas y es mas facil que todo este en uno

#basicamente me sirve para la estetica de las pantallas
def cargar_fondo():
    """carga la foto de fondo y la adapta al tamaño de la pantalla que vamos a utilizar."""
    fondo = pygame.image.load("imagenes/fondo.jpg").convert()
    fondo = pygame.transform.scale(fondo, (1200, 650))
    return fondo 
