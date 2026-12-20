-- ref_match_contrast: each token is one normalized lowercase word (letters and
-- digits only), the two tokens differ, the pair is not entered twice in either
-- order, and source_id is in ref_source.
select token_a, token_b, 'bad pair' as problem
from ref_match_contrast
where token_a is null or token_b is null
   or not regexp_full_match(token_a, '[a-z0-9]+')
   or not regexp_full_match(token_b, '[a-z0-9]+')
   or token_a = token_b
   or source_id is null
   or source_id not in (select source_id from ref_source where source_id is not null)
union all
select least(token_a, token_b), greatest(token_a, token_b), 'duplicate pair'
from ref_match_contrast
group by least(token_a, token_b), greatest(token_a, token_b)
having count(*) > 1
