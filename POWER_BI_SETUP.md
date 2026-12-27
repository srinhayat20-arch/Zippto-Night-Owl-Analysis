# Power BI dashboard without MySQL

1. Extract the ZIP. Extract data/orders_clean.csv.gz using 7-Zip to get orders_clean.csv, or use Power BI Get Data > Parquet if your desktop installation supports local Parquet. With Python: `python -c "import gzip,shutil; shutil.copyfileobj(gzip.open('data/orders_clean.csv.gz','rb'),open('data/orders_clean.csv','wb'))"`
2. Home > Get data > Text/CSV > orders_clean.csv > Transform Data. Rename query to **orders_clean**.
3. Set date to Date, created_at_ist to Date/Time, week/hour/on_time/since_launch to Whole Number, monetary columns to Decimal Number, IDs and grouping fields to Text. Use decimal number for delivered_minutes.
4. Close & Apply. Create the following measures (Modeling > New measure, one at a time):

```DAX
Orders = COUNTROWS(orders_clean)
Gross GMV = SUM(orders_clean[gmv])
Net GMV = SUM(orders_clean[net_gmv])
AOV = DIVIDE([Gross GMV], [Orders])
Margin = SUM(orders_clean[margin])
Margin per Order = DIVIDE([Margin], [Orders])
On Time % = AVERAGE(orders_clean[on_time])
Refund Rate = DIVIDE(SUM(orders_clean[refund_amount]), [Gross GMV])
Customers = DISTINCTCOUNT(orders_clean[customer_id])
Repeat Customers = COUNTROWS(FILTER(VALUES(orders_clean[customer_id]), CALCULATE(COUNTROWS(orders_clean)) >= 2))
Repeat Rate = DIVIDE([Repeat Customers], [Customers])
Night Orders = CALCULATE([Orders], orders_clean[hour_band] = "Night")
Night Share = DIVIDE([Night Orders], CALCULATE([Orders], REMOVEFILTERS(orders_clean[hour_band])))
Net Revenue = SUM(orders_clean[net_revenue])
Rider Cost = SUM(orders_clean[rider_cost_per_order])
Packaging Cost = SUM(orders_clean[packaging_cost])
Night Store Cost = SUM(orders_clean[night_store_cost])
```

Format percentage measures as percentage; monetary measures as INR. Repeat Rate is calculated within current filter context; filter only Night and weeks 9–16 to reproduce Q8. Set page filter since_launch=1 for post-launch results.
5. Add four slicers: city, hour_band, week, experiment_group; add Cards for Orders, Gross GMV, AOV, Margin per Order, Repeat Rate, On Time %. Add clustered column chart city + hour_band + Margin per Order. Add line chart week + hour_band + Orders. Create city > store_id > date drill-down using the visual's hierarchy. Add table of cost measures.
6. Save as .pbix. On the experiment page use results/experiment_metrics.csv and weekly_experiment.csv as separate imported tables; use the full experiment denominators, not active buyers. Do not relate aggregate tables directly to order rows. Keep results as full post-launch reference.
7. For public submission you must have a no-login URL. If your account does not allow public Power BI publishing, use the provided Streamlit app. Do not publish non-public data without authorization.
