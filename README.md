Para el trabajo práctico final de Pensamiento Computacional hicimos una versión de Guitar Hero utilizando Python y Pygame. 
La idea del juego es que el usuario pueda elegir una canción y una dificultad, y después tocar las notas que van apareciendo en la pantalla usando el teclado.
El objetivo es acertar la mayor cantidad de notas posible para conseguir puntos, mantener el combo y evitar quedarse sin energía.

Esta branch fue modificada posteriormente a la entrega por Isa, para arreglar errores, y comentarios para poder estudiar para la defensa. Está en el repo para que sus amigos puedan jugarlo con las mejoras.


El programa está dividido en distintas pantallas:
Menú principal: permite elegir una canción entre las que están disponibles, organizadas por género.
Selección de dificultad: se puede elegir entre fácil, medio, difícil y experto.
Generación: si una canción todavía no tiene un nivel creado, se utiliza Autochart para generar las notas automáticamente.
Partida: después de una cuenta regresiva de tres segundos, empieza la música y aparecen las notas. Se utilizan las teclas A, S, D, F y G para jugar.
Pausa: apretar esc permite detener la partida, continuar jugando o volver al menú.
Resultados: muestra el puntaje final, la precisión, las estrellas y otras estadísticas de la partida. Se guarda el record solo si completaste el nivel!

ERRORES arreglados post entrega: 
- MENU.PY: que se rompa el codigo si subis/bajas mas de 4 lugares -> ahora podes subri y va al ultimo lugar, y podes subir y bajar por todas las canciones
- JUGABILIDAD.PY: que no anden las notas largas porque no se usa el dato calculado de cuando termina cada una -> ya anda!
- INTERFAZ.PY: como no existian los dato, no podia recibirlos y no podia hacer nada con eso -> ahora los recibe, y los usa, y dibuja una franja sosten

Agregar:
- poder quitear el juego desde el menú
- que te diga de antemano en pantalla como pausar/despausar, que teclas vas a usar para el nivel (segun seleccion de dificultad)
- que se vayan visualmente los carriles no usados
- que puedas guardar en "puntajes" quien hizo ese score, y que aparezca cuando vas a seleccionar la cancion como f"record de {nombre}: {puntaje}" -> preguntar quien juega antes de empezar? si se desea guardar cuando haces "nuevo record!"?
- eliminar autochart para que sea mas liviano de descargar? dejar ya todos los archivos hechos en charts? no se ni si anda si la persona que se baja el repo no tiene autochart, tengo que probar, pero creo que no
- eliminar el .wav del nombre de las canciones en el display para elegir las canciones!!!