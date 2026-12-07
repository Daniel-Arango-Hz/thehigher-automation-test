from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver import ActionChains
from termcolor import colored
import time
import random


# ============================
# CONFIGURACIÓN
# ============================
EMAIL = "ragac13784@noyavip.com"
PASSWORD = "123456Qa$"

service = Service()
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")

# Habilitar permisos automáticos para cámara (Chrome)
prefs = {
    "profile.default_content_setting_values.media_stream_camera": 1,
    "profile.default_content_setting_values.media_stream_mic": 1
}
options.add_experimental_option("prefs", prefs)

driver = webdriver.Chrome(service=service, options=options)
wait = WebDriverWait(driver, 20)
actions = ActionChains(driver)


# ============================
# Función robusta para scroll + click
# ============================
def scroll_to_and_click(xpath, timeout_seconds=25, poll=0.5):
    end_time = time.time() + timeout_seconds
    last_exc = None

    while time.time() < end_time:
        try:
            elem = driver.find_element(By.XPATH, xpath)

            driver.execute_script(
                "arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});",
                elem
            )
            time.sleep(0.5)

            try:
                wait_short = WebDriverWait(driver, 3)
                wait_short.until(EC.element_to_be_clickable((By.XPATH, xpath)))
                elem.click()
                return True

            except:
                try:
                    actions.move_to_element(elem).pause(0.2).click().perform()
                    return True
                except:
                    driver.execute_script("arguments[0].click();", elem)
                    return True

        except Exception as e:
            last_exc = e
            driver.execute_script("window.scrollBy(0, window.innerHeight * 0.8);")
            time.sleep(poll)

    raise Exception(f"No se pudo localizar ó clickear el elemento: {xpath}. Error: {last_exc}")


# ======================================
#               FLUJO
# ======================================

try:
    print(colored("[1] Abriendo página...", "cyan"))
    driver.get("https://dev.app.thehigher.net/login")

    print(colored("[2] Rellenando email...", "yellow"))
    email_input = wait.until(EC.element_to_be_clickable((By.ID, "email")))
    email_input.clear()
    email_input.send_keys(EMAIL)

    print(colored("[3] Rellenando password...", "yellow"))
    pass_input = wait.until(EC.element_to_be_clickable((By.ID, "password")))
    pass_input.clear()
    pass_input.send_keys(PASSWORD)

    print(colored("[4] Dando click en login...", "yellow"))
    login_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".mb-2")))
    login_btn.click()

    wait.until(EC.url_contains("/dashboard-client"))
    print(colored("[✔] Login exitoso, dashboard cargado", "green"))
    time.sleep(1)

    # XPATH DEL BOTÓN
    proceed_xpath = "//button[contains(@class,'btn-blue-light') and contains(.,'Proceed to Assessment')]"

    print(colored("[5] Haciendo scroll para encontrar botón...", "yellow"))
    scroll_to_and_click(proceed_xpath)

    print(colored("[✔] Redirigiendo a pantalla de cámara...", "green"))
    time.sleep(3)

    # ============================
    # PERMISOS DE CÁMARA
    # ============================
    print(colored("[6] Aceptando permisos de cámara...", "yellow"))

    try:
        allow_btn = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//button[contains(.,'Permitir mientras visitas el sitio')]")
        ))
        allow_btn.click()
        print(colored("[✔] Permiso concedido", "green"))
    except:
        print(colored("[i] No apareció popup (Chrome ya tiene permisos)", "cyan"))

    time.sleep(4)  # Aumentado a 4 segundos para que la cámara se inicialice

    # ============================
    # TOMAR FOTO
    # ============================
    print(colored("[7] Tomando foto...", "yellow"))

    take_photo_btn = wait.until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, ".actionBtn > img"))
    )
    take_photo_btn.click()

    print(colored("[✔] Foto tomada correctamente", "green"))
    time.sleep(1)

    # ============================
    # PRESIONAR BOTÓN CONTINUE
    # ============================
    print(colored("[8] Presionando botón Continue...", "yellow"))

    continue_xpath = "//button[contains(@class,'btn-blue-light') and contains(.,'Continue')]"
    scroll_to_and_click(continue_xpath)

    print(colored("[✔] Botón Continue presionado", "green"))
    time.sleep(2)

    # ============================
    # RESPONDER 312 PREGUNTAS
    # ============================
    print(colored("[9] Iniciando cuestionario...", "cyan"))
    
    time.sleep(2)  # Esperar a que cargue la página de preguntas
    
    selectors = [
        ".col-6:nth-child(1) .font-avenir-book",      # Agree
        ".col-6:nth-child(2) .font-avenir-book",      # Somewhat agree
        ".col-6:nth-child(3) .font-avenir-book",      # Somewhat disagree
        ".col-6:nth-child(4) > .box-shadow"           # Disagree
    ]
    
    # Mapeo de respuestas a índices de selectores
    respuesta_a_selector = {
        "Agree": 0,
        "Somewhat Agree": 1,
        "Somewhat Disagree": 2,
        "Disagree": 3
    }
    
    # Lista para almacenar todas las preguntas
    preguntas = []
    
    # Función para obtener el número de pregunta actual del DOM
    def obtener_numero_pregunta():
        """Obtiene el número de pregunta del título en el DOM"""
        selectors_posibles = [
            "h1[_ngcontent-wey-c19]",
            ".assessment-question-title",
            "h1.assessment-question-title",
            "h1"
        ]
        
        for selector in selectors_posibles:
            try:
                question_title = driver.find_element(By.CSS_SELECTOR, selector)
                if question_title.text.strip():
                    question_text = question_title.text.strip()
                    numero_str = question_text.split(".")[0].strip()
                    return int(numero_str), question_text
            except:
                continue
        return None, None
    
    # Función para cargar respuestas desde archivo
    def cargar_respuestas():
        """Carga las respuestas del archivo respuestas_assessment.txt"""
        import os
        base_dir = os.path.dirname(os.path.abspath(__file__))
        rutas_candidatas = [
            os.path.join(base_dir, "respuestas_assessment.txt"),
            os.path.join(os.getcwd(), "respuestas_assessment.txt"),
            os.path.expanduser("~/Desktop/useit/automatizacion higher/respuestas_assessment.txt"),
        ]
        archivo_respuestas = next((ruta for ruta in rutas_candidatas if os.path.exists(ruta)), None)
        respuestas = {}
        
        try:
            if not archivo_respuestas:
                raise FileNotFoundError(
                    "No se encontró respuestas_assessment.txt en las rutas esperadas"
                )

            with open(archivo_respuestas, 'r', encoding='utf-8') as f:
                contenido = f.read()
                # Procesar cada línea
                lineas = contenido.split('\n')
                for linea in lineas:
                    linea_original = linea
                    linea = linea.strip()
                    
                    # Saltar líneas vacías y líneas de encabezado
                    if not linea or "RESPUESTAS" in linea or "===" in linea:
                        continue
                    
                    # Si la línea comienza con un número
                    if linea and linea[0].isdigit():
                        # Separar número de respuesta (buscar primer punto)
                        puntos = linea.find('.')
                        if puntos > 0:
                            try:
                                num_str = linea[:puntos].strip()
                                num = int(num_str)
                                # La respuesta es todo después del primer punto
                                respuesta = linea[puntos+1:].strip()
                                respuestas[num] = respuesta
                            except ValueError:
                                pass
            
            if respuestas:
                print(colored(f"[✔] Se cargaron {len(respuestas)} respuestas desde: {archivo_respuestas}", "green"))
            return respuestas
        except FileNotFoundError:
            print(colored("[⚠] Archivo de respuestas no encontrado en rutas esperadas", "yellow"))
            return {}
        except Exception as e:
            print(colored(f"[✗] Error al cargar respuestas: {e}", "red"))
            return {}
    
    # Función para guardar preguntas a archivo
    def guardar_preguntas_a_archivo():
        """Guarda todas las preguntas con sus respuestas en un archivo de texto"""
        import os
        archivo_preguntas = os.path.expanduser("~/Desktop/preguntas_assessment.txt")
        
        # Cargar respuestas
        respuestas_dict = cargar_respuestas()
        
        try:
            with open(archivo_preguntas, 'w', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write("PREGUNTAS Y RESPUESTAS DEL ASSESSMENT - CLIENTE\n")
                f.write("=" * 80 + "\n\n")
                f.write(f"Total de preguntas: {len(preguntas)}\n")
                f.write(f"Fecha: {time.strftime('%d/%m/%Y %H:%M:%S')}\n")
                f.write("=" * 80 + "\n\n")
                
                for i, pregunta in enumerate(preguntas, 1):
                    respuesta = respuestas_dict.get(i, "Sin respuesta")
                    f.write(f"{i}. PREGUNTA:\n")
                    f.write(f"   {pregunta}\n\n")
                    f.write(f"   RESPUESTA: {respuesta}\n")
                    f.write("-" * 80 + "\n\n")
            
            print(colored(f"[✔] Archivo de preguntas y respuestas guardado en: {archivo_preguntas}", "green"))
        except Exception as e:
            print(colored(f"[✗] Error al guardar preguntas: {e}", "red"))
    
    # CARGAR RESPUESTAS AL INICIO
    print(colored("[10] Cargando respuestas del archivo...", "yellow"))
    respuestas_dict = cargar_respuestas()
    
    # Detectar número de pregunta actual
    pregunta_actual, texto_pregunta = obtener_numero_pregunta()
    if pregunta_actual is None:
        pregunta_actual = 1
        print(colored("[i] No se encontró elemento de pregunta, comenzando desde 1", "cyan"))
    else:
        print(colored(f"[i] Comenzando desde pregunta {pregunta_actual}", "cyan"))
        if texto_pregunta:
            preguntas.append(texto_pregunta)
    
    pregunta_esperada = pregunta_actual  # Almacenar la pregunta esperada para validar consecutividad
    
    for i in range(500):  # Máximo de iteraciones
        try:
            # Validar que estamos en la pregunta esperada
            if pregunta_actual != pregunta_esperada:
                print(colored(f"[⚠] SALTO DETECTADO: Se esperaba pregunta {pregunta_esperada} pero se encontró {pregunta_actual}", "red"))
                break
            
            # Obtener la respuesta para esta pregunta del diccionario
            respuesta_esperada = respuestas_dict.get(pregunta_actual, None)
            
            if respuesta_esperada:
                # Limpiar la respuesta y validar que esté en nuestro mapeo
                respuesta_limpia = respuesta_esperada.strip()
                
                if respuesta_limpia in respuesta_a_selector:
                    # Seleccionar el selector correcto según la respuesta
                    indice_selector = respuesta_a_selector[respuesta_limpia]
                    selector_a_usar = selectors[indice_selector]
                    
                    opcion = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector_a_usar)))
                    opcion.click()
                    print(colored(f"[{pregunta_actual}] ✔ Respuesta del archivo: {respuesta_limpia}", "cyan"))
                else:
                    print(colored(f"[{pregunta_actual}] ⚠ Respuesta '{respuesta_limpia}' no reconocida, usando aleatoria", "yellow"))
                    selector_aleatorio = random.choices(
                        selectors,
                        weights=[5, 40, 40, 5],
                        k=1
                    )[0]
                    opcion = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector_aleatorio)))
                    opcion.click()
            else:
                # Si no hay respuesta registrada, usar aleatorio
                print(colored(f"[{pregunta_actual}] ⚠ Respuesta no encontrada en archivo para pregunta {pregunta_actual}, usando opción aleatoria", "yellow"))
                selector_aleatorio = random.choices(
                    selectors,
                    weights=[5, 40, 40, 5],
                    k=1
                )[0]
                opcion = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector_aleatorio)))
                opcion.click()
            
            time.sleep(0.5)
            
            # Presionar botón NEXT
            next_btn_xpath = "//button[contains(@class,'btn-blue-light') and contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'next')]"
            scroll_to_and_click(next_btn_xpath, timeout_seconds=10)
            
            print(colored(f"[{pregunta_actual}] NEXT presionado", "green"))
            time.sleep(2)  # Esperar a que cargue la siguiente pregunta
            
            # Esperar a que se cargue completamente la nueva pregunta
            time.sleep(1)
            
            # Obtener el número de pregunta después de NEXT
            pregunta_real, texto_pregunta_real = obtener_numero_pregunta()
            
            if pregunta_real is not None:
                pregunta_actual = pregunta_real
                pregunta_esperada_proxima = pregunta_actual + 1
                
                # Guardar la pregunta
                if texto_pregunta_real:
                    preguntas.append(texto_pregunta_real)
                
                # Validar que sea consecutiva
                if pregunta_real == pregunta_esperada + 1:
                    print(colored(f"[✓] Pregunta validada: {pregunta_real} (consecutiva)", "green"))
                    pregunta_esperada = pregunta_real
                else:
                    print(colored(f"[⚠] SALTO DETECTADO: Se esperaba pregunta {pregunta_esperada + 1} pero se encontró {pregunta_real}", "red"))
                    break
                
                # Si llegamos a pregunta 300, detener
                if pregunta_real > 300:
                    print(colored(f"[✔] Alcanzada pregunta {pregunta_real}, deteniendo", "green"))
                    break
            else:
                print(colored("[⚠] No se pudo obtener el número de pregunta", "yellow"))
                break
            
        except Exception as e:
            print(colored(f"ERROR en pregunta {pregunta_actual}: {e}", "red"))
            break
    
    print(colored(f"[✔] Cuestionario detenido en pregunta {pregunta_actual}", "green"))
    print(colored(f"[*] Se guardaron {len(preguntas)} preguntas", "cyan"))
    
    # Guardar todas las preguntas a archivo
    guardar_preguntas_a_archivo()
    
    time.sleep(2)

except Exception as e:
    print(colored(f"ERROR durante la automatización: {e}", "red"))
    
    # Registrar pregunta actual al cerrar por error
    try:
        pregunta_final, _ = obtener_numero_pregunta()
        if pregunta_final:
            print(colored(f"[i] Automatización detenida en pregunta {pregunta_final}", "yellow"))
    except:
        pass
    
    # Guardar las preguntas capturadas hasta el momento
    if preguntas:
        print(colored(f"[*] Se guardaron {len(preguntas)} preguntas antes del error", "cyan"))
        guardar_preguntas_a_archivo()

finally:
    print(colored("[*] Cerrando navegador en 3 segundos...", "magenta"))
    time.sleep(3)
    driver.quit()
