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
3. Iniciar servidor local: `python app.py`
4. Abrir en el navegador: `http://localhost:5000`