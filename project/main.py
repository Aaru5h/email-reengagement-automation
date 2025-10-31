import os
import logging
import argparse
from datetime import datetime
from dotenv import load_dotenv
import pandas as pd

from utils.cleaner import load_csv, clean_list
from utils.verifier import verify_emails
from utils.uploader import upload_to_esp
from utils.logger import log_results

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def find_most_recent_csv(directory: str) -> str | None:
    """
    Finds the most recently modified CSV file in the specified directory.

    Args:
        directory (str): The directory to search for CSV files.

    Returns:
        str | None: The path to the most recent CSV file, or None if no CSVs are found.
    """
    csv_files = [os.path.join(directory, f) for f in os.listdir(directory) if f.endswith('.csv')]
    if not csv_files:
        return None
    
    most_recent_csv = max(csv_files, key=os.path.getmtime)
    return most_recent_csv

def main():
    """
    Main entry point for the Ad Hoc List Cleaning and Re-Engagement Automation System.
    Loads configuration from .env, processes subscriber data, and orchestrates the workflow.
    Accepts an optional CSV file path as a command-line argument.
    """
    load_dotenv()

    parser = argparse.ArgumentParser(description="Automate cleaning and re-engagement of email subscribers.")
    parser.add_argument('--csv', type=str, help="Path to the input CSV file.")
    args = parser.parse_args()

    # Load configuration from .env
    email_column_name = os.getenv("EMAIL_COLUMN_NAME")
    esp_api_key = os.getenv("ESP_API_KEY")
    esp_list_id = os.getenv("ESP_LIST_ID")
    zerobounce_api_key = os.getenv("ZEROBOUNCE_API_KEY")
    output_log_csv_base_path = os.getenv("OUTPUT_LOG_CSV_PATH") # This will now be a base path

    if not all([email_column_name, esp_api_key, esp_list_id, zerobounce_api_key, output_log_csv_base_path]):
        logging.error("One or more environment variables are not set. Please check your .env file.")
        return

    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(script_dir) # Go up one level from 'project' directory (i.e., /Users/aarushgupta/Desktop/reengagement)
    input_dir = os.path.join(script_dir, "input") # New input directory within 'project'

    # Determine input CSV path
    input_csv_path = args.csv
    if not input_csv_path:
        logging.info(f"No CSV path provided. Searching for most recent CSV in {input_dir}")
        input_csv_path = find_most_recent_csv(input_dir)
        if not input_csv_path:
            logging.error(f"No CSV files found in {input_dir}. Please provide a CSV via --csv argument or place one in the /input folder.")
            return
        logging.info(f"Found most recent CSV: {input_csv_path}")
    else:
        # If a CSV path is provided, ensure it's an absolute path or relative to current working directory
        if not os.path.isabs(input_csv_path):
            input_csv_path = os.path.join(os.getcwd(), input_csv_path)
        logging.info(f"Using provided CSV: {input_csv_path}")

    # Generate timestamped output log path
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_filename = f"reengagement_results_{timestamp}.csv"
    
    # output_log_csv_base_path is like "logs/reengagement_results.csv", we need to replace the filename
    log_dir = os.path.dirname(os.path.join(script_dir, output_log_csv_base_path))
    output_log_csv_path = os.path.join(log_dir, log_filename)

    # Ensure the logs directory exists
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
        logging.info(f"Created log directory: {log_dir}")

    logging.info(f"Starting email list cleaning and re-engagement process for {input_csv_path}")

    try:
        # 1. Load CSV
        df = load_csv(input_csv_path)
        if df is None:
            logging.error("Failed to load CSV. Exiting.")
            return
        logging.info(f"Loaded {len(df)} subscribers from {input_csv_path}")

        # 2. Clean List
        cleaned_df = clean_list(df, email_column_name)
        logging.info(f"Cleaned list: {len(df) - len(cleaned_df)} duplicates/invalid/role-based emails removed.")

        # 3. Verify Emails
        verified_df = verify_emails(cleaned_df, zerobounce_api_key, email_column_name)
        logging.info(f"Verified {len(verified_df)} emails using ZeroBounce.")

        # 4. Upload to ESP
        upload_to_esp(verified_df, esp_api_key, esp_list_id, email_column_name)
        logging.info(f"Uploaded {len(verified_df)} emails to ESP.")

        # 5. Log Results
        log_results(verified_df, output_log_csv_path)
        logging.info(f"Logged results to {output_log_csv_path}")

        logging.info("Email list cleaning and re-engagement process completed successfully.")

    except Exception as e:
        logging.error(f"An error occurred during the workflow: {e}", exc_info=True)

if __name__ == "__main__":
    main()
