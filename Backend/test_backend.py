"""Contrato HTTP con modelo simulado: no verifica exactitud del clasificador."""

import io
import unittest
from unittest.mock import patch

import torch
from PIL import Image
from fastapi.testclient import TestClient

from Backend import main
from Backend.categorias import clases_checkpoint, normalizar_categoria
from Backend.configuracion_modelo import configuracion_checkpoint, crear_transformacion


class ModeloSimulado(torch.nn.Module):
    def forward(self, entrada):
        return torch.tensor([[0., 0., 0., 0., 0., 5.]])


class BackendTest(unittest.TestCase):
    def setUp(self):
        self.cliente = TestClient(main.app)

    def test_salud_informa_indisponibilidad(self):
        with patch.object(main, "modelo", None):
            r = self.cliente.get("/salud")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["clasificador_disponible"])

    def test_sin_pesos_no_genera_predicciones(self):
        with patch.object(main, "modelo", None):
            r = self.cliente.post("/predecir/", files={"file": ("foto.png", b"", "image/png")})
        self.assertEqual(r.status_code, 503)
        self.assertNotIn("diagnostico", r.json())

    def test_prediccion_entrega_etiquetas_compatibles_con_rag(self):
        imagen = io.BytesIO()
        Image.new("RGB", (224, 224)).save(imagen, format="PNG")
        with patch.object(main, "modelo", ModeloSimulado()):
            r = self.cliente.post("/predecir/", files={"file": ("foto.png", imagen.getvalue(), "image/png")})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["diagnostico"], "Mouth Ulcer")
        self.assertEqual(len(r.json()["probabilidades"]), 6)

    def test_rechaza_archivo_no_imagen(self):
        with patch.object(main, "modelo", ModeloSimulado()):
            r = self.cliente.post("/predecir/", files={"file": ("texto.txt", b"texto", "text/plain")})
        self.assertEqual(r.status_code, 400)

    def test_alias_y_orden_del_checkpoint(self):
        self.assertEqual(normalizar_categoria("Ulcers"), "Mouth Ulcer")
        self.assertEqual(clases_checkpoint({})[5], "Mouth Ulcer")
        with self.assertRaises(ValueError):
            clases_checkpoint({"class_to_idx": {"Caries": 0}})

    def test_respeta_class_names_aunque_el_orden_sea_distinto_al_legacy(self):
        nombres = ["Ulcers", "Caries", "Calculus", "Gingivitis", "Hypodontia", "Tooth Discoloration"]
        clases = clases_checkpoint({"class_names": nombres})
        self.assertEqual(clases[0], "Mouth Ulcer")
        self.assertEqual(clases[2], "Calculus")

    def test_rechaza_ordenes_contradictorios_y_clases_repetidas(self):
        nombres = ["Ulcers", "Caries", "Calculus", "Gingivitis", "Hypodontia", "Tooth Discoloration"]
        mapping = {n: i for i, n in enumerate(reversed(nombres))}
        with self.assertRaises(ValueError):
            clases_checkpoint({"class_names": nombres, "class_to_idx": mapping})
        with self.assertRaises(ValueError):
            clases_checkpoint({"class_names": ["Caries"] * 6})

    def test_transformacion_usa_metadatos_del_checkpoint(self):
        configuracion = configuracion_checkpoint({"input_size": 32,
            "normalize_mean": [0., 0., 0.], "normalize_std": [1., 1., 1.]})
        imagen = Image.new("RGB", (64, 48), color="white")
        tensor = crear_transformacion(configuracion)(imagen)
        self.assertEqual(tuple(tensor.shape), (3, 32, 32))
        self.assertTrue(torch.equal(tensor, torch.ones_like(tensor)))

    def test_rechaza_configuracion_incompatible(self):
        for metadatos in ({"architecture": "ResNet"}, {"input_size": -1},
                          {"normalize_std": [1., 0., 1.]}, {"normalize_mean": [float("nan")] * 3}):
            with self.subTest(metadatos=metadatos), self.assertRaises(ValueError):
                configuracion_checkpoint(metadatos)
