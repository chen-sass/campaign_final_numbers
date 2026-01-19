import duckdb
import os
import pandas as pd


def get_clean_path(data_dir, filename):
    # DuckDB prefers forward slashes
    path = os.path.join(data_dir, filename)
    return path.replace("\\", "/")


# Extract data from a CSV file filtered by month and year, if we want to do it from postgres sql we will do it here
def extract_data(
    filename,
    date_column,
    month,
    year,
    data_dir="data",
    date_format="%m/%d/%Y %H:%M",
    encoding="latin-1",
):
    """
    Extracts data from a CSV file filtered by month and year.
    Returns a pandas DataFrame.
    """
    con = duckdb.connect(database=":memory:")
    file_path = get_clean_path(data_dir, filename)
    print(f"--- Extracting from {filename} [Month: {month}, Year: {year}] ---")

    # Query: Read CSV with latin-1 encoding
    # We parse the date column using strptime.
    query = f"""
        SELECT *
        FROM read_csv('{file_path}', encoding='{encoding}', auto_detect=true, ignore_errors=true)
        WHERE month(strptime("{date_column}", '{date_format}')) = {month}
          AND year(strptime("{date_column}", '{date_format}')) = {year}
    """

    try:
        df = con.execute(query).fetchdf()
        print(f"Success! Extracted {len(df)} rows.")
        return df
    except Exception as e:
        print(f"Error extracting data: {e}")
        return pd.DataFrame()
