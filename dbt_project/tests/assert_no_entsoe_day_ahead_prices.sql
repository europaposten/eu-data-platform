select series_id
from {{ ref('eu_energy_flows') }}
where article = '12.1.d'
   or document_type = 'A44'
   or dataset_code = 'day_ahead_prices'
   or indicator = 'day_ahead_price'
