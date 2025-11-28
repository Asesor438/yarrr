# 🦾 Asistente Visual Háptico para Personas No Videntes

> Sistema de detección inteligente de obstáculos con feedback táctil en tiempo real mediante visión artificial.

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![YOLOv8](https://img.shields.io/badge/YOLO-v8-green.svg)](https://github.com/ultralytics/ultralytics)
[![Arduino](https://img.shields.io/badge/Arduino-Uno%20R3-teal.svg)](https://www.arduino.cc/)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.8+-red.svg)](https://opencv.org/)

---

## 📖 **Descripción**

Este proyecto implementa un **sistema de asistencia a la movilidad** para personas con discapacidad visual, utilizando:

- **Visión Artificial** (YOLOv8 + OpenCV) para detectar obstáculos
- **Feedback Háptico** (motores vibradores) para alertar al usuario
- **Comunicación Serial** Arduino ↔ Python en tiempo real
- **Algoritmo de priorización inteligente** para seleccionar el peligro más crítico

### 🎯 **Funcionalidades Principales**

✅ Detección de **personas, muebles y objetos tecnológicos**  
✅ Identificación de **puertas** mediante análisis de formas  
✅ Clasificación de distancia en **3 niveles**: SEGURO / ATENCIÓN / PELIGRO  
✅ Sistema de **vibración diferenciada**:
   - 🔴 **PELIGRO**: Vibración constante fuerte
   - 🟠 **ATENCIÓN**: Vibración pulsante intermitente
   - 🟢 **SEGURO**: Sin vibración

✅ Optimizado para **espacios interiores** (oficinas, hogares)

---

## 🛠️ **Hardware Necesario**

| Componente | Especificación |
|------------|----------------|
| **Computadora** | Windows con Python 3.11+ |
| **Webcam** | USB, mínimo 640x480 (recomendado: 1280x720) |
| **Microcontrolador** | Arduino Uno R3 |
| **Motores** | 2x vibradores DC 3V |
| **Cable** | USB tipo B (Arduino ↔ PC) |
| **Opcional** | 2x Transistores NPN (2N2222) + fuente 3V externa |

### 🔌 **Conexión Arduino**

```
Motor 1 (+) → Pin 9 PWM → [Transistor] → +3V
Motor 2 (+) → Pin 10 PWM → [Transistor] → +3V
Motores (-) → GND común
```

> **Nota:** Si los motores consumen >40mA, usar transistores para evitar sobrecargar el Arduino.

---

## 🚀 **Instalación Rápida**

### **1. Clonar o Descargar el Proyecto**

```powershell
cd C:\Users\marti\Desktop
# (El proyecto ya debería estar en yoloarduino/)
```

### **2. Instalar Dependencias Python**

```powershell
cd yoloarduino
pip install -r requirements.txt
```

### **3. Descargar Modelo YOLO**

El modelo `yolov8n.pt` se descarga automáticamente en la primera ejecución, o descárgalo manualmente:

```powershell
# Se descargará automáticamente al ejecutar main.py por primera vez
```

### **4. Subir Firmware al Arduino**

1. Abrir Arduino IDE
2. Cargar `arduino_firmware/haptic_controller.ino`
3. Seleccionar **Board:** Arduino Uno
4. Seleccionar **Port:** COM6 (o el puerto correspondiente)
5. Subir el código (Ctrl + U)

### **5. Verificar Puerto Serial**

Abrir **Administrador de Dispositivos** en Windows y verificar el puerto del Arduino (debe ser `COM6` según configuración actual).

Si es diferente, editar en `main.py`:

```python
PUERTO = 'COMX'  # Reemplazar X con tu número de puerto
```

---

## ▶️ **Ejecución**

```powershell
cd C:\Users\marti\Desktop\yoloarduino
python main.py
```

### **Salida Esperada:**

```
🚀 INICIANDO SISTEMA DE ASISTENCIA VISUAL...
✅ Arduino conectado en COM6
🔄 Cargando modelo YOLOv8...
✅ Modelo cargado
✅ Cámara iniciada
📹 Resolución: 1280x720 @ 30FPS

🎯 SISTEMA ACTIVO - Presiona 'Q' para salir
```

### **Controles:**

- **Q** → Salir del sistema

---

## 📊 **Interfaz Visual**

La ventana muestra:

- ✅ **Estado actual** (SEGURO/ATENCIÓN/PELIGRO)
- 🎯 **Objeto detectado** con porcentaje de confianza
- 📦 **Bounding box** coloreado según nivel de peligro:
  - 🟢 Verde → Seguro
  - 🟠 Naranja → Atención
  - 🔴 Rojo → Peligro

---

## ⚙️ **Configuración Avanzada**

### **Ajustar Sensibilidad**

Editar en `main.py`:

```python
# Más sensible (detecta objetos más lejanos)
UMBRAL_PELIGRO = 0.25
UMBRAL_PRECAUCION = 0.10

# Menos sensible (solo objetos muy cercanos)
UMBRAL_PELIGRO = 0.40
UMBRAL_PRECAUCION = 0.20
```

### **Cambiar Confianza de Detección**

```python
CONFIANZA_MINIMA = 0.50  # Más estricto (menos falsos positivos)
CONFIANZA_MINIMA = 0.25  # Más permisivo (detecta más objetos)
```

### **Activar/Desactivar Detección de Puertas**

```python
DETECTAR_PUERTAS = False  # Desactivar si genera falsos positivos
```

---

## 📂 **Estructura del Proyecto**

```
yoloarduino/
├── 📄 main.py                    # Script principal Python
├── 📄 requirements.txt           # Dependencias
├── 📄 README.md                  # Esta guía
├── 📄 CONTEXTO_PROYECTO.md       # Documentación técnica completa
├── 📦 yolov8n.pt                 # Modelo YOLO (se descarga automáticamente)
└── 📁 arduino_firmware/
    └── 📄 haptic_controller.ino  # Código Arduino
```

---

## 🧪 **Objetos Detectables**

| Categoría | Objetos |
|-----------|---------|
| **Personas** | Peatones, usuarios |
| **Muebles** | Sillas, sofás, mesas |
| **Tecnología** | TV, laptops, teclados, celulares |
| **Estructuras** | Puertas (detección por forma) |

---

## ⚠️ **Limitaciones**

- 🌙 **Iluminación:** Requiere luz suficiente (espacios oscuros reducen precisión)
- 📹 **Cámara:** Webcams de baja calidad (<720p) limitan detección
- 🪟 **Vidrio:** Puertas/ventanas transparentes no son detectables
- 📏 **Rango efectivo:** 0.5m - 3m (objetos muy lejanos o muy cercanos pierden precisión)
- 🐛 **Falsos positivos:** Ventanas grandes pueden confundirse con puertas

---

## 🔧 **Solución de Problemas**

### **Error: No se puede abrir la cámara**

```python
# Cambiar índice de cámara
cap = cv2.VideoCapture(1, cv2.CAP_DSHOW)  # Probar con 1, 2, etc.
```

### **Error: Arduino no detectado**

1. Verificar cable USB conectado
2. Revisar puerto en **Administrador de Dispositivos**
3. Cerrar Arduino IDE (liberar puerto)
4. Verificar drivers CH340/FTDI instalados

### **Vibración no funciona**

1. Verificar que los motores estén conectados correctamente
2. Medir voltaje en pines 9 y 10 con multímetro (debe variar según comando)
3. Si motores >40mA, usar transistores

### **Detección lenta**

```python
# Reducir resolución de cámara
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

# Reducir FPS de procesamiento
FPS_OBJETIVO = 5
```

---

## 📚 **Documentación Adicional**

Para información técnica detallada, consultar:

- 📖 **[CONTEXTO_PROYECTO.md](CONTEXTO_PROYECTO.md)** → Arquitectura completa del sistema
- 🔌 **[arduino_firmware/haptic_controller.ino](arduino_firmware/haptic_controller.ino)** → Comentarios en código Arduino

---

## 🎓 **Contexto Académico**

**Proyecto:** Sistema de Asistencia para Personas No Videntes  
**Curso/Institución:** [Información académica]  
**Tecnologías:** YOLOv8, OpenCV, Arduino, PySerial  
**Fase:** Prototipo funcional  

---

## 🤝 **Contribuciones**

Este es un proyecto académico. Para mejoras sugeridas:

1. Documentar el problema/mejora en detalle
2. Probar en el hardware disponible
3. Actualizar documentación si es necesario

---

## 📄 **Licencia**

Este proyecto es de código abierto para fines educativos.

---

## 📞 **Contacto**

**Autor:** Martín  
**Ubicación:** `C:\Users\marti\Desktop\yoloarduino`  
**Fecha:** Noviembre 2025  

---

## 🌟 **Agradecimientos**

- **Ultralytics** por YOLOv8
- **OpenCV** por herramientas de visión artificial
- **Arduino** por plataforma de hardware abierto

---

## 🚀 **Próximos Pasos**

- [ ] Añadir detección de escaleras
- [ ] Implementar sonido direccional (TTS)
- [ ] Portabilidad con Raspberry Pi
- [ ] Cámara de profundidad (RealSense)
- [ ] Múltiples motores para indicar dirección

---

**¿Listo para probar?** 🎉

```powershell
python main.py
```

**Presiona Q para salir en cualquier momento.**
