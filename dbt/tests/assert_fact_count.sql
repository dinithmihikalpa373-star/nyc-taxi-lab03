select 1 as mismatch
where (select count(*) from {{ ref('fct_trips') }})
   <> (select count(*) from {{ source('raw', 'yellow_taxi_trips') }})
