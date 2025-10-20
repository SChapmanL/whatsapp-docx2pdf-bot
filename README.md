# Bot de WhatsApp Convertidor de DOCX a PDF con AWS y Twilio

<img width="811" height="469" alt="nigga drawio" src="https://github.com/user-attachments/assets/32a62e4f-4077-4210-b25f-54f5b9cba3f9" />

¡Hola! Este es el repositorio de un bot que construí para convertir archivos de Word a PDF directamente desde WhatsApp. Lo que empezó como una idea simple se convirtió en una aventura épica (noches pensando en cómo resolver cada problema) a través de la nube de AWS. ¡Sigue leyendo para descubrir cómo funciona y cómo me estampé tantas veces con varias paredes(se pudo al final, chilllll)!

## ✨ ¿Qué Hace este bot?

Sencillo:
1.  Le envías un archivo `.docx` a un número de WhatsApp.
2.  El bot te responde al instante: "¡Recibido! Estoy en ello..." bla bla bla.
3.  Unos segundos después, te envía de vuelta el archivo convertido a `.pdf`. ¡Magia!

La meta era crear algo útil, pero sobre todo, aprender a construir una aplicación real, escalable y robusta en la nube.

## 💻 Mi Tech Stack

Aquí están las herramientas y tecnologías que usé para darle vida a este proyecto:

| Componente | Tecnología | ¿Por qué la elegí? |
| :--- | :--- | :--- |
| **Lenguaje** | Python 3 | Mi lenguaje principal. Es versátil y tiene librerías geniales como Boto3. |
| **Mensajería** | Twilio API for WhatsApp | Una forma súper fácil de conectar mi código con WhatsApp. |
| **Cloud** | Amazon Web Services (AWS) | Quería aprender a usar las herramientas que usan los profesionales. |
| **API** | AWS API Gateway | Para crear un endpoint público y seguro que Twilio pudiera llamar. |
| **Receptor** | AWS Lambda | Perfecto para una función rápida: recibir, validar y pasar la posta. |
| **Cola de Trabajos**| Amazon SQS | ¡El pegamento del sistema! Para que el bot no se colapse si muchos lo usan a la vez. |
| **Almacenamiento**| Amazon S3 | Un lugar simple y barato para guardar los archivos temporalmente. |
| **Servidor**| Amazon EC2 (`t2.micro`)| Un pequeño pero poderoso servidor virtual para hacer el trabajo pesado (la conversión). |
| **Conversión** | LibreOffice (headless) | Un motor de conversión open-source y súper potente. |

---

## 💡 El Viaje del Desarrollo: Mi Aventura usando por primera vez AWS

Construir esto fue un proceso de prueba y error. Cada obstáculo fue una lección increíble. Aquí está la historia de cómo la arquitectura evolucionó.

### Intento #1: "¡Hagámoslo todo con Lambda!" (La idea Serverless)

Mi primer instinto fue ser 100% "serverless". Pensé: "Una función Lambda que haga todo, ¡qué fácil!".

- **El Plan:** Empaquetar un convertidor como `Pandoc` dentro de una Capa de Lambda.
- **El Muro:** Me topé de frente con el **límite de 250 MB de las capas de Lambda**. Los binarios que necesitaba eran enormes y simplemente no cabían. Fue mi primera gran lección de "no todo cabe en serverless".

> **Lo que aprendí:** Lambda es increíble para tareas rápidas, pero para "trabajo pesado" con dependencias grandes, hay que pensar diferente.

### Intento #2: "¡Docker al Rescate!" (O eso creía...)

Mi siguiente idea fue usar Docker para empaquetar todo en un contenedor, ya que Lambda permite imágenes de hasta 10 GB.

- **El Plan:** Un `Dockerfile` que instalara todo con `yum` sobre una imagen de Amazon Linux.
- **El Laberinto:** Esto se convirtió en una pesadilla de depuración. La imagen base de Lambda es tan minimalista que `yum` fallaba constantemente por falta de espacio, repositorios rotos o dependencias no encontradas. Incluso intentando una construcción multi-etapa, me encontré con problemas de incompatibilidad binaria (`exit status 127`).

> **Lo que aprendí:** Solo porque *puedes* meter algo en un contenedor no significa que vaya a funcionar en cualquier entorno. El runtime de Lambda es un ecosistema muy específico.

### Intento #3: La Arquitectura Final

Después de luchar con los límites de Lambda, me di cuenta de que estaba forzando la herramienta equivocada para el trabajo. La solución fue separar las responsabilidades.

- **El Plan Ganador:**
    1.  **Lambda hace lo que mejor sabe hacer:** Recibir la solicitud web, responder al instante y poner un "trabajo" en una cola SQS. Rápido y eficiente.
    2.  **Un worker EC2 hace el trabajo sucio:** Un pequeño servidor Ubuntu se dedica a una sola cosa: escuchar la cola, tomar los trabajos y ejecutar la conversión con LibreOffice (que se instala con un simple `apt-get install`).
    3.  **SQS es el héroe silencioso:** Actúa como un intermediario, asegurando que ningún trabajo se pierda y que el sistema no se sobrecargue.

- **El Resultado:** Una arquitectura híbrida, robusta y escalable que usa cada servicio de AWS para lo que fue diseñado.

> **La gran lección:** La mejor arquitectura no es la más "pura", sino la más práctica. Entender las fortalezas y debilidades de cada herramienta es clave para diseñar sistemas que realmente funcionen.

## 🚀 ¿Cómo Ponerlo en Marcha?

Si quieres replicar este proyecto, aquí tienes la guía rápida:

1.  **Configura tu Nube:** Despliega la infraestructura en AWS (S3, SQS, EC2, Lambda, IAM Roles).
2.  **Prepara el Servidor (EC2):** Instala LibreOffice y Python, clona este repo, crea un `venv`, instala las dependencias (`pip install`) y configura el `worker.py` como un servicio `systemd`.
3.  **Despliega la Función (Lambda):** Crea un paquete `.zip` con el código y las dependencias, súbelo a Lambda y configura las variables de entorno.
4.  **Conecta Todo:** Crea un disparador de API Gateway para tu Lambda y pega la URL en el webhook de tu Sandbox de Twilio.

## 🔮 Próximos Pasos

¡Esto es solo el comienzo! Aquí hay algunas ideas para llevarlo al siguiente nivel:
- [ ] **Pasar a Producción:** Salir del Sandbox de Twilio con un número de teléfono real.
- [ ] **Automatizar Despliegues (CI/CD):** Crear un pipeline con GitHub Actions para que cada `git push` actualice la función Lambda.
- [ ] **Monitoreo:** Crear alarmas en CloudWatch que me avisen por email si el worker se detiene.
- [ ] **Soportar más formatos:** Añadir lógica para convertir `.pptx`, `.xlsx`, etc.
