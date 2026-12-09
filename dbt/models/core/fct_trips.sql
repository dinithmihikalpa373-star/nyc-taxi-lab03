select t.trip_id, t.pickup_datetime::date as pickup_date,
       t.pickup_datetime, t.dropoff_datetime,
       p.location_key as pickup_location_key,
       d.location_key as dropoff_location_key,
       t.vendor_id, t.payment_type, t.passenger_count, t.trip_distance,
       t.fare_amount, t.tip_amount, t.total_amount
from {{ ref('stg_yellow_taxi_trips') }} as t
left join {{ ref('dim_locations') }} as p on t.pickup_location_id = p.location_key
left join {{ ref('dim_locations') }} as d on t.dropoff_location_id = d.location_key
