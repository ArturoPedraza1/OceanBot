from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from oceanbot.dialogo import MENSAJE_INICIAL, GestorDialogo

FUENTE = ("Segoe UI", 10)
FUENTE_TITULO = ("Segoe UI", 18, "bold")
# Pausa breve para que la respuesta no aparezca de golpe. Cambiar a gusto.
TIEMPO_PENSAMIENTO_MS = 1000

COLOR = {
    "fondo": "#e0f2fe",
    "profundo": "#0c4a6e",
    "medio": "#0369a1",
    "claro": "#bae6fd",
    "texto": "#0f172a",
    "bot": "#134e4a",
    "usuario": "#0c4a6e",
    "sistema": "#475569",
    "burbuja_usuario": "#dbeafe",
    "burbuja_bot": "#ecfeff",
    "burbuja_sistema": "#f0f9ff",
    "boton": "#0284c7",
    "boton_activo": "#0369a1",
    "boton_reinicio": "#0f766e",
}

EJEMPLOS = (
    ("🧭", "¿Qué es la zona abisal?"),
    ("🐙", "¿Qué son los microplásticos?"),
    ("🌊", "¿Cómo se forman las mareas?"),
    ("🚫", "¿Cómo programo en Java?"),
)


class Aplicacion:
    """Ventana de chat oceánica con pausa antes de responder."""

    def __init__(self, root: tk.Tk, gestor: GestorDialogo):
        self.root = root
        self.gestor = gestor
        self.root.title("OceanBot — Guía de ciencias marinas")
        self.root.geometry("800x660")
        self.root.minsize(580, 480)
        self.root.configure(bg=COLOR["fondo"])
        self.ocupado = False
        self._id_pensamiento: str | None = None
        self._id_burbujas: str | None = None
        self.burbujas = [
            {"frac": 0.62, "y": 96, "r": 5, "vel": 0.35},
            {"frac": 0.70, "y": 40, "r": 8, "vel": 0.25},
            {"frac": 0.78, "y": 120, "r": 4, "vel": 0.45},
            {"frac": 0.85, "y": 70, "r": 6, "vel": 0.30},
            {"frac": 0.92, "y": 104, "r": 3, "vel": 0.50},
        ]

        self._construir_cabecera()
        self._construir_chat()
        self._construir_controles()
        self._construir_estado()
        self._animar_burbujas()

        self._escribir("sistema", MENSAJE_INICIAL)
        self.entrada.focus_set()

    # -------------------------------------------------------------- construcción

    def _construir_cabecera(self) -> None:
        self.header_canvas = tk.Canvas(
            self.root, height=112, bg=COLOR["profundo"], highlightthickness=0
        )
        self.header_canvas.pack(fill="x")
        self.header_canvas.bind("<Configure>", self._dibujar_cabecera)

    def _dibujar_cabecera(self, _evento=None) -> None:
        lienzo = self.header_canvas
        ancho = lienzo.winfo_width() or 800
        alto = 112
        lienzo.delete("all")

        # Degradado simulado con franjas, de profundo a superficial.
        franjas = (
            "#0c4a6e", "#0e5a86", "#106a9d", "#127ab4",
            "#158ac8", "#1b99d7", "#22a8e0", "#2ab7e6",
        )
        for i, color in enumerate(franjas):
            y0 = i * alto // len(franjas)
            y1 = (i + 1) * alto // len(franjas) + 1
            lienzo.create_rectangle(0, y0, ancho, y1, fill=color, outline="")

        # Dos olas superpuestas en la base.
        lienzo.create_polygon(
            [
                0, 84, ancho * 0.14, 72, ancho * 0.28, 86, ancho * 0.42, 74,
                ancho * 0.56, 88, ancho * 0.70, 72, ancho * 0.84, 86, ancho, 76,
                ancho, alto, 0, alto,
            ],
            fill=COLOR["medio"], outline="",
        )
        lienzo.create_polygon(
            [
                0, 96, ancho * 0.18, 84, ancho * 0.36, 98, ancho * 0.54, 86,
                ancho * 0.72, 100, ancho * 0.88, 88, ancho, 96,
                ancho, alto, 0, alto,
            ],
            fill="#075985", outline="",
        )

        lienzo.create_text(
            20, 34, anchor="w", text="🐬  OceanBot", fill="white", font=FUENTE_TITULO
        )
        lienzo.create_text(
            22, 66, anchor="w",
            text="Tu guía virtual del museo de ciencias marinas",
            fill=COLOR["claro"], font=FUENTE,
        )
        lienzo.create_text(
            ancho - 52, 48, text="🌊", font=("Segoe UI", 28), fill="white"
        )

    def _animar_burbujas(self) -> None:
        """Burbujas que suben lentamente por la cabecera."""
        lienzo = self.header_canvas
        if not lienzo.winfo_exists():
            return
        ancho = lienzo.winfo_width() or 800
        for burbuja in self.burbujas:
            burbuja["y"] -= burbuja["vel"]
            if burbuja["y"] < -burbuja["r"]:
                burbuja["y"] = 118 + burbuja["r"]
        lienzo.delete("burbuja")
        for burbuja in self.burbujas:
            x = burbuja["frac"] * ancho
            y, r = burbuja["y"], burbuja["r"]
            lienzo.create_oval(
                x - r, y - r, x + r, y + r,
                outline=COLOR["claro"], width=1, tags="burbuja",
            )
        self._id_burbujas = self.root.after(90, self._animar_burbujas)

    def _construir_chat(self) -> None:
        marco = ttk.Frame(self.root, padding=(14, 12, 14, 4))
        marco.pack(fill="both", expand=True)

        self.chat = tk.Text(
            marco,
            wrap="word",
            font=FUENTE,
            bg=COLOR["burbuja_sistema"],
            fg=COLOR["texto"],
            relief="flat",
            padx=14,
            pady=12,
            state="disabled",
        )
        barra = ttk.Scrollbar(marco, orient="vertical", command=self.chat.yview)
        self.chat.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.chat.pack(side="left", fill="both", expand=True)

        # Cada mensaje lleva su propio fondo: efecto de burbuja de chat.
        comun = {"spacing1": 6, "spacing3": 6, "lmargin2": 22, "rmargin": 22}
        self.chat.tag_configure(
            "usuario", background=COLOR["burbuja_usuario"], foreground=COLOR["usuario"],
            lmargin1=70, **comun,
        )
        self.chat.tag_configure(
            "bot", background=COLOR["burbuja_bot"], foreground=COLOR["bot"],
            lmargin1=22, rmargin=80, **{k: v for k, v in comun.items() if k != "rmargin"},
        )
        self.chat.tag_configure(
            "sistema", background="#ffffff", foreground=COLOR["sistema"],
            lmargin1=22, **comun,
        )
        self.chat.tag_configure(
            "pensando", background=COLOR["burbuja_bot"], foreground="#94a3b8",
            font=("Segoe UI", 9, "italic"), lmargin1=22, rmargin=80,
            spacing1=6, spacing3=6, lmargin2=22,
        )
        self.chat.tag_configure(
            "etiqueta", font=("Segoe UI", 10, "bold"), foreground=COLOR["usuario"]
        )
        self.chat.tag_configure(
            "etiqueta_bot", font=("Segoe UI", 10, "bold"), foreground=COLOR["bot"]
        )
        self.chat.tag_configure(
            "etiqueta_sistema", font=("Segoe UI", 10, "italic"), foreground=COLOR["sistema"]
        )

    def _construir_controles(self) -> None:
        marco = ttk.Frame(self.root, padding=(14, 4, 14, 6))
        marco.pack(fill="x")

        sugerencias = ttk.Frame(marco)
        sugerencias.pack(fill="x", pady=(0, 10))
        ttk.Label(sugerencias, text="Prueba:", background=COLOR["fondo"]).pack(
            side="left", padx=(0, 6)
        )
        for emoji, ejemplo in EJEMPLOS:
            tk.Button(
                sugerencias,
                text=f"{emoji} {ejemplo}",
                font=("Segoe UI", 9),
                bg="#f0f9ff",
                fg=COLOR["profundo"],
                activebackground=COLOR["claro"],
                relief="flat",
                padx=8,
                pady=4,
                command=lambda texto=ejemplo: self._usar_ejemplo(texto),
            ).pack(side="left", padx=2)

        fila = ttk.Frame(marco)
        fila.pack(fill="x")
        self.entrada_var = tk.StringVar()
        self.entrada = tk.Entry(
            fila,
            textvariable=self.entrada_var,
            font=FUENTE,
            bg="white",
            fg=COLOR["texto"],
            insertbackground=COLOR["medio"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLOR["claro"],
            highlightcolor=COLOR["medio"],
        )
        self.entrada.pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 8))
        self.entrada.bind("<Return>", lambda _evento: self.enviar())

        self.boton_enviar = tk.Button(
            fila, text="Enviar ➤", command=self.enviar, font=("Segoe UI", 10, "bold"),
            bg=COLOR["boton"], fg="white", activebackground=COLOR["boton_activo"],
            activeforeground="white", relief="flat", padx=14, pady=6,
        )
        self.boton_enviar.pack(side="left", padx=3)
        tk.Button(
            fila,
            text="↻  Nueva conversación",
            command=self.reiniciar,
            font=("Segoe UI", 10, "bold"),
            bg=COLOR["boton_reinicio"],
            fg="white",
            activebackground="#115e59",
            activeforeground="white",
            relief="flat",
            padx=12,
            pady=6,
        ).pack(side="left", padx=3)

    def _construir_estado(self) -> None:
        self.estado_var = tk.StringVar()
        barra = tk.Frame(self.root, bg="#cffafe", padx=14, pady=7)
        barra.pack(fill="x")
        tk.Label(
            barra, textvariable=self.estado_var, font=("Segoe UI", 9),
            bg="#cffafe", fg=COLOR["profundo"],
        ).pack(anchor="w")
        self._actualizar_estado()

    # ------------------------------------------------------------------ acciones

    def _usar_ejemplo(self, texto: str) -> None:
        if self.ocupado:
            return
        self.entrada_var.set(texto)
        self.entrada.focus_set()

    def enviar(self) -> None:
        """Muestra «pensando…» y calcula la respuesta después de una pausa."""
        if self.ocupado:
            return
        texto = self.entrada_var.get().strip()
        if not texto:
            return
        self.entrada_var.set("")

        self._escribir("usuario", texto)
        self.ocupado = True
        self.entrada.configure(state="disabled")
        self.boton_enviar.configure(state="disabled")
        inicio_pensamiento = self._escribir_pensando()
        self._actualizar_estado()
        self._id_pensamiento = self.root.after(
            TIEMPO_PENSAMIENTO_MS,
            lambda: self._responder_diferido(texto, inicio_pensamiento),
        )

    def _escribir_pensando(self) -> str:
        """Escribe el indicador temporal y devuelve su índice para borrarlo."""
        self.chat.configure(state="normal")
        inicio = self.chat.index("end-1c")
        self.chat.insert("end", "🐬 OceanBot: está pensando…", ("pensando",))
        self.chat.insert("end", "\n\n")
        self.chat.see("end")
        self.chat.configure(state="disabled")
        return inicio

    def _responder_diferido(self, texto: str, inicio_pensamiento: str) -> None:
        self._id_pensamiento = None
        try:
            resultado = self.gestor.responder(texto)
        except Exception as exc:
            resultado = {
                "respuesta": f"Error inesperado: {exc}",
                "accion": "error",
                "intencion": None,
            }
            messagebox.showerror("OceanBot", str(exc))

        self.chat.configure(state="normal")
        self.chat.delete(inicio_pensamiento, "end")
        self.chat.insert("end", "\n")  # conserva el espacio entre turnos
        self.chat.configure(state="disabled")

        if resultado["accion"] == "reinicio":
            self.chat.configure(state="normal")
            self.chat.delete("1.0", "end")
            self.chat.configure(state="disabled")
            self._escribir("sistema", resultado["respuesta"])
        else:
            self._escribir("bot", resultado["respuesta"])

        self._actualizar_estado(resultado)
        self.ocupado = False
        self.entrada.configure(state="normal")
        self.boton_enviar.configure(state="normal")
        self.entrada.focus_set()

    def reiniciar(self) -> None:
        """Cancela la respuesta en curso, borra el chat y reinicia el contexto."""
        if self._id_pensamiento is not None:
            self.root.after_cancel(self._id_pensamiento)
            self._id_pensamiento = None
        self.ocupado = False
        self.entrada.configure(state="normal")
        self.boton_enviar.configure(state="normal")
        resultado = self.gestor.reiniciar()
        self.chat.configure(state="normal")
        self.chat.delete("1.0", "end")
        self.chat.configure(state="disabled")
        self._escribir("sistema", resultado["respuesta"])
        self._actualizar_estado(resultado)
        self.entrada_var.set("")
        self.entrada.focus_set()

    def _escribir(self, quien: str, mensaje: str) -> None:
        if quien == "usuario":
            etiqueta, burbuja, etiqueta_tag = "🧑 Tú", "usuario", "etiqueta"
        elif quien == "bot":
            etiqueta, burbuja, etiqueta_tag = "🐬 OceanBot", "bot", "etiqueta_bot"
        else:
            etiqueta, burbuja, etiqueta_tag = "🐬 OceanBot", "sistema", "etiqueta_sistema"

        self.chat.configure(state="normal")
        inicio = self.chat.index("end-1c")
        self.chat.insert("end", f"{etiqueta}: {mensaje}", (burbuja,))
        self.chat.tag_add(etiqueta_tag, inicio, f"{inicio}+{len(etiqueta) + 2}c")
        self.chat.insert("end", "\n\n")
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def _actualizar_estado(self, resultado: dict | None = None) -> None:
        estado = self.gestor.estado()
        intencion = estado["intencion"] or "—"
        referente = estado["referente"] or "ninguno"
        detalle = ""
        if resultado and resultado.get("confianza") is not None:
            detalle = f" | confianza {resultado['confianza']:.2f}"
        self.estado_var.set(
            f"🌊  Intención: {intencion}{detalle} | Contexto: {referente} "
            f"| Turnos: {estado['turnos']}"
        )


def main() -> None:
    try:
        gestor = GestorDialogo()
    except Exception as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "OceanBot",
            "No se pudo cargar el modelo. Instala las dependencias con "
            "`py -3 -m pip install -r requirements.txt` y vuelve a intentarlo.\n\n"
            f"{type(exc).__name__}: {exc}",
        )
        return

    root = tk.Tk()
    Aplicacion(root, gestor)
    root.mainloop()


if __name__ == "__main__":
    main()
