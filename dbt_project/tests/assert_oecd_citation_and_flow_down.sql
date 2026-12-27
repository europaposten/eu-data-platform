select series_id
from {{ ref('eu_macro_panel') }}
where source_id = 'oecd'
  and (
    _source_attribution not like 'OECD (%'
    or _source_attribution not like '%accessed %'
    or _flow_down_required <> true
    or _license_id <> 'OECD-TERMS-DATA'
  )
