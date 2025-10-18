from data_preprocessing import load_and_preprocess_excel
import pandas as pd
if __name__ == "__main__":
    # Show all rows and columns
    pd.set_option('display.max_rows', None)
    pd.set_option('display.max_columns', None)
    nodes_df, persons_df, vehicles, df_persons, agg_persons, bad_pairs = load_and_preprocess_excel("AVT_POC_DummyData.xlsx")
    print(agg_persons)
    # print(f"Loaded {len(df_persons)} person records and {len(agg_persons)} aggregated pairs.")