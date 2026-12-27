select geo_code
from {{ ref('eu_macro_panel') }}
where source_id = 'eurostat'
  and geo_code in ('US', 'CN', 'JP', 'GB', 'UK')
