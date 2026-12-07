from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver import ActionChains
from termcolor import colored
import time
import json
import random


# ============================
# CONFIGURACIÓN
# ============================
EMAIL = "pafonoh713@medevsa.com"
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


# ============================
# Función para extraer preguntas del localStorage
# ============================
def obtener_preguntas_del_localstorage():
    """Extrae todas las preguntas del localStorage del navegador - Múltiples estrategias"""
    try:
        # Ejecutar JavaScript para obtener todo el localStorage
        script = """
        const allData = {};
        for(let i = 0; i < localStorage.length; i++) {
            const key = localStorage.key(i);
            allData[key] = localStorage.getItem(key);
        }
        return allData;
        """
        
        localstorage_data = driver.execute_script(script)
        print(colored("[*] Datos del localStorage obtenidos", "cyan"))
        
        preguntas_extraidas = []
        claves_procesadas = set()
        
        # Función recursiva para buscar preguntas
        def buscar_preguntas_recursiva(obj, max_profundidad=5):
            preguntas_temp = []
            if max_profundidad <= 0:
                return preguntas_temp
            
            if isinstance(obj, dict):
                # Búsqueda en keys comunes
                keys_preguntas = [
                    'questions', 'preguntas', 'items', 'data', 'assessment', 
                    'questionnaire', 'content', 'quiz', 'surveyItems', 'surveyQuestions',
                    'questionnaireItems', 'assessmentQuestions', 'evaluation', 'form'
                ]
                
                for q_key in keys_preguntas:
                    if q_key in obj:
                        items = obj[q_key]
                        if isinstance(items, list) and len(items) > 0:
                            if isinstance(items[0], str):
                                preguntas_temp.extend(items)
                                print(colored(f"[✔] Encontradas {len(items)} preguntas en '{q_key}'", "green"))
                            elif isinstance(items[0], dict):
                                texto_keys = [
                                    'text', 'question', 'pregunta', 'title', 'content', 
                                    'description', 'body', 'statement', 'prompt', 'q', 'stem'
                                ]
                                for item in items:
                                    for txt_key in texto_keys:
                                        if txt_key in item and isinstance(item[txt_key], str):
                                            preguntas_temp.append(item[txt_key])
                                            break
                                if preguntas_temp:
                                    print(colored(f"[✔] Encontradas preguntas extraídas en '{q_key}'", "green"))
                
                # Búsqueda recursiva en diccionarios anidados
                for k, v in obj.items():
                    if isinstance(v, (dict, list)):
                        preguntas_temp.extend(buscar_preguntas_recursiva(v, max_profundidad - 1))
            
            elif isinstance(obj, list) and len(obj) > 0:
                # Si es una lista directa de strings
                if isinstance(obj[0], str):
                    # Filtrar solo strings que parezcan preguntas
                    preguntas_temp.extend([item for item in obj if isinstance(item, str) and len(item) > 5])
                # Si es una lista de diccionarios
                elif isinstance(obj[0], dict):
                    texto_keys = [
                        'text', 'question', 'pregunta', 'title', 'content', 
                        'description', 'body', 'statement', 'prompt', 'q', 'stem'
                    ]
                    for item in obj:
                        if isinstance(item, dict):
                            for txt_key in texto_keys:
                                if txt_key in item and isinstance(item[txt_key], str):
                                    preguntas_temp.append(item[txt_key])
                                    break
            
            return preguntas_temp
        
        print(colored("[*] Buscando preguntas en múltiples ubicaciones...", "yellow"))
        
        for key, value in localstorage_data.items():
            if value is None:
                continue
            
            print(colored(f"[DEBUG] Clave: {key[:60]}...", "blue"))
            
            try:
                data = json.loads(value)
                preguntas_encontradas = buscar_preguntas_recursiva(data)
                
                if preguntas_encontradas:
                    # Filtrar duplicados pero mantener orden
                    for p in preguntas_encontradas:
                        if p not in claves_procesadas and isinstance(p, str) and len(p) > 5:
                            preguntas_extraidas.append(p)
                            claves_procesadas.add(p)
            
            except json.JSONDecodeError:
                # Intentar parsear como array directo
                try:
                    data_array = json.loads(value)
                    if isinstance(data_array, list):
                        for item in data_array:
                            if isinstance(item, str) and len(item) > 5:
                                if item not in claves_procesadas:
                                    preguntas_extraidas.append(item)
                                    claves_procesadas.add(item)
                except:
                    pass
            
            except Exception as e:
                print(colored(f"[DEBUG] Error en clave {key}: {str(e)[:50]}", "yellow"))
        
        if preguntas_extraidas:
            print(colored(f"[✔] Total de preguntas extraídas: {len(preguntas_extraidas)}", "green"))
            return preguntas_extraidas
        else:
            print(colored("[⚠] No se encontraron preguntas en el localStorage", "yellow"))
            return []
    
    except Exception as e:
        print(colored(f"[✗] Error al obtener preguntas: {e}", "red"))
        import traceback
        traceback.print_exc()
        return []


# ============================
# Función para cargar preguntas y respuestas desde archivo TXT
# ============================
def cargar_preguntas_respuestas_del_archivo():
    """Carga preguntas y respuestas del archivo formateado (número + respuesta)"""
    import os
    import re
    
    archivo = os.path.expanduser("~/Desktop/useit/automatizacion higher/respuestas_assessment.txt")
    preguntas_respuestas = {}  # {número_pregunta: respuesta}
    
    try:
        with open(archivo, 'r', encoding='utf-8') as f:
            contenido = f.read()
        
        # Patrón para extraer líneas con formato "número. respuesta"
        patron = r'^(\d+)\.\s+(.+?)$'
        
        matches = re.findall(patron, contenido, re.MULTILINE)
        
        for numero_str, respuesta in matches:
            try:
                numero_pregunta = int(numero_str)
                respuesta_limpia = respuesta.strip()
                preguntas_respuestas[numero_pregunta] = respuesta_limpia
                print(colored(f"[✔] Pregunta {numero_pregunta} => {respuesta_limpia}", "blue"))
            except ValueError:
                continue
        
        if preguntas_respuestas:
            print(colored(f"[✔] Se cargaron {len(preguntas_respuestas)} preguntas con respuestas", "green"))
        else:
            print(colored(f"[⚠] No se encontraron coincidencias en el archivo", "yellow"))
        
        return preguntas_respuestas
    
    except FileNotFoundError:
        print(colored(f"[⚠] Archivo no encontrado: {archivo}", "yellow"))
        return {}
    except Exception as e:
        print(colored(f"[✗] Error al cargar archivo: {e}", "red"))
        return {}


# ============================
# Función para buscar respuesta por número de pregunta
# ============================
def obtener_respuesta_por_numero(numero_pregunta, respuestas_dict):
    """Obtiene la respuesta directamente por número de pregunta"""
    if numero_pregunta in respuestas_dict:
        respuesta = respuestas_dict[numero_pregunta]
        print(colored(f"[✓] Pregunta #{numero_pregunta} => Respuesta: {respuesta}", "cyan"))
        return respuesta
    else:
        print(colored(f"[⚠] No hay respuesta registrada para pregunta #{numero_pregunta}", "yellow"))
        return None


# ============================
# Función para obtener número de pregunta
# ============================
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


# ============================
# Función para guardar preguntas
# ============================
def guardar_preguntas(preguntas):
    """Guarda las preguntas en múltiples formatos"""
    import os
    
    if not preguntas:
        print(colored("[⚠] No hay preguntas para guardar", "yellow"))
        return
    
    timestamp = time.strftime('%d/%m/%Y %H:%M:%S')
    
    # 1. Guardar en TXT
    archivo_txt = os.path.expanduser("~/Desktop/preguntas_assessment_candidato.txt")
    try:
        with open(archivo_txt, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("PREGUNTAS DEL ASSESSMENT - CANDIDATO\n")
            f.write("=" * 80 + "\n\n")
            f.write(f"Total de preguntas: {len(preguntas)}\n")
            f.write(f"Fecha: {timestamp}\n")
            f.write("=" * 80 + "\n\n")
            
            for i, pregunta in enumerate(preguntas, 1):
                f.write(f"{i}. {pregunta}\n\n")
        
        print(colored(f"[✔] TXT guardado: {archivo_txt}", "green"))
    except Exception as e:
        print(colored(f"[✗] Error al guardar TXT: {e}", "red"))
    
    # 2. Guardar en JSON (para procesamiento programático)
    archivo_json = os.path.expanduser("~/Desktop/preguntas_assessment_candidato.json")
    try:
        datos = {
            "fecha": timestamp,
            "usuario": EMAIL,
            "total_preguntas": len(preguntas),
            "preguntas": preguntas
        }
        
        with open(archivo_json, 'w', encoding='utf-8') as f:
            json.dump(datos, f, indent=2, ensure_ascii=False)
        
        print(colored(f"[✔] JSON guardado: {archivo_json}", "green"))
    except Exception as e:
        print(colored(f"[✗] Error al guardar JSON: {e}", "red"))
    
    # 3. Guardar en CSV (para Excel)
    archivo_csv = os.path.expanduser("~/Desktop/preguntas_assessment_candidato.csv")
    try:
        import csv
        
        with open(archivo_csv, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['#', 'Pregunta'])
            writer.writerow([])
            
            for i, pregunta in enumerate(preguntas, 1):
                writer.writerow([i, pregunta])
        
        print(colored(f"[✔] CSV guardado: {archivo_csv}", "green"))
    except Exception as e:
        print(colored(f"[✗] Error al guardar CSV: {e}", "red"))
    
    print(colored(f"\n[✔] Proceso completado: {len(preguntas)} preguntas guardadas en 3 formatos", "green"))


# ======================================
#               FLUJO
# ======================================

try:
    print(colored("[1] Abriendo página...", "cyan"))
    driver.get("https://app.thehigher.net/login")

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

    wait.until(lambda d: "/dashboard-employed" in d.current_url or "/dashboard-candidate" in d.current_url)
    current_url = driver.current_url

    if "/dashboard-candidate" in current_url:
        print(colored("[✔] Login exitoso, dashboard candidato cargado", "green"))
        assess_xpath = "//button[contains(@class,'btn-blue-light') and contains(.,'Assess')]"
        print(colored("[5] Presionando botón Assess...", "yellow"))
        scroll_to_and_click(assess_xpath)
        print(colored("[✔] Botón Assess presionado", "green"))
        time.sleep(1)
    else:
        print(colored("[✔] Login exitoso, dashboard empleado cargado", "green"))
        time.sleep(1)

    proceed_xpath = "//button[contains(@class,'btn-blue-light') and contains(.,'Proceed to Assessment')]"
    print(colored("[6] Presionando Proceed to Assessment...", "yellow"))
    scroll_to_and_click(proceed_xpath)
    print(colored("[✔] Redirigiendo a pantalla de cámara...", "green"))
    time.sleep(3)

    print(colored("[7] Aceptando permisos de cámara...", "yellow"))
    try:
        allow_btn = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//button[contains(.,'Permitir mientras visitas el sitio')]")
        ))
        allow_btn.click()
        print(colored("[✔] Permiso concedido", "green"))
    except:
        print(colored("[i] No apareció popup (Chrome ya tiene permisos)", "cyan"))

    time.sleep(4)

    print(colored("[8] Tomando foto...", "yellow"))
    take_photo_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".actionBtn > img")))
    take_photo_btn.click()
    print(colored("[✔] Foto tomada correctamente", "green"))
    time.sleep(1)

    print(colored("[9] Presionando Continue...", "yellow"))
    continue_xpath = "//button[contains(@class,'btn-blue-light') and contains(.,'Continue')]"
    scroll_to_and_click(continue_xpath)
    print(colored("[✔] Continue presionado", "green"))
    time.sleep(3)

    # ============================
    # EXTRAER PREGUNTAS Y RESPONDER
    # ============================
    
    print(colored("[10] Extrayendo preguntas del localStorage...", "cyan"))
    preguntas = obtener_preguntas_del_localstorage()

    if preguntas:
        guardar_preguntas(preguntas)
        print(colored(f"[✔] {len(preguntas)} preguntas guardadas", "green"))
    else:
        print(colored("[⚠] No se encontraron preguntas", "yellow"))
    
    # Configuración de selectores para respuestas
    selectors = [
        ".col-6:nth-child(1) .font-avenir-book",      # Agree
        ".col-6:nth-child(2) .font-avenir-book",      # Somewhat agree
        ".col-6:nth-child(3) .font-avenir-book",      # Somewhat disagree
        ".col-6:nth-child(4) > .box-shadow"           # Disagree
    ]
    
    respuesta_a_selector = {
        "Agree": 0,
        "Somewhat Agree": 1,
        "Somewhat Disagree": 2,
        "Disagree": 3
    }
    
    # Cargar preguntas y respuestas del archivo
    print(colored("[11] Cargando preguntas y respuestas del archivo...", "yellow"))
    preguntas_respuestas_dict = cargar_preguntas_respuestas_del_archivo()
    
    # Detectar número de pregunta actual
    pregunta_actual, texto_pregunta = obtener_numero_pregunta()
    if pregunta_actual is None:
        pregunta_actual = 1
        print(colored("[i] Comenzando desde pregunta 1", "cyan"))
    else:
        print(colored(f"[i] Comenzando desde pregunta {pregunta_actual}", "cyan"))
    
    # ============================
    # FLUJO CON BACK Y RESPUESTAS DOBLES POR PREGUNTA
    # ============================
    
    # Responder preguntas
    print(colored("[12] Iniciando cuestionario con BACK/NEXT...", "cyan"))
    
    historial_preguntas = {}  # {número_pregunta: respuesta}
    respuestas_guardadas = {}  # {número_pregunta: respuesta_original}
    estado_respuestas = {}  # {número_pregunta: contador (1 o 2)}
    
    next_btn_xpath = "//button[contains(@class,'btn-blue-light') and contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'next')]"
    back_btn_xpath = "//button[contains(@class,'btn-blue-light') and contains(translate(., 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'back')]"
    
    iteracion = 0
    max_iteraciones = 2000
    
    while iteracion < max_iteraciones:
        iteracion += 1
        
        try:
            # Obtener la pregunta actual
            pregunta_actual, texto_pregunta_actual = obtener_numero_pregunta()
            
            if pregunta_actual is None:
                print(colored("[⚠] No se pudo obtener el número de pregunta", "yellow"))
                break
            
            # Verificar cuántas veces se respondió esta pregunta
            contador = estado_respuestas.get(pregunta_actual, 0)
            
            # Si ya se respondió 2 veces, solo presionar NEXT
            if contador >= 2:
                print(colored(f"[{pregunta_actual}] ✓ Ya respondida 2 veces. Presionando NEXT...", "yellow"))
                scroll_to_and_click(next_btn_xpath, timeout_seconds=10)
                print(colored(f"[{pregunta_actual}] NEXT presionado ✓", "green"))
                time.sleep(2)
                
                pregunta_siguiente, _ = obtener_numero_pregunta()
                if pregunta_siguiente is not None and pregunta_siguiente >= 301:
                    print(colored(f"[✔] Alcanzada pregunta final {pregunta_siguiente}", "green"))
                    break
                continue
            
            # Obtener respuesta para esta pregunta
            respuesta_encontrada = obtener_respuesta_por_numero(pregunta_actual, preguntas_respuestas_dict)
            
            # Si ya respondimos antes, usar la misma respuesta
            if pregunta_actual in respuestas_guardadas:
                respuesta_encontrada = respuestas_guardadas[pregunta_actual]
                print(colored(f"[{pregunta_actual}] (Respuesta #2) Usando respuesta anterior: {respuesta_encontrada}", "cyan"))
            
            # Responder la pregunta
            if respuesta_encontrada and respuesta_encontrada in respuesta_a_selector:
                indice_selector = respuesta_a_selector[respuesta_encontrada]
                selector_a_usar = selectors[indice_selector]
                
                opcion = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector_a_usar)))
                opcion.click()
                print(colored(f"[{pregunta_actual}] Respondida #{contador + 1}: {respuesta_encontrada}", "cyan"))
                
                # Guardar la respuesta si es la primera vez
                if pregunta_actual not in respuestas_guardadas:
                    respuestas_guardadas[pregunta_actual] = respuesta_encontrada
                
                historial_preguntas[pregunta_actual] = respuesta_encontrada
            else:
                # Usar opción aleatoria si no hay respuesta
                print(colored(f"[{pregunta_actual}] ⚠ Sin respuesta, usando opción aleatoria", "yellow"))
                selector_aleatorio = random.choices(
                    selectors,
                    weights=[5, 40, 40, 5],
                    k=1
                )[0]
                opcion = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector_aleatorio)))
                opcion.click()
                if pregunta_actual not in respuestas_guardadas:
                    respuestas_guardadas[pregunta_actual] = "Aleatoria"
            
            time.sleep(0.5)
            
            # Incrementar contador
            estado_respuestas[pregunta_actual] = contador + 1
            
            # ====== LÓGICA DE NAVEGACIÓN ======
            if contador == 0:
                # PRIMERA respuesta: NEXT → BACK
                print(colored(f"[{pregunta_actual}] (1ª respuesta) Presionando NEXT...", "green"))
                scroll_to_and_click(next_btn_xpath, timeout_seconds=10)
                print(colored(f"[{pregunta_actual}] NEXT presionado ✓", "green"))
                time.sleep(2)
                
                pregunta_siguiente, _ = obtener_numero_pregunta()
                if pregunta_siguiente is not None and pregunta_siguiente > pregunta_actual:
                    print(colored(f"[✓] Navegación NEXT: {pregunta_actual} → {pregunta_siguiente}", "green"))
                
                # Presionar BACK inmediatamente
                print(colored(f"[{pregunta_actual}] Presionando BACK para repetir respuesta...", "yellow"))
                scroll_to_and_click(back_btn_xpath, timeout_seconds=10)
                print(colored(f"[{pregunta_actual}] BACK presionado ✓", "green"))
                time.sleep(2)
                
                pregunta_back, _ = obtener_numero_pregunta()
                if pregunta_back is not None and pregunta_back == pregunta_actual:
                    print(colored(f"[✓] Navegación BACK: volviendo a pregunta {pregunta_actual}", "green"))
                else:
                    print(colored(f"[⚠] Error en BACK: esperaba {pregunta_actual}, llegó a {pregunta_back}", "yellow"))
                
            elif contador == 1:
                # SEGUNDA respuesta: solo NEXT
                print(colored(f"[{pregunta_actual}] (2ª respuesta) Presionando NEXT...", "green"))
                scroll_to_and_click(next_btn_xpath, timeout_seconds=10)
                print(colored(f"[{pregunta_actual}] NEXT presionado ✓", "green"))
                time.sleep(2)
                
                pregunta_siguiente, _ = obtener_numero_pregunta()
                if pregunta_siguiente is not None and pregunta_siguiente > pregunta_actual:
                    print(colored(f"[✓] Navegación NEXT: {pregunta_actual} → {pregunta_siguiente}", "green"))
                
                if pregunta_siguiente is not None and pregunta_siguiente >= 301:
                    print(colored(f"[✔] Alcanzada pregunta final {pregunta_siguiente}", "green"))
                    break
            
            print(colored(f"[PROGRESO] Pregunta: {pregunta_actual} | Respuestas: {estado_respuestas.get(pregunta_actual, 0)}/2 | Total: {len(respuestas_guardadas)} | Iter: {iteracion}", "blue"))
        
        except Exception as e:
            print(colored(f"[⚠] ERROR en iteración {iteracion}: {str(e)[:80]}", "red"))
            import traceback
            traceback.print_exc()
            break
    
    print(colored(f"\n[✔] Cuestionario completado", "green"))
    print(colored(f"[✔] Total de preguntas respondidas: {len(respuestas_guardadas)}", "green"))
    print(colored(f"[✔] Historial final: {historial_preguntas}", "blue"))
    print(colored("[*] Cerrando navegador en 10 segundos...", "yellow"))
    time.sleep(10)

except Exception as e:
    print(colored(f"[✗] ERROR: {e}", "red"))
    import traceback
    traceback.print_exc()

finally:
    driver.quit()

