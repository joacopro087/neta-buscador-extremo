import asyncio
import aiohttp
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import sqlite3

def iniciar_base_datos():
    conexion = sqlite3.connect('buscador.db')
    cursor = conexion.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS paginas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT UNIQUE,
            titulo TEXT,
            contenido TEXT
        )
    ''')
    conexion.commit()
    conexion.close()

async def rastrear_url(sesion, url, visitadas):
    if url in visitadas:
        return None
    
    # Camuflaje liviano pero ultra efectivo
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    try:
        # Bajamos el tiempo de espera a 1.5 segundos. Si una página es lenta, se descarta al instante.
        async with sesion.get(url, headers=headers, timeout=1.5) as respuesta:
            if respuesta.status == 200:
                html = await respuesta.text()
                visitadas.add(url)
                
                # Motor lxml de máxima velocidad de procesado de texto
                sopa = BeautifulSoup(html, 'lxml')
                
                titulo = sopa.title.string.strip() if sopa.title else "Página sin título"
                titulo = " ".join(titulo.split())
                
                # Extraemos párrafos informativos largos e ignoramos botones o códigos de menús
                parrafos = [p.text.strip() for p in sopa.find_all('p') if len(p.text.strip()) > 50]
                contenido_texto = " ".join(parrafos[:3]) # Extraemos los mejores 3 párrafos de información
                
                enlaces = []
                for etiqueta_a in sopa.find_all('a', href=True):
                    enlace_completo = urljoin(url, etiqueta_a['href'])
                    # Evitamos que el robot se quede atrapado en bucles de la misma página
                    if enlace_completo.startswith('http') and enlace_completo not in visitadas and "#" not in enlace_completo:
                        enlaces.append(enlace_completo)
                        
                return {"url": url, "titulo": titulo, "contenido": contenido_texto, "enlaces": enlaces}
    except Exception:
        pass
    return None

async def motor_rafaga(semillas, max_paginas=10000):
    iniciar_base_datos()
    cola_espera = list(semillas)
    visitadas = set()
    contador_guardadas = 0
    lote_guardado = []
    
    # 15 conexiones simultáneas es el punto ideal para internet de hogar
    conector = aiohttp.TCPConnector(limit=15)
    
    print(f"🚀 ULTRA-MOTOR EN RÁFAGA ACTIVO. Indexando {max_paginas} páginas...")
    
    async with aiohttp.ClientSession(connector=conector) as sesion:
        while cola_espera and contador_guardadas < max_paginas:
            tareas = []
            # Tomamos un lote continuo de 15 URLs de la cola
            while cola_espera and len(tareas) < 15:
                url_siguiente = cola_espera.pop(0)
                if url_siguiente not in visitadas:
                    tareas.append(rastrear_url(sesion, url_siguiente, visitadas))
            
            if not tareas:
                continue
                
            # Ejecutamos en paralelo a toda velocidad
            resultados = await asyncio.gather(*tareas)
            
            for res in resultados:
                if res and res["titulo"] and len(res["contenido"]) > 60:
                    lote_guardado.append((res["url"], res["titulo"], res["contenido"]))
                    contador_guardadas += 1
                    print(f"⚡ [{contador_guardadas}/{max_paginas}] EXTRACCIÓN EXITOSA: {res['titulo'][:45]}...")
                    
                    # Agregamos los links descubiertos para mantener la cola llena
                    cola_espera.extend(res["enlaces"])
            
            # Guardado masivo inmediato en el disco sin frenar el bucle
            if lote_guardado:
                conexion = sqlite3.connect('buscador.db')
                cursor = conexion.cursor()
                try:
                    cursor.executemany('INSERT OR IGNORE INTO paginas (url, titulo, contenido) VALUES (?, ?, ?)', lote_guardado)
                    conexion.commit()
                except Exception:
                    pass
                conexion.close()
                lote_guardado.clear()

# --- SEMILLAS DIRECTAS E INFORMATIVAS (Apuntan a artículos profundos, no a portadas) ---
paginas_semilla = [
    "https://wikipedia.org",
    "https://wikipedia.org",
    "https://wikipedia.org",
    "https://wikipedia.org",
    "https://wikipedia.org",
    "https://bbc.com" # Sección directa de tecnología de BBC
]

# Configurado para meter 10.000 páginas volando
asyncio.run(motor_rafaga(paginas_semilla, max_paginas=15000))

