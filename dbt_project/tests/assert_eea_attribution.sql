select series_id
from {{ ref('eu_macro_panel') }}
where source_id = 'eea'
  and (
    _source_attribution not like '%European Environment Agency (EEA)%'
    or _source_attribution not like '%CC BY 4.0%'
    or _license_id <> 'CC-BY-4.0-EEA'
  )
