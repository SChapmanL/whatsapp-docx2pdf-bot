import os
import boto3
import json
import subprocess
import time
from twilio.rest import Client

try:
    ACCOUNT_SID = os.environ['TWILIO_ACCOUNT_SID']
    AUTH_TOKEN = os.environ['TWILIO_AUTH_TOKEN']
    S3_BUCKET = os.environ['S3_BUCKET']
    SQS_QUEUE_URL = os.environ['SQS_QUEUE_URL']
    AWS_REGION = os.environ['AWS_REGION']
except KeyError as e:
    print(f"Error: La variable de entorno {e} no está configurada. Por favor, configúrala y vuelve a intentarlo.")
    exit(1)

s3 = boto3.client('s3', region_name=AWS_REGION)
sqs = boto3.client('sqs', region_name=AWS_REGION)
twilio_client = Client(ACCOUNT_SID, AUTH_TOKEN)


def convert_file(docx_key, pdf_key):
    """
    Descarga un archivo .docx de S3, lo convierte a .pdf usando LibreOffice,
    y sube el resultado de vuelta a S3.
    """
    docx_path = f"/tmp/{os.path.basename(docx_key)}"
    output_dir = "/tmp"
    pdf_path_local = docx_path.replace('.docx', '.pdf')
    
    try:
        print(f"Descargando {docx_key} de S3...")
        s3.download_file(S3_BUCKET, docx_key, docx_path)
        
        print("Iniciando conversión a PDF...")
        command = ['libreoffice', '--headless', '--convert-to', 'pdf', '--outdir', output_dir, docx_path]
        subprocess.run(command, check=True, timeout=120)
        print(f"Conversión exitosa. PDF creado en: {pdf_path_local}")
        
        print(f"Subiendo {pdf_key} a S3...")
        s3.upload_file(
            pdf_path_local,
            S3_BUCKET,
            pdf_key,
            ExtraArgs={'ContentType': 'application/pdf'}
        )
        print("Subida a S3 completada.")
        
    finally:
        print("Limpiando archivos temporales...")
        if os.path.exists(docx_path):
            os.remove(docx_path)
        if os.path.exists(pdf_path_local):
            os.remove(pdf_path_local)

def main():
    """
    Bucle principal del worker. Escucha continuamente la cola SQS en busca de nuevos trabajos.
    """
    print("✅ Worker iniciado. Esperando trabajos de conversión...")
    while True:
        try:
            response = sqs.receive_message(
                QueueUrl=SQS_QUEUE_URL,
                MaxNumberOfMessages=1,
                WaitTimeSeconds=20, # Long polling
                VisibilityTimeout=300
            )
            
            if 'Messages' in response:
                message = response['Messages'][0]
                receipt_handle = message['ReceiptHandle']
                
                try:
                    body = json.loads(message['Body'])
                    msg_from = body['msg_from']
                    docx_key = body['docx_key']
                    pdf_key = docx_key.replace('.docx', '.pdf').replace('originals/', 'converted/')
                    
                    print(f"\n--- Nuevo Trabajo Recibido para {msg_from} ---")
                    
                    convert_file(docx_key, pdf_key)
                    
                    pdf_presigned_url = s3.generate_presigned_url(
                        'get_object',
                        Params={'Bucket': S3_BUCKET, 'Key': pdf_key},
                        ExpiresIn=3600
                    )
                    
                    print(f"Enviando PDF a {msg_from}...")
                    twilio_client.messages.create(
                        body="✅ ¡Tu PDF está listo! Aquí lo tienes.",
                        from_="whatsapp:+14155238886",
                        to=msg_from,
                        media_url=[pdf_presigned_url]
                    )
                    
                    sqs.delete_message(QueueUrl=SQS_QUEUE_URL, ReceiptHandle=receipt_handle)
                    print("--- Trabajo completado con éxito. Esperando el siguiente... ---")
                    
                except Exception as e:
                    print(f"❌ ERROR procesando el trabajo: {e}")
                    print("El mensaje no será borrado de la cola para un posible reintento.")
            
        except Exception as e:
            print(f"❌ ERROR en el bucle principal del worker: {e}")
            time.sleep(10)

if __name__ == "__main__":
    main()
