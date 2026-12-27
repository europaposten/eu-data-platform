select series_id
from {{ ref('eu_energy_flows') }}
where geo_iso2 in ('MD', 'TR')
   or geo_code in ('MD', 'TR')
   or in_domain in ('MD', 'TR')
   or out_domain in ('MD', 'TR')
   or upper(coalesce(interconnector, '')) in ('BRITNED', 'IFA', 'NEMO LINK', 'NEMOLINK')
   or (
     data_item in (24, 26, 29, 30, 32, 33, 34, 35)
     and (
       geo_iso2 = 'UA'
       or in_domain = 'UA'
       or out_domain = 'UA'
     )
   )
