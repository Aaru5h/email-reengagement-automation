import pandas as pd
import re
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def load_csv(file_path: str) -> pd.DataFrame | None:
    """
    Loads subscriber data from a CSV file into a pandas DataFrame.

    Args:
        file_path (str): The path to the CSV file.

    Returns:
        pd.DataFrame | None: A DataFrame containing the subscriber data, or None if an error occurs.
    """
    try:
        df = pd.read_csv(file_path)
        logging.info(f"Successfully loaded CSV from {file_path}")
        return df
    except FileNotFoundError:
        logging.error(f"Error: CSV file not found at {file_path}")
        return None
    except pd.errors.EmptyDataError:
        logging.error(f"Error: CSV file at {file_path} is empty.")
        return None
    except Exception as e:
        logging.error(f"An unexpected error occurred while loading CSV from {file_path}: {e}")
        return None

def clean_list(df: pd.DataFrame, email_column: str) -> pd.DataFrame:
    """
    Cleans the subscriber list by removing duplicates, invalid, and role-based emails.

    Args:
        df (pd.DataFrame): The DataFrame containing subscriber data.
        email_column (str): The name of the column containing email addresses.

    Returns:
        pd.DataFrame: A new DataFrame with cleaned subscriber data.
    """
    if email_column not in df.columns:
        logging.error(f"DataFrame must contain an '{email_column}' column for cleaning.")
        return pd.DataFrame()

    initial_count = len(df)
    cleaned_df = df.copy()

    # Remove duplicates
    cleaned_df.drop_duplicates(subset=[email_column], inplace=True)
    duplicates_removed = initial_count - len(cleaned_df)
    logging.info(f"Removed {duplicates_removed} duplicate emails.")

    # Remove invalid emails (basic regex validation)
    email_regex = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    valid_emails_mask = cleaned_df[email_column].apply(lambda x: bool(re.match(email_regex, str(x))))
    invalid_emails_removed = len(cleaned_df) - valid_emails_mask.sum()
    cleaned_df = cleaned_df[valid_emails_mask]
    logging.info(f"Removed {invalid_emails_removed} invalid format emails.")

    # Remove role-based emails (e.g., admin@, support@)
    role_based_patterns = ['^admin@', '^support@', '^info@', '^sales@', '^hello@', '^noreply@']
    role_based_mask = cleaned_df[email_column].apply(lambda x: any(re.match(pattern, str(x)) for pattern in role_based_patterns))
    role_based_emails_removed = role_based_mask.sum()
    cleaned_df = cleaned_df[~role_based_mask]
    logging.info(f"Removed {role_based_emails_removed} role-based emails.")

    logging.info(f"Cleaned list size: {len(cleaned_df)} subscribers remaining.")
    return cleaned_df
