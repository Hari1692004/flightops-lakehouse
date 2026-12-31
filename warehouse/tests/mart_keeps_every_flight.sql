select 1
where (select sum(flights) from {{ ref('mart_on_time_monthly') }})
   <> (select count(*) from {{ ref('fct_flights') }})
