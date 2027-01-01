-- Grain: month, airline, origin airport and cause of delay.
-- BTS gives causes only for flights that arrive 15 or more minutes late.
with monthly as (
    select
        cast(date_trunc('month', f.flight_date) as date) as month_start,
        f.airline_code,
        a.airport_id as origin_airport_id,
        sum(f.late_aircraft_delay_min) as "Late aircraft",
        sum(f.carrier_delay_min) as "Airline",
        sum(f.nas_delay_min) as "Air traffic system",
        sum(f.weather_delay_min) as "Extreme weather",
        sum(f.security_delay_min) as "Security"
    from {{ ref('fct_flights') }} f
    join {{ ref('dim_airport') }} a on f.origin_airport_seq_id = a.airport_seq_id
    group by all
)
select
    md5(concat_ws('|', month_start, airline_code, origin_airport_id, cause)) as cause_key,
    month_start, airline_code, origin_airport_id, cause, delay_min
from monthly
unpivot (delay_min for cause in
    ("Late aircraft", "Airline", "Air traffic system", "Extreme weather", "Security"))
where delay_min > 0
