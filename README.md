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
2. Instalar dependencias desde `backend`: `pip install -r requirements.txt`
3. Antes de compilar el firmware, crear `firmware/esp32_smarthome/src/secrets.h` copiando `firmware/esp32_smarthome/src/secrets.example.h`. Configurar allí el SSID y la contraseña de una red Wi-Fi de 2.4 GHz; no compartir ni subir `secrets.h`.
4. Conectar la computadora y el ESP32 a la misma red Wi-Fi. El ESP32 se conecta como cliente usando DHCP y anuncia `smarthome-esp32.local`; ya no crea un punto de acceso propio.
5. Compilar y cargar el firmware desde PlatformIO. En el monitor Serial a 115200 baudios, confirmar la conexión y la IP asignada por el router.
6. Copiar `backend/.env.example` a `backend/.env` y confirmar `ESP32_HOST=smarthome-esp32.local`. Si la red no resuelve mDNS, usar en `ESP32_HOST` la IP que aparece en Serial.
7. Para STT local, configurar `FASTER_WHISPER_MODEL_PATH` en `.env` con la carpeta de un modelo descargado y `FASTER_WHISPER_COMPUTE_TYPE=int8`.
8. Para TTS, descargar una voz estándar en español desde PowerShell: `python -m piper_tts.download_voices es_MX-claude-high --download-dir "$env:LOCALAPPDATA\SmartHome\piper-voices"`. Configurar `PIPER_MODEL_PATH` en `.env` con la ruta completa al archivo `es_MX-claude-high.onnx`.
9. Iniciar el backend desde `backend`: `python app.py`
10. Abrir en la computadora: `http://localhost:5000`; cada respuesta del asistente tendrá el botón **Escuchar respuesta**.

La voz Piper indicada es sintética estándar, no clonada. Solo se debe clonar la voz de una persona con su consentimiento explícito.

`secrets.h` y `.env` contienen configuración privada y están excluidos de Git. Cada desarrollador debe crearlos localmente desde sus plantillas. El ESP32 y la computadora deben permanecer en la misma red local para consultar sensores y controlar las luces.