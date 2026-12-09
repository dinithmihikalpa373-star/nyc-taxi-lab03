select trip_id, pickup_datetime, dropoff_datetime, vendor_id,
       passenger_count, pickup_location_id, dropoff_location_id,
       payment_type, trip_distance, fare_amount, tip_amount, total_amount
from {{ source('raw', 'yellow_taxi_trips') }}
