import numpy as np
import pandas as pd
from custom_rule import RulePerformancePlotter
#Example usage (to be run in environment with pandas, altair, numpy):
np.random.seed(42)
date_range = pd.date_range(start='2025-01-01', periods=12, freq='ME').astype(str)
data = pd.DataFrame({'date': np.tile(date_range, 1000), 
                     'val1': np.random.randint(0, 100, 12000), 
                     'val2': np.random.randint(0, 100, 12000), 
                     'target': np.random.binomial(1, 0.4, 12000)})
rule = 'val1 > 20 & val2 < 10'
plotter = RulePerformancePlotter(df=data, target='target', 
                                 rule_str=rule, x_col='date', 
                                 main_title='Rule Performance', 
                                 subtitle='30+ at MOB4', 
                                 x_lower_bound='Oct 2025', 
                                 x_upper_bound='Nov 2025', 
                                 parse_format="%b %Y", 
                                 axis_date_format="%m/%y")
plotter.create_plot()