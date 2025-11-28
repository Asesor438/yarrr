"""
ASISTENTE VISUAL HÁPTICO PARA PERSONAS NO VIDENTES
Sistema de detección de obstáculos con feedback táctil
Autor: Proyecto YOLOArduino
"""

print("🚀 INICIANDO SISTEMA DE ASISTENCIA VISUAL...")

import cv2
from ultralytics import YOLO
import serial
import time
import numpy as np

# ============ CONFIGURACIÓN DEL SISTEMA ============

# Puerto Serial (Arduino)
PUERTO = 'COM5'
BAUD_RATE = 9600

# Parámetros de Detección
CONFIANZA_MINIMA = 0.35  # Umbral de confianza (35% - más permisivo)
FPS_OBJETIVO = 10        # Procesar 10 frames/segundo (ahorra recursos)

# Clases de objetos peligrosos (COCO Dataset)
# 0=persona, 56=silla, 57=sofá, 58=planta, 59=cama, 60=mesa/comedor
# 61=inodoro, 62=TV, 63=laptop, 64=ratón, 65=control, 66=teclado, 67=celular
OBJETOS_CRITICOS = {
    0: "Persona",
    56: "Silla", 
    57: "Sofa",
    60: "Mesa",
    62: "TV/Monitor",
    63: "Laptop",
    64: "Raton",
    66: "Teclado",
    67: "Celular",
    999: "Puerta"  # ID ficticio para detección por forma
}

# Umbrales de distancia (AJUSTADOS PARA ESPACIOS CERRADOS Y MESAS)
UMBRAL_PELIGRO = 0.30    # >30% altura = PELIGRO INMEDIATO (antes 0.45)
UMBRAL_PRECAUCION = 0.12  # 12%-30% = PRECAUCIÓN (antes 0.20)
# <12% = Zona segura

# Zona de análisis (centro de la pantalla = camino real del usuario)
MARGEN_HORIZONTAL = 0.35  # Ignorar objetos en los extremos laterales (ampliado para mesas)

# Detección de puertas por forma
DETECTAR_PUERTAS = True
UMBRAL_PUERTA_ANCHO_MIN = 0.15  # Ancho mínimo 15% de la pantalla
UMBRAL_PUERTA_ALTO_MIN = 0.40   # Alto mínimo 40% de la pantalla

# ====== Parámetros de estabilidad y comunicación ======
# Histeresis: tiempo que debe mantenerse un estado antes de aceptarlo (segundos)
HYSTERESIS_SEC = 0.6
# Reenvío periódico del mismo comando para robustez (segundos)
RESEND_INTERVAL = 2.0
# Cooldown mínimo entre cambios de comando (segundos)
COOLDOWN = 0.2
# ============ FUNCIONES DEL SISTEMA ============

def detectar_puertas_por_forma(frame):
    """
    Detecta puertas usando análisis de bordes (rectángulos verticales grandes)
    """
    alto_f, ancho_f = frame.shape[:2]
    
    # Convertir a escala de grises
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Reducir ruido
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    
    # Detectar bordes
    edges = cv2.Canny(blur, 50, 150)
    
    # Buscar contornos
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    puertas_detectadas = []
    
    for contour in contours:
        # Aproximar contorno a polígono
        epsilon = 0.02 * cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, epsilon, True)
        
        # Buscar rectángulos (4 vértices)
        if len(approx) == 4:
            x, y, w, h = cv2.boundingRect(approx)
            
            # Verificar proporciones de puerta (alto > ancho, tamaño significativo)
            ratio_forma = h / w if w > 0 else 0
            ratio_ancho = w / ancho_f
            ratio_alto = h / alto_f
            
            # Debe ser vertical, alto y centrado
            if (ratio_forma > 1.8 and 
                ratio_ancho > UMBRAL_PUERTA_ANCHO_MIN and
                ratio_alto > UMBRAL_PUERTA_ALTO_MIN):
                
                puertas_detectadas.append({
                    'bbox': [x, y, x+w, y+h],
                    'ratio': ratio_alto,
                    'conf': 0.6  # Confianza sintética
                })
    
    return puertas_detectadas

def calcular_peligrosidad(bbox, ancho_frame, alto_frame, clase_id):
    """
    Calcula qué tan peligroso es un obstáculo basándose en:
    - Tamaño en pantalla (proximidad)
    - Posición central (está en el camino?)
    - Área ocupada
    - Tipo de objeto (mesas/laptops son más bajas pero peligrosas)
    """
    x1, y1, x2, y2 = bbox
    
    # Dimensiones del objeto
    ancho_obj = x2 - x1
    alto_obj = y2 - y1
    area = ancho_obj * alto_obj
    
    # Ratio de altura (cuánto ocupa verticalmente)
    ratio_altura = alto_obj / alto_frame
    
    # BOOST para objetos bajos pero peligrosos (mesas, laptops, teclados)
    objetos_bajos_peligrosos = [60, 62, 63, 64, 66]  # Mesas, TVs, laptops, etc.
    factor_tipo = 2.0 if clase_id in objetos_bajos_peligrosos else 1.0
    
    # Posición horizontal (centro del objeto)
    centro_x = (x1 + x2) / 2
    centro_frame = ancho_frame / 2
    desviacion = abs(centro_x - centro_frame) / centro_frame
    
    # Objetos centrados = MÁS peligrosos
    factor_centrado = 1.0 if desviacion < MARGEN_HORIZONTAL else 0.4
    
    # Posición vertical (objetos en el tercio inferior = más peligrosos)
    centro_y = (y1 + y2) / 2
    tercio_inferior = centro_y > (alto_frame * 0.5)
    factor_altura_en_frame = 1.3 if tercio_inferior else 1.0
    
    # Peligrosidad = tamaño × centralidad × tipo × posición vertical
    peligrosidad = area * ratio_altura * factor_centrado * factor_tipo * factor_altura_en_frame
    
    return peligrosidad, ratio_altura

def clasificar_distancia(ratio_altura):
    """Convierte ratio de altura en nivel de peligro"""
    if ratio_altura > UMBRAL_PELIGRO:
        return 'C', (0, 0, 255), "PELIGRO"  # Rojo
    elif ratio_altura > UMBRAL_PRECAUCION:
        return 'M', (0, 165, 255), "ATENCION"  # Naranja
    else:
        return 'L', (0, 255, 0), "SEGURO"  # Verde

def enviar_comando_arduino(arduino, comando, estado_previo, tiempo_previo, cooldown=COOLDOWN, resend_interval=RESEND_INTERVAL):
    """Envía comandos al Arduino evitando saturación.
    - Envía inmediatamente si el comando cambió y pasó el cooldown.
    - Reenvía el mismo comando periódicamente (resend_interval) para robustez.
    - Maneja excepciones de serial y hace flush del buffer de salida.
    """
    tiempo_actual = time.time()

    if arduino is None:
        return estado_previo, tiempo_previo

    try:
        # Enviar inmediatamente si cambió el estado (no bloquear cambios por cooldown)
        if comando != estado_previo:
            arduino.write(comando.encode())
            try:
                arduino.flush()
            except Exception:
                pass
            nombres = {'L': 'SEGURO', 'M': 'ATENCION', 'C': 'PELIGRO'}
            print(f"📡 Arduino ← '{comando}' ({nombres.get(comando, 'DESCONOCIDO')})")
            return comando, tiempo_actual

        # Reenviar el mismo comando periódicamente para asegurar recepción
        if comando == estado_previo and (tiempo_actual - tiempo_previo) > resend_interval:
            arduino.write(comando.encode())
            try:
                arduino.flush()
            except Exception:
                pass
            print(f"🔁 Reenviando comando '{comando}' al Arduino")
            return estado_previo, tiempo_actual

    except Exception as e:
        print(f"⚠️ Error enviando a Arduino: {e}")
        return estado_previo, tiempo_previo

    return estado_previo, tiempo_previo

# ============ INICIALIZACIÓN ============

# Conectar Arduino
arduino = None
try:
    arduino = serial.Serial(PUERTO, BAUD_RATE, timeout=0.1)
    time.sleep(2)
    print(f"✅ Arduino conectado en {PUERTO}")
except:
    print(f"⚠️  Arduino NO detectado. Modo solo-visual activado.")

# Cargar modelo YOLO
print("🔄 Cargando modelo YOLOv8...")
model = YOLO('yolov8n.pt')
print("✅ Modelo cargado")

# Iniciar cámara con configuración optimizada (DroidCam)
# DroidCam funciona mejor sin especificar backend o con CAP_ANY
print("📱 Intentando conectar con DroidCam...")
cap = cv2.VideoCapture(0)  # Sin CAP_DSHOW para DroidCam
if not cap.isOpened():
    print("⚠️  Probando con índice 1...")
    cap = cv2.VideoCapture(1)
    if not cap.isOpened():
        print("❌ ERROR: No se pudo acceder a la cámara")
        print("💡 Asegúrate de que DroidCam Client esté conectado")
        exit(1)

# Intentar forzar resolución alta
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
cap.set(cv2.CAP_PROP_FPS, 30)

# Verificar configuración real de la cámara
ancho_real = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
alto_real = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
fps_real = int(cap.get(cv2.CAP_PROP_FPS))

print("✅ Cámara iniciada")
print(f"📹 Resolución: {ancho_real}x{alto_real} @ {fps_real}FPS")
print("\n🎯 SISTEMA ACTIVO - Presiona 'Q' para salir\n")

# Variables de estado
ultimo_comando = 'L'
ultimo_envio = time.time()
ultimo_procesamiento = time.time()
tiempo_entre_detecciones = 1.0 / FPS_OBJETIVO
frame_count = 0
# Estado lógico con histeresis
estado_logico = 'L'             # Estado aplicado lógicamente (L/M/C)
tiempo_ultimo_cambio_logico = time.time()
estado_candidato = None         # Estado candidato en evaluación (para histeresis)
tiempo_inicio_candidato = 0.0

# ============ BUCLE PRINCIPAL ============

while True:
    ret, frame = cap.read()
    if not ret:
        print("⚠️  Fallo al capturar frame")
        break
    
    frame_count += 1
    tiempo_actual = time.time()
    
    # Decidir si procesar YOLO en este frame (cada X frames)
    procesar_deteccion = (tiempo_actual - ultimo_procesamiento) >= tiempo_entre_detecciones
    
    alto_frame, ancho_frame = frame.shape[:2]
    comando_actual = 'L'
    obstaculo_principal = None
    
    # Ejecutar detección SOLO cada X frames (optimización)
    if procesar_deteccion:
        ultimo_procesamiento = tiempo_actual
        
        # 1. DETECCIÓN DE PUERTAS (OpenCV)
        max_peligrosidad = 0
        
        if DETECTAR_PUERTAS:
            puertas = detectar_puertas_por_forma(frame)
            for puerta in puertas:
                bbox = puerta['bbox']
                ratio = puerta['ratio']
                
                # Calcular peligrosidad de la puerta
                peligro, ratio = calcular_peligrosidad(bbox, ancho_frame, alto_frame, 999)
                
                if peligro > max_peligrosidad:
                    max_peligrosidad = peligro
                    obstaculo_principal = {
                        'bbox': bbox,
                        'clase': 'Puerta',
                        'ratio': ratio,
                        'conf': puerta['conf']
                    }
        
        # 2. DETECCIÓN DE OBJETOS (YOLO)
        results = model(frame, verbose=False, conf=CONFIANZA_MINIMA)
        
        for resultado in results:
            boxes = resultado.boxes
            for box in boxes:
                clase_id = int(box.cls[0])
                
                # Filtrar solo objetos críticos
                if clase_id not in OBJETOS_CRITICOS:
                    continue
                
                confianza = float(box.conf[0])
                bbox = box.xyxy[0].cpu().numpy().astype(int)
                
                # Calcular peligrosidad
                peligro, ratio = calcular_peligrosidad(bbox, ancho_frame, alto_frame, clase_id)
                
                # Quedarse con el obstáculo MÁS peligroso
                if peligro > max_peligrosidad:
                    max_peligrosidad = peligro
                    obstaculo_principal = {
                        'bbox': bbox,
                        'clase': OBJETOS_CRITICOS[clase_id],
                        'ratio': ratio,
                        'conf': confianza
                    }
        
        # Determinar comando deseado según el obstáculo detectado
        if obstaculo_principal:
            comando_deseado, _, _ = clasificar_distancia(obstaculo_principal['ratio'])
        else:
            comando_deseado = 'L'

        # Debug: mostrar comando deseado y ratio
        if obstaculo_principal:
            print(f"🔍 Detectado: {obstaculo_principal['clase']} ratio={obstaculo_principal['ratio']:.3f} -> deseado='{comando_deseado}'")
        else:
            print(f"🔍 Ningún obstáculo -> deseado='{comando_deseado}'")

        # ===== Lógica de histeresis / estabilidad =====
        # 'C' (PELIGRO) se aplica inmediatamente. 'M'/'L' requieren estabilidad.
        if comando_deseado == 'C':
            if estado_logico != 'C':
                print("⚠️ Aplicando estado lógico: 'C' (PELIGRO) inmediato")
                estado_logico = 'C'
                tiempo_ultimo_cambio_logico = tiempo_actual
                estado_candidato = None
        else:
            if comando_deseado != estado_logico:
                # Iniciar o continuar evaluación del candidato
                if estado_candidato != comando_deseado:
                    estado_candidato = comando_deseado
                    tiempo_inicio_candidato = tiempo_actual
                else:
                    # Si el candidato se mantiene el tiempo suficiente, aplicarlo
                    if (tiempo_actual - tiempo_inicio_candidato) >= HYSTERESIS_SEC:
                        print(f"ℹ️ Estado lógico cambiado a '{comando_deseado}' después de {HYSTERESIS_SEC}s de estabilidad")
                        estado_logico = comando_deseado
                        tiempo_ultimo_cambio_logico = tiempo_actual
                        estado_candidato = None
            else:
                estado_candidato = None

        # Enviar comando al Arduino (estado lógico estabilizado)
        ultimo_comando, ultimo_envio = enviar_comando_arduino(
            arduino, estado_logico, ultimo_comando, ultimo_envio
        )
    
    # DIBUJAR en TODOS los frames (incluso si no se procesó YOLO)
    if obstaculo_principal:
        bbox = obstaculo_principal['bbox']
        ratio = obstaculo_principal['ratio']
        clase = obstaculo_principal['clase']
        
        # Clasificar distancia para colores
        _, color, nivel = clasificar_distancia(ratio)
        
        # Dibujar visualización
        x1, y1, x2, y2 = bbox
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 3)
        
        # Texto informativo
        texto = f"{clase} - {nivel} ({int(ratio*100)}%)"
        cv2.putText(frame, texto, (x1, y1-10), 
                   cv2.FONT_HERSHEY_DUPLEX, 0.7, color, 2)
    
    # Mostrar interfaz visual con diagnóstico
    # Mostrar el estado lógico (lo que se está aplicando) en lugar del último envío
    estado_texto = {'L': 'SEGURO', 'M': 'ATENCION', 'C': 'PELIGRO'}[estado_logico]
    cv2.putText(frame, f"Estado: {estado_texto}", (10, 30),
               cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    
    # Info de detección (esquina superior derecha)
    if obstaculo_principal:
        info = f"Detectado: {obstaculo_principal['clase']} ({int(obstaculo_principal['conf']*100)}%)"
        cv2.putText(frame, info, (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    
    cv2.imshow("Asistente Visual Haptico", frame)
    
    # Salir con 'Q'
    if cv2.waitKey(1) & 0xFF == ord('q'):
        print("\n🛑 Deteniendo sistema...")
        break

# ============ LIMPIEZA ============

cap.release()
cv2.destroyAllWindows()
if arduino:
    arduino.write(b'L')  # Apagar motores
    arduino.close()
    
print("✅ Sistema detenido correctamente")
