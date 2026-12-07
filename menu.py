"""
Selector de Canciones y Géneros Musicales
¿Qué hace?: Administra la pantalla principal donde el usuario explora las canciones 
disponibles organizadas por género.
¿Cómo funciona?:
buscar_canciones(): Inspecciona la carpeta canciones/. Si encuentra subcarpetas las 
trata como géneros; si encuentra archivos .wav sueltos los agrupa bajo "Sin género".
manejar_evento(): Flechas IZQ/DER cambian de género; ARRIBA/ABAJO cambian de canción; 
ENTER confirma la elección.
dibujar(): Renderiza la lista recortando a 3 canciones arriba y abajo de la seleccionada.
Entradas / Salidas: Recibe eventos de Pygame y el fondo. Devuelve la canción elegida en 
self.cancion_elegida.
Interacción: Es la primera pantalla interactiva que invoca main.py.
💡 Clave para la defensa: Organiza dinámicamente el catálogo de canciones sin requerir 
listas hardcodeadas en el código.
"""
import os
import pygame
from colores import BLANCO, AMARILLO, VIOLETA, PANEL, GRIS

class Menu: 
    """muestra las canciones por género y permite que el usuario eliga una."""
    def __init__(self, fondo) -> None:
        """Guarda el fondo, prepara las fuentes y busca las canciones WAV."""
        self.fondo = fondo
        self.fuente_titulo = pygame.font.Font(None, 75)
        self.fuente_grande = pygame.font.Font(None, 45)
        self.fuente_media = pygame.font.Font(None, 30)
        self.fuente_chica = pygame.font.Font(None, 25)

        self.generos = [] #esta lista vacia va a contener los generos -> creo que voy a hacer que dentro de la lista, haya una tupla con el genero y la cancion
        self.indice_genero = 0 #que se elige de genero, como default es la primera 
        self.indice_cancion = 0
        self.cancion_elegida = None #pongo como none porque todavia no se eligio la cancion 
        self.buscar_canciones() #llena de lista de generos llamando la funcion que defino abajo 
    def buscar_canciones(self) -> None:
        """agrupa las canciones WAV por carpeta y las sin género, me sirve para guardar luego la agrupacion"""
        carpeta = "canciones" #aca van a estar todas las canciones, es el nombre de la carpeta que los contiene 
        self.generos = []
        sueltas = []
        if os.path.isdir(carpeta): #me aseguro de la existencia de la carpeta
            nombres = os.listdir(carpeta) #uso para descubrir las canciones disponibles 
            nombres.sort() #asi estan en orden alfabetico 
            for nombre in nombres:
                ruta = os.path.join(carpeta, nombre) # me quedaria algo tipo canciones/nombre que despues verifico si esta 
                if os.path.isdir(ruta): #comprueba si la ruta es una carpeta existente 
                    canciones = [] #aca guardo todas las canciones de ese genero 
                    archivos = os.listdir(ruta)
                    archivos.sort()
                    for archivo in archivos:
                        if archivo[-4:].lower() == ".wav": #uso para que confirmaar que es .wav
                            canciones.append(os.path.join(ruta, archivo))
                    if len(canciones) > 0: #comprobar que hay al menos UNA canciones asi no esta vacio 
                        self.generos.append((nombre, canciones)) # a la lista de gneneros le agrego la tupla con el nombre y las canciones
                elif nombre[-4:].lower() == ".wav": #esto es despues de verificar los que eran carpeta, esto es tipo "si no era carpeta pero tiene wav" -> cancion suelta
                    sueltas.append(ruta)
        if len(sueltas) > 0:
            self.generos.append(("Sin género", sueltas))
    
    def manejar_evento(self, evento) -> None:
        """Cambia de género o canción, y elige con enter el usuario."""
        if evento.type == pygame.KEYDOWN and len(self.generos) > 0: #si se acaba de apretar una tecla y si hay al menos un genero de canciones
            if evento.key == pygame.K_LEFT: #si presiono la flecha izquierda 
                self.indice_genero = (self.indice_genero - 1) % len(self.generos) # esto me parece que resulta, osea me manda a otro genero si presiono la flecha porque le cambia el numero de indice, resto porque la izquierda va para atras
                self.indice_cancion = 0
            elif evento.key == pygame.K_RIGHT:
                self.indice_genero = (self.indice_genero + 1) % len(self.generos) #+ porque con la derecha va avanzando 
                self.indice_cancion = 0 #por las, se empieza con la primera cancion 
            else:
                canciones = self.generos[self.indice_genero][1] #porque es una lista de tuplas, donde em 0 esta el genero y 1 las canciones de ese genero 
                if evento.key == pygame.K_UP: #si presiono arriba
                    self.indice_cancion = (self.indice_cancion - 1) % len(canciones) #vamos a la cancion anterior 
                elif evento.key == pygame.K_DOWN: #si presiono abajo 
                    self.indice_cancion = (self.indice_cancion + 1) % len(canciones) #vamos a la siguiente cancion 
                elif evento.key == pygame.K_RETURN: #si presiono enter 
                    self.cancion_elegida = canciones[self.indice_cancion] #se guarda la cancion 

    def dibujar(self, ventana) -> None:
        """muestra el fondo, el género y la canción seleccionada, es la pantalla lista"""
        ventana.blit(self.fondo, (0, 0)) #coloca el fondo que elegi 
        pygame.draw.rect(ventana, PANEL, (170, 55, 860, 540)) #en el rectangulo oscuro 
        pygame.draw.rect(ventana, VIOLETA, (170, 55, 860, 540), 3) # rectangulo violeta en mismas cordeenadas pero con borde con grosor 3 
        titulo = self.fuente_titulo.render("GUITAR HERO", True, BLANCO) 
        ventana.blit(titulo, titulo.get_rect(center=(600, 105))) #para que el titulo este en el centro 
        if len(self.generos) == 0:
            aviso = self.fuente_media.render("No hay canciones WAV en canciones", True, AMARILLO)
            ventana.blit(aviso, aviso.get_rect(center=(600, 320)))
        else:
            genero, canciones = self.generos[self.indice_genero]
            texto = self.fuente_media.render("<  " + genero + "  >", True, AMARILLO)
            ventana.blit(texto, texto.get_rect(center=(600, 180)))
            for i in range(len(canciones)):
                if abs(i - self.indice_cancion) <= 3: # no entran todas las canciones si hay 40, por eso pongo esto 
                    y = 310 + (i - self.indice_cancion) * 49 # 310 es la alturs de las canciones y 49 el espacio entre ellas 
                    nombre = os.path.basename(canciones[i]) # asi muestra el nombre de la cancion 
                    if i == self.indice_cancion:
                        pygame.draw.rect(ventana, VIOLETA, (285, y - 18, 630, 40))
                        color = BLANCO
                    else:
                        color = GRIS
                    """ EN EL CODIGO QUE ENTREGAMOS, ESTAS SIGUIENTES DOS LINEAS UEDARON FUERA DEL 
                    IF Y HACEN MUCHO LIO!!! render y blit estan mal alineadas, como despues de la 
                    tercera no puede definir nombre, color, y Y, se rompe el codigo, se soluciona
                    con meter estas dos lineas adentro del if"""
                    texto = self.fuente_media.render(nombre, True, color) 
                    ventana.blit(texto, texto.get_rect(center=(600, y)))

        ayuda = self.fuente_chica.render("ARRIBA/ABAJO: canción   IZQUIERDA/DERECHA: género   ENTER: elegir", True, BLANCO)
        ventana.blit(ayuda, ayuda.get_rect(center=(600, 550)))