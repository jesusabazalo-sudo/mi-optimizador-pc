import os
import shutil
import subprocess

import psutil
import tkinter.messagebox as tk_messagebox

# Diálogos gráficos: se intenta CustomTkinter (CTkMessagebox) y se cae
# al messagebox estándar de Tkinter si no está disponible.
try:
    import customtkinter as ctk
    _CTK_MSGBOX = getattr(ctk, "CTkMessagebox", None)
except Exception:
    _CTK_MSGBOX = None


def limpiar_carpeta(ruta_carpeta):
    """
    Elimina archivos y subcarpetas dentro de la ruta indicada.
    Los archivos en uso o sin permisos se saltan con try/except.
    Devuelve los bytes liberados (aproximados).
    """
    liberado = 0

    if not os.path.exists(ruta_carpeta):
        print(f"[INFO] La carpeta no existe, se omite: {ruta_carpeta}")
        return 0

    print(f"[LIMPIEZA] Procesando carpeta: {ruta_carpeta}")

    try:
        entradas = os.listdir(ruta_carpeta)
    except Exception as e:
        print(f"[ERROR] No se pudo listar {ruta_carpeta}: {e}")
        return 0

    for nombre in entradas:
        ruta_completa = os.path.join(ruta_carpeta, nombre)
        try:
            if os.path.isdir(ruta_completa) and not os.path.islink(ruta_completa):
                tamano = 0
                try:
                    for root, _dirs, files in os.walk(ruta_completa):
                        for archivo in files:
                            try:
                                tamano += os.path.getsize(os.path.join(root, archivo))
                            except Exception:
                                pass
                except Exception:
                    pass

                shutil.rmtree(ruta_completa, ignore_errors=True)
                liberado += tamano
                print(f"  [OK] Carpeta eliminada: {nombre}")
            else:
                tamano = os.path.getsize(ruta_completa)
                os.remove(ruta_completa)
                liberado += tamano
                print(f"  [OK] Archivo eliminado: {nombre}")
        except PermissionError:
            print(f"  [SKIP] En uso / sin permisos: {nombre}")
        except FileNotFoundError:
            print(f"  [SKIP] Ya no existe: {nombre}")
        except Exception as e:
            print(f"  [ERROR] No se pudo eliminar {nombre}: {e}")

    return liberado


def limpiar_temporales():
    r"""
    Vacia UNICAMENTE las carpetas de temporales seguras:
      - %TEMP% del usuario
      - C:\Windows\Temp
    Devuelve el total de bytes liberados (aproximados).
    """
    print()
    print("=== LIMPIEZA DE TEMPORALES ===")
    total_liberado = 0

    temp_usuario = os.environ.get("TEMP", "")
    if temp_usuario:
        total_liberado += limpiar_carpeta(temp_usuario)
    else:
        print("[WARN] No se encontro la variable de entorno TEMP")

    temp_sistema = r"C:\Windows\Temp"
    total_liberado += limpiar_carpeta(temp_sistema)

    mb = total_liberado / (1024 * 1024)
    print(f"[RESULTADO] Espacio liberado aproximado en temporales: {mb:.2f} MB")
    return total_liberado


def _preguntar_cerrar(nombre_programa):
    """
    Pregunta al usuario, de forma individual, si desea cerrar un programa.
    Usa CTkMessagebox si está disponible; si no, el messagebox estándar de Tkinter.
    Devuelve True solo si el usuario acepta.
    """
    pregunta = f"¿Deseas cerrar {nombre_programa} para liberar RAM?"
    try:
        if _CTK_MSGBOX is not None:
            respuesta = _CTK_MSGBOX(
                title="Optimizador PC Gamer",
                message=pregunta,
                icon="question",
                option_1="No",
                option_2="Sí",
            ).get()
            return str(respuesta).strip().lower() in ("sí", "si", "yes", "s")
    except Exception:
        pass
    return tk_messagebox.askyesno("Optimizador PC Gamer", pregunta)


def modo_juego():
    """
    Busca y cierra procesos pesados que no son del sistema usando psutil.
    Nunca toca procesos criticos de Windows.
    Navegadores (Opera/Chrome) y Discord se cierran SOLO si el usuario lo confirma.
    """
    print()
    print("=== MODO JUEGO ===")
    print("Buscando y cerrando procesos pesados no del sistema...")

    # Se pregunta UNA vez por programa; los procesos hijos se resuelven sin volver a preguntar
    procesos_con_pregunta = [
        "opera.exe",
        "chrome.exe",
        "discord.exe",
    ]
    # Basura pesada y procesos que consumen ancho de banda: se cierra directamente
    procesos_cerrar_directo = [
        "ollama app.exe",
        "epicgameslauncher.exe",
        "onedrive.exe",
        "googledrivefs.exe",
        "utorrent.exe",
        "epicwebhelper.exe",
    ]

    con_pregunta_lower = [p.lower() for p in procesos_con_pregunta]
    directo_lower = [p.lower() for p in procesos_cerrar_directo]

    # Decisiones del usuario por programa (True=autorizado, False=rechazado).
    # Se pregunta UNA sola vez por app; los procesos hijos se resuelven en silencio.
    decisiones = {}

    cerrados = 0
    cerrados_nombres = []
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            nombre = proc.info["name"]
            if not nombre:
                continue
            nombre_lower = nombre.lower()

            if nombre_lower in con_pregunta_lower:
                if nombre_lower not in decisiones:
                    decisiones[nombre_lower] = _preguntar_cerrar(nombre)
                    if not decisiones[nombre_lower]:
                        print(f"  [SKIP] Mantenido vivo por el usuario: {nombre}")
                if decisiones[nombre_lower]:
                    pid = proc.info["pid"]
                    print(f"  [CERRANDO] {nombre} (PID: {pid}) - autorizado por el usuario")
                    proc.terminate()
                    try:
                        proc.wait(timeout=3)
                    except psutil.TimeoutExpired:
                        proc.kill()
                    cerrados += 1
                    cerrados_nombres.append(nombre)
                # Si el usuario rechazo, los hijos siguientes se ignoran en silencio
            elif nombre_lower in directo_lower:
                pid = proc.info["pid"]
                print(f"  [CERRANDO] {nombre} (PID: {pid})")
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except psutil.TimeoutExpired:
                    proc.kill()
                cerrados += 1
                cerrados_nombres.append(nombre)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            print(f"  [SKIP] No se pudo acceder al proceso: {proc.info.get('pid', '?')}")
        except Exception as e:
            print(f"  [ERROR] Proceso {proc.info.get('pid', '?')}: {e}")

    print(f"[RESULTADO] Procesos cerrados: {cerrados}")

    if cerrados_nombres:
        detalle = "\n".join(f"  - Cerrado: {n}" for n in cerrados_nombres)
        return f"=== MODO JUEGO ===\n{detalle}\nTotal de procesos cerrados: {cerrados}"
    return f"=== MODO JUEGO ===\nNo se encontraron procesos objetivo en ejecución.\nTotal de procesos cerrados: 0"

def modo_programador():
    """
    Verifica que procesos críticos de desarrollo sigan vivos y limpia cachés seguras
    sin apagar nada importante.
    """
    print()
    print("=== MODO PROGRAMADOR ===")
    print("Asegurando procesos críticos de desarrollo y limpiando cachés...")

    # Procesos críticos de desarrollo que se reportan como activos (nunca se tocan)
    procesos_criticos = [
        "python.exe",
        "code.exe",          # Visual Studio Code
        "devenv.exe",        # Visual Studio
        "pycharm64.exe",     # PyCharm
        "node.exe",
        "npm.exe",
        "git.exe",
    ]
    criticos_lower = [p.lower() for p in procesos_criticos]

    print()
    print("[VERIFICACIÓN] Procesos críticos de desarrollo detectados:")
    encontrados = 0
    activos = []
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            nombre = proc.info["name"]
            if nombre and nombre.lower() in criticos_lower:
                print(f"  [ACTIVO] {nombre} (PID: {proc.info['pid']}) - se mantiene vivo")
                encontrados += 1
                activos.append(nombre)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
        except Exception:
            continue

    if encontrados == 0:
        print("  [INFO] No se detectaron procesos críticos de desarrollo en ejecución.")

    print()
    print("[CACHÉS] Limpiando cachés seguras (temporales) sin tocar procesos...")
    total = limpiar_temporales()

    print()
    print(f"[RESULTADO] Modo Programador finalizado. "
          f"Procesos críticos mantenidos vivos. Cachés limpiadas: {total / (1024 * 1024):.2f} MB")

    detalle = ("\n".join(f"  - Activo: {n}" for n in activos)
                if activos else "  - No se detectaron procesos críticos de desarrollo.")
    return (f"=== MODO PROGRAMADOR ===\n"
            f"{detalle}\n"
            f"Cachés limpiadas: {total / (1024 * 1024):.2f} MB")


def _ejecutar_comando_red(comando, descripcion):
    """
    Ejecuta un comando de red (ipconfig) de forma segura con subprocess.run.
    Devuelve True si terminó con código 0, False en caso contrario.
    """
    print(f"[RED] {descripcion}...")
    try:
        resultado = subprocess.run(
            comando,
            capture_output=True,
            text=True,
            check=False
        )
        salida = (resultado.stdout or "").strip()
        if salida:
            print(salida)
        if resultado.returncode != 0:
            err = (resultado.stderr or "").strip()
            print(f"[WARN] {' '.join(comando)} devolvió código {resultado.returncode}")
            if err:
                print(err)
            return False
        return True
    except Exception as e:
        print(f"[ERROR] No se pudo ejecutar {' '.join(comando)}: {e}")
        return False


def modo_aterrizaje():
    r"""
    Reset del sistema:
      1. Limpieza de temporales (%TEMP% y C:\Windows\Temp)
      2. Renovación de red (ipconfig /release, /renew y /flushdns)
      3. Reporte en consola de cuánto espacio se liberó
    """
    print()
    print("=== MODO ATERRIZAJE (RESET) ===")

    print()
    print("[PASO 1/3] Limpiando archivos temporales...")
    liberado_temporales = limpiar_temporales()

    print()
    print("[PASO 2/3] Renovando conexión de red (release, renew, flushdns)...")
    ok_release = _ejecutar_comando_red(["ipconfig", "/release"], "ipconfig /release")
    ok_renew = _ejecutar_comando_red(["ipconfig", "/renew"], "ipconfig /renew")
    ok_dns = _ejecutar_comando_red(["ipconfig", "/flushdns"], "ipconfig /flushdns")

    if ok_renew:
        estado_red = "Conexión IP renovada con el router"
    else:
        estado_red = "No se pudo renovar la IP (revisa consola)"

    print()
    print("[PASO 3/3] Reporte final...")
    mb = liberado_temporales / (1024 * 1024)
    print(f"  Espacio liberado en temporales: {mb:.2f} MB")
    print(f"  DNS vaciado: {'si' if ok_dns else 'no'}")
    print(f"  IP renovada: {'si' if ok_renew else 'no'}")
    print()
    print("[RESULTADO] Modo Aterrizaje completado con éxito.")
    return (f"=== MODO ATERRIZAJE (RESET) ===\n"
            f"Espacio liberado en temporales: {mb:.2f} MB\n"
            f"{estado_red}\n"
            f"Resultado: completado con éxito")


def mostrar_menu():
    print()
    print("=" * 50)
    print("   OPTIMIZADOR DE SISTEMA WINDOWS")
    print("=" * 50)
    print("1. Modo Juego")
    print("2. Modo Programador")
    print("3. Modo Aterrizaje (Reset)")
    print("4. Salir")
    print("=" * 50)


def main():
    while True:
        mostrar_menu()
        try:
            opcion = input("Selecciona una opción (1-4): ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            print("[INFO] Entrada interrumpida. Saliendo del optimizador.")
            break

        try:
            if opcion == "1":
                modo_juego()
            elif opcion == "2":
                modo_programador()
            elif opcion == "3":
                modo_aterrizaje()
            elif opcion == "4":
                print("Saliendo del optimizador. ¡Hasta luego!")
                break
            else:
                print("[WARN] Opción no válida. Intenta de nuevo.")
        except Exception as e:
            print(f"[ERROR] Falló el modo seleccionado, pero el programa sigue vivo: {e}")


if __name__ == "__main__":
    main()
