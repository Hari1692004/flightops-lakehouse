-- One row per airline in the data. A code without a name yet keeps its code, so a
-- new airline never breaks the load: add it to seeds/airline_names.csv.
select airline_code, coalesce(n.airline_name, airline_code) as airline_name
from (select distinct airline_code from {{ ref('stg_flights') }})
left join {{ ref('airline_names') }} n using (airline_code)
