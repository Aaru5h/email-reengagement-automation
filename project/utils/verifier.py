import pandas as pd
import requests
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def verify_emails(df: pd.DataFrame, zerobounce_api_key: str, email_column: str) -> pd.DataFrame:
    """
    Verifies emails using an external API like ZeroBounce.
    Adds a 'verification_status' column to the DataFrame.

    Args:
        df (pd.DataFrame): The DataFrame containing subscriber data.
        zerobounce_api_key (str): Your ZeroBounce API key.
        email_column (str): The name of the column containing email addresses.

    Returns:
        pd.DataFrame: The DataFrame with an added 'verification_status' column.
    """
    if email_column not in df.columns:
        logging.error(f"DataFrame must contain an '{email_column}' column for verification.")
        return df

    if not zerobounce_api_key or zerobounce_api_key == "your_zerobounce_api_key_here":
        logging.warning("ZeroBounce API key not provided or is a placeholder. Skipping email verification.")
        df['verification_status'] = 'skipped_no_api_key'
        return df

    verified_df = df.copy()
    verified_df['verification_status'] = 'unverified'
    verified_emails = []

    # ZeroBounce API endpoint
    api_url = "https://api.zerobounce.net/v2/validate"

    for index, row in verified_df.iterrows():
        email = row[email_column]
        try:
            params = {
                'api_key': zerobounce_api_key,
                'email': email
            }
            response = requests.get(api_url, params=params, timeout=10)
            response.raise_for_status()  # Raise an exception for HTTP errors
            data = response.json()

            # ZeroBounce status values: valid, invalid, catch-all, unknown, spamtrap, abuse, do_not_mail
            status = data.get('status', 'unknown')
            verified_emails.append(status)
            logging.debug(f"Email {email} verification status: {status}")

        except requests.exceptions.RequestException as e:
            logging.error(f"API request failed for email {email}: {e}")
            verified_emails.append('api_error')
        except Exception as e:
            logging.error(f"An unexpected error occurred during verification for email {email}: {e}")
            verified_emails.append('error')

    verified_df['verification_status'] = verified_emails
    logging.info("Email verification process completed.")
    return verified_df
