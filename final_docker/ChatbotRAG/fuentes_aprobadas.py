"""Selección documental aprobada para el bloque NIDCR y edición editorial 2020."""

from datetime import date


COMUN = {"idioma": "es", "fecha_consulta": date.today().isoformat(),
         "tipo_contenido": "texto de la fuente", "nivel": "pacientes"}
NUEVAS_FUENTES = {
    "enfermedad_encias_nidcr": {
        **COMUN, "id": "enfermedad_encias_nidcr_es", "titulo": "La enfermedad periodontal (de las encías)",
        "institucion": "Instituto Nacional de Investigación Dental y Craneofacial (NIDCR)",
        "url": "https://www.nidcr.nih.gov/espanol/temas-de-salud/la-enfermedad-de-las-encias",
        "categoria_modelo": "Gingivitis", "categorias_modelo": ["Gingivitis", "Calculus"],
        "ultima_revision_fuente": "2026-09",
        "secciones_incluir": ["Aspectos generales", "Causas", "Síntomas", "Diagnóstico", "Tratamiento", "Consejos útiles"],
        "alcance": "Guía de enfermedad periodontal en distintas etapas. No atribuir daño óseo ni tratamientos de etapas avanzadas a toda gingivitis.",
    },
    "empastes_nidcr": {
        **COMUN, "id": "empastes_nidcr_es", "titulo": "Los empastes dentales",
        "institucion": "Instituto Nacional de Investigación Dental y Craneofacial (NIDCR)",
        "url": "https://www.nidcr.nih.gov/espanol/temas-de-salud/los-empastes-dentales",
        "categoria_modelo": "Caries", "ultima_revision_fuente": "2025-07",
        "secciones_incluir": ["Aspectos generales", "Causas", "Tratamiento"],
        "alcance": "Información general sobre lesión temprana y restauración; no determina tratamientos ni materiales individuales.",
    },
    "agenesia_prevalencia_editorial_2020": {
        **COMUN, "id": "agenesia_prevalencia_editorial_2020_es",
        "titulo": "Prevalencia de agenesia dental en pacientes evaluados en ortodoncia, Santiago de Chile",
        "institucion": "Odontología Vital; Universidad Latina de Costa Rica",
        "url": "https://revistas.ulatina.ac.cr/index.php/odontologiavital/article/view/380",
        "categoria_modelo": "Hypodontia", "nivel": "tecnico", "fecha_publicacion": "2020-10-06",
        "ultima_revision_fuente": None,
        "doi": "10.59334/ROV.v1i32.380",
        "autores": ["Karim Yagnam Díaz", "Isidora Rozas Escobar", "Natasha Abdala Torres", "Víctor Román Monsalve", "Claudia Tapia Soler"],
        "secciones_incluir": ["INTRODUCCIÓN", "MATERIAL Y MÉTODO"],
        "alcance": "Introducción y método de un estudio de pacientes de ortodoncia de un centro de Santiago, 2017. Sus criterios de muestra no son reglas universales de diagnóstico ni estimaciones personales.",
        "sustituye_a": "agenesia_prevalencia_scielo_2020_es",
    },
}
