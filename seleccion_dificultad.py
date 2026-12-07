# esta pantalla es para elegir dificultad y mostrar records
"""
Elección de Nivel y Consulta de Récords
¿Qué hace?: Presenta las cuatro dificultades (FACIL, MEDIO, DIFICIL, EXPERTO) y muestra 
el puntaje récord del usuario para la canción elegida en cada una.
¿Cómo funciona?:
Muestra una lista vertical navegable con las flechas ARRIBA/ABAJO.
Consulta el diccionario records traído del GestorPuntajes para renderizar el récord 
actual junto a cada dificultad.
Entradas / Salidas: Recibe la canción seleccionada y el diccionario de récords. 
Devuelve self.dificultad_elegida o activa self.volver = True si se presiona ESC.
Interacción: Conecta el menú principal con el generador de niveles de archivos.py.
💡 Clave para la defensa: Permite al usuario conocer sus récords guardados en el CSV 
antes de iniciar una partida.
"""
import pygame 
from colores import BLANCO, AMARILLO, VIOLETA, PANEL, GRIS
import os 

class select_dificultad:
    """muestra cuatro dificultades y sus récords."""

    def __init__(self, fondo, cancion: str, records: dict) -> None:
        """guarda la canción y los récords recibidos del programa principal."""
        self.fondo = fondo
        self.cancion = cancion
        self.records = records
        self.dificultades = ["FACIL", "MEDIO", "DIFICIL", "EXPERTO"]
        self.indice = 0 
        self.dificultad_elegida = None
        self.volver = False
        self.fuente_titulo = pygame.font.Font(None, 60)
        self.fuente = pygame.font.Font(None, 35)
        self.fuente_chica = pygame.font.Font(None, 25)

    def manejar_evento(self, evento) -> None:
        """permite elegir dificultad con las flechas y Enter; ESC vuelve."""
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_UP:
                self.indice = (self.indice - 1) % 4 #vuelva atras en la dificultad
            elif evento.key == pygame.K_DOWN:
                self.indice = (self.indice + 1) % 4 #avanza en la dificultad 
            elif evento.key == pygame.K_RETURN: 
                self.dificultad_elegida = self.dificultades[self.indice] #guarda la dificultad seleccionada 
            elif evento.key == pygame.K_ESCAPE: 
                self.volver = True

    def dibujar(self, ventana) -> None:
        """dibuja las dificultades y el récord de cada una."""
        ventana.blit(self.fondo, (0, 0))
        pygame.draw.rect(ventana, PANEL, (240, 70, 720, 520))
        pygame.draw.rect(ventana, VIOLETA, (240, 70, 720, 520), 3)
        titulo = self.fuente_titulo.render("ELEGIR DIFICULTAD", True, BLANCO)
        ventana.blit(titulo, titulo.get_rect(center=(600, 125)))
        nombre = self.fuente_chica.render(os.path.basename(self.cancion), True, GRIS)
        ventana.blit(nombre, nombre.get_rect(center=(600, 175)))

        for i in range(4): #por cada dificultad 
            dificultad = self.dificultades[i]
            y = 245 + i * 75 #para la altura de cada dificultad, asi aparecen una abajo de cada una 
            if i == self.indice:
                pygame.draw.rect(ventana, VIOLETA, (320, y - 23, 560, 54))
                color = BLANCO
            else:
                color = GRIS
            texto = self.fuente.render(dificultad, True, color)
            ventana.blit(texto, (350, y - 12))
            if dificultad in self.records:
                record = self.records[dificultad] #obtiene el record de esa dificultad 
            else:
                record = 0
            texto_record = self.fuente_chica.render(f"Récord: {record}", True, color)
            ventana.blit(texto_record, (665, y - 8))

        ayuda = self.fuente_chica.render("ARRIBA/ABAJO: elegir   ENTER: confirmar   ESC: volver", True, BLANCO)
        ventana.blit(ayuda, ayuda.get_rect(center=(600, 555))) #asi queda en la parte de abajo 