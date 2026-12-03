"""Descarga únicamente las fuentes seleccionadas con reutilización comprobada.

No descarga la enciclopedia A.D.A.M., monografías de medicamentos ni páginas
de terceros sin permiso comprobado. Los HTML son evidencia de procedencia.
"""

import hashlib
import json
import argparse
import ssl
from pathlib import Path
from urllib.request import Request, urlopen


CARPETA = Path(__file__).resolve().parent
FUENTES = {
    "caries_nidcr": "https://www.nidcr.nih.gov/espanol/temas-de-salud/la-caries-dental",
    "higiene_oral_nidcr": "https://www.nidcr.nih.gov/espanol/temas-de-salud/la-higiene-oral",
    "aftas_herpes_nidcr": "https://www.nidcr.nih.gov/espanol/temas-de-salud/las-calenturas-labiales-y-las-aftas-bucales",
    "caries_medlineplus": "https://medlineplus.gov/spanish/toothdecay.html",
    "agenesias_scielo_2004": "https://scielo.isciii.es/scielo.php?script=sci_arttext&pid=S1698-44472004000500003",
    "agenesia_prevalencia_scielo_2020": "https://www.scielo.sa.cr/scielo.php?script=sci_arttext&pid=S1659-07752020000100057",
    "decoloracion_scielo_2018": "https://scielo.isciii.es/scielo.php?script=sci_arttext&pid=S0213-12852018000200002&lng=es&nrm=iso",
    "gingivitis_imss_2017": "https://www.imss.gob.mx/prensa/archivo/201710/335",
    "enfermedad_encias_nidcr": "https://www.nidcr.nih.gov/espanol/temas-de-salud/la-enfermedad-de-las-encias",
    "empastes_nidcr": "https://www.nidcr.nih.gov/espanol/temas-de-salud/los-empastes-dentales",
    "agenesia_prevalencia_editorial_2020": "https://revistas.ulatina.ac.cr/index.php/odontologiavital/article/download/380/422/899?inline=1",
    "agenesia_prevalencia_editorial_2020_ficha": "https://revistas.ulatina.ac.cr/index.php/odontologiavital/article/view/380",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solo", nargs="+", choices=list(FUENTES))
    argumentos = parser.parse_args()
    # Usa el almacén de certificados del sistema; no desactiva la verificación TLS.
    import truststore
    contexto_tls = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    destino = CARPETA / "originales_html"
    destino.mkdir(exist_ok=True)
    ruta_informe = destino / "procedencia.json"
    anteriores = json.loads(ruta_informe.read_text(encoding="utf-8")) if ruta_informe.exists() else []
    informe = {r["archivo"]: r for r in anteriores}
    for nombre, url in FUENTES.items():
        if argumentos.solo and nombre not in argumentos.solo:
            continue
        solicitud = Request(url, headers={"User-Agent": "DentalCorpusAcademic/1.0"})
        try:
            with urlopen(solicitud, timeout=40, context=contexto_tls) as respuesta:
                datos = respuesta.read()
                url_final = respuesta.url
                codificacion = respuesta.headers.get_content_charset() or "utf-8"
            ruta = destino / (nombre + ".html")
            ruta.write_bytes(datos)
            registro = {"archivo": ruta.name, "url": url, "url_final": url_final,
                        "codificacion": codificacion, "sha256": hashlib.sha256(datos).hexdigest(),
                        "bytes": len(datos), "estado": "descargada"}
            print(f"Descargada: {nombre} ({len(datos)} bytes)", flush=True)
        except Exception as error:
            registro = {"archivo": nombre + ".html", "url": url, "estado": "error", "detalle": str(error)}
            print(f"No descargada: {nombre}: {error}", flush=True)
        informe[registro["archivo"]] = registro
    ruta_informe.write_text(json.dumps(list(informe.values()), ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
