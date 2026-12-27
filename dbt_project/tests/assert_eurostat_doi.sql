select series_id
from {{ ref('eu_macro_panel') }}
where source_id = 'eurostat'
  and (
    _doi is null
    or _source_attribution not like '%DOI:%'
    or _access_date is null
  )
