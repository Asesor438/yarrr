/*
 * ===============================================================
 * CONTROLADOR HÁPTICO - ASISTENTE VISUAL PARA NO VIDENTES
 * ===============================================================
 * 
 * Descripción:
 * Firmware para Arduino Uno R3 que controla 2 motores vibradores
 * de 3V basándose en comandos recibidos vía Serial desde Python.
 * 
 * Hardware:
 * - Arduino Uno R3
 * - 2x Motores de vibración DC 3V
 * - Conexión Serial USB (9600 baudios)
 * 
 * Protocolo de Comunicación:
 * - 'C' → PELIGRO (vibración constante fuerte)
 * - 'M' → ATENCIÓN (vibración pulsante intermitente)
 * - 'L' → SEGURO (motores apagados)
 * 
 * Autor: Proyecto YOLOArduino
 * Fecha: 28 de Noviembre 2025
 * Versión: 2.0
 * ===============================================================
 */

// Incluir cabecera de Arduino para que VS Code/IntelliSense reconozca API
#include <Arduino.h>

// ============ CONFIGURACIÓN DE PINES ============

// Motores vibradores (PWM para control de intensidad)
const int MOTOR_1 = 3;   // Pin digital PWM para motor izquierdo
const int MOTOR_2 = 5;  // Pin digital PWM para motor derecho

// LED indicador de estado (opcional - LED integrado)
const int LED_STATUS = 13;

// ============ PARÁMETROS DE VIBRACIÓN ============

// Intensidades (0-255 en PWM)
const int INTENSIDAD_PELIGRO = 255;    // 100% - vibración máxima
const int INTENSIDAD_ATENCION = 180;   // ~70% - vibración moderada
const int INTENSIDAD_APAGADO = 0;      // 0% - motores off

// Patrón de pulsación para modo ATENCIÓN
const int PULSO_DURACION = 300;   // Vibrar 300ms
const int PULSO_PAUSA = 200;      // Pausar 200ms
unsigned long ultimo_cambio_pulso = 0;
bool estado_pulso = false;

// ============ VARIABLES GLOBALES ============

char estado_actual = 'L';  // Estado inicial: SEGURO
char comando_recibido = 'L';
// Para modo ATENCIÓN: pedir ejecución de pulso (n pulses)
bool pulse_request = false;
int pulses_to_do = 2;
int pulses_done = 0;
bool pulse_state_on = false; // true = currently ON, false = OFF
unsigned long pulse_last_change = 0;

// ============ SETUP (INICIALIZACIÓN) ============

void setup() {
  // Configurar pines como salida
  pinMode(MOTOR_1, OUTPUT);
  pinMode(MOTOR_2, OUTPUT);
  pinMode(LED_STATUS, OUTPUT);
  
  // Apagar motores al inicio
  analogWrite(MOTOR_1, INTENSIDAD_APAGADO);
  analogWrite(MOTOR_2, INTENSIDAD_APAGADO);
  digitalWrite(LED_STATUS, LOW);
  
  // Iniciar comunicación serial
  Serial.begin(9600);
  
  // Mensaje de inicio (opcional - para debug)
  Serial.println("ARDUINO: Controlador Haptico Iniciado");
  Serial.println("Esperando comandos: C=Peligro | M=Atencion | L=Seguro");
  
  // Parpadeo de confirmación (3 veces)
  for (int i = 0; i < 3; i++) {
    digitalWrite(LED_STATUS, HIGH);
    delay(100);
    digitalWrite(LED_STATUS, LOW);
    delay(100);
  }
}

// ============ LOOP PRINCIPAL ============

void loop() {
  // Leer comandos desde Serial (si hay datos disponibles)
  if (Serial.available() > 0) {
    comando_recibido = Serial.read();
    
    // Validar comando recibido
    if (comando_recibido == 'C' || comando_recibido == 'M' || comando_recibido == 'L') {
      // Debug: confirmar comando recibido
      Serial.print("ARDUINO: Comando recibido -> ");
      Serial.println(comando_recibido);

      if (comando_recibido == 'M') {
        // Solicitar ejecución de N pulsos de atención
        pulse_request = true;
        pulses_done = 0;
        // Iniciar con pulso ON inmediato para respuesta rápida
        pulse_state_on = true;
        pulse_last_change = millis();
        // Encender motores para el primer pulso
        analogWrite(MOTOR_1, INTENSIDAD_ATENCION);
        analogWrite(MOTOR_2, INTENSIDAD_ATENCION);
        digitalWrite(LED_STATUS, HIGH);
        // No cambiar estado_actual a 'M' permanente; we'll execute pulses on request
      } else {
        // 'C' o 'L' -- cancelar cualquier pulso pendiente y aplicar estado
        pulse_request = false;
        estado_actual = comando_recibido;
      }
    }
  }
  
  // Ejecutar acción según estado_actual o pulse_request
  if (estado_actual == 'C') {
    // ===== PELIGRO: vibración constante =====
    analogWrite(MOTOR_1, INTENSIDAD_PELIGRO);
    analogWrite(MOTOR_2, INTENSIDAD_PELIGRO);
    digitalWrite(LED_STATUS, HIGH);
  } else if (pulse_request) {
    // ===== ATENCIÓN: ejecutar N pulsos y luego volver a SEGURO =====
    unsigned long now = millis();
    if (pulse_state_on) {
      // Estamos en fase ON
      if (now - pulse_last_change >= PULSO_DURACION) {
        // Apagar motores
        analogWrite(MOTOR_1, INTENSIDAD_APAGADO);
        analogWrite(MOTOR_2, INTENSIDAD_APAGADO);
        digitalWrite(LED_STATUS, LOW);
        pulse_state_on = false;
        pulse_last_change = now;
        pulses_done++;
        if (pulses_done >= pulses_to_do) {
          pulse_request = false;
          estado_actual = 'L';
        }
      }
    } else {
      // Estamos en fase OFF (pausa entre pulsos)
      if (now - pulse_last_change >= PULSO_PAUSA) {
        // Encender motores para el siguiente pulso
        analogWrite(MOTOR_1, INTENSIDAD_ATENCION);
        analogWrite(MOTOR_2, INTENSIDAD_ATENCION);
        digitalWrite(LED_STATUS, HIGH);
        pulse_state_on = true;
        pulse_last_change = now;
      }
    }
  } else {
    // ===== SEGURO =====
    analogWrite(MOTOR_1, INTENSIDAD_APAGADO);
    analogWrite(MOTOR_2, INTENSIDAD_APAGADO);
    digitalWrite(LED_STATUS, LOW);
    estado_pulso = false; // mantener compatibilidad
  }
  
  // Pequeño delay para estabilidad
  delay(10);
}

// ============ FUNCIÓN: PATRÓN DE PULSACIÓN ============

void ejecutar_pulso() {
  /*
   * Genera un patrón de vibración intermitente:
   * ON (300ms) → OFF (200ms) → ON → OFF → ...
   */
  
  unsigned long tiempo_actual = millis();
  
  if (estado_pulso) {
    // Estado ON (vibrando)
    analogWrite(MOTOR_1, INTENSIDAD_ATENCION);
    analogWrite(MOTOR_2, INTENSIDAD_ATENCION);
    digitalWrite(LED_STATUS, HIGH);
    
    // Cambiar a OFF después de PULSO_DURACION
    if (tiempo_actual - ultimo_cambio_pulso >= PULSO_DURACION) {
      estado_pulso = false;
      ultimo_cambio_pulso = tiempo_actual;
    }
    
  } else {
    // Estado OFF (pausa)
    analogWrite(MOTOR_1, INTENSIDAD_APAGADO);
    analogWrite(MOTOR_2, INTENSIDAD_APAGADO);
    digitalWrite(LED_STATUS, LOW);
    
    // Cambiar a ON después de PULSO_PAUSA
    if (tiempo_actual - ultimo_cambio_pulso >= PULSO_PAUSA) {
      estado_pulso = true;
      ultimo_cambio_pulso = tiempo_actual;
    }
  }
}

// ===============================================================
// NOTAS TÉCNICAS:
// ===============================================================
// 
// 1. CONEXIÓN DE MOTORES:
//    - Motor 1 (+) → Pin 9
//    - Motor 1 (-) → GND
//    - Motor 2 (+) → Pin 10
//    - Motor 2 (-) → GND
// 
// 2. ALIMENTACIÓN:
//    - Si los motores consumen >40mA cada uno, usar:
//      * Transistores NPN (2N2222 o similar)
//      * Fuente externa de 3V (2xAA)
//      * GND común entre Arduino y fuente externa
// 
// 3. DIAGRAMA RECOMENDADO CON TRANSISTOR:
//    Arduino Pin 9 → Resistencia 1kΩ → Base (Transistor)
//    Emisor → GND Arduino
//    Colector → Motor (-) 
//    Motor (+) → +3V fuente externa
//    GND fuente externa → GND Arduino (común)
// 
// 4. BAUDRATE:
//    - Debe coincidir con Python (9600)
//    - Para debug más rápido, cambiar a 115200 en ambos lados
// 
// 5. DELAY AL ABRIR SERIAL:
//    - Python debe esperar 2 segundos después de abrir el puerto
//    - Esto es porque Arduino se reinicia al establecer conexión
// 
// ===============================================================
