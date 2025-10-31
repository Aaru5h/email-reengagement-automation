import pandas as pd
import requests
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def upload_to_esp(df: pd.DataFrame, esp_api_key: str, esp_list_id: str, email_column: str) -> None:
    """
    Uploads cleaned and verified subscriber data to an Email Service Provider (ESP)
    like Mailchimp or Brevo via their API.

    This function currently includes a placeholder for Mailchimp integration.
    You will need to adapt this for your specific ESP (e.g., Brevo, Constant Contact).

    Args:
        df (pd.DataFrame): The DataFrame containing subscriber data.
        esp_api_key (str): The API key for your Email Service Provider.
        esp_list_id (str): The ID of the list in your ESP to upload subscribers to.
        email_column (str): The name of the column containing email addresses.
    """
    if email_column not in df.columns:
        logging.error(f"DataFrame must contain an '{email_column}' column for uploading to ESP.")
        return

    if not esp_api_key or esp_api_key == "your_esp_api_key_here":
        logging.warning("ESP API key not provided or is a placeholder. Skipping upload to ESP.")
        return

    if not esp_list_id or esp_list_id == "your_esp_list_id_here":
        logging.warning("ESP List ID not provided or is a placeholder. Skipping upload to ESP.")
        return

    # Filter for 'valid' or 'catch-all' emails if verification was performed
    if 'verification_status' in df.columns:
        upload_df = df[df['verification_status'].isin(['valid', 'catch-all'])].copy()
        logging.info(f"Filtered {len(upload_df)} emails for upload based on verification status.")
    else:
        upload_df = df.copy()
        logging.info(f"No 'verification_status' column found. Uploading all {len(upload_df)} emails.")

    if upload_df.empty:
        logging.info("No valid emails to upload to ESP.")
        return

    # --- Mailchimp Example (Adapt for your ESP) ---
    # Mailchimp API endpoint structure: https://<dc>.api.mailchimp.com/3.0/lists/<list_id>/members
    # 'dc' is the data center, e.g., us1, us2, eu. It's part of your API key (e.g., 'apikey-us1').
    try:
        dc = esp_api_key.split('-')[1]
        api_url = f"https://{dc}.api.mailchimp.com/3.0/lists/{esp_list_id}/members"
        headers = {
            "Authorization": f"apikey {esp_api_key}",
            "Content-Type": "application/json"
        }

        for index, row in upload_df.iterrows():
            email = row[email_column]
            # You might want to include other merge fields if available in your DataFrame
            member_data = {
                "email_address": email,
                "status": "subscribed" # or "pending" for double opt-in
            }
            try:
                response = requests.post(api_url, headers=headers, json=member_data, timeout=10)
                response.raise_for_status()
                logging.debug(f"Successfully uploaded {email} to ESP. Status: {response.status_code}")
            except requests.exceptions.HTTPError as http_err:
                if response.status_code == 400 and "Member Exists" in response.text:
                    logging.warning(f"Email {email} already exists in ESP list. Skipping.")
                else:
                    logging.error(f"HTTP error uploading {email} to ESP: {http_err} - {response.text}")
            except requests.exceptions.RequestException as req_err:
                logging.error(f"Request error uploading {email} to ESP: {req_err}")
            except Exception as e:
                logging.error(f"An unexpected error occurred while uploading {email} to ESP: {e}")

        logging.info(f"Attempted to upload {len(upload_df)} emails to ESP.")

    except IndexError:
        logging.error("Invalid Mailchimp API key format. Expected 'key-dc'. Please check your .env file.")
    except Exception as e:
        logging.error(f"An error occurred during ESP upload process: {e}")
