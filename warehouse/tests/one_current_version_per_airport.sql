select airport_id from {{ ref('dim_airport') }}
group by airport_id having count(*) filter (where is_current) <> 1
