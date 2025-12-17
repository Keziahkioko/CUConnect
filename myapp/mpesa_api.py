# myapp/mpesa_api.py

import base64
import requests
import datetime
from decouple import config

# --- Load Credentials from .env ---
MPESA_CONSUMER_KEY = config('MPESA_CONSUMER_KEY')
MPESA_CONSUMER_SECRET = config('MPESA_CONSUMER_SECRET')

# Sandbox URL for Authorization
AUTH_URL = 'https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials'


def get_mpesa_access_token():
    """
    Retrieves the required M-Pesa API Access Token.
    """
    try:
        # Concatenate key and secret, then encode to Base64
        credentials = f"{MPESA_CONSUMER_KEY}:{MPESA_CONSUMER_SECRET}"
        encoded_credentials = base64.b64encode(credentials.encode()).decode('utf-8')

        headers = {
            'Authorization': f'Basic {encoded_credentials}'
        }

        # Make the request to the M-Pesa API
        response = requests.get(AUTH_URL, headers=headers)

        # Check for successful response (e.g., status 200)
        response.raise_for_status()

        # Parse and return the access token
        result = response.json()
        return result.get('access_token')

    except requests.exceptions.RequestException as e:
        print(f"Error retrieving M-Pesa Access Token: {e}")
        return None


# myapp/mpesa_api.py (continued)

# --- M-Pesa STK Push Credentials & URLs ---
MPESA_SHORTCODE = config('MPESA_SHORTCODE')
MPESA_PASSKEY = config('MPESA_PASSKEY')
STK_PUSH_URL = 'https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest'

# IMPORTANT: Replace YOUR_DOMAIN below with your actual public domain or ngrok URL.
# Safaricom MUST be able to reach this endpoint!
CALLBACK_URL = "https://a4771723d249.ngrok-free.app/api/mpesa/callback/"


def initiate_stk_push(phone_number, amount, account_reference, transaction_desc):
    """
    Initiates an M-Pesa STK Push request to the user's phone.
    """
    token = get_mpesa_access_token()
    if not token:
        return {'ResponseCode': '1', 'errorMessage': 'Failed to get M-Pesa access token'}

    # 1. Generate Timestamp
    timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')

    # 2. Generate Password (security credentials)
    data_to_encode = f"{MPESA_SHORTCODE}{MPESA_PASSKEY}{timestamp}"
    password = base64.b64encode(data_to_encode.encode()).decode('utf-8')

    # 3. Format Phone Number (convert 07... to 2547...)
    phone_number = phone_number.strip().replace('+', '')
    if phone_number.startswith('0'):
        phone_number = '254' + phone_number[1:]
    elif phone_number.startswith('7') and len(phone_number) == 9:
        phone_number = '254' + phone_number

    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

    payload = {
        "BusinessShortCode": MPESA_SHORTCODE,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": amount,
        "PartyA": phone_number,
        "PartyB": MPESA_SHORTCODE,
        "PhoneNumber": phone_number,
        "CallBackURL": CALLBACK_URL,
        "AccountReference": account_reference,  # Unique reference, e.g., User ID
        "TransactionDesc": transaction_desc
    }

    try:
        response = requests.post(STK_PUSH_URL, json=payload, headers=headers)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        # Return a dictionary format similar to the M-Pesa error structure
        return {'ResponseCode': '1', 'errorMessage': f'STK Push connection failed: {e}'}