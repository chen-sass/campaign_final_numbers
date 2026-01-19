from extract import extract_data
import pandas as pd
import os


# Column Constants
COL_AD_ID = "Ad ID"
COL_INSTALL_TIME = "Install Time"
COL_PARTNER = "Partner"
COL_COUNTRY_CODE = "Country Code"
COL_EVENT_NAME = "Event Name"
COL_EVENT_TIME = "Event Time"

# Calculated Column Constants
COL_NUM_INSTALLS = "Num Installs"
COL_NUM_FTBS = "Num FTBs"
COL_PARTNER_NAME = "Partner Name"
COL_COUNTRY_CODE_HEADER = "Country Code"
COL_PROFIT = "Profit"
COL_CONVERSION_RATE = "Conversion Rate"
COL_PAID_EVENTS_RATIO = "Paid Events to Install Ratio"

# Values
VAL_FTB = "FTB"
VAL_COERCE = "coerce"
VAL_INNER = "inner"

# Files
FILE_IN_APP_EVENTS = "In-App Events (1).csv"
FILE_INSTALLS = "Installs.csv"
FILE_OUTPUT_SUMMARY = "results/campaign_summary.csv"
FILE_OUTPUT_DETAILS = "results/campaign_details.csv"


def clean_installs(installs_df):
    """
    Cleans the installs DataFrame by dropping rows without Ad ID
    and converting Install Time to datetime.
    """
    # Ensure we have Ad IDs
    installs_df = installs_df.dropna(subset=[COL_AD_ID]).copy()

    # Ensure datetime format
    installs_df[COL_INSTALL_TIME] = pd.to_datetime(
        installs_df[COL_INSTALL_TIME], errors=VAL_COERCE
    )
    return installs_df


def filter_ftbs(events_df):
    """
    Filters events for First Time Buyers (FTB) and ensures datetime format.
    """
    # Assuming 'FTB' is the event name for First Time Buyer
    ftb_events = events_df[events_df[COL_EVENT_NAME] == VAL_FTB].copy()
    ftb_events[COL_INSTALL_TIME] = pd.to_datetime(
        ftb_events[COL_INSTALL_TIME], errors=VAL_COERCE
    )
    return ftb_events


def merge_ftbs_with_source(ftb_events, installs_df):
    """
    Merges FTB events with user acquisition source info (Partner, Country)
    from the installs DataFrame based on Ad ID and Install Time.
    """
    # We attribute FTBs to the Partner and Country from the original Install
    # Select key columns from Installs to map Ad ID -> Partner/Country
    install_keys = installs_df[
        [COL_AD_ID, COL_INSTALL_TIME, COL_PARTNER, COL_COUNTRY_CODE]
    ].copy()

    # Inner join on Ad ID and Install Time to find confirmed FTBs for these installs
    ftb_merged = pd.merge(
        ftb_events[[COL_AD_ID, COL_INSTALL_TIME]],
        install_keys,
        on=[COL_AD_ID, COL_INSTALL_TIME],
        how=VAL_INNER,
    )
    return ftb_merged


def calculate_metrics_per_partner(installs_df, ftb_merged, ftb_value, install_cost):
    """
    Calculates installs, FTBs, and profit for each partner.
    Returns a dictionary of DataFrames keyed by partner name.
    """
    # 4. Group Data
    # Count installs per Partner & Country
    # Index: [Partner, Country Code]
    installs_grouped = (
        installs_df.groupby([COL_PARTNER, COL_COUNTRY_CODE])
        .size()
        .rename(COL_NUM_INSTALLS)
    )

    # Count FTBs per Partner & Country
    ftbs_grouped = (
        ftb_merged.groupby([COL_PARTNER, COL_COUNTRY_CODE]).size().rename(COL_NUM_FTBS)
    )

    # 5. Create DataFrame for each Partner
    unique_partners = installs_df[COL_PARTNER].dropna().unique()

    partner_dfs = {}

    print(f"\n--- Processing {len(unique_partners)} Partners ---")

    for partner in unique_partners:
        # Extract Series for this partner (Index: Country Code)

        # Filter Installs for this partner
        if partner in installs_grouped.index.get_level_values(0):
            p_installs = installs_grouped.xs(partner, level=COL_PARTNER)
        else:
            p_installs = pd.Series(dtype=int)

        # Filter FTBs for this partner
        if partner in ftbs_grouped.index.get_level_values(0):
            p_ftbs = ftbs_grouped.xs(partner, level=COL_PARTNER)
        else:
            p_ftbs = pd.Series(dtype=int)

        # Merge them into a single DF based on Country Code
        df_partner = pd.DataFrame({COL_NUM_INSTALLS: p_installs, COL_NUM_FTBS: p_ftbs})

        # Fill missing values (NaN) with 0 since indices might not overlap exactly
        df_partner = df_partner.fillna(0).astype(int)

        # Reset index so Country Code becomes a column
        df_partner.index.name = COL_COUNTRY_CODE_HEADER
        df_partner = df_partner.reset_index()

        # Add Partner Name
        df_partner.insert(0, COL_PARTNER_NAME, partner)

        # Calculate Profit
        # Profit = (ftb * ftb_value) - (install * install_cost)
        df_partner[COL_PROFIT] = (df_partner[COL_NUM_FTBS] * ftb_value) - (
            df_partner[COL_NUM_INSTALLS] * install_cost
        )

        # Select columns in requested order
        # column names: 1. partner name, 2. country code, 3. num of installs, 4. num of ftbs, 5 profit
        df_partner = df_partner[
            [
                COL_PARTNER_NAME,
                COL_COUNTRY_CODE_HEADER,
                COL_NUM_INSTALLS,
                COL_NUM_FTBS,
                COL_PROFIT,
            ]
        ]

        # Store
        partner_dfs[partner] = df_partner

    return partner_dfs


def calculate_partner_summary(installs_df, ftb_merged):
    """
    Calculates summary metrics for each partner:
    - Conversion Rate (Installs / 100,000 clicks)
    - Paid Events to Install Ratio (FTBs / Installs)
    """
    print("\n--- Partner Summary Table ---")

    # Group by Partner
    installs_by_partner = (
        installs_df.groupby(COL_PARTNER).size().rename(COL_NUM_INSTALLS)
    )
    ftbs_by_partner = ftb_merged.groupby(COL_PARTNER).size().rename(COL_NUM_FTBS)

    # Combine (outer join to include partners with 0 installs or 0 ftbs if any,
    # though 0 installs is unlikely if they exist in installs_df)
    summary_df = (
        pd.DataFrame(
            {COL_NUM_INSTALLS: installs_by_partner, COL_NUM_FTBS: ftbs_by_partner}
        )
        .fillna(0)
        .astype(int)
    )

    # Constants
    clicks_cap = 100000

    # Calculate Ratios
    # Conversion Rate = Installs / Clicks
    summary_df[COL_CONVERSION_RATE] = (summary_df[COL_NUM_INSTALLS] / clicks_cap) * 100

    # Paid Events (FTB) to Install Ratio = FTBs / Installs
    summary_df[COL_PAID_EVENTS_RATIO] = (
        summary_df[COL_NUM_FTBS] / summary_df[COL_NUM_INSTALLS]
    ) * 100

    # Handle division by zero
    summary_df[COL_PAID_EVENTS_RATIO] = summary_df[COL_PAID_EVENTS_RATIO].fillna(0)

    # Display
    # Format for printing with %
    print_df = summary_df[[COL_CONVERSION_RATE, COL_PAID_EVENTS_RATIO]].copy()
    print_df[COL_CONVERSION_RATE] = print_df[COL_CONVERSION_RATE].map("{:.2f}%".format)
    print_df[COL_PAID_EVENTS_RATIO] = print_df[COL_PAID_EVENTS_RATIO].map(
        "{:.2f}%".format
    )
    print(print_df)
    return summary_df


def main():

    # Target month
    month = 7
    year = 2025

    # Financials
    ftb_value = 10  # $
    install_cost = 1  # $

    print(f"--- Loading Data for {month}/{year} ---")
    events_df = extract_data(FILE_IN_APP_EVENTS, COL_EVENT_TIME, month, year)
    installs_df = extract_data(FILE_INSTALLS, COL_EVENT_TIME, month, year)

    # 1. Clean Installs
    installs_df = clean_installs(installs_df)

    # 2. Filter FTBs and Format
    ftb_events = filter_ftbs(events_df)

    # 3. Merge FTBs with Install Source info
    ftb_merged = merge_ftbs_with_source(ftb_events, installs_df)

    # 4. Group Data and Calculate Metrics
    partner_dfs = calculate_metrics_per_partner(
        installs_df, ftb_merged, ftb_value, install_cost
    )

    # Output result (first few rows)
    for partner, df_partner in partner_dfs.items():
        print(f"\n--- Partner: {partner} ---")
        print(df_partner.head())

    # 5. Partner Summary
    summary_df = calculate_partner_summary(installs_df, ftb_merged)

    # 6. Save Results
    print("\n--- Saving Results ---")
    os.makedirs("results", exist_ok=True)
    summary_df.to_csv(FILE_OUTPUT_SUMMARY)
    print(f"Summary saved to {FILE_OUTPUT_SUMMARY}")

    if partner_dfs:
        all_partners_df = pd.concat(partner_dfs.values(), ignore_index=True)
        all_partners_df.to_csv(FILE_OUTPUT_DETAILS, index=False)
        print(f"Detailed results saved to {FILE_OUTPUT_DETAILS}")
    else:
        print("No partner data to save.")


if __name__ == "__main__":
    main()
