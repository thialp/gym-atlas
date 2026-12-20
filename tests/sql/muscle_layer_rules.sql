-- dim_muscle layer rules: a surface muscle is drawn as itself, so
-- shown_as_muscle_id must be empty; a deep muscle must name the surface
-- muscle it is drawn under (an existing surface row); layer and view must be
-- in their allowed sets.
select muscle_id, layer, view, shown_as_muscle_id, 'surface row with shown_as_muscle_id' as problem
from dim_muscle
where layer = 'surface' and shown_as_muscle_id is not null
union all
select muscle_id, layer, view, shown_as_muscle_id, 'deep row without shown_as_muscle_id'
from dim_muscle
where layer = 'deep' and shown_as_muscle_id is null
union all
select muscle_id, layer, view, shown_as_muscle_id, 'shown_as_muscle_id is not a surface muscle'
from dim_muscle
where shown_as_muscle_id is not null
  and shown_as_muscle_id not in (select muscle_id from dim_muscle where layer = 'surface' and muscle_id is not null)
union all
select muscle_id, layer, view, shown_as_muscle_id, 'layer or view outside allowed values'
from dim_muscle
where layer is null or layer not in ('surface', 'deep')
   or view is null or view not in ('front', 'back', 'both')
