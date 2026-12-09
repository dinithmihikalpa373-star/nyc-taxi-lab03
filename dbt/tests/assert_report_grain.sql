select pickup_date, pickup_borough
from {{ ref('daily_taxi_report') }}
group by pickup_date, pickup_borough
having count(*) <> 1
