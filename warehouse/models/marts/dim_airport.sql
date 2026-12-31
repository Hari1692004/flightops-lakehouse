-- One row per version of an airport (slowly changing dimension, type 2).
-- BTS issues a new airport_seq_id whenever an airport's details change, so the
-- history is real. Validity dates are as observed in the loaded flights.
with sightings as (
    select origin_airport_seq_id as airport_seq_id, origin_airport_id as airport_id,
           origin as airport_code, origin_city as city, origin_state as state, flight_date
    from {{ ref('stg_flights') }}
    union all
    select dest_airport_seq_id, dest_airport_id, dest, dest_city, dest_state, flight_date
    from {{ ref('stg_flights') }}
),
versions as (
    select airport_seq_id,
           arg_max(airport_id, flight_date) as airport_id,
           arg_max(airport_code, flight_date) as airport_code,
           arg_max(city, flight_date) as city,
           arg_max(state, flight_date) as state,
           min(flight_date) as valid_from
    from sightings
    group by airport_seq_id
)
select *,
       lead(valid_from) over w as valid_to,  -- exclusive; null means current
       lead(valid_from) over w is null as is_current
from versions
window w as (partition by airport_id order by valid_from, airport_seq_id)
