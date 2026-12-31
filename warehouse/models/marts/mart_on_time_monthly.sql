-- Grain: month, airline and origin airport.
select
    md5(concat_ws('|', date_trunc('month', f.flight_date), f.airline_code, a.airport_id)) as mart_key,
    cast(date_trunc('month', f.flight_date) as date) as month_start,
    f.airline_code,
    a.airport_id as origin_airport_id,
    count(*) as flights,
    count(*) filter (where f.is_on_time) as on_time_flights,
    count(*) filter (where f.cancelled) as cancelled_flights,
    round(100.0 * count(*) filter (where f.is_on_time) / count(*), 2) as on_time_pct,
    sum(f.carrier_delay_min) as carrier_delay_min,
    sum(f.weather_delay_min) as weather_delay_min,
    sum(f.late_aircraft_delay_min) as late_aircraft_delay_min
from {{ ref('fct_flights') }} f
join {{ ref('dim_airport') }} a on f.origin_airport_seq_id = a.airport_seq_id
group by all
