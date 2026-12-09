with expected as (
    select date(t.pickup_datetime) as pickup_date,
           coalesce(z.borough, 'Unknown') as pickup_borough,
           count(*) as trip_count,
           sum(t.fare_amount) as total_fare_amount,
           round(avg(t.trip_distance), 2) as average_trip_distance
    from {{ source('raw', 'yellow_taxi_trips') }} t
    left join {{ source('raw', 'taxi_zones') }} z
        on t.pickup_location_id = z.location_id
    group by 1, 2
), actual as (
    select * from {{ ref('daily_taxi_report') }}
)
select coalesce(e.pickup_date, a.pickup_date) as pickup_date,
       coalesce(e.pickup_borough, a.pickup_borough) as pickup_borough
from expected e full outer join actual a
    on e.pickup_date = a.pickup_date
   and e.pickup_borough = a.pickup_borough
where e.pickup_date is null or a.pickup_date is null
   or e.trip_count is distinct from a.trip_count
   or e.total_fare_amount is distinct from a.total_fare_amount
   or e.average_trip_distance is distinct from a.average_trip_distance
