# para la pantalla de pausa 
"""
Menú Emergente de Pausa
¿Qué hace?: Superpone un menú modal durante el juego para congelar la partida o 
abandonarla.
¿Cómo funciona?:
Presenta dos opciones: "CONTINUAR" y "VOLVER AL MENU".
Permite cambiar de opción con flechas ARRIBA/ABAJO y confirmar con ENTER o ESC.
Entradas / Salidas: Recibe eventos. Devuelve la acción seleccionada en self.accion.
Interacción: main.py detiene temporalmente el cronómetro de jugabilidad.py y la música 
de sonido.py mientras esta pantalla está activa.
💡 Clave para la defensa: Garantiza que el tiempo de pausa no desincronice el audio de 
la llegada de las notas al reanudar.
"""
import pygame
from colores import BLANCO, AMARILLO, VIOLETA, PANEL, GRIS

class Pausa:
    """permite continuar la partida o volver al menú."""
    def __init__(self, fondo) -> None:
        """[repara el fondo, las opciones y los fonts ."""
        self.fondo = fondo
        self.opciones = ["CONTINUAR", "VOLVER AL MENU"]
        self.indice = 0
        self.accion = None 
        self.fuente_titulo = pygame.font.Font(None, 75)
        self.fuente = pygame.font.Font(None, 40)
        self.fuente_chica = pygame.font.Font(None, 25)
    def manejar_evento(self, evento) -> None:
        """permite elegir una opción con las flechas y Enter."""
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_UP or evento.key == pygame.K_DOWN:
                self.indice = (self.indice + 1) % 2 #cambia la opcion seleccionada
            elif evento.key == pygame.K_RETURN:
                self.accion = self.opciones[self.indice] #guarda la opcion seleccionada 
            elif evento.key == pygame.K_ESCAPE:
                self.accion = "CONTINUAR"
    def dibujar(self, ventana) -> None:
        """dibuja la pantalla de pausa"""
        ventana.blit(self.fondo, (0, 0)) 
        pygame.draw.rect(ventana, PANEL, (310, 140, 580, 370))
        pygame.draw.rect(ventana, VIOLETA, (310, 140, 580, 370), 3)
        titulo = self.fuente_titulo.render("PAUSA", True, BLANCO)
        ventana.blit(titulo, titulo.get_rect(center=(600, 215)))
        for i in range(2): #primero para continuar y despues para volver el menu 
            y = 310 + 85 * i #altura de cada opcion 
            if i == self.indice:
                color = AMARILLO
            else:
                color = GRIS
            texto = self.fuente.render(self.opciones[i], True, color)
            ventana.blit(texto, texto.get_rect(center=(600, y)))
        ayuda = self.fuente_chica.render( "ENTER: elegir    ESC: continuar", True, BLANCO)
        ventana.blit(ayuda, ayuda.get_rect(center=(600, 475)))
