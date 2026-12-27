select series_id
from {{ ref('eu_macro_panel') }}
where source_id = 'ecb'
  and _source_attribution <> 'Source: ECB statistics.'
