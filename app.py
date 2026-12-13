import json
import os
import time
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit

ARCHIVO_DATOS = "estado.json"


def cargar_estado(estado_por_defecto):
    if os.path.exists(ARCHIVO_DATOS):
        try:
            with open(ARCHIVO_DATOS, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return estado_por_defecto


def guardar_estado(estado):
    with open(ARCHIVO_DATOS, "w", encoding="utf-8") as f:
        json.dump(estado, f, ensure_ascii=False, indent=2)


app = Flask(__name__)
app.config["SECRET_KEY"] = "clave_super_secreta_cumple"
socketio = SocketIO(app, cors_allowed_origins="*")

# Estado global de la fiesta
estado_fiesta = cargar_estado({
    "puntuacion": 4.50,
    "objetivo": 4.80,
    "fase": "jugando",  # esperando, jugando, final
    "alerta": {
        "activa": False,
        "titulo": "",
        "mensaje": ""
    },
    "logs": []
})


@app.route("/")
def index():
    return render_template("index.html")


# Cuando alguien entra a la web, le mandamos el estado actual
@socketio.on("conectar_usuario")
def handle_connect():
    emit("actualizar_estado", estado_fiesta)


# Cuando un invitado vota (+0.05 o -0.05)
@socketio.on("votar")
def handle_vote(data):
    if estado_fiesta["fase"] != "jugando":
        return

    nombre = data.get("nombre", "Anónimo")
    delta = float(data.get("delta", 0))

    # Limitar rango entre 1.00 y 5.00
    nueva_nota = round(max(1.00, min(5.00, estado_fiesta["puntuacion"] + delta)), 2)
    estado_fiesta["puntuacion"] = nueva_nota

    signo = "+" if delta > 0 else ""
    log_msg = f"{nombre} ha dado {signo}{delta:.2f} ★"
    estado_fiesta["logs"].insert(0, log_msg)
    estado_fiesta["logs"] = estado_fiesta["logs"][:15]  # Guardar solo los últimos 15

    # Guardar y enviar la actualización a TODOS los móviles conectados
    guardar_estado(estado_fiesta)
    emit("actualizar_estado", estado_fiesta, broadcast=True)


# Acciones exclusivas de tu móvil (Administrador)
@socketio.on("admin_accion")
def handle_admin(data):
    if data.get("password") != "ADMIN123":  # Cambia esta contraseña si quieres
        return

    tipo = data.get("tipo")

    if tipo == "alerta_on":
        estado_fiesta["alerta"] = {
            "activa": True,
            "titulo": data.get("titulo", "¡ALERTA DEL SISTEMA!"),
            "mensaje": data.get("mensaje", "Cumple el reto ahora.")
        }
    elif tipo == "alerta_off":
        estado_fiesta["alerta"]["activa"] = False
    elif tipo == "ajustar_puntos":
        delta = float(data.get("delta", 0))
        estado_fiesta["puntuacion"] = round(max(1.00, min(5.00, estado_fiesta["puntuacion"] + delta)), 2)
    elif tipo == "cambiar_fase":
        estado_fiesta["fase"] = data.get("fase", "jugando")
    elif tipo == "reset":
        estado_fiesta["puntuacion"] = 4.50
        estado_fiesta["fase"] = "jugando"
        estado_fiesta["alerta"]["activa"] = False
        estado_fiesta["logs"] = ["Sistema reiniciado."]

    # Guardar y enviar la actualización a TODOS los móviles conectados
    guardar_estado(estado_fiesta)
    emit("actualizar_estado", estado_fiesta, broadcast=True)


if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000, debug=True)
