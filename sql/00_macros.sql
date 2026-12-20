-- normalize_name: strip accents ("é" -> "e"), lowercase, collapse every run of
-- characters outside [a-z0-9] into one space, trim. Accents go first so an
-- accented letter keeps its base letter instead of becoming a space.
-- Plurals are kept (fuzzy matching handles them).
create or replace macro normalize_name(s) as
    trim(regexp_replace(lower(strip_accents(s)), '[^a-z0-9]+', ' ', 'g'));

-- singular_name: for fuzzy matching and the ambiguous guard. Takes a
-- normalized name. First an -es plural after ss, x, ch or sh loses "es"
-- ("presses" -> "press", "benches" -> "bench"); then ONE trailing 's' is
-- dropped from each token longer than 3 characters ("curls" -> "curl", "abs"
-- stays). Crude on purpose ("press" -> "pres", and "presses" -> "pres" too);
-- it is applied to both sides of every comparison, so it stays consistent.
create or replace macro singular_name(s) as
    regexp_replace(
        regexp_replace(s, '\b([a-z0-9]+(?:ss|x|ch|sh))es\b', '\1', 'g'),
        '\b([a-z0-9]{3,})s\b', '\1', 'g');
