select 1
where (select coalesce(sum(delay_min), 0) from {{ ref('mart_delay_causes_monthly') }})
   <> (select coalesce(sum(late_aircraft_delay_min), 0) + coalesce(sum(carrier_delay_min), 0)
            + coalesce(sum(nas_delay_min), 0) + coalesce(sum(weather_delay_min), 0)
            + coalesce(sum(security_delay_min), 0)
       from {{ ref('fct_flights') }})
