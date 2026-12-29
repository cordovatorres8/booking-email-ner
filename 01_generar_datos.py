"""Paso 1: genera los correos sintéticos anotados en data/."""
from ner.datos import escribir_jsonl
from ner.generador import generar

conocidos, nuevos = generar()
escribir_jsonl("data/correos_sinteticos.jsonl", conocidos)
escribir_jsonl("data/correos_plantillas_nuevas.jsonl", nuevos)
print(f"Correos con plantillas conocidas: {len(conocidos)} -> data/correos_sinteticos.jsonl")
print(f"Correos con plantillas nuevas:    {len(nuevos)} -> data/correos_plantillas_nuevas.jsonl")
