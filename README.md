# SmartHome - Asistente Doméstico IoT Local (M4 Edge AI)

**Institución:** Instituto Tecnológico de Nuevo León (ITNL)  
**Equipo:** Equipo XX  
**Integrantes:**
- Eduardo Moisés Ortega Contreras
- Jair Mardoqueo Sanchez Villa
- San Martin Santes Víctor Manuel

## Arquitectura y Estructura del Proyecto
Sistema domótico 100% local (*Edge-First*) desacoplado de servicios en la nube:
- `firmware/esp32_smarthome/`: Código C++ (PlatformIO) para lectura de temperatura (DHT11/22), detección de acceso con anti-rebote (HC-SR04) y control físico de 3 habitaciones.
- `backend/`: API REST en Python (Flask) y base de datos local SQLite (`smarthome.db`).
- `frontend/`: Tablero web local de monitoreo en tiempo real y control de iluminación.
- `docs/`: Diagrama de arquitectura de 3 capas y reporte técnico del Avance 1.

## Ejecución Rápida (Backend)
1. Abrir terminal en la carpeta raíz y entrar al backend: `cd backend`
2. Instalar dependencias: `pip install flask requests`
3. Antes de compilar el firmware, crear `firmware/esp32_smarthome/src/secrets.h` copiando `firmware/esp32_smarthome/src/secrets.example.h` y reemplazar `CAMBIA_ESTA_CLAVE` por una clave propia (mínimo 8 caracteres).
4. Conectar la computadora a la red Wi-Fi `SmartHome-ESP32` que crea el ESP32.
5. Iniciar el backend: `$env:ESP32_IP="192.168.4.1"; python app.py`
6. Abrir en la computadora: `http://localhost:5000`

`secrets.h` contiene configuración privada y está excluido de Git. No subas ese archivo; cada desarrollador debe crearlo localmente desde la plantilla.