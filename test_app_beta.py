from product.data.damodaran_data import get_industry_beta
import numpy as np
import pandas as pd

beta_data = get_industry_beta('Computer')
print(beta_data)
avg_beta = beta_data.get('average_beta')
print("avg_beta:", avg_beta, type(avg_beta))
print("bool(avg_beta):", bool(avg_beta))
print("not bool(avg_beta):", not bool(avg_beta))

if not beta_data or not beta_data.get('average_beta'):
    print("Warning branch triggered")
else:
    print("Else branch triggered")
