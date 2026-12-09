select f.pickup_date, coalesce(l.borough, 'Unknown') as pickup_borough,
       count(*) as trip_count, sum(f.fare_amount) as total_fare_amount,
       round(avg(f.trip_distance), 2) as average_trip_distance
from {{ ref('fct_trips') }} as f
left join {{ ref('dim_locations') }} as l on f.pickup_location_key = l.location_key
group by f.pickup_date, coalesce(l.borough, 'Unknown')
