import customtkinter as ctk
import optimizador

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

root = ctk.CTk()
root.title("Optimizador PC Gamer")
root.geometry("550x450")
root.resizable(False, False)

# Frame superior con los 3 botones y sus descripciones
frame_botones = ctk.CTkFrame(root)
frame_botones.pack(fill="x", padx=15, pady=(15, 10))


def run_mode(func):
    """Ejecuta la función del modo y muestra su resultado en el textbox."""
    try:
        resultado = func()
    except Exception as e:
        resultado = f"[ERROR] Falló el modo: {e}"
    result_text.configure(state="normal")
    result_text.insert("end", resultado + "\n")
    result_text.configure(state="disabled")
    result_text.see("end")


def crear_boton(texto, comando, descripcion):
    """Crea una columna con el botón grande y su descripción debajo."""
    contenedor = ctk.CTkFrame(frame_botones, fg_color="transparent")
    contenedor.pack(side="left", expand=True, fill="both", padx=5, pady=5)

    boton = ctk.CTkButton(contenedor, text=texto, command=comando, height=40)
    boton.pack(fill="x", pady=(5, 2))

    etiqueta = ctk.CTkLabel(
        contenedor,
        text=descripcion,
        font=ctk.CTkFont(size=10),
        text_color=("#6B7280", "#A5A5A5"),  # gris claro (claro, oscuro)
        wraplength=150,
        justify="center",
    )
    etiqueta.pack(fill="x", padx=2, pady=(0, 5))
    return boton


crear_boton("Modo Juego",
            lambda: run_mode(optimizador.modo_juego),
            "Cierra apps pesadas. Pregunta antes de cerrar el navegador.")

crear_boton("Modo Programador",
            lambda: run_mode(optimizador.modo_programador),
            "Limpia cachés de código y protege tu entorno de desarrollo.")

crear_boton("Modo Aterrizaje",
            lambda: run_mode(optimizador.modo_aterrizaje),
            "Limpia basura del sistema diario y refresca tu red (DNS).")

# Área de texto en la parte inferior (solo lectura)
result_text = ctk.CTkTextbox(root, wrap="word")
result_text.pack(fill="both", expand=True, padx=15, pady=(0, 15))
result_text.configure(state="disabled")

root.mainloop()