"""
Download Damodaran's industry data for valuation inputs.
"""

import pandas as pd

def get_damodaran_industry_data(data_type: str = 'betas') -> pd.DataFrame:
    """
    Fetch Damodaran's industry data from his website.

    Args:
        data_type: 'betas', 'wacc', or 'margins'

    Returns:
        DataFrame with industry data
    """
    base_url = "https://pages.stern.nyu.edu/~adamodar/pc/datasets/"

    urls = {
        'betas': f"{base_url}betas.xls",
        'wacc': f"{base_url}wacc.xls",
        'margins': f"{base_url}margin.xls",
        'capex': f"{base_url}capex.xls"
    }

    url = urls.get(data_type)
    if not url:
        raise ValueError(f"Unknown data type: {data_type}")

    # Read Excel file from URL
    df = pd.read_excel(url, engine='xlrd', sheet_name='Industry Averages')

    # 1. Drop completely empty rows
    df = df.dropna(how='all')

    # 2. Detect the real header row by finding a row that contains the word "Industry Name"
    header_idx = None
    for idx, row in df.iterrows():
        if any('industry name' in str(val).lower() for val in row.values):
            header_idx = idx
            break

    if header_idx is not None:
        # 3. Reassign dataframe columns using that row
        df.columns = df.loc[header_idx]
        # 4. Drop all rows above it and including header
        df = df.iloc[header_idx + 1:]
        # 5. Reset index
        df = df.reset_index(drop=True)

    # Normalize column names
    df.columns = (
        df.columns
          .astype(str)
          .str.strip()
          .str.lower()
          .str.replace(' ', '_')
    )
    
    # Ensure one column contains "industry"
    industry_col = next((col for col in df.columns if 'industry' in col), None)

    return df


def get_industry_beta(industry_name: str) -> dict:
    """
    Get beta data for a specific industry.

    Args:
        industry_name: Industry name (e.g., 'Computer Services')

    Returns:
        Dictionary with unlevered beta, D/E ratio, tax rate
    """
    betas = get_damodaran_industry_data('betas')

    # Detect industry column dynamically
    industry_col = next((col for col in betas.columns if 'industry' in col), None)

    if not industry_col:
        return None

    # Normalize names for matching
    target_industry = str(industry_name).strip().lower()
    
    # Ensure dataset industry column is lowercase
    betas[industry_col] = betas[industry_col].astype(str).str.lower()

    # Stage A: Direct contains match
    matches = betas[betas[industry_col].fillna('').str.contains(target_industry, regex=False)]

    if matches.empty:
        # Stage B: Partial word match
        target_words = set(target_industry.split())
        
        def word_match(val):
            val_str = str(val)
            return any(word in val_str for word in target_words)
            
        matches = betas[betas[industry_col].apply(word_match)]

    if matches.empty:
        print("Available industries sample:", betas[industry_col].head(20).tolist())
        return None

    row = matches.iloc[0]
    print("Matched Industry:", row[industry_col])

    return {
        'industry': row[industry_col],
        'num_firms': row.get('number_of_firms', 'N/A'),
        'average_beta': row.get('beta', None),
        'average_de_ratio': row.get('d/e_ratio', None),
        'average_tax_rate': row.get('effective_tax_rate', None)
    }


# Example usage
if __name__ == "__main__":
    # Get beta for technology sector
    tech_beta = get_industry_beta('Software')
    print("Software Industry Beta Data:")
    for key, value in tech_beta.items():
        print(f"  {key}: {value}")
