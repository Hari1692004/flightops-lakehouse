select flight_key from {{ ref('fct_flights') }}
where (cancelled or diverted) and is_on_time
