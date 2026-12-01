import sys
import os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from oceanbot.dialogo import GestorDialogo

def ejecutar_pruebas():
    print("Iniciando pruebas funcionales de OceanBot...\n")
    try:
        gestor = GestorDialogo()
    except Exception as e:
        print(f"Error al cargar el gestor: {e}")
        print("Asegúrate de tener la carpeta 'modelo' con el archivo .joblib dentro.")
        return
    
    casos = [
        {
            "nombre": "Caso A: Conversación de 3 turnos (Contexto)",
            "mensajes": ["¿Qué es la zona abisal?", "¿Qué animales viven ahí?", "¿Cómo sobreviven sin luz?"]
        },
        {
            "nombre": "Caso B: Contaminación y seguimiento (Anáfora 'los')",
            "mensajes": ["¿Qué son los microplásticos?", "¿Cómo afectan a los peces?", "¿Cómo podemos reducirlos?"]
        },
        {
            "nombre": "Caso C: Ambigüedad (Pide aclaración)",
            "mensajes": ["¿Qué tan grande es?", "Al océano Pacífico."]
        },
        {
            "nombre": "Caso D: Fuera de dominio",
            "mensajes": ["¿Cómo programo en Java?"]
        },
        {
            "nombre": "Caso E: Reinicio de conversación",
            "mensajes": ["¿Qué son los arrecifes de coral?", "¿Qué animales viven ahí?", "Nueva conversación.", "¿Qué animales viven ahí?"]
        }
    ]

    for caso in casos:
        print(f"--- {caso['nombre']} ---")
        if caso['nombre'] != "Caso E: Reinicio de conversación":
            gestor.reiniciar()
            
        for i, mensaje in enumerate(caso['mensajes']):
            print(f"Usuario: {mensaje}")
            resultado = gestor.responder(mensaje)
            print(f"OceanBot: {resultado['respuesta']}")
            print(f"  [Debug] Acción: {resultado['accion']} | Intención: {resultado['intencion']} | Confianza: {resultado['confianza']}")
            print()
        print("\n" + "="*50 + "\n")

if __name__ == "__main__":
    ejecutar_pruebas()
