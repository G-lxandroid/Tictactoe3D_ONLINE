# Proyecto Semestral TicTacToe 3D Multiplayer a través de Render
# Diego Pérez Torres 8-1030-939 1SF133
from tkinter import *
from tkinter import messagebox
import threading
import asyncio
import websockets
import json
import sys

# --- CONFIGURACIÓN DE RED ---
SERVER_URL = "wss://servidor-tictactoe-3d.onrender.com" 

mi_id = None       
mi_turno = False   
loop_red = None    
ws_conexion = None 

# Cola para enviar mensajes desde Tkinter al hilo de red de forma segura
cola_mensajes = []

def enviar_movimiento_red(i):
    cola_mensajes.append({"tipo": "movimiento", "index": i})

def enviar_reinicio_red():
    cola_mensajes.append({"tipo": "reiniciar"})

async def escuchar_servidor():
    global ws_conexion, mi_id, mi_turno
    try:
        async with websockets.connect(SERVER_URL) as ws:
            ws_conexion = ws
            
            # Tarea secundaria para mandar mensajes pendientes al servidor
            async def enviar_pendientes():
                while True:
                    if cola_mensajes:
                        msg = cola_mensajes.pop(0)
                        await ws.send(json.dumps(msg))
                    await asyncio.sleep(0.05)
            
            asyncio.create_task(enviar_pendientes())

            async for mensaje in ws:
                datos = json.loads(mensaje)
                
                if datos["tipo"] == "asignar_id":
                    mi_id = datos["id"]
                    mi_turno = (mi_id == 0) 
                    actualizar_status(f"Conectado. Eres el Jugador {mi_id + 1}. Esperando oponente...")
                
                elif datos["tipo"] == "iniciar":
                    actualizar_status(f"¡Partida Iniciada! Turno del Jugador 1")
                    
                elif datos["tipo"] == "movimiento":
                    index_rival = datos["index"]
                    procesar_click_local(index_rival, desde_red=True)
                    
                elif datos["tipo"] == "reiniciar":
                    # El servidor nos ordena limpiar el tablero a ambos de forma síncrona
                    tablero.after(0, realizar_reinicio_local)
                    
                elif datos["tipo"] == "desconexion":
                    messagebox.showwarning("Oponente desconectado", "El otro jugador abandonó la partida.")
                    tablero.destroy()
                    sys.exit()
    except Exception as e:
        messagebox.showerror("Error de Conexión", f"No se pudo conectar al servidor:\n{e}")
        tablero.destroy()

def iniciar_red():
    global loop_red
    loop_red = asyncio.new_event_loop()
    asyncio.set_event_loop(loop_red)
    loop_red.run_until_complete(escuchar_servidor())

def actualizar_status(texto_msg):
    tablero.after(0, lambda: label_status.config(text=texto_msg))

# --- LÓGICA DEL JUEGO ---

def crearBoton(valor, i):
    return Button(frame_tablero, text=valor, width=4, height=1, font=("Segoe UI", 13),
                  bg="#2b2b3d", fg="white", activebackground="#3d3d55",
                  command=lambda: botonClick(i))

def seguir_o_finalizar():
    global g
    resp = messagebox.askyesno("FINALIZAR", "¿Quieres continuar jugando?")
    if resp:
        if g:
            # Enviamos la petición de reinicio agregándola a la cola de red de forma segura
            enviar_reinicio_red()
    else:
        tablero.destroy()
        sys.exit()

def realizar_reinicio_local():
    """Limpia el tablero de manera local"""
    inicio()

def botonClick(i):
    global mi_turno, g
    # Si el juego ya terminó (g == 1), cualquier clic pregunta para reiniciar
    if g:
        seguir_o_finalizar()
        return

    if not mi_turno:
        return 
    
    z = int(i/16); y = int((i%16)/4); x = (i%16)%4
    if jugadas[z][y][x] == 0:
        mi_turno = False 
        enviar_movimiento_red(i) 
        procesar_click_local(i, desde_red=False)

def procesar_click_local(i, desde_red=False):
    global X, Y, Z, texto, g, jugador     
    Z = int(i/16)  
    y = i%16
    Y = int(y/4)
    X = y%4
    
    Label(tablero, text='X='+str(X), font='"Segoe UI" 20', fg='#4ade80', bg='#1e1e2f').place(x=20, y=50)
    Label(tablero, text='Y='+str(Y), font='"Segoe UI" 20', fg='#4ade80', bg='#1e1e2f').place(x=20, y=100)
    Label(tablero, text='Z='+str(Z), font='"Segoe UI" 20', fg='#4ade80', bg='#1e1e2f').place(x=20, y=150)
    
    if jugadas[Z][Y][X] == 0: 
        global mi_turno
        if desde_red:
            mi_turno = True
            
        texto_label = Label(tablero, text='                          ', font='"Segoe UI" 20', fg='gray', bg='#1e1e2f')
        texto_label.place(x=300, y=5)
        
        jugadas[Z][Y][X], marca, color = (1, 'O', '#ff5555') if jugador == 0 else (-1, 'X', '#4da6ff')
        botones[i].config(text=marca, font='"Segoe UI" 13', fg=color)
        
        for j in range(13):  
            if jugada_13(j): 
                Label(tablero, text='Jugador '+str(jugador+1)+' GANO', font='"Segoe UI" 20', fg='#4da6ff', bg='#1e1e2f').place(x=300, y=5)
                g = 1
                # Habilitar temporalmente el turno para permitir que hagan clic en cualquier botón y gatille el reinicio
                mi_turno = True 
                return
        
        if not g:  
            jugador = 1 if jugador == 0 else 0
            label_status.config(text='Turno del Jugador ' + str(jugador+1))

def jugada_13(c):  
    tz, ty, tx = C[c][0], C[c][1], C[c][2]
    z1 = Z if tz>0 else -1  
    y1 = Y if ty>0 else -1 
    x1 = X if tx>0 else -1
    s = 0
    for i in range(4):
        z = Z if z1>=0 else 3-i if tz else i       
        y = Y if y1>=0 else 3-i if ty else i 
        x = X if x1>=0 else 3-i if tx else i       
        s += jugadas[z][y][x] 
    if (s<4 and s>-4):      
        return False        
    else:
        for i in range(4):  
            z = Z if z1>=0 else 3-i if tz else i 
            y = Y if y1>=0 else 3-i if ty else i 
            x = X if x1>=0 else 3-i if tx else i  
            botones[z*16+y*4+x].config(text='X' if jugador==1 else 'O', font='"Segoe UI" 13', fg='#fef08a', bg='#b91c1c') 
        return True

def inicio():  
    global g, jugador, mi_turno, mi_id
    for z in range(4):
        for y in range(4):
            for x in range(4):
                jugadas[z][y][x] = 0
                botones[z*16+y*4+x].config(text='', font='"Segoe UI" 13', fg='white', bg='#2b2b3d')
    g = 0
    jugador = 0
    if mi_id is not None:
        mi_turno = (mi_id == 0)
    label_status.config(text='¡Partida Iniciada! Turno del Jugador 1')

# --- ESTRUCTURAS DE DATOS ---
jugadas = [[[0]*4 for _ in range(4)] for _ in range(4)]
C = [[1,1,0],[1,0,1],[0,1,1],[1,0,0],[1,-1,0],[0,0,1],[-1,0,1],[0,1,0],[0,1,-1],[0,-1,-1],[0,-1,0],[0,0,-1],[0,0,0]]

g = jugador = 0
botones = []
tablero = Tk()
tablero.title('Tic Tac Toe 3D - Online')
tablero.geometry("1150x740+30+5")
tablero.resizable(0, 0)
tablero.config(bg="#1e1e2f")

# 1. Crear el frame del tablero y centrarlo en la ventana
frame_tablero = Frame(tablero, bg="#1e1e2f")
frame_tablero.place(relx=0.5, y=60, anchor='n')

# 2. Crear los botones dentro del frame
for b in range(64):
    botones.append(crearBoton(' ', b))        

contador = 0
for z in range(3, -1, -1):
    for y in range(4):
        for x in range(4):
            botones[contador].grid(row=y+z*4, column=x+(3-z)*4)
            contador += 1

# 3. Crear los Labels de la interfaz
label_status = Label(tablero, text='Conectando al servidor...', font='"Segoe UI" 20', fg='#4ade80', bg='#1e1e2f')
label_status.place(relx=1.0, x=-15, y=650, anchor='ne')

botonexit = Button(tablero, text='Exit', width=5, height=1, font=("Segoe UI", 15),
                    bg="#b91c1c", fg="white", activebackground="#dc2626",
                    command=seguir_o_finalizar)
botonexit.place(relx=0.5, y=8, anchor='n')

label_creditos = Label(tablero, text='Proyecto Semestral OAC - Diego Pérez 8-1030-939',
                        font='"Segoe UI" 10', fg='#9ca3af', bg='#1e1e2f')
label_creditos.place(relx=1.0, x=-15, y=690, anchor='ne')

# 4. Inicializar el estado local
inicio()

# 5. Lanzar hilos de red y la interfaz
hilo_red = threading.Thread(target=iniciar_red, daemon=True)
hilo_red.start()

tablero.mainloop()