# Campaign Final Numbers

This project processes In-App Events and Installs data to calculate campaign performance metrics per partner, including installs, First Time Buyers (FTBs), profit, and conversion ratios.

## Overview

The scripts extract data from CSV files, clean and merge the datasets, and calculate key performance indicators (KPIs) such as:
- Number of Installs
- Number of FTBs
- Profit ((FTB * Value) - (Installs * Cost))
- Conversion Rate (Installs / Clicks)
- Paid Events to Install Ratio

## Project Structure

- `campaign_final_numbers.py`: Main script performing data processing, calculation, and reporting.
- `extract.py`: Helper module for extracting data from CSV files using DuckDB.
- `data/`: Directory containing input CSV files:
    - `Installs.csv`
    - `In-App Events (1).csv`
- `results/`: Directory where output CSV files are saved:
    - `campaign_summary.csv`: Summary metrics per partner.
    - `campaign_details.csv`: Detailed metrics per partner and country.

## Setup

1. **Prerequisites**: Python 3.x installed.
2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run the main script:

```bash
python campaign_final_numbers.py
```

The script will:
1. Load data for the configured month/year.
2. clean and filter the data.
3. Calculate metrics.
4. Print summary tables to the console.
5. Save results to the `results/` directory.

## Configuration

You can modify the `main()` function in `campaign_final_numbers.py` to change:
- Target Month/Year (`month`, `year`)
- Financial constants (`ftb_value`, `install_cost`)
