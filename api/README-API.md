# 🚀 API FastAPI - reservas-db

API REST completa para el sistema de gestión educativa con MongoDB.

## 📋 Características

- ✅ 16 endpoints implementados según las consultas del documento
- 📊 Dashboard completo del alumno
- 📈 Estadísticas y rankings
- 🔍 Búsquedas optimizadas con índices MongoDB
- 📝 Documentación automática con Swagger
- 🔒 Validación de datos con Pydantic

## 🛠️ Instalación

### 1. Clonar el repositorio
```bash
git clone <tu-repo>
cd reservas-api
```

### 2. Crear entorno virtual
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno
```bash
cp .env.example .env
# Editar .env con tu URI de MongoDB
```

### 5. Ejecutar la API
```bash
python main.py
```

La API estará disponible en: `http://localhost:8000`

## 📚 Documentación

Una vez ejecutando, accede a:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🔗 Endpoints Principales

### Organizaciones
- `GET /organizaciones` - Listar todas las organizaciones

### Usuarios
- `GET /usuarios/{correo}` - Obtener perfil de usuario por email

### Cursos
- `GET /usuarios/{usuario_id}/cursos` - Cursos de un usuario

### Tareas
- `GET /alumnos/{alumno_id}/tareas-pendientes` - Tareas pendientes
- `GET /alumnos/{alumno_id}/entregas` - Entregas realizadas

### Mensajes
- `GET /usuarios/{usuario_id}/mensajes` - Mensajes recibidos

### Reservas
- `GET /recursos/{recurso_id}/reservas` - Reservas de un recurso
- `GET /reservas/disponibles` - Recursos disponibles por fecha/hora

### Dashboard
- `GET /alumnos/{alumno_id}/dashboard` - Dashboard completo del alumno

### Estadísticas
- `GET /estadisticas/resumen` - Resumen general de la BD
- `GET /alumnos/{alumno_id}/estadisticas` - Estadísticas del alumno
- `GET /estadisticas/top-alumnos` - Top 5 alumnos con mejor promedio
- `GET /estadisticas/recursos-populares` - Recursos más reservados

### Clases
- `GET /clases/semana` - Calendario semanal de clases

### Recursos
- `GET /recursos` - Listar todos los recursos

### Info
- `GET /` - Información de la API
- `GET /health` - Estado de salud de la API

## 📊 Ejemplos de Uso

### Obtener tareas pendientes de un alumno
```bash
curl http://localhost:8000/alumnos/68bb4ee563c48a866bfa3350/tareas-pendientes
```

### Dashboard completo
```bash
curl http://localhost:8000/alumnos/68bb4ee563c48a866bfa3350/dashboard
```

### Recursos disponibles
```bash
curl "http://localhost:8000/reservas/disponibles?fecha=2025-11-10&hora=14:00:00"
```

### Top alumnos
```bash
curl http://localhost:8000/estadisticas/top-alumnos?limit=5
```

## 🔧 Tecnologías

- **FastAPI** - Framework web moderno y rápido
- **MongoDB** - Base de datos NoSQL
- **PyMongo** - Driver oficial de MongoDB para Python
- **Pydantic** - Validación de datos
- **Uvicorn** - Servidor ASGI

## 📝 Notas

- Los ObjectId se convierten automáticamente a strings en las respuestas
- Todas las fechas se manejan en formato ISO 8601
- La API incluye validación automática de parámetros
- CORS habilitado para desarrollo (ajustar en producción)

## 🚀 Despliegue en Producción

Para producción, considera:

1. Configurar CORS correctamente
2. Agregar autenticación (JWT)
3. Implementar rate limiting
4. Usar variables de entorno seguras
5. Configurar logging adecuado
6. Usar HTTPS

## 📄 Licencia

Este proyecto es parte de un sistema educativo.
