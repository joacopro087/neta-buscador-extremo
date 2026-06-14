from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
from datetime import date
import ollama

app = FastAPI(title="Neta API")

# Permitir que la pantalla web se conecte al servidor sin bloqueos de seguridad
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def conectar_db():
    conexion = sqlite3.connect('buscador.db', check_same_thread=False)
    return conexion

# --- CONTROL SEMANAL DE NETA ---
@app.get("/estado-usuario/{usuario_id}")
def obtener_estado(usuario_id: str):
    conexion = conectar_db()
    cursor = conexion.cursor()
    
    # 1. Verificar Plan
    cursor.execute("CREATE TABLE IF NOT EXISTS usuarios (id TEXT PRIMARY KEY, plan TEXT)")
    cursor.execute("INSERT OR IGNORE INTO usuarios VALUES ('Joaco.pta', 'Gratis')")
    cursor.execute("SELECT plan FROM usuarios WHERE id = ?", (usuario_id,))
    
    fila_plan = cursor.fetchone()
    plan = fila_plan[0] if fila_plan else "Gratis"
    
    if plan == "Premium":
        conexion.close()
        return {"usuario": usuario_id, "plan": plan, "restantes": "Ilimitado"}
        
    # 2. Verificar límite de 300 consultas semanales
    cursor.execute("CREATE TABLE IF NOT EXISTS control_semanal (usuario_id TEXT, semana TEXT, contador INTEGER, PRIMARY KEY(usuario_id, semana))")
    año, semana, _ = date.today().isocalendar()
    id_semana = f"{año}-W{semana}"
    
    cursor.execute("SELECT contador FROM control_semanal WHERE usuario_id = ? AND semana = ?", (usuario_id, id_semana))
    resultado = cursor.fetchone()
    contador = resultado[0] if resultado else 0
    
    if not resultado:
        cursor.execute("INSERT INTO control_semanal VALUES (?, ?, 0)", (usuario_id, id_semana))
        conexion.commit()
        
    conexion.close()
    return {"usuario": usuario_id, "plan": plan, "restantes": max(0, 300 - contador)}

# --- MOTOR DE BÚSQUEDA DIRECTO CON TU ROBOT ---
@app.get("/buscar")
def buscar(q: str, usuario_id: str):
    estado = obtener_estado(usuario_id)
    if estado["plan"] == "Gratis" and estado["restantes"] <= 0:
        raise HTTPException(status_code=403, detail="Límite semanal alcanzado")
        
    conexion = conectar_db()
    cursor = conexion.cursor()
    
    if estado["plan"] == "Gratis":
        año, semana, _ = date.today().isocalendar()
        id_semana = f"{año}-W{semana}"
        cursor.execute("UPDATE control_semanal SET contador = contador + 1 WHERE usuario_id = ? AND semana = ?", (usuario_id, id_semana))
        conexion.commit()
        
    # CONEXIÓN REAL CON TU ROBOT: Escanea coincidencia exacta en títulos y links
    cursor.execute("SELECT titulo, url FROM paginas WHERE titulo LIKE ? OR url LIKE ? LIMIT 10", (f'%{q}%', f'%{q}%'))
    resultados = cursor.fetchall()
    conexion.close()
    
    lista_resultados = [{"titulo": r[0], "url": r[1]} for r in resultados]
    
    # Respuesta inteligente de la IA de Gemma para preguntas
    respuesta_ia = ""
    palabras_pregunta = ["que", "quien", "como", "porque", "cuando", "explicame", "busca", "quién", "qué", "cómo"]
    
    if any(palabra in q.lower() for palabra in palabras_pregunta) or len(q.split()) > 2:
        try:
            response = ollama.chat(model='gemma:2b', messages=[
                {
                    'role': 'system',
                    'content': 'Sos neta-IA, el asistente inteligente del buscador neta creado por Joaco.pta. Responde de forma muy corta y directa en español.'
                },
                {
                    'role': 'user',
                    'content': q
                }
            ])
            respuesta_ia = response['message']['content']
        except Exception:
            respuesta_ia = "neta-IA lista para procesar las búsquedas del sistema."

    return {
        "resultados": lista_resultados, 
        "plan": estado["plan"],
        "respuesta_inteligente": respuesta_ia
    }
