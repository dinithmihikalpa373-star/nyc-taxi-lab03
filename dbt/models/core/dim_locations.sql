select location_id as location_key, borough, zone, service_zone
from {{ ref('stg_taxi_zones') }}
