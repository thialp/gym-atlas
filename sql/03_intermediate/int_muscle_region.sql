-- int_muscle_region: one row per muscle, body map view and drawn region the
-- muscle lights in that view. A drawn region is a leaf muscle (one with no
-- parts) that has hexes in dim_body_hex in that view; a parent is never drawn.
-- Views: front and back draw the surface leaves of that side; deep_front and
-- deep_back draw the deep leaves of that side and the surface leaves of the
-- matching surface view that no deep muscle covers, which frames the body. A
-- muscle with view "both" is in all four views.
--   self      a surface leaf in a view it is drawn in, mapped to itself.
--   deep_self a deep leaf in its deep view, mapped to itself.
--   shown_as  a deep muscle (a leaf or a deep parent) in a surface view, mapped
--             to shown_as_muscle_id, or to that muscle's drawn parts when it
--             has parts.
--   covered   a surface leaf with no hexes in a deep view (a deep muscle is
--             drawn over all of it), mapped to the deep leaves drawn there whose
--             shown_as_muscle_id is that leaf or its parent.
--   part      a parent in any other case, mapped to every region its parts
--             light in that view (each part by the rules above).
-- Every candidate region is kept only when it has hexes in that view.
-- The views list below and the allowed views and rules in
-- tests/sql/muscle_region_rules.sql change together.
create or replace table int_muscle_region as
with views(view, side, is_deep) as (
    values ('front', 'front', false), ('back', 'back', false),
           ('deep_front', 'front', true), ('deep_back', 'back', true)
),
parents as (
    select distinct part_of_muscle_id as muscle_id
    from dim_muscle
    where part_of_muscle_id is not null
),
muscle_view as (
    select
        m.muscle_id,
        m.layer,
        m.shown_as_muscle_id,
        m.part_of_muscle_id,
        m.muscle_id in (select muscle_id from parents) as is_parent,
        v.view,
        v.is_deep
    from dim_muscle m
    join views v on m.view in (v.side, 'both')
),
hexes as (
    select distinct view, muscle_id from dim_body_hex where muscle_id is not null
),
candidate as (
    select muscle_id as region_muscle_id, view
    from muscle_view
    where not is_parent and (layer = 'surface' or is_deep)
),
drawn as (
    select c.region_muscle_id, c.view
    from candidate c
    join hexes h on h.view = c.view and h.muscle_id = c.region_muscle_id
),
-- shown_as targets, expanded to their parts when the target has parts
shown_target as (
    select m.muscle_id as target_id, m.muscle_id as region_muscle_id
    from dim_muscle m
    where m.muscle_id not in (select muscle_id from parents)
    union all
    select p.part_of_muscle_id, p.muscle_id
    from dim_muscle p
    where p.part_of_muscle_id is not null
),
own as (
    select muscle_id, view, muscle_id as region_muscle_id,
           case when is_deep and layer = 'deep' then 'deep_self' else 'self' end as rule
    from muscle_view
    where not is_parent and (layer = 'surface' or is_deep)
    union all
    select mv.muscle_id, mv.view, t.region_muscle_id, 'shown_as'
    from muscle_view mv
    join shown_target t on t.target_id = mv.shown_as_muscle_id
    where mv.layer = 'deep' and not mv.is_deep
),
covered as (
    select mv.muscle_id, mv.view, d.muscle_id as region_muscle_id, 'covered' as rule
    from muscle_view mv
    join dim_muscle d
      on d.layer = 'deep'
     and d.shown_as_muscle_id in (mv.muscle_id, mv.part_of_muscle_id)
    join drawn dr on dr.region_muscle_id = d.muscle_id and dr.view = mv.view
    where mv.is_deep and mv.layer = 'surface' and not mv.is_parent
      and not exists (select 1 from hexes h where h.view = mv.view and h.muscle_id = mv.muscle_id)
),
own_drawn as (
    select o.*
    from own o
    join drawn d on d.region_muscle_id = o.region_muscle_id and d.view = o.view
    union all
    select * from covered
),
from_parts as (
    select mv.muscle_id, mv.view, o.region_muscle_id, 'part' as rule
    from muscle_view mv
    join own_drawn o on o.view = mv.view
    join dim_muscle p on p.muscle_id = o.muscle_id and p.part_of_muscle_id = mv.muscle_id
    where mv.is_parent and not (mv.layer = 'deep' and not mv.is_deep)
)
select distinct muscle_id, view, region_muscle_id, rule
from (
    select muscle_id, view, region_muscle_id, rule from own_drawn
    union all
    select muscle_id, view, region_muscle_id, rule from from_parts
)
order by muscle_id, view, region_muscle_id;
