-- Q1: Delivered order count, full 16 weeks
select count(*) as delivered_orders from orders_clean;
-- Q2: Ranked net GMV since launch
select city, round(sum(net_gmv),2) as net_gmv,
       rank() over (order by sum(net_gmv) desc) as city_rank
from orders_clean where since_launch=1 group by city order by city_rank;
-- Q3: Night share
select round(100.0*sum(case when hour_band='Night' then 1 else 0 end)/count(*),4) as night_share_pct
from orders_clean where since_launch=1;
-- Q4: Gross AOV
select hour_band,round(avg(gmv),2) as aov from orders_clean
where since_launch=1 group by hour_band;
-- Q5: On-time percent
select hour_band,round(100.0*avg(on_time),4) as on_time_pct
from orders_clean where since_launch=1 group by hour_band;
-- Q6: Contribution per order includes scheduled store-nights via allocated cost
select hour_band,round(sum(net_revenue-rider_cost_per_order-packaging_cost-night_store_cost)/count(*),2) as margin_per_order
from orders_clean where since_launch=1 group by hour_band;
-- Q7: Lowest night margin city
select city,round(avg(margin),2) as margin_per_order
from orders_clean where since_launch=1 and hour_band='Night'
group by city order by avg(margin) asc limit 1;
-- Q8: Night repeat rate
with night_users as (
 select customer_id,count(*) as orders from orders_clean
 where since_launch=1 and hour_band='Night' group by customer_id
)
select round(100.0*sum(case when orders>=2 then 1 else 0 end)/count(*),4) as repeat_rate_pct from night_users;
-- Q9: Refund rate as refunded GMV divided by gross GMV
select hour_band,round(100.0*sum(refund_amount)/sum(gmv),4) as refund_rate_pct
from orders_clean where since_launch=1 group by hour_band;
-- Q10: Duplicate rows removed (after normalization)
select duplicates as duplicate_rows_removed from data_quality;
-- Q11: Raw UTC rows, prior to deduplication
select raw_utc as raw_utc_rows from data_quality;
-- Q12: Assigned-user ITT (including non-ordering users)
with night_counts as (
 select customer_id,count(*) as n from orders_clean
 where since_launch=1 and hour_band='Night' group by customer_id
), groups as (
 select experiment_group, count(*) as assigned_users, sum(coalesce(n,0)) as night_orders,
        avg(coalesce(n,0)) as orders_per_assigned_user
 from experiment_assignment a left join night_counts n on a.customer_id=n.customer_id
 group by experiment_group
)
select experiment_group, assigned_users, night_orders, round(orders_per_assigned_user,6) as orders_per_assigned_user,
 (select round(100.0*(max(case when experiment_group='free_delivery' then orders_per_assigned_user end)/
 max(case when experiment_group='control' then orders_per_assigned_user end)-1),4) from groups) as lift_pct
from groups order by experiment_group;
