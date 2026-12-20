-- Matching constants (the tests depend on them).
set variable FUZZY_THRESHOLD = 0.90;  -- lowest similarity a fuzzy match may have
set variable FUZZY_MARGIN = 0.02;     -- how far the best type must beat any other qualifying type
set variable FUZZY_TOKEN_THRESHOLD = 0.88;  -- lowest similarity for two words to count as counterparts

-- int_gym_equipment_match: one row per distinct (gym_id, raw_name) in
-- input_gym_equipment, never dropped.
--   1. exact alias: normalize_name(raw_name) equals an alias_normalized; score 1.0.
--   2. a name whose singular_name equals the singular_name of a name in
--      ref_equipment_ambiguous ("Rows" as well as "row"): unmatched, type and
--      score null.
--   3. fuzzy: jaro_winkler_similarity between singular_name of both sides.
--      A candidate alias is dropped when the two token sets differ by a
--      ref_match_contrast pair (one side has token_a and not token_b, the other
--      has token_b and not token_a, either order). It is also dropped by the
--      token gate: split both singular names into words and ignore the word
--      "machine"; every word on each side needs a counterpart on the other side
--      with jaro_winkler_similarity >= FUZZY_TOKEN_THRESHOLD, and each side
--      needs at least one word ("seated leg extension" is not "seated back
--      extension": "leg" has no counterpart). Candidates below
--      FUZZY_THRESHOLD do not qualify. The best type is the top score (ties:
--      shorter alias, then equipment_type_id); it is accepted only if no other
--      type qualifies or it beats the best other type by at least FUZZY_MARGIN.
--   4. otherwise unmatched, type null, score = best similarity left after the
--      contrast filter and the token gate (null if none).
-- Core SQL only (no lambdas): the gate is written with unnest and joins.
create or replace table int_gym_equipment_match as
with
input_names as (
    select distinct gym_id, raw_name, normalize_name(raw_name) as raw_name_normalized
    from input_gym_equipment
),
aliases as (
    select distinct
        alias_normalized,
        equipment_type_id,
        singular_name(alias_normalized) as alias_singular
    from ref_equipment_alias
),
contrast as (
    select singular_name(normalize_name(token_a)) as tok_x,
           singular_name(normalize_name(token_b)) as tok_y
    from ref_match_contrast
    union
    select singular_name(normalize_name(token_b)),
           singular_name(normalize_name(token_a))
    from ref_match_contrast
),
exact as (
    select i.gym_id, i.raw_name, min(a.equipment_type_id) as equipment_type_id
    from input_names i
    join aliases a on a.alias_normalized = i.raw_name_normalized
    group by i.gym_id, i.raw_name
),
ambiguous as (
    select distinct i.gym_id, i.raw_name
    from input_names i
    join ref_equipment_ambiguous r
      on singular_name(r.name_normalized) = singular_name(i.raw_name_normalized)
),
to_fuzz as (
    select i.*, string_split(singular_name(i.raw_name_normalized), ' ') as raw_tokens,
           singular_name(i.raw_name_normalized) as raw_singular
    from input_names i
    anti join exact e using (gym_id, raw_name)
    anti join ambiguous b using (gym_id, raw_name)
),
contrast_ok as (
    select
        f.gym_id, f.raw_name, a.equipment_type_id, a.alias_singular,
        jaro_winkler_similarity(f.raw_singular, a.alias_singular) as score
    from to_fuzz f
    cross join aliases a
    where not exists (
        select 1
        from contrast c
        where list_contains(f.raw_tokens, c.tok_x)
          and not list_contains(f.raw_tokens, c.tok_y)
          and list_contains(string_split(a.alias_singular, ' '), c.tok_y)
          and not list_contains(string_split(a.alias_singular, ' '), c.tok_x)
    )
),
raw_words as (
    select distinct gym_id, raw_name, word
    from (select gym_id, raw_name, unnest(raw_tokens) as word from to_fuzz)
    where word <> '' and word <> 'machine'
),
alias_words as (
    select distinct alias_singular, word
    from (select alias_singular, unnest(string_split(alias_singular, ' ')) as word
          from (select distinct alias_singular from aliases))
    where word <> '' and word <> 'machine'
),
word_pairs as (
    -- every raw word against every alias word, for the candidate pairs only
    select c.gym_id, c.raw_name, c.alias_singular,
           r.word as raw_word, w.word as alias_word,
           jaro_winkler_similarity(r.word, w.word) >= getvariable('FUZZY_TOKEN_THRESHOLD') as close
    from (select distinct gym_id, raw_name, alias_singular from contrast_ok) c
    join raw_words r on r.gym_id = c.gym_id and r.raw_name = c.raw_name
    join alias_words w on w.alias_singular = c.alias_singular
),
gate_fail as (
    -- a raw word with no counterpart among the alias words, or the reverse
    select gym_id, raw_name, alias_singular
    from word_pairs group by gym_id, raw_name, alias_singular, raw_word
    having not bool_or(close)
    union
    select gym_id, raw_name, alias_singular
    from word_pairs group by gym_id, raw_name, alias_singular, alias_word
    having not bool_or(close)
),
candidates as (
    -- word_pairs only has rows when both sides have at least one word
    select c.*
    from contrast_ok c
    semi join (select distinct gym_id, raw_name, alias_singular from word_pairs) p
      using (gym_id, raw_name, alias_singular)
    anti join gate_fail g using (gym_id, raw_name, alias_singular)
),
best_per_type as (
    -- each type's best alias for this name
    select * from candidates
    qualify row_number() over (
        partition by gym_id, raw_name, equipment_type_id
        order by score desc, length(alias_singular), alias_singular
    ) = 1
),
ranked_types as (
    select *,
        row_number() over (
            partition by gym_id, raw_name
            order by score desc, length(alias_singular), equipment_type_id
        ) as type_rank
    from best_per_type
),
fuzzy as (
    select
        t1.gym_id, t1.raw_name, t1.score,
        case
            when t1.score >= getvariable('FUZZY_THRESHOLD')
             and (t2.score is null
                  or t2.score < getvariable('FUZZY_THRESHOLD')
                  or t1.score - t2.score >= getvariable('FUZZY_MARGIN'))
            then t1.equipment_type_id
        end as accepted_type_id
    from ranked_types t1
    left join ranked_types t2
      on t2.gym_id = t1.gym_id and t2.raw_name = t1.raw_name and t2.type_rank = 2
    where t1.type_rank = 1
)
select
    i.gym_id,
    i.raw_name,
    i.raw_name_normalized,
    coalesce(e.equipment_type_id, z.accepted_type_id) as equipment_type_id,
    case
        when e.equipment_type_id is not null then 'exact alias'
        when z.accepted_type_id is not null then 'fuzzy'
        else 'unmatched'
    end as match_method,
    case
        when e.equipment_type_id is not null then 1.0::double
        else z.score
    end as match_score
from input_names i
left join exact e using (gym_id, raw_name)
left join fuzzy z using (gym_id, raw_name)
order by i.gym_id, i.raw_name;
