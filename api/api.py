from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime, timedelta
from typing import Optional, List
from pydantic import BaseModel, Field
import os

# Configuración de la aplicación
app = FastAPI(
    title="Reservas DB API",
    description="API para gestión de portal educativo con MongoDB",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Conexión a MongoDB
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
client = MongoClient(MONGO_URI)
db = client["reservas-db"]

# Helper para convertir ObjectId a string
def serialize_doc(doc):
    if doc and "_id" in doc:
        doc["_id"] = str(doc["_id"])
    return doc

def serialize_docs(docs):
    return [serialize_doc(doc) for doc in docs]

# Modelos Pydantic
class PyObjectId(str):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return str(v)

# ============== ENDPOINTS ==============

# 1. LISTAR TODAS LAS ORGANIZACIONES
@app.get("/organizaciones", tags=["Organizaciones"])
async def listar_organizaciones():
    """Obtener todas las organizaciones con su información básica"""
    organizaciones = db.organizaciones.find(
        {},
        {"nombre": 1, "dominio": 1, "_id": 1}
    )
    return {"organizaciones": serialize_docs(list(organizaciones))}

# 2. LISTAR TODOS LOS RECURSOS
@app.get("/recursos", tags=["Recursos"])
async def listar_recursos():
    """Ver todos los recursos que se pueden reservar"""
    recursos = db.recursos.find(
        {},
        {"nombre": 1, "descripcion": 1, "organizacion": 1}
    ).sort("nombre", 1)
    return {"recursos": serialize_docs(list(recursos))}

# 3. VER PERFIL DE UN USUARIO ESPECÍFICO
@app.get("/usuarios/{correo}", tags=["Usuarios"])
async def obtener_usuario_por_correo(correo: str):
    """Obtener información completa de un usuario por su email"""
    usuario = db.usuarios.find_one(
        {"correo": correo},
        {"nombre_usuario": 1, "correo": 1, "admin": 1, "organizaciones": 1}
    )
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return serialize_doc(usuario)

# 4. LISTAR TAREAS PENDIENTES DE UN ALUMNO
@app.get("/alumnos/{alumno_id}/tareas-pendientes", tags=["Tareas"])
async def listar_tareas_pendientes(alumno_id: str):
    """Obtener todas las tareas que un alumno NO ha entregado"""
    try:
        alumno_oid = ObjectId(alumno_id)
    except:
        raise HTTPException(status_code=400, detail="ID de alumno inválido")
    
    # Obtener tareas entregadas
    entregas = db.entregas.find(
        {"alumno": alumno_oid},
        {"tarea": 1}
    )
    tareas_entregadas = [e["tarea"] for e in entregas]
    
    # Obtener tareas pendientes
    tareas_pendientes = db.tareas.find({
        "_id": {"$nin": tareas_entregadas},
        "fecha_vencimiento": {"$gte": datetime.now()}
    }).sort("fecha_vencimiento", 1)
    
    return {
        "alumno_id": alumno_id,
        "tareas_pendientes": serialize_docs(list(tareas_pendientes)),
        "total": len(list(tareas_pendientes))
    }

# 5. VER RESERVAS DE UN RECURSO ESPECÍFICO
@app.get("/recursos/{recurso_id}/reservas", tags=["Reservas"])
async def listar_reservas_recurso(recurso_id: str):
    """Listar todas las reservas de un recurso ordenadas por fecha"""
    try:
        recurso_oid = ObjectId(recurso_id)
    except:
        raise HTTPException(status_code=400, detail="ID de recurso inválido")
    
    reservas = db.reservas.find(
        {
            "recursos": recurso_oid,
            "estado": {"$ne": "cancelada"}
        },
        {"fecha": 1, "hora_inicio": 1, "hora_fin": 1, "estado": 1, "emisor": 1}
    ).sort([("fecha", 1), ("hora_inicio", 1)])
    
    return {"reservas": serialize_docs(list(reservas))}

# 6. MENSAJES RECIBIDOS POR UN USUARIO CON EMISOR
@app.get("/usuarios/{usuario_id}/mensajes", tags=["Mensajes"])
async def obtener_mensajes_usuario(usuario_id: str, limit: int = Query(10, ge=1, le=100)):
    """Ver mensajes con información del remitente"""
    try:
        usuario_oid = ObjectId(usuario_id)
    except:
        raise HTTPException(status_code=400, detail="ID de usuario inválido")
    
    pipeline = [
        {"$match": {"destinatario": usuario_oid}},
        {"$lookup": {
            "from": "usuarios",
            "localField": "emisor",
            "foreignField": "_id",
            "as": "emisor_info"
        }},
        {"$unwind": "$emisor_info"},
        {"$project": {
            "asunto": 1,
            "contenido": 1,
            "fecha_envio": 1,
            "leido": 1,
            "emisor_nombre": "$emisor_info.nombre_usuario",
            "emisor_correo": "$emisor_info.correo"
        }},
        {"$sort": {"fecha_envio": -1}},
        {"$limit": limit}
    ]
    
    mensajes = list(db.mensajes.aggregate(pipeline))
    return {"mensajes": serialize_docs(mensajes)}

# 7. MIS CURSOS CON INFORMACIÓN DEL PROFESOR Y ORGANIZACIÓN
@app.get("/usuarios/{usuario_id}/cursos", tags=["Cursos"])
async def obtener_cursos_usuario(usuario_id: str):
    """Listar cursos de un alumno con datos completos"""
    try:
        usuario_oid = ObjectId(usuario_id)
    except:
        raise HTTPException(status_code=400, detail="ID de usuario inválido")
    
    # Obtener organizaciones del usuario
    usuario = db.usuarios.find_one({"_id": usuario_oid}, {"organizaciones": 1})
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    
    pipeline = [
        {"$match": {"organizacion": {"$in": usuario["organizaciones"]}}},
        {"$lookup": {
            "from": "organizaciones",
            "localField": "organizacion",
            "foreignField": "_id",
            "as": "org_info"
        }},
        {"$unwind": "$org_info"},
        {"$project": {
            "nombre": 1,
            "organizacion_nombre": "$org_info.nombre",
            "organizacion_dominio": "$org_info.dominio"
        }},
        {"$sort": {"nombre": 1}}
    ]
    
    cursos = list(db.cursos.aggregate(pipeline))
    return {"cursos": serialize_docs(cursos)}

# 8. ENTREGAS DE UN ALUMNO CON NOMBRE DE TAREA Y CURSO
@app.get("/alumnos/{alumno_id}/entregas", tags=["Entregas"])
async def obtener_entregas_alumno(alumno_id: str):
    """Ver todas las entregas con contexto completo"""
    try:
        alumno_oid = ObjectId(alumno_id)
    except:
        raise HTTPException(status_code=400, detail="ID de alumno inválido")
    
    pipeline = [
        {"$match": {"alumno": alumno_oid}},
        {"$lookup": {
            "from": "tareas",
            "localField": "tarea",
            "foreignField": "_id",
            "as": "tarea_info"
        }},
        {"$unwind": "$tarea_info"},
        {"$project": {
            "tarea_nombre": "$tarea_info.nombre",
            "fecha_vencimiento": "$tarea_info.fecha_vencimiento",
            "fecha_envio": 1,
            "calificacion": 1,
            "comentarios": 1,
            "estado_entrega": {
                "$cond": {
                    "if": {"$lte": ["$fecha_envio", "$tarea_info.fecha_vencimiento"]},
                    "then": "A tiempo",
                    "else": "Tarde"
                }
            }
        }},
        {"$sort": {"fecha_envio": -1}}
    ]
    
    entregas = list(db.entregas.aggregate(pipeline))
    return {"entregas": serialize_docs(entregas)}

# 9. PROMEDIOS POR CURSO DE UN ALUMNO
@app.get("/alumnos/{alumno_id}/promedios", tags=["Estadísticas"])
async def obtener_promedios_alumno(alumno_id: str):
    """Calcular promedio de calificaciones por curso"""
    try:
        alumno_oid = ObjectId(alumno_id)
    except:
        raise HTTPException(status_code=400, detail="ID de alumno inválido")
    
    pipeline = [
        {"$match": {
            "alumno": alumno_oid,
            "calificacion": {"$ne": None}
        }},
        {"$lookup": {
            "from": "tareas",
            "localField": "tarea",
            "foreignField": "_id",
            "as": "tarea_info"
        }},
        {"$unwind": "$tarea_info"},
        {"$group": {
            "_id": "$tarea_info.nombre",
            "promedio": {"$avg": "$calificacion"},
            "cantidad_entregas": {"$sum": 1},
            "calificacion_maxima": {"$max": "$calificacion"},
            "calificacion_minima": {"$min": "$calificacion"}
        }},
        {"$sort": {"promedio": -1}}
    ]
    
    promedios = list(db.entregas.aggregate(pipeline))
    return {"promedios": serialize_docs(promedios)}

# 10. CALENDARIO SEMANAL DE CLASES
@app.get("/clases/semana", tags=["Clases"])
async def obtener_calendario_semanal(fecha: Optional[str] = None):
    """Obtener clases de la semana actual con información del curso"""
    if fecha:
        try:
            hoy = datetime.fromisoformat(fecha)
        except:
            raise HTTPException(status_code=400, detail="Formato de fecha inválido")
    else:
        hoy = datetime.now()
    
    inicio_semana = hoy - timedelta(days=hoy.weekday())
    inicio_semana = inicio_semana.replace(hour=0, minute=0, second=0, microsecond=0)
    fin_semana = inicio_semana + timedelta(days=7)
    
    pipeline = [
        {"$match": {
            "fecha_clase": {
                "$gte": inicio_semana,
                "$lt": fin_semana
            }
        }},
        {"$lookup": {
            "from": "cursos",
            "localField": "curso",
            "foreignField": "_id",
            "as": "curso_info"
        }},
        {"$unwind": {
            "path": "$curso_info",
            "preserveNullAndEmptyArrays": True
        }},
        {"$project": {
            "fecha_clase": 1,
            "curso_nombre": "$curso_info.nombre",
            "dia_semana": {"$dayOfWeek": "$fecha_clase"}
        }},
        {"$sort": {"fecha_clase": 1}}
    ]
    
    clases = list(db.clases.aggregate(pipeline))
    return {
        "inicio_semana": inicio_semana.isoformat(),
        "fin_semana": fin_semana.isoformat(),
        "clases": serialize_docs(clases)
    }

# 11. RESERVAS DISPONIBLES PARA UN DÍA Y HORARIO
@app.get("/reservas/disponibles", tags=["Reservas"])
async def obtener_recursos_disponibles(
    fecha: str,
    hora: str = Query(..., description="Formato: HH:MM:SS")
):
    """Ver qué recursos están libres en un horario específico"""
    try:
        fecha_buscada = datetime.fromisoformat(fecha)
    except:
        raise HTTPException(status_code=400, detail="Formato de fecha inválido")
    
    # Obtener recursos ocupados
    reservas_ocupadas = db.reservas.find({
        "fecha": fecha_buscada,
        "estado": {"$in": ["confirmada", "pendiente"]},
        "$or": [
            {
                "hora_inicio": {"$lte": hora},
                "hora_fin": {"$gt": hora}
            }
        ]
    })
    
    recursos_ocupados = []
    for reserva in reservas_ocupadas:
        recursos_ocupados.extend(reserva.get("recursos", []))
    
    # Buscar recursos libres
    recursos_libres = db.recursos.find({
        "_id": {"$nin": recursos_ocupados}
    })
    
    return {
        "fecha": fecha,
        "hora": hora,
        "recursos_disponibles": serialize_docs(list(recursos_libres))
    }

# 12. DASHBOARD COMPLETO DEL ALUMNO
@app.get("/alumnos/{alumno_id}/dashboard", tags=["Dashboard"])
async def obtener_dashboard_alumno(alumno_id: str):
    """Genera información principal del alumno"""
    try:
        alumno_oid = ObjectId(alumno_id)
    except:
        raise HTTPException(status_code=400, detail="ID de alumno inválido")
    
    pipeline = [
        {"$match": {"_id": alumno_oid}},
        {"$lookup": {
            "from": "cursos",
            "let": {"org_ids": "$organizaciones"},
            "pipeline": [
                {"$match": {"$expr": {"$in": ["$organizacion", "$$org_ids"]}}},
                {"$lookup": {
                    "from": "organizaciones",
                    "localField": "organizacion",
                    "foreignField": "_id",
                    "as": "org_data"
                }},
                {"$unwind": "$org_data"},
                {"$project": {
                    "nombre": 1,
                    "organizacion_nombre": "$org_data.nombre"
                }}
            ],
            "as": "cursos"
        }},
        {"$lookup": {
            "from": "entregas",
            "localField": "_id",
            "foreignField": "alumno",
            "as": "entregas_realizadas"
        }},
        {"$lookup": {
            "from": "tareas",
            "let": {"entregas_ids": "$entregas_realizadas.tarea"},
            "pipeline": [
                {"$match": {
                    "$expr": {"$not": {"$in": ["$_id", "$$entregas_ids"]}},
                    "fecha_vencimiento": {"$gte": datetime.now()}
                }},
                {"$sort": {"fecha_vencimiento": 1}},
                {"$limit": 5}
            ],
            "as": "tareas_pendientes"
        }},
        {"$lookup": {
            "from": "mensajes",
            "let": {"user_id": "$_id"},
            "pipeline": [
                {"$match": {"$expr": {"$eq": ["$destinatario", "$$user_id"]}}},
                {"$lookup": {
                    "from": "usuarios",
                    "localField": "emisor",
                    "foreignField": "_id",
                    "as": "emisor_data"
                }},
                {"$unwind": "$emisor_data"},
                {"$project": {
                    "emisor_nombre": "$emisor_data.nombre_usuario",
                    "asunto": 1,
                    "contenido": {"$substr": ["$contenido", 0, 100]},
                    "fecha_envio": 1,
                    "leido": 1
                }},
                {"$sort": {"fecha_envio": -1}},
                {"$limit": 3}
            ],
            "as": "mensajes_recientes"
        }},
        {"$lookup": {
            "from": "entregas",
            "let": {"user_id": "$_id"},
            "pipeline": [
                {"$match": {
                    "$expr": {"$eq": ["$alumno", "$$user_id"]},
                    "calificacion": {"$ne": None}
                }},
                {"$group": {
                    "_id": None,
                    "promedio_general": {"$avg": "$calificacion"},
                    "total_entregas": {"$sum": 1}
                }}
            ],
            "as": "estadisticas"
        }},
        {"$project": {
            "nombre_usuario": 1,
            "correo": 1,
            "cursos": 1,
            "tareas_pendientes": 1,
            "mensajes_recientes": 1,
            "estadisticas": {"$arrayElemAt": ["$estadisticas", 0]},
            "fecha_consulta": datetime.now()
        }}
    ]
    
    resultado = list(db.usuarios.aggregate(pipeline))
    if not resultado:
        raise HTTPException(status_code=404, detail="Alumno no encontrado")
    
    return serialize_doc(resultado[0])

# 13. RESUMEN GENERAL DE LA BASE DE DATOS
@app.get("/estadisticas/resumen", tags=["Estadísticas"])
async def obtener_resumen_general():
    """Conteo simple de documentos principales"""
    return {
        "usuarios_totales": db.usuarios.count_documents({}),
        "organizaciones": db.organizaciones.count_documents({}),
        "cursos_activos": db.cursos.count_documents({}),
        "tareas_creadas": db.tareas.count_documents({}),
        "entregas_realizadas": db.entregas.count_documents({}),
        "recursos_disponibles": db.recursos.count_documents({}),
        "reservas_totales": db.reservas.count_documents({}),
        "mensajes_enviados": db.mensajes.count_documents({})
    }

# 14. ESTADÍSTICAS DE UN ALUMNO ESPECÍFICO
@app.get("/alumnos/{alumno_id}/estadisticas", tags=["Estadísticas"])
async def obtener_estadisticas_alumno(alumno_id: str):
    """Resumen académico de un estudiante"""
    try:
        alumno_oid = ObjectId(alumno_id)
    except:
        raise HTTPException(status_code=400, detail="ID de alumno inválido")
    
    total_entregas = db.entregas.count_documents({"alumno": alumno_oid})
    
    promedio_result = list(db.entregas.aggregate([
        {"$match": {"alumno": alumno_oid, "calificacion": {"$ne": None}}},
        {"$group": {"_id": None, "promedio": {"$avg": "$calificacion"}}}
    ]))
    
    promedio = promedio_result[0]["promedio"] if promedio_result else 0
    
    mensajes_sin_leer = db.mensajes.count_documents({
        "destinatario": alumno_oid,
        "leido": False
    })
    
    reservas_activas = db.reservas.count_documents({
        "emisor": alumno_oid,
        "estado": {"$in": ["confirmada", "pendiente"]},
        "fecha": {"$gte": datetime.now()}
    })
    
    return {
        "entregas_realizadas": total_entregas,
        "promedio_general": round(promedio, 2),
        "mensajes_sin_leer": mensajes_sin_leer,
        "reservas_futuras": reservas_activas
    }

# 15. TOP 5 ALUMNOS CON MEJOR PROMEDIO
@app.get("/estadisticas/top-alumnos", tags=["Estadísticas"])
async def obtener_top_alumnos(limit: int = Query(5, ge=1, le=20)):
    """Ranking de estudiantes por calificación"""
    pipeline = [
        {"$match": {"calificacion": {"$ne": None}}},
        {"$group": {
            "_id": "$alumno",
            "promedio": {"$avg": "$calificacion"},
            "entregas": {"$sum": 1}
        }},
        {"$sort": {"promedio": -1}},
        {"$limit": limit},
        {"$lookup": {
            "from": "usuarios",
            "localField": "_id",
            "foreignField": "_id",
            "as": "alumno_info"
        }},
        {"$unwind": "$alumno_info"},
        {"$project": {
            "_id": 0,
            "nombre": "$alumno_info.nombre_usuario",
            "promedio": {"$round": ["$promedio", 2]},
            "entregas": 1
        }}
    ]
    
    top_alumnos = list(db.entregas.aggregate(pipeline))
    return {"top_alumnos": top_alumnos}

# 16. RECURSOS MÁS RESERVADOS
@app.get("/estadisticas/recursos-populares", tags=["Estadísticas"])
async def obtener_recursos_populares(limit: int = Query(5, ge=1, le=20)):
    """Ranking de recursos más solicitados"""
    pipeline = [
        {"$unwind": "$recursos"},
        {"$group": {
            "_id": "$recursos",
            "total_reservas": {"$sum": 1}
        }},
        {"$sort": {"total_reservas": -1}},
        {"$limit": limit},
        {"$lookup": {
            "from": "recursos",
            "localField": "_id",
            "foreignField": "_id",
            "as": "recurso_info"
        }},
        {"$unwind": "$recurso_info"},
        {"$project": {
            "_id": 0,
            "recurso": "$recurso_info.nombre",
            "reservas": "$total_reservas"
        }}
    ]
    
    recursos_populares = list(db.reservas.aggregate(pipeline))
    return {"recursos_mas_reservados": recursos_populares}

# Endpoint raíz
@app.get("/", tags=["Info"])
async def root():
    return {
        "nombre": "Reservas DB API",
        "version": "1.0.0",
        "descripcion": "API para gestión de portal educativo con MongoDB",
        "documentacion": "/docs"
    }

# Health check
@app.get("/health", tags=["Info"])
async def health_check():
    try:
        # Verificar conexión a MongoDB
        client.admin.command('ping')
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
