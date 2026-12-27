select geo_iso2
from (
    select 'AT' as geo_iso2 union all
    select 'BE' union all
    select 'BG' union all
    select 'HR' union all
    select 'CY' union all
    select 'CZ' union all
    select 'DK' union all
    select 'EE' union all
    select 'FI' union all
    select 'FR' union all
    select 'DE' union all
    select 'GR' union all
    select 'HU' union all
    select 'IE' union all
    select 'IT' union all
    select 'LV' union all
    select 'LT' union all
    select 'LU' union all
    select 'MT' union all
    select 'NL' union all
    select 'PL' union all
    select 'PT' union all
    select 'RO' union all
    select 'SK' union all
    select 'SI' union all
    select 'ES' union all
    select 'SE'
) as members
