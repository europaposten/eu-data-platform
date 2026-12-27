select series_id
from {{ ref('eu_macro_panel') }}
where source_id = 'dst'
  and _source_attribution not like 'StatBank.dk/%'
  and _source_attribution not like 'Egne beregninger på baggrund af data fra Danmarks Statistik. StatBank.dk/%'
