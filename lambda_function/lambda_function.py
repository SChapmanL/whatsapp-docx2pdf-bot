import os
import boto3
import json
import requests
from urllib.parse import parse_qs
import base64
from twilio.rest import Client

s3 = boto3.client('s3')
sqs = boto3.client('sqs')
twilio_client = Client(os.environ['TWILIO_ACCOUNT_SID'], os.environ['TWILIO_AUTH_TOKEN'])

def lambda_handler(event, context):
    try:
        body_str = base64.b64decode(event.get('body', '')).decode('utf-8')
        parsed_body = parse_qs(body_str)
        msg_from = parsed_body.get('From', [None])[0]
        media_url = parsed_body.get('MediaUrl0', [None])[0]
        
        docx_response = requests.get(
            media_url, auth=(os.environ['TWILIO_ACCOUNT_SID'], os.environ['TWILIO_AUTH_TOKEN'])
        )
        docx_response.raise_for_status()
        
        docx_key = f"originals/{msg_from.split(':')[1]}_{context.aws_request_id}.docx"
        s3.put_object(Body=docx_response.content, Bucket=os.environ['S3_BUCKET'], Key=docx_key)
        
        message_body = json.dumps({
            'msg_from': msg_from,
            'docx_key': docx_key
        })
        sqs.send_message(
            QueueUrl=os.environ['SQS_QUEUE_URL'],
            MessageBody=message_body
        )
        
        twilio_client.messages.create(
            body="✅ ¡Recibí tu documento! Lo estoy convirtiendo a PDF ahora mismo. Te lo enviaré en un momento.",
            from_="whatsapp:+14155238886",
            to=msg_from
        )
        
    except Exception as e:
        print(f"Ocurrió un error en la función Lambda: {str(e)}"
        
    return {'statusCode': 200}
