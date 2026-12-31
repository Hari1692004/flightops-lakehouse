-- Grain: one row per scheduled flight.
select
    flight_key, flight_date, airline_code, flight_number, tail_number,
    origin_airport_seq_id, dest_airport_seq_id,
    cancelled, diverted, is_on_time, dep_delay_min, arr_delay_min, distance_miles,
    carrier_delay_min, weather_delay_min, nas_delay_min, security_delay_min,
    late_aircraft_delay_min
from {{ ref('stg_flights') }}
