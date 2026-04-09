import pandas as pd
from product.data.damodaran_data import get_damodaran_industry_data

betas = get_damodaran_industry_data('betas')
print("Original cols:", betas.columns.tolist())
betas.columns = betas.columns.str.strip().str.lower().str.replace(' ', '_')
print("Normalized cols:", betas.columns.tolist())
