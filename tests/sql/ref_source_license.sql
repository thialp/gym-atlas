-- ref_source license and use: empty license, use outside the allowed set,
-- or empty url / empty accessed_on outside the three sources that have no
-- single page to open (manufacturer catalogs, sample gym survey, Gym Atlas).
select source_id, license, use, url, accessed_on
from ref_source
where license is null or trim(license) = ''
   or use is null or use not in ('copied', 'facts cited', 'studied only')
   or (((url is null or trim(url) = '') or accessed_on is null)
       and source_id not in ('src_manufacturer_catalogs', 'src_sample_gym_survey', 'src_gym_atlas'))
