select series_id, period, count(*) as n
from {{ ref('eu_macro_panel') }}
group by series_id, period
having count(*) > 1
