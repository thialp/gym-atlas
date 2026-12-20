-- fact_exercise_muscle rules. Keys: exercise_id missing from dim_exercise or
-- out of scope; muscle_id missing from dim_muscle; source_id missing from
-- ref_source; the same exercise and muscle twice (two sources that disagree
-- must not give two rows). Allowed values: role, involvement, evidence.
-- Coverage: an in-scope exercise without a prime mover. Body map: a muscle that
-- is neither surface nor shown as a surface muscle. Parts: an exercise with a
-- parent muscle row and a row for one of its parts. Sources: an emg review or
-- emg study row whose source has no DOI or PubMed Central URL.
-- Level caps: a stabilizer above 2, or not below the exercise's highest prime
-- mover level (a stabilizer at 1 is always allowed); an
-- anatomy-derived prime mover above 2; an anatomy-derived synergist or
-- stabilizer not at 1; an anatomy-derived row above the highest EMG level of
-- the same exercise.
with study_source as (
    select source_id
    from ref_source
    where starts_with(url, 'https://doi.org/')
       or starts_with(url, 'https://pmc.ncbi.nlm.nih.gov/articles/PMC')
),
prime_max as (
    select exercise_id, max(involvement) as max_level
    from fact_exercise_muscle
    where role = 'prime mover'
    group by exercise_id
),
emg_max as (
    select exercise_id, max(involvement) as max_level
    from fact_exercise_muscle
    where evidence in ('emg review', 'emg study')
    group by exercise_id
)
select exercise_id, muscle_id, 'exercise_id not an in-scope dim_exercise row' as problem
from fact_exercise_muscle
where exercise_id is null
   or exercise_id not in (select exercise_id from dim_exercise where in_scope and exercise_id is not null)
union all
select exercise_id, muscle_id, 'muscle_id not in dim_muscle'
from fact_exercise_muscle
where muscle_id is null
   or muscle_id not in (select muscle_id from dim_muscle where muscle_id is not null)
union all
select exercise_id, muscle_id, 'source_id not in ref_source'
from fact_exercise_muscle
where source_id is null
   or source_id not in (select source_id from ref_source where source_id is not null)
union all
select exercise_id, muscle_id, 'exercise and muscle entered twice'
from fact_exercise_muscle
group by exercise_id, muscle_id
having count(*) > 1
union all
select exercise_id, muscle_id, 'role not allowed'
from fact_exercise_muscle
where role is null or role not in ('prime mover', 'synergist', 'stabilizer')
union all
select exercise_id, muscle_id, 'involvement not allowed'
from fact_exercise_muscle
where involvement is null or involvement not in (1, 2, 3)
union all
select exercise_id, muscle_id, 'evidence not allowed'
from fact_exercise_muscle
where evidence is null
   or evidence not in ('emg review', 'emg study', 'anatomy derivation', 'catalog')
union all
select exercise_id, null, 'in-scope exercise without a prime mover'
from dim_exercise
where in_scope
  and exercise_id not in (select exercise_id from fact_exercise_muscle
                          where role = 'prime mover' and exercise_id is not null)
union all
select f.exercise_id, f.muscle_id, 'muscle neither surface nor shown as a surface muscle'
from fact_exercise_muscle f
join dim_muscle m using (muscle_id)
where m.layer is distinct from 'surface'
  and (m.shown_as_muscle_id is null
       or m.shown_as_muscle_id not in (select muscle_id from dim_muscle where layer = 'surface'))
union all
select f.exercise_id, f.muscle_id, 'parent muscle listed beside one of its parts'
from fact_exercise_muscle f
where exists (select 1
              from fact_exercise_muscle p
              join dim_muscle m on m.muscle_id = p.muscle_id
              where p.exercise_id = f.exercise_id
                and m.part_of_muscle_id = f.muscle_id)
union all
select exercise_id, muscle_id, 'study row whose source has no DOI or PMC URL'
from fact_exercise_muscle
where evidence in ('emg review', 'emg study')
  and source_id not in (select source_id from study_source)
union all
select exercise_id, muscle_id, 'stabilizer above 2'
from fact_exercise_muscle
where role = 'stabilizer' and involvement > 2
union all
select f.exercise_id, f.muscle_id, 'stabilizer not below the highest prime mover'
from fact_exercise_muscle f
join prime_max p using (exercise_id)
where f.role = 'stabilizer' and f.involvement > 1 and f.involvement >= p.max_level
union all
select exercise_id, muscle_id, 'anatomy-derived prime mover above 2'
from fact_exercise_muscle
where evidence = 'anatomy derivation' and role = 'prime mover' and involvement > 2
union all
select exercise_id, muscle_id, 'anatomy-derived synergist or stabilizer not at 1'
from fact_exercise_muscle
where evidence = 'anatomy derivation' and role in ('synergist', 'stabilizer') and involvement <> 1
union all
select f.exercise_id, f.muscle_id, 'anatomy-derived row above the highest EMG level of the exercise'
from fact_exercise_muscle f
join emg_max e using (exercise_id)
where f.evidence = 'anatomy derivation' and f.involvement > e.max_level
